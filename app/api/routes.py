"""FastAPI REST API routes for product tracking, history, and Telegram tests."""

from datetime import datetime, timezone
from typing import Optional
from urllib.parse import urlparse

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database.db import get_db
from app.database.models import (
    CrossPlatformOffer,
    NotificationLog,
    PriceHistory,
    Product,
)
from app.scrapers.manager import detect_platform, scrape_product
from app.services.analytics_service import analyze_price_history
from app.services.comparison_service import compare_product_prices, serialize_offers
from app.services.scheduler import check_single_product
from app.services.telegram_service import (
    get_last_telegram_error,
    send_price_alert,
    send_telegram_message_detailed,
)

router = APIRouter(prefix="/api", tags=["api"])


class ProductCreate(BaseModel):
    url: str = Field(..., min_length=5, max_length=2048)
    target_price: Optional[float] = Field(default=None, gt=0)


class ProductUpdate(BaseModel):
    target_price: Optional[float] = Field(default=None, gt=0)
    is_active: Optional[bool] = None


class ProductResponse(BaseModel):
    id: int
    name: str
    url: str
    platform: str
    current_price: Optional[float]
    target_price: Optional[float]
    in_stock: bool
    image_url: Optional[str]
    is_active: bool
    last_checked: Optional[datetime]
    created_at: datetime
    scrape_warning: Optional[str] = None

    model_config = {"from_attributes": True}


class PriceHistoryResponse(BaseModel):
    id: int
    product_id: int
    price: Optional[float]
    in_stock: bool
    recorded_at: datetime

    model_config = {"from_attributes": True}


class CrossPlatformOfferResponse(BaseModel):
    id: int
    product_id: int
    platform: str
    title: str
    price: Optional[float]
    url: str
    last_checked_at: datetime
    is_cheapest: bool = False
    is_cheaper_than_main: bool = False
    is_more_expensive: bool = False

    model_config = {"from_attributes": True}


def _fallback_name_from_url(url: str, platform: str) -> str:
    parsed = urlparse(url)
    slug = parsed.path.strip("/").split("/")[-1] if parsed.path else ""
    if slug:
        cleaned = slug.replace("-", " ").replace("_", " ").strip()
        if cleaned:
            return cleaned[:120].title()
    return f"{platform.capitalize()} Ürünü"


@router.get("/products", response_model=list[ProductResponse])
def list_products(
    platform: Optional[str] = None, db: Session = Depends(get_db)
) -> list[Product]:
    """List all tracked products, optionally filtered by platform."""
    query = db.query(Product)
    if platform and platform.lower() != "all":
        query = query.filter(Product.platform == platform.lower())
    return query.order_by(Product.created_at.desc()).all()


@router.post(
    "/products",
    response_model=ProductResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_product(
    payload: ProductCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
) -> ProductResponse:
    """Validate URL, perform initial scrape, and save the tracked product."""
    clean_url = payload.url.strip()
    platform = detect_platform(clean_url)
    if not platform:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Desteklenmeyen platform URL'si. Trendyol, Hepsiburada, Amazon Türkiye veya Sahibinden bağlantısı girin.",
        )

    existing = db.query(Product).filter(Product.url == clean_url).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Bu ürün URL'si zaten takip listesinde bulunuyor.",
        )

    scraped = await scrape_product(clean_url)
    now = datetime.now(timezone.utc)

    name = scraped.name or _fallback_name_from_url(clean_url, platform)
    product = Product(
        name=name,
        url=clean_url,
        platform=platform,
        current_price=scraped.price,
        target_price=payload.target_price,
        in_stock=scraped.in_stock if not scraped.error else True,
        image_url=scraped.image_url,
        is_active=True,
        last_checked=now,
    )
    db.add(product)
    db.commit()
    db.refresh(product)

    if scraped.price is not None:
        history = PriceHistory(
            product_id=product.id,
            price=scraped.price,
            in_stock=scraped.in_stock,
            recorded_at=now,
        )
        db.add(history)
        db.commit()

    background_tasks.add_task(compare_product_prices, product.id)

    response_data = ProductResponse.model_validate(product)
    if scraped.error:
        response_data.scrape_warning = scraped.error
    return response_data


@router.put("/products/{product_id}", response_model=ProductResponse)
def update_product(
    product_id: int, payload: ProductUpdate, db: Session = Depends(get_db)
) -> Product:
    """Update target_price and/or is_active status of a tracked product."""
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ürün bulunamadı.",
        )

    fields_set = payload.model_fields_set
    if "target_price" in fields_set:
        product.target_price = payload.target_price
    if "is_active" in fields_set and payload.is_active is not None:
        product.is_active = payload.is_active

    db.commit()
    db.refresh(product)
    return product


