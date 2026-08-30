import logging
from datetime import datetime, timezone, timedelta
from typing import Tuple, Optional, List, Dict
from sqlalchemy.orm import Session
from app.models import Product, ProductListing, PriceObservation, NotificationEvent
from app.notifications import notification_service

logger = logging.getLogger(__name__)

def evaluate_price_status(price: Optional[float], target_price: float, max_price: float) -> Tuple[str, str]:
    """
    Evaluates price status and returns (status_code, recommendation_text).
    """
    if price is None or price <= 0:
        return ("FETCH_FAILED", "Unable to retrieve price observation.")
    
    if price <= target_price:
        return (
            "BUY_NOW",
            f"🔥 BUY NOW! Price (₹{price:,.0f}) is at or below target price of ₹{target_price:,.0f}."
        )
    elif price <= 1800:
        return (
            "GOOD_PRICE",
            f"✨ GOOD PRICE! Price (₹{price:,.0f}) is close to target (₹{target_price:,.0f}). Great buy if needed soon."
        )
    elif price <= 1900:
        return (
            "NEAR_TARGET",
            f"📈 NEAR TARGET. Price (₹{price:,.0f}) is within ₹{price - target_price:,.0f} of target."
        )
    elif price <= max_price:
        return (
            "WAIT",
            f"⏳ WAIT. Price (₹{price:,.0f}) is above target (₹{target_price:,.0f}) but within max budget (₹{max_price:,.0f})."
        )
    else:
        return (
            "ABOVE_BUDGET",
            f"❌ ABOVE BUDGET. Price (₹{price:,.0f}) exceeds maximum budget of ₹{max_price:,.0f}."
        )


