import logging
from typing import Tuple, Optional
import httpx
from app.config import settings

logger = logging.getLogger(__name__)

class TelegramNotificationService:

    async def send_telegram_message(
        self,
        text: str,
        bot_token: Optional[str] = None,
        chat_id: Optional[str] = None,
        parse_mode: str = "HTML"
    ) -> Tuple[bool, Optional[str]]:
        """
        Sends an HTML formatted message to Telegram via Bot API.
        Never logs full token to avoid credentials leak.
        """
        token = bot_token or settings.TELEGRAM_BOT_TOKEN
        cid = chat_id or settings.TELEGRAM_CHAT_ID

        if not token or not cid:
            logger.warning("Telegram notification skipped: TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID is missing.")
            return False, "Telegram Bot Token or Chat ID not configured."

        if not settings.TELEGRAM_NOTIFICATIONS_ENABLED and not bot_token:
            logger.info("Telegram notifications are disabled in settings.")
            return False, "Notifications are currently disabled."

        url = f"https://api.telegram.org/bot{token}/sendMessage"
        payload = {
            "chat_id": cid,
            "text": text,
            "parse_mode": parse_mode,
            "disable_web_page_preview": False
        }

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.post(url, json=payload)

            if resp.status_code == 200:
                logger.info(f"Telegram message sent successfully to chat_id {cid[:4]}***")
                return True, None
            else:
                err_body = resp.text
                logger.error(f"Telegram API error HTTP {resp.status_code}: {err_body}")
                return False, f"Telegram API HTTP {resp.status_code}: {err_body}"
        except Exception as e:
            logger.error(f"Failed to send Telegram message: {e}", exc_info=True)
            return False, str(e)

    async def send_test_message(self, bot_token: str, chat_id: str) -> Tuple[bool, str]:
        test_msg = "✅ <b>Price Tracker Telegram integration is working.</b>"
        success, err = await self.send_telegram_message(test_msg, bot_token=bot_token, chat_id=chat_id)
        if success:
            return True, "✅ Price Tracker Telegram integration is working."
        else:
            return False, f"Failed to send Telegram test message: {err}"

notification_service = TelegramNotificationService()