@router.delete("/products/{product_id}", status_code=status.HTTP_200_OK)
def delete_product(product_id: int, db: Session = Depends(get_db)) -> dict[str, str]:
    """Delete a tracked product and its price history."""
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ürün bulunamadı.",
        )

    db.delete(product)
    db.commit()
    return {"message": "Ürün ve fiyat geçmişi silindi."}


@router.post("/products/{product_id}/check")
async def check_product_now(
    product_id: int, db: Session = Depends(get_db)
) -> dict:
    """Trigger an immediate scrape and alert evaluation for a product."""
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ürün bulunamadı.",
        )

    result = await check_single_product(product_id, db=db)
    return result


@router.get(
    "/products/{product_id}/history",
    response_model=list[PriceHistoryResponse],
)
def get_product_history(
    product_id: int, db: Session = Depends(get_db)
) -> list[PriceHistory]:
    """Return chronological price history records for a product."""
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ürün bulunamadı.",
        )

    return (
        db.query(PriceHistory)
        .filter(PriceHistory.product_id == product_id)
        .order_by(PriceHistory.recorded_at.asc())
        .all()
    )


@router.get(
    "/products/{product_id}/offers",
    response_model=list[CrossPlatformOfferResponse],
)
def get_product_offers(
    product_id: int, db: Session = Depends(get_db)
) -> list[dict]:
    """Return saved cross-platform offers for a tracked product."""
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ürün bulunamadı.",
        )

    offers = (
        db.query(CrossPlatformOffer)
        .filter(CrossPlatformOffer.product_id == product_id)
        .all()
    )
    return serialize_offers(offers, product_price=product.current_price)


@router.post(
    "/products/{product_id}/compare",
    response_model=list[CrossPlatformOfferResponse],
)
async def compare_product_now(
    product_id: int, db: Session = Depends(get_db)
) -> list[dict]:
    """Search other supported platforms for the product and save offers."""
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ürün bulunamadı.",
        )

    return await compare_product_prices(product_id, db=db)


@router.get("/products/{product_id}/analytics")
def get_product_analytics(
    product_id: int, db: Session = Depends(get_db)
) -> dict:
    """Return price change intervals, min/max/avg stats, and drop trend window."""
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ürün bulunamadı.",
        )

    return analyze_price_history(product_id, db)


@router.post("/telegram/test")
async def test_telegram_notification(db: Session = Depends(get_db)) -> dict:
    """Send a test notification via Telegram Bot API and log the result."""
    sent, err = await send_telegram_message_detailed(
        "✅ <b>Akıllı Fiyat ve Stok Takip Botu</b>\nTelegram bildirim bağlantısı başarıyla doğrulandı!"
    )
    db.add(
        NotificationLog(
            product_id=None,
            product_name="Sistem Testi",
            platform="telegram",
            event_type="test",
            reason="Genel Telegram Test Bildirimi",
            success=sent,
            error_message=err,
        )
    )
    db.commit()
    if not sent:
        return {
            "ok": False,
            "message": f"Telegram bildirimi gönderilmedi (sebep: {err})",
        }
    return {
        "ok": True,
        "message": "Telegram bildirimi gönderildi.",
    }


@router.post("/products/{product_id}/test-notification")
async def test_product_notification(
    product_id: int, db: Session = Depends(get_db)
) -> dict:
    """Send a test Telegram alert for a specific product and record it in NotificationLog."""
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ürün bulunamadı.",
        )

    cheapest_offer = (
        db.query(CrossPlatformOffer)
        .filter(
            CrossPlatformOffer.product_id == product.id,
            CrossPlatformOffer.price.isnot(None),
        )
        .order_by(CrossPlatformOffer.price.asc())
        .first()
    )
    cheapest_info = None
    if (
        cheapest_offer
        and cheapest_offer.price is not None
        and product.current_price is not None
        and cheapest_offer.price < product.current_price
    ):
        cheapest_info = {
            "platform": cheapest_offer.platform,
            "price": cheapest_offer.price,
            "url": cheapest_offer.url,
            "title": cheapest_offer.title,
        }

    sent = await send_price_alert(
        product_name=product.name,
        platform=product.platform,
        old_price=product.current_price,
        new_price=product.current_price,
        url=product.url,
        reason="Test Bildirimi",
        cheapest_offer=cheapest_info,
    )
    err = None if sent else (get_last_telegram_error() or "Telegram bildirimi gönderilemedi.")

    db.add(
        NotificationLog(
            product_id=product.id,
            product_name=product.name,
            platform=product.platform,
            event_type="test",
            reason="Manuel Test Bildirimi",
            success=sent,
            error_message=err,
        )
    )
    db.commit()

    if not sent:
        return {
            "ok": False,
            "message": f"Telegram bildirimi gönderilmedi (sebep: {err})",
        }
    return {
        "ok": True,
        "message": "Telegram bildirimi gönderildi.",
    }