async def process_price_observations(
    db: Session,
    product: Product,
    observations_map: Dict[ProductListing, PriceObservation],
    is_scheduled_run: bool = False
) -> Dict:
    """
    Processes observations for a product across all listings, updates DB, calculates lowest price,
    evaluates alert triggers, and dispatches Telegram notifications with deduplication.
    """
    successful_prices = [
        obs.price for obs in observations_map.values() 
        if obs.status == "SUCCESS" and obs.price is not None
    ]

    lowest_obs = None
    lowest_price = None
    if successful_prices:
        lowest_price = min(successful_prices)
        for listing, obs in observations_map.items():
            if obs.price == lowest_price:
                lowest_obs = (listing, obs)
                break

    # Determine overall product decision status
    if lowest_price:
        status, reason = evaluate_price_status(lowest_price, product.target_price, product.max_price)
    else:
        status, reason = ("UNAVAILABLE", "No active retailers offered a valid price observation.")

    # Historical lowest check
    all_past_prices = [
        p[0] for p in db.query(PriceObservation.price)
        .join(ProductListing)
        .filter(ProductListing.product_id == product.id, PriceObservation.status == "SUCCESS", PriceObservation.price.isnot(None))
        .all()
    ]
    
    historical_low = min(all_past_prices) if all_past_prices else lowest_price

    alert_sent = False

    # Check alert triggers per listing
    for listing, obs in observations_map.items():
        if obs.status != "SUCCESS" or obs.price is None:
            continue

        obs_price = obs.price
        retailer_name = listing.retailer.name if listing.retailer else "Retailer"

        # 1. Check Target Price Reached
        if obs_price <= product.target_price:
            if not is_duplicate_alert(db, product.id, listing.id, "TARGET_REACHED", obs_price):
                msg = (
                    f"🔥 <b>TARGET PRICE REACHED</b>\n\n"
                    f"<b>{product.name}</b>\n"
                    f"🏬 <b>Store:</b> {retailer_name}\n"
                    f"💰 <b>Current Price:</b> ₹{obs_price:,.0f}\n"
                    f"🎯 <b>Target:</b> ₹{product.target_price:,.0f}\n"
                    f"📉 <b>Historical Low:</b> ₹{(historical_low or obs_price):,.0f}\n"
                    f"👤 <b>Seller:</b> {obs.seller or listing.seller or 'N/A'}\n\n"
                    f"👉 <a href='{listing.url}'>BUY NOW ON {retailer_name.upper()}</a>"
                )
                success, err = await notification_service.send_telegram_message(msg)
                record_notification_event(db, product.id, listing.id, "TARGET_REACHED", msg, obs_price, success, err)
                alert_sent = True

        # 2. Check Exceptional Deal (<= historical low)
        elif historical_low and obs_price <= historical_low:
            if not is_duplicate_alert(db, product.id, listing.id, "EXCEPTIONAL_DEAL", obs_price):
                msg = (
                    f"🚨 <b>EXCEPTIONAL DEAL</b>\n\n"
                    f"<b>{product.name}</b>\n"
                    f"🏬 <b>Store:</b> {retailer_name}\n"
                    f"💰 <b>Current:</b> ₹{obs_price:,.0f}\n"
                    f"🏆 <b>Historical Low:</b> ₹{historical_low:,.0f}\n"
                    f"Status: Lowest price ever observed!\n\n"
                    f"👉 <a href='{listing.url}'>VIEW DEAL ON {retailer_name.upper()}</a>"
                )
                success, err = await notification_service.send_telegram_message(msg)
                record_notification_event(db, product.id, listing.id, "EXCEPTIONAL_DEAL", msg, obs_price, success, err)
                alert_sent = True

        # 3. Check Price Drop (>= 5% drop from previous observation on same listing)
        prev_obs = (
            db.query(PriceObservation)
            .filter(PriceObservation.listing_id == listing.id, PriceObservation.status == "SUCCESS", PriceObservation.price.isnot(None))
            .order_by(PriceObservation.checked_at.desc())
            .offset(1)  # Get the previous one before current
            .first()
        )
        if prev_obs and prev_obs.price and prev_obs.price > obs_price:
            drop_val = prev_obs.price - obs_price
            drop_pct = (drop_val / prev_obs.price) * 100
            if drop_pct >= 5.0 and not is_duplicate_alert(db, product.id, listing.id, "PRICE_DROP", obs_price):
                msg = (
                    f"📉 <b>PRICE DROP ALERT</b>\n\n"
                    f"<b>{product.name}</b>\n"
                    f"🏬 <b>Store:</b> {retailer_name}\n"
                    f"💸 ₹{prev_obs.price:,.0f} ➔ <b>₹{obs_price:,.0f}</b> (Drop: ₹{drop_val:,.0f})\n"
                    f"🎯 <b>Target:</b> ₹{product.target_price:,.0f}\n"
                    f"Status: {status}\n\n"
                    f"👉 <a href='{listing.url}'>VIEW OFFER ON {retailer_name.upper()}</a>"
                )
                success, err = await notification_service.send_telegram_message(msg)
                record_notification_event(db, product.id, listing.id, "PRICE_DROP", msg, obs_price, success, err)
                alert_sent = True

    # 4. If scheduled run, send Daily Report (if enabled and no high-priority alert was sent)
    if is_scheduled_run and not alert_sent:
        store_lines = []
        buy_links = []
        for listing, obs in observations_map.items():
            rname = listing.retailer.name if listing.retailer else "Store"
            if obs.status == "SUCCESS" and obs.price:
                store_lines.append(f"• <a href='{listing.url}'><b>{rname}</b></a>: ₹{obs.price:,.0f}")
                buy_links.append(f"<a href='{listing.url}'>🛒 {rname}</a>")
            else:
                store_lines.append(f"• <a href='{listing.url}'><b>{rname}</b></a>: {obs.status}")
        
        stores_summary = "\n".join(store_lines)
        links_summary = " | ".join(buy_links) if buy_links else ""
        
        daily_msg = (
            f"⌨️ <b>Daily Price Summary</b>\n\n"
            f"<b>{product.name}</b>\n"
            f"{stores_summary}\n\n"
            f"🏆 <b>Lowest Today:</b> ₹{lowest_price:,.0f}\n" if lowest_price else "🏆 <b>Lowest Today:</b> N/A\n"
            f"🎯 <b>Target:</b> ₹{product.target_price:,.0f}\n"
            f"💰 <b>Max Budget:</b> ₹{product.max_price:,.0f}\n"
            f"Status: <b>{status}</b>\n\n"
            f"<b>Direct Links:</b> {links_summary}"
        )
        if not is_duplicate_alert(db, product.id, None, "DAILY_REPORT", lowest_price or 0, window_hours=18):
            success, err = await notification_service.send_telegram_message(daily_msg)
            record_notification_event(db, product.id, None, "DAILY_REPORT", daily_msg, lowest_price, success, err)

    return {
        "lowest_price": lowest_price,
        "decision_status": status,
        "recommendation_reason": reason,
        "historical_low": historical_low
    }


def is_duplicate_alert(
    db: Session,
    product_id: int,
    listing_id: Optional[int],
    alert_type: str,
    price: float,
    window_hours: int = 12
) -> bool:
    """
    Prevents duplicate Telegram notifications within a time window if price hasn't changed.
    """
    cutoff = datetime.now(timezone.utc) - timedelta(hours=window_hours)
    query = (
        db.query(NotificationEvent)
        .filter(
            NotificationEvent.product_id == product_id,
            NotificationEvent.type == alert_type,
            NotificationEvent.price == price,
            NotificationEvent.sent_at >= cutoff,
            NotificationEvent.success == True
        )
    )
    if listing_id is not None:
        query = query.filter(NotificationEvent.listing_id == listing_id)
        
    existing = query.first()
    return existing is not None


def record_notification_event(
    db: Session,
    product_id: int,
    listing_id: Optional[int],
    alert_type: str,
    message: str,
    price: Optional[float],
    success: bool,
    error_message: Optional[str]
):
    event = NotificationEvent(
        product_id=product_id,
        listing_id=listing_id,
        type=alert_type,
        message=message,
        price=price,
        sent_at=datetime.now(timezone.utc),
        success=success,
        error_message=error_message
    )
    db.add(event)
    db.commit()
