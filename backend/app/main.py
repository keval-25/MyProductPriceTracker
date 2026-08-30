import os
import sys
import asyncio
import logging
from pathlib import Path

# Add backend root directory to sys.path so 'app' package is always resolvable
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import httpx

from app.config import settings
from app.database import Base, engine
from seed_data import seed_database
from app.scheduler import price_scheduler
from app.bot import bot_handler

from app.routers import products, retailers, settings as settings_router, telegram, stats

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger(__name__)

bot_task = None
keepalive_task = None

async def keep_alive_loop():
    """
    Prevents Render Free Tier web service from spinning down after 15 minutes of inactivity.
    Pings the service every 10 minutes automatically.
    """
    render_url = os.getenv("RENDER_EXTERNAL_URL") or f"http://localhost:{settings.PORT}"
    health_url = f"{render_url.rstrip('/')}/health"
    logger.info(f"Keep-alive self-ping background worker initialized targeting: {health_url}")
    
    await asyncio.sleep(10) # Initial startup delay
    while True:
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.get(health_url)
                logger.info(f"Keep-alive self-ping dispatched to Render ({resp.status_code})")
        except Exception as e:
            logger.debug(f"Keep-alive ping cycle note: {e}")
        await asyncio.sleep(600) # Ping every 10 minutes (600 seconds)

@asynccontextmanager
async def lifespan(app: FastAPI):
    global bot_task, keepalive_task
    logger.info("Initializing database tables...")
    Base.metadata.create_all(bind=engine)
    
    logger.info("Checking seed data...")
    seed_database()

    logger.info("Starting Price Check Scheduler...")
    price_scheduler.start()

    if settings.TELEGRAM_BOT_TOKEN:
        logger.info("Starting Telegram Bot listener task...")
        bot_task = asyncio.create_task(bot_handler.start_polling())

    logger.info("Starting Render keep-alive self-ping worker...")
    keepalive_task = asyncio.create_task(keep_alive_loop())

    yield

    logger.info("Shutting down Price Tracker backend...")
    price_scheduler.scheduler.shutdown(wait=False)
    if bot_handler.is_running:
        bot_handler.stop()
    if bot_task:
        bot_task.cancel()
    if keepalive_task:
        keepalive_task.cancel()

app = FastAPI(
    title="Personal Product Price Tracker API",
    description="API for tracking Indian e-commerce prices (Amazon, Flipkart, Amkette) & Telegram alerts",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
def health_check():
    return {"status": "ok", "service": "Personal Price Tracker", "bot": "Active"}

app.include_router(products.router)
app.include_router(retailers.router)
app.include_router(settings_router.router)
app.include_router(telegram.router)
app.include_router(stats.router)

# Mount static frontend build files if present
frontend_dist = Path(__file__).resolve().parent.parent.parent / "frontend" / "dist"
if frontend_dist.exists():
    app.mount("/", StaticFiles(directory=str(frontend_dist), html=True), name="static")
else:
    @app.get("/")
    def root():
        return {
            "name": "Personal Product Price Tracker API",
            "status": "running",
            "docs": "/docs",
            "frontend": "Frontend static build not present. Run frontend Vite server on http://localhost:5173"
        }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host=settings.HOST, port=settings.PORT, reload=True)
