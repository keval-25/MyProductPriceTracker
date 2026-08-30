import sys
import asyncio
import logging
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
BACKEND_DIR = BASE_DIR / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app.config import settings
from app.database import Base, engine
from seed_data import seed_database
from app.scheduler import price_scheduler
from app.bot import bot_handler

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger(__name__)

async def run_telegram_bot_daemon():
    print("=" * 65)
    print("🤖 Standalone Telegram Bot Daemon Started")
    print("=" * 65)
    print("• Background Scheduler: Running (10:00 AM & 8:00 PM IST)")
    print("• Telegram Bot Polling: Active")
    print("• Send /help or /start to your bot in Telegram to begin!")
    print("=" * 65)

    # Initialize DB & Seed
    Base.metadata.create_all(bind=engine)
    seed_database()

    # Start Scheduler
    price_scheduler.start()

    if not settings.TELEGRAM_BOT_TOKEN:
        logger.error("TELEGRAM_BOT_TOKEN is missing! Set it in .env file.")
        return

    # Start Bot Polling loop
    await bot_handler.start_polling()

if __name__ == "__main__":
    try:
        asyncio.run(run_telegram_bot_daemon())
    except KeyboardInterrupt:
        logger.info("Bot daemon stopped.")
