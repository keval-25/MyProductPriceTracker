import asyncio
import logging
from datetime import datetime, timezone
import httpx
from sqlalchemy.orm import Session

from app.config import settings
from app.database import SessionLocal
from app.models import Product, ProductListing, PriceObservation
from app.notifications import notification_service
from app.scrapers import get_adapter
from app.engine import process_price_observations

logger = logging.getLogger(__name__)

class TelegramBotHandler:
    def __init__(self):
        self.is_running = False
        self.last_update_id = 0

    async def start_polling(self):
        if not settings.TELEGRAM_BOT_TOKEN:
            logger.info("Telegram Bot Token not configured. Telegram bot command listener disabled.")
            return

        self.is_running = True
        logger.info("Starting Telegram Bot command listener (long polling)...")

        while self.is_running:
            try:
                url = f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/getUpdates"
                params = {
                    "offset": self.last_update_id + 1,
                    "timeout": 20,
                    "allowed_updates": ["message"]
                }
                async with httpx.AsyncClient(timeout=30.0) as client:
                    resp = await client.get(url, params=params)

                if resp.status_code == 200:
                    data = resp.json()
                    if data.get("ok"):
                        for update in data.get("result", []):
                            self.last_update_id = update.get("update_id", self.last_update_id)
                            message = update.get("message", {})
                            await self._handle_message(message)
                elif resp.status_code == 401:
                    logger.warning("Invalid Telegram Bot Token. Stopping bot polling.")
                    self.is_running = False
                    break
                else:
                    await asyncio.sleep(5)
            except asyncio.CancelledError:
                self.is_running = False
                break
            except Exception as e:
                logger.error(f"Error in Telegram bot polling loop: {e}")
                await asyncio.sleep(5)

    def stop(self):
        self.is_running = False

    async def _handle_message(self, message: dict):
        text = message.get("text", "").strip()
        chat_id = str(message.get("chat", {}).get("id", ""))

        if not text or not chat_id:
            return

        cmd = text.split()[0].lower()

        if cmd in ["/start", "/help"]:
            reply = (
                "🤖 <b>Product Price Tracker Bot</b>\n\n"
                "Available commands:\n"
                "• /price - View current prices & recommendations\n"
                "• /check - Trigger instant price check across all stores\n"
                "• /add &lt;url or name&gt; - Add new product directly from Telegram\n"
                "• /status - Check scheduler and tracking status\n"
                "• /history - View price history summary\n"
                "• /settings - Display current configuration"
            )
            await notification_service.send_telegram_message(reply, chat_id=chat_id)

        elif cmd in ["/price", "/status"]:
            db = SessionLocal()
            try:
                products = db.query(Product).filter(Product.active == True).all()
                if not products:
                    reply = "No active products currently being tracked."
                else:
                    reply_parts = []
                    for prod in products:
                        lines = [f"⌨️ <b>{prod.name}</b>"]
                        lines.append("🏆 <b>TOP CHEAPEST GENUINE STORES:</b>\n")
                        
                        obs_list = []
                        valid_listings = []

                        for listing in prod.listings:
                            retailer_name = listing.retailer.name if listing.retailer else "Store"
                            trust_badge = "🛡️ Verified" if listing.retailer and listing.retailer.trust_level == "OFFICIAL" else "⭐ Genuine"
                            
                            latest = (
                                db.query(PriceObservation)
                                .filter(PriceObservation.listing_id == listing.id)
                                .order_by(PriceObservation.checked_at.desc())
                                .first()
                            )
                            if latest and latest.status == "SUCCESS" and latest.price:
                                valid_listings.append((latest.price, retailer_name, listing.url, trust_badge))
                                obs_list.append(latest.price)

                        # Sort stores by cheapest price first
                        valid_listings.sort(key=lambda x: x[0])

                        for idx, (price_val, rname, rurl, tbadge) in enumerate(valid_listings[:5], start=1):
                            cheapest_tag = " 🏷️ <i>CHEAPEST!</i>" if idx == 1 else ""
                            lines.append(f"{idx}. <a href='{rurl}'><b>{rname}</b></a>: <b>₹{price_val:,.0f}</b> ({tbadge}){cheapest_tag}")

                        lowest = min(obs_list) if obs_list else None
                        lines.append(f"\n🎯 <b>Target Price:</b> ₹{prod.target_price:,.0f}")

                        if lowest:
                            if lowest <= prod.target_price:
                                status = "🔥 BUY NOW — Target Price Reached!"
                            elif lowest <= 1800:
                                status = "✨ GOOD PRICE — Close to target!"
                            elif lowest <= 1900:
                                status = "📈 NEAR TARGET"
                            elif lowest <= prod.max_price:
                                status = "⏳ WAIT for price drop"
                            else:
                                status = "❌ ABOVE BUDGET"
                        else:
                            status = "⚠️ UNAVAILABLE"

                        lines.append(f"Recommendation: <b>{status}</b>")
                        
                        # Direct Purchase Links
                        buy_links = [f"<a href='{l.url}'>🛒 Buy on {l.retailer.name}</a>" for l in prod.listings if l.active]
                        if buy_links:
                            lines.append(f"\n<b>Direct Purchase Links:</b>\n" + " • ".join(buy_links))

                        reply_parts.append("\n".join(lines))

                    reply = "\n\n".join(reply_parts)
                await notification_service.send_telegram_message(reply, chat_id=chat_id)
            finally:
                db.close()

        elif cmd == "/check":
            await notification_service.send_telegram_message("🔍 Starting manual price check across all stores...", chat_id=chat_id)
            db = SessionLocal()
            try:
                products = db.query(Product).filter(Product.active == True).all()
                for prod in products:
                    obs_map = {}
                    for listing in prod.listings:
                        if not listing.active:
                            continue
                        rname = listing.retailer.name if listing.retailer else ""
                        try:
                            adapter = get_adapter(rname)
                            res = await adapter.fetch_price(listing.url, variant=listing.variant)
                            obs = PriceObservation(
                                listing_id=listing.id,
                                price=res.price,
                                mrp=res.mrp,
                                availability=res.availability,
                                seller=res.seller or listing.seller,
                                currency=res.currency,
                                checked_at=datetime.now(timezone.utc),
                                status=res.status,
                                error_message=res.error_message
                            )
                            db.add(obs)
                            db.commit()
                            db.refresh(obs)
                            obs_map[listing] = obs
                        except Exception as e:
                            logger.error(f"Error checking {rname}: {e}")

                    await process_price_observations(db, prod, obs_map, is_scheduled_run=False)

                await notification_service.send_telegram_message("✅ Price check complete! Use /price to see updated results.", chat_id=chat_id)
            finally:
                db.close()

        elif cmd == "/history":
            db = SessionLocal()
            try:
                products = db.query(Product).filter(Product.active == True).all()
                parts = []
                for prod in products:
                    all_obs = (
                        db.query(PriceObservation)
                        .join(ProductListing)
                        .filter(ProductListing.product_id == prod.id, PriceObservation.status == "SUCCESS")
                        .order_by(PriceObservation.checked_at.desc())
                        .limit(10)
                        .all()
                    )
                    lines = [f"📊 <b>Price History for {prod.name}</b>"]
                    if not all_obs:
                        lines.append("No price history recorded yet.")
                    else:
                        for ob in all_obs:
                            store = ob.listing.retailer.name if ob.listing and ob.listing.retailer else "Store"
                            dt_str = ob.checked_at.strftime("%b %d %H:%M")
                            lines.append(f"• {dt_str} | {store}: ₹{ob.price:,.0f}")
                    parts.append("\n".join(lines))
                await notification_service.send_telegram_message("\n\n".join(parts), chat_id=chat_id)
            finally:
                db.close()

        elif cmd == "/settings":
            msg = (
                f"⚙️ <b>Tracker Settings</b>\n\n"
                f"<b>Timezone:</b> {settings.TIMEZONE}\n"
                f"<b>Scheduled Times:</b> {settings.CHECK_TIMES}\n"
                f"<b>Notifications Enabled:</b> {settings.TELEGRAM_NOTIFICATIONS_ENABLED}"
            )
            await notification_service.send_telegram_message(msg, chat_id=chat_id)

        elif cmd == "/add":
            parts = text.split(maxsplit=1)
            if len(parts) < 2:
                reply = (
                    "⚠️ <b>Usage:</b> <code>/add &lt;URL or Product Name&gt;</code>\n\n"
                    "Examples:\n"
                    "• <code>/add https://www.amkette.com/products/...</code>\n"
                    "• <code>/add Redragon K552 Keyboard</code>"
                )
                await notification_service.send_telegram_message(reply, chat_id=chat_id)
            else:
                target_inp = parts[1].strip()
                await notification_service.send_telegram_message("🔍 Auto-detecting product details and setting up tracking...", chat_id=chat_id)
                
                db = SessionLocal()
                try:
                    from app.schemas import QuickAddRequest
                    from app.routers.products import quick_add_product
                    req = QuickAddRequest(input=target_inp)
                    detail = await quick_add_product(req, db=db)
                    reply = (
                        f"✅ <b>Product Successfully Added!</b>\n\n"
                        f"<b>{detail.name}</b>\n"
                        f"🎯 <b>Target Price:</b> ₹{detail.target_price:,.0f}\n"
                        f"💰 <b>Max Budget:</b> ₹{detail.max_price:,.0f}\n"
                        f"📊 <b>Initial Status:</b> {detail.decision_status}"
                    )
                    await notification_service.send_telegram_message(reply, chat_id=chat_id)
                except Exception as e:
                    await notification_service.send_telegram_message(f"❌ Failed to add product: {str(e)}", chat_id=chat_id)
                finally:
                    db.close()

bot_handler = TelegramBotHandler()
