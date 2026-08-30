from fastapi import APIRouter
from app.config import settings
from app.schemas import TelegramSettings

router = APIRouter(prefix="/api/settings", tags=["Settings"])

@router.get("", response_model=TelegramSettings)
def get_settings():
    # Return masked token for UI safety
    masked_token = settings.TELEGRAM_BOT_TOKEN
    if masked_token and len(masked_token) > 8:
        masked_token = f"{masked_token[:4]}...{masked_token[-4:]}"
    
    return TelegramSettings(
        bot_token=masked_token,
        chat_id=settings.TELEGRAM_CHAT_ID,
        notifications_enabled=settings.TELEGRAM_NOTIFICATIONS_ENABLED
    )

@router.put("", response_model=TelegramSettings)
def update_settings(payload: TelegramSettings):
    if payload.bot_token and "..." not in payload.bot_token:
        settings.TELEGRAM_BOT_TOKEN = payload.bot_token
    settings.TELEGRAM_CHAT_ID = payload.chat_id
    settings.TELEGRAM_NOTIFICATIONS_ENABLED = payload.notifications_enabled

    masked_token = settings.TELEGRAM_BOT_TOKEN
    if masked_token and len(masked_token) > 8:
        masked_token = f"{masked_token[:4]}...{masked_token[-4:]}"

    return TelegramSettings(
        bot_token=masked_token,
        chat_id=settings.TELEGRAM_CHAT_ID,
        notifications_enabled=settings.TELEGRAM_NOTIFICATIONS_ENABLED
    )
