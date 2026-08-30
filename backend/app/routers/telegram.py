from fastapi import APIRouter
from app.notifications import notification_service
from app.schemas import TelegramSettings, TelegramTestResponse, CheckNowResponse
from app.scheduler import price_scheduler
from app.config import settings

router = APIRouter(prefix="/api/telegram", tags=["Telegram & Checks"])

@router.post("/test", response_model=TelegramTestResponse)
async def test_telegram_connection(payload: TelegramSettings):
    token = payload.bot_token
    # If token is masked from UI, fall back to current configured token
    if "..." in token or not token:
        token = settings.TELEGRAM_BOT_TOKEN

    success, msg = await notification_service.send_test_message(bot_token=token, chat_id=payload.chat_id)
    return TelegramTestResponse(success=success, message=msg)

@router.post("/check-now")
async def trigger_manual_check_all():
    results = await price_scheduler.run_all_checks(is_scheduled_run=False)
    return {
        "status": "SUCCESS",
        "message": "Manual price check completed successfully.",
        "results": results
    }
