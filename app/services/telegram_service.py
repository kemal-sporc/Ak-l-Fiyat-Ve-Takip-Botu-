"""Telegram Bot notification service using httpx."""

from contextvars import ContextVar
import html
import logging
from typing import Any, Optional

import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)

TELEGRAM_API_BASE = "https://api.telegram.org"

_last_telegram_error: ContextVar[Optional[str]] = ContextVar(
    "_last_telegram_error", default=None
)


def get_last_telegram_error() -> Optional[str]:
    """Return the most recent Telegram delivery error in the current async context."""
    return _last_telegram_error.get()


def _format_price(value: Optional[float]) -> str:
    if value is None:
        return "Bilinmiyor"
    return f"{value:,.2f} TL".replace(",", "X").replace(".", ",").replace("X", ".")


async def send_telegram_message_detailed(text: str) -> tuple[bool, Optional[str]]:
    """Send a message via Telegram Bot API and return (success, error_message)."""
    _last_telegram_error.set(None)
    token = settings.TELEGRAM_BOT_TOKEN
    chat_id = settings.TELEGRAM_CHAT_ID

    if not token or not chat_id:
        err = "Telegram bildirim ayarları eksik (TELEGRAM_BOT_TOKEN veya TELEGRAM_CHAT_ID boş)."
        logger.warning(err)
        _last_telegram_error.set(err)
        return False, err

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
                err = f"Telegram API hatası ({response.status_code}): {response.text[:250]}"
                logger.error(err)
                _last_telegram_error.set(err)
                return False, err
            data = response.json()
            if not data.get("ok"):
                err = f"Telegram API başarısız yanıt döndürdü: {data.get('description', data)}"
                logger.error(err)
                _last_telegram_error.set(err)
                return False, err
            return True, None
    except httpx.TimeoutException:
        err = "Telegram mesajı gönderilirken zaman aşımı (10 sn) oluştu."
        logger.error(err)
        _last_telegram_error.set(err)
        return False, err
    except Exception as exc:
        err = f"Telegram mesajı gönderilirken beklenmeyen hata: {exc}"
        logger.exception(err)
        _last_telegram_error.set(err)
        return False, err


async def send_telegram_message(text: str) -> bool:
    """Send a message via Telegram Bot API. Returns False if unconfigured or on error."""
    ok, _ = await send_telegram_message_detailed(text)
    return ok


async def send_price_alert(
    product_name: str,
    platform: str,
    old_price: Optional[float],
    new_price: Optional[float],
    url: str,
    reason: str,
    cheapest_offer: Optional[dict[str, Any]] = None,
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

    if cheapest_offer and cheapest_offer.get("price") is not None:
        offer_platform = html.escape(str(cheapest_offer.get("platform", "")).upper())
        offer_price = _format_price(cheapest_offer.get("price"))
        offer_url = html.escape(str(cheapest_offer.get("url", "")))
        if offer_url:
            lines.append(
                f'💡 <b>Diğer Sitelerdeki En Ucuz Fiyat:</b> {offer_platform} - <b>{offer_price}</b> (<a href="{offer_url}">Teklife Git</a>)'
            )
        else:
            lines.append(
                f"💡 <b>Diğer Sitelerdeki En Ucuz Fiyat:</b> {offer_platform} - <b>{offer_price}</b>"
            )

    if safe_url:
        lines.append(f'🔗 <a href="{safe_url}">Ürüne Git</a>')

    message = "\n".join(lines)
    return await send_telegram_message(message)
