"""Telegram Bot notification service using httpx."""

import html
import logging
from typing import Optional

import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)

TELEGRAM_API_BASE = "https://api.telegram.org"


def _format_price(value: Optional[float]) -> str:
    if value is None:
        return "Bilinmiyor"
    return f"{value:,.2f} TL".replace(",", "X").replace(".", ",").replace("X", ".")


async def send_telegram_message(text: str) -> bool:
    """Send a message via Telegram Bot API. Returns False if unconfigured or on error."""
    token = settings.TELEGRAM_BOT_TOKEN
    chat_id = settings.TELEGRAM_CHAT_ID

    if not token or not chat_id:
        logger.warning(
            "Telegram bildirim ayarları eksik (TELEGRAM_BOT_TOKEN veya TELEGRAM_CHAT_ID boş)."
        )
        return False

    endpoint = f"{TELEGRAM_API_BASE}/bot{token}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": False,
    }

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(endpoint, json=payload)
            if response.status_code != 200:
                logger.error(
                    "Telegram API hatası (%s): %s",
                    response.status_code,
                    response.text[:300],
                )
                return False
            data = response.json()
            if not data.get("ok"):
                logger.error("Telegram API başarısız yanıt döndürdü: %s", data)
                return False
            return True
    except httpx.TimeoutException:
        logger.error("Telegram mesajı gönderilirken zaman aşımı (10 sn) oluştu.")
        return False
    except Exception as exc:
        logger.exception("Telegram mesajı gönderilirken beklenmeyen hata: %s", exc)
        return False


async def send_price_alert(
    product_name: str,
    platform: str,
    old_price: Optional[float],
    new_price: Optional[float],
    url: str,
    reason: str,
) -> bool:
    """Format and send a price/stock alert message to Telegram."""
    safe_name = html.escape(product_name or "İsimsiz Ürün")
    safe_platform = html.escape((platform or "platform").upper())
    safe_reason = html.escape(reason or "Fiyat/Stok Güncellemesi")
    safe_url = html.escape(url or "")

    lines = [
        f"🔔 <b>{safe_reason}</b>",
        f"📦 <b>Ürün:</b> {safe_name}",
        f"🏷️ <b>Platform:</b> {safe_platform}",
    ]

    if old_price is not None and new_price is not None and old_price != new_price:
        lines.append(
            f"💰 <b>Fiyat:</b> <s>{_format_price(old_price)}</s> → <b>{_format_price(new_price)}</b>"
        )
    elif new_price is not None:
        lines.append(f"💰 <b>Güncel Fiyat:</b> <b>{_format_price(new_price)}</b>")

    if safe_url:
        lines.append(f'🔗 <a href="{safe_url}">Ürüne Git</a>')

    message = "\n".join(lines)
    return await send_telegram_message(message)
