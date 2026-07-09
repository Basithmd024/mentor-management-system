import logging
from typing import Optional

import httpx

from app.config import settings


logger = logging.getLogger(__name__)


async def send_telegram_message_async(text: str) -> None:
    """
    Asynchronously send a message to the configured Telegram chat.

    This is best-effort only:
    - If TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID is missing, it silently no-ops.
    - Any network / API errors are logged but not raised.
    """
    token: Optional[str] = settings.TELEGRAM_BOT_TOKEN
    chat_id: Optional[str] = settings.TELEGRAM_CHAT_ID

    if not token or not chat_id:
        # Telegram not configured; do nothing.
        return

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "HTML",
    }

    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            await client.post(url, json=payload)
    except Exception as exc:  # noqa: BLE001
        logger.warning("Failed to send Telegram message: %s", exc)


def send_telegram_message(text: str) -> None:
    """
    Synchronous wrapper for convenience in regular FastAPI endpoints.

    Uses httpx in blocking mode so we don't have to make handlers async
    just for this side-effect. Same best-effort semantics as the async version.
    """
    token: Optional[str] = settings.TELEGRAM_BOT_TOKEN
    chat_id: Optional[str] = settings.TELEGRAM_CHAT_ID

    if not token or not chat_id:
        return

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "HTML",
    }

    try:
        with httpx.Client(timeout=5.0) as client:
            client.post(url, json=payload)
    except Exception as exc:  # noqa: BLE001
        logger.warning("Failed to send Telegram message: %s", exc)

