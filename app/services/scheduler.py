"""APScheduler background job service for periodic product price/stock checks."""

from datetime import datetime, timezone
import logging
from typing import Any, Optional

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from sqlalchemy.orm import Session

from app.core.config import settings
from app.database.db import SessionLocal
from app.database.models import PriceHistory, Product
from app.scrapers.manager import scrape_product
from app.services.telegram_service import send_price_alert

logger = logging.getLogger(__name__)

scheduler = AsyncIOScheduler()
JOB_ID = "check_all_products_job"


async def check_single_product(
    product_id: int, db: Optional[Session] = None
) -> dict[str, Any]:
    """Scrape a single product, update DB and PriceHistory, and trigger alerts if needed."""
    owns_session = db is None
    session = db or SessionLocal()
    try:
        product = session.query(Product).filter(Product.id == product_id).first()
        if not product:
            return {"ok": False, "error": "Ürün bulunamadı."}

        old_price = product.current_price
        old_in_stock = product.in_stock

        scraped = await scrape_product(product.url)
        now = datetime.now(timezone.utc)
        product.last_checked = now

        if scraped.error:
            session.commit()
            logger.warning(
                "Ürün tarama hatası (id=%s, platform=%s): %s",
                product.id,
                product.platform,
                scraped.error,
            )
            return {
                "ok": False,
                "product_id": product.id,
                "error": scraped.error,
            }

        if scraped.name:
            product.name = scraped.name
        if scraped.image_url:
            product.image_url = scraped.image_url
        if scraped.price is not None:
            product.current_price = scraped.price
        product.in_stock = scraped.in_stock

        history_entry = PriceHistory(
            product_id=product.id,
            price=scraped.price if scraped.price is not None else product.current_price,
            in_stock=scraped.in_stock,
            recorded_at=now,
        )
        session.add(history_entry)
        session.commit()
        session.refresh(product)

        alert_reasons: list[str] = []
        new_price = product.current_price

        if (
            product.target_price is not None
            and new_price is not None
            and new_price <= product.target_price
        ):
            alert_reasons.append("Hedef Fiyat Yakalandı")

        if old_price is not None and new_price is not None and new_price < old_price:
            alert_reasons.append("Fiyat Düştü")

        if not old_in_stock and product.in_stock:
            alert_reasons.append("Ürün Stoğa Girdi")

        alert_sent = False
        if alert_reasons:
            reason_text = " & ".join(alert_reasons)
            alert_sent = await send_price_alert(
                product_name=product.name,
                platform=product.platform,
                old_price=old_price,
                new_price=new_price,
                url=product.url,
                reason=reason_text,
            )

        return {
            "ok": True,
            "product_id": product.id,
            "price": product.current_price,
            "in_stock": product.in_stock,
            "alert_sent": alert_sent,
            "reasons": alert_reasons,
        }
    except Exception as exc:
        session.rollback()
        logger.exception("Ürün kontrolü sırasında hata (id=%s): %s", product_id, exc)
        return {"ok": False, "product_id": product_id, "error": str(exc)}
    finally:
        if owns_session:
            session.close()


async def check_all_products() -> None:
    """Check all active products sequentially in the background."""
    session = SessionLocal()
    try:
        product_ids = [
            row[0]
            for row in session.query(Product.id)
            .filter(Product.is_active.is_(True))
            .all()
        ]
    finally:
        session.close()

    logger.info("Zamanlayıcı kontrolü başladı: %d aktif ürün.", len(product_ids))
    for pid in product_ids:
        await check_single_product(pid)


def start_scheduler() -> None:
    """Start AsyncIOScheduler with the configured check interval."""
    if scheduler.running:
        return

    scheduler.add_job(
        check_all_products,
        trigger="interval",
        minutes=settings.CHECK_INTERVAL_MINUTES,
        id=JOB_ID,
        replace_existing=True,
        coalesce=True,
        max_instances=1,
    )
    scheduler.start()
    logger.info(
        "APScheduler başlatıldı (periyot: %d dakika).",
        settings.CHECK_INTERVAL_MINUTES,
    )


def shutdown_scheduler() -> None:
    """Shut down AsyncIOScheduler gracefully."""
    if scheduler.running:
        scheduler.shutdown(wait=False)
        logger.info("APScheduler durduruldu.")
