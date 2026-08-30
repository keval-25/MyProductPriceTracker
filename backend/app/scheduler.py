import logging
from datetime import datetime, timezone, date
from typing import Optional, List, Dict
import pytz
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from sqlalchemy.orm import Session

from app.config import settings
from app.database import SessionLocal
from app.models import Product, ProductListing, PriceObservation
from app.scrapers import get_adapter
from app.engine import process_price_observations

logger = logging.getLogger(__name__)

class PriceCheckScheduler:
    def __init__(self):
        self.scheduler = AsyncIOScheduler()
        self.last_check_time: Optional[datetime] = None
        self.last_failed_check: Optional[str] = None
        self.checks_today_count: int = 0
        self.last_check_date: Optional[date] = None

    def start(self):
        tz = pytz.timezone(settings.TIMEZONE)
        self.scheduler.configure(timezone=tz)

        # Parse check times e.g. "10:00,20:00"
        times = settings.CHECK_TIMES.split(",")
        for t in times:
            t = t.strip()
            if ":" in t:
                hour, minute = t.split(":")
                trigger = CronTrigger(hour=int(hour), minute=int(minute), timezone=tz)
                self.scheduler.add_job(
                    self.execute_scheduled_checks,
                    trigger=trigger,
                    id=f"scheduled_check_{t}",
                    replace_existing=True
                )
                logger.info(f"Scheduled daily price check job registered for {t} ({settings.TIMEZONE})")

        self.scheduler.start()

    def get_info(self) -> Dict:
        next_job = self.scheduler.get_jobs()
        next_run_str = None
        if next_job:
            next_run_times = [j.next_run_time for j in next_job if j.next_run_time]
            if next_run_times:
                next_run_str = min(next_run_times).isoformat()

        # Reset checks_today if date changed
        today = datetime.now(pytz.timezone(settings.TIMEZONE)).date()
        if self.last_check_date != today:
            self.checks_today_count = 0
            self.last_check_date = today

        return {
            "timezone": settings.TIMEZONE,
            "check_times": [t.strip() for t in settings.CHECK_TIMES.split(",")],
            "next_check": next_run_str,
            "last_check": self.last_check_time.isoformat() if self.last_check_time else None,
            "last_failed_check": self.last_failed_check,
            "checks_today": self.checks_today_count
        }

    async def execute_scheduled_checks(self):
        logger.info("Executing scheduled price checks...")
        await self.run_all_checks(is_scheduled_run=True)

    async def run_all_checks(self, is_scheduled_run: bool = False) -> List[Dict]:
        now = datetime.now(timezone.utc)
        self.last_check_time = now
        
        today = datetime.now(pytz.timezone(settings.TIMEZONE)).date()
        if self.last_check_date != today:
            self.checks_today_count = 1
            self.last_check_date = today
        else:
            self.checks_today_count += 1

        db = SessionLocal()
        results = []
        try:
            products = db.query(Product).filter(Product.active == True).all()
            for prod in products:
                obs_map = {}
                prod_results = []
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
                            checked_at=now,
                            status=res.status,
                            error_message=res.error_message
                        )
                        db.add(obs)
                        db.commit()
                        db.refresh(obs)
                        obs_map[listing] = obs

                        if res.status != "SUCCESS":
                            self.last_failed_check = f"{rname}: {res.error_message or 'Fetch failed'}"

                        prod_results.append({
                            "retailer": rname,
                            "status": res.status,
                            "price": res.price,
                            "mrp": res.mrp,
                            "seller": res.seller or listing.seller,
                            "availability": res.availability,
                            "message": res.error_message or "Successfully checked"
                        })
                    except Exception as e:
                        logger.error(f"Error checking listing {listing.id} on {rname}: {e}", exc_info=True)
                        self.last_failed_check = f"{rname}: {str(e)}"
                        prod_results.append({
                            "retailer": rname,
                            "status": "FETCH_FAILED",
                            "price": None,
                            "mrp": None,
                            "seller": listing.seller,
                            "availability": False,
                            "message": str(e)
                        })

                eval_res = await process_price_observations(db, prod, obs_map, is_scheduled_run=is_scheduled_run)

                results.append({
                    "product_id": prod.id,
                    "product_name": prod.name,
                    "timestamp": now,
                    "results": prod_results,
                    "lowest_price": eval_res["lowest_price"],
                    "decision_status": eval_res["decision_status"],
                    "telegram_alert_sent": eval_res.get("alert_sent", False)
                })

            # Sync full DB state to persistent JSON storage file
            from app.json_storage import dump_db_to_json
            dump_db_to_json(db)

        except Exception as e:
            logger.error(f"Error running all price checks: {e}", exc_info=True)
        finally:
            db.close()

        return results

price_scheduler = PriceCheckScheduler()
