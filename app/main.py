"""FastAPI application entrypoint, lifespan management, and HTML page routes."""

from contextlib import asynccontextmanager
import logging
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.api.routes import router as api_router
from app.core.config import settings
from app.database.db import get_db, init_db
from app.database.models import NotificationLog, PriceHistory, Product
from app.services.analytics_service import analyze_price_history
from app.services.comparison_service import SUPPORTED_PLATFORMS, serialize_offers
from app.services.scheduler import shutdown_scheduler, start_scheduler

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)

APP_DIR = Path(__file__).resolve().parent
TEMPLATES_DIR = APP_DIR / "templates"
STATIC_DIR = APP_DIR / "static"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize database and start background scheduler on startup."""
    init_db()
    start_scheduler()
    try:
        yield
    finally:
        shutdown_scheduler()


app = FastAPI(
    title="Akıllı Fiyat ve Stok Takip Botu",
    description="Trendyol, Hepsiburada, Amazon Türkiye ve Sahibinden fiyat/stok takip sistemi.",
    version="1.0.0",
    lifespan=lifespan,
)

app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))
app.include_router(api_router)


@app.get("/", response_class=HTMLResponse)
def dashboard_page(request: Request, db: Session = Depends(get_db)):
    """Render the main dashboard page."""
    products = db.query(Product).order_by(Product.created_at.desc()).all()
    total_count = len(products)
    active_count = sum(1 for p in products if p.is_active)
    below_target_count = sum(
        1
        for p in products
        if p.current_price is not None
        and p.target_price is not None
        and p.current_price <= p.target_price
    )
    in_stock_count = sum(1 for p in products if p.in_stock)
    offers_by_product = {
        p.id: serialize_offers(p.cross_platform_offers, product_price=p.current_price)
        for p in products
    }

    # Build recent audit log entries from NotificationLog and PriceHistory
    recent_notifications = (
        db.query(NotificationLog)
        .order_by(NotificationLog.created_at.desc())
        .limit(15)
        .all()
    )
    recent_histories = (
        db.query(PriceHistory)
        .order_by(PriceHistory.recorded_at.desc())
        .limit(25)
        .all()
    )
    # Group by product to compare consecutive prices for direction
    history_by_product: dict[int, list[PriceHistory]] = {}
    for h in recent_histories:
        history_by_product.setdefault(h.product_id, []).append(h)

    product_map = {p.id: p for p in products}
    audit_logs = []

    for n in recent_notifications:
        prod = product_map.get(n.product_id) if n.product_id else None
        audit_logs.append(
            {
                "product_id": n.product_id,
                "product_name": (prod.name if prod else n.product_name) or "Sistem",
                "platform": (prod.platform if prod else n.platform) or "telegram",
                "price": prod.current_price if prod else None,
                "in_stock": prod.in_stock if prod else True,
                "recorded_at": n.created_at,
                "event_type": "notification_ok" if n.success else "notification_error",
                "diff_amount": None,
                "is_below_target": False,
                "telegram_sent": n.success,
                "telegram_error": n.error_message,
                "reason": n.reason,
            }
        )

    for h in recent_histories[:12]:
        prod = product_map.get(h.product_id)
        if not prod:
            continue
        prod_hist = history_by_product.get(h.product_id, [])
        idx = prod_hist.index(h)
        prev_h = prod_hist[idx + 1] if idx + 1 < len(prod_hist) else None

        event_type = "check"
        diff_amount = None
        if prev_h and h.price is not None and prev_h.price is not None:
            diff_amount = h.price - prev_h.price
            if diff_amount < 0:
                event_type = "drop"
            elif diff_amount > 0:
                event_type = "increase"

        is_below_target = (
            h.price is not None
            and prod.target_price is not None
            and h.price <= prod.target_price
        )
        audit_logs.append(
            {
                "product_id": prod.id,
                "product_name": prod.name,
                "platform": prod.platform,
                "price": h.price,
                "in_stock": h.in_stock,
                "recorded_at": h.recorded_at,
                "event_type": event_type,
                "diff_amount": diff_amount,
                "is_below_target": is_below_target,
                "telegram_sent": False,
                "telegram_error": None,
                "reason": None,
            }
        )

    def _sort_dt(entry: dict) -> float:
        dt = entry["recorded_at"]
        if dt.tzinfo is None:
            return dt.timestamp()
        return dt.timestamp()

    audit_logs.sort(key=_sort_dt, reverse=True)
    audit_logs = audit_logs[:15]

    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "products": products,
            "offers_by_product": offers_by_product,
            "supported_platforms": SUPPORTED_PLATFORMS,
            "audit_logs": audit_logs,
            "telegram_configured": settings.is_telegram_configured,
            "stats": {
                "total": total_count,
                "active": active_count,
                "below_target": below_target_count,
                "in_stock": in_stock_count,
            },
            "active_page": "dashboard",
        },
    )


@app.get("/products/{product_id}", response_class=HTMLResponse)
def product_detail_page(
    request: Request, product_id: int, db: Session = Depends(get_db)
):
    """Render product price history chart and detail table."""
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Ürün bulunamadı.")

    history = (
        db.query(PriceHistory)
        .filter(PriceHistory.product_id == product_id)
        .order_by(PriceHistory.recorded_at.asc())
        .all()
    )
    offers = serialize_offers(
        product.cross_platform_offers, product_price=product.current_price
    )
    analytics = analyze_price_history(product_id, db)

    return templates.TemplateResponse(
        request=request,
        name="product_detail.html",
        context={
            "product": product,
            "history": history,
            "offers": offers,
            "analytics": analytics,
            "active_page": "dashboard",
        },
    )


@app.get("/settings", response_class=HTMLResponse)
def settings_page(request: Request):
    """Render settings and Telegram configuration status page."""
    settings.reload()
    return templates.TemplateResponse(
        request=request,
        name="settings.html",
        context={
            "check_interval": settings.CHECK_INTERVAL_MINUTES,
            "telegram_configured": settings.is_telegram_configured,
            "has_token": bool(settings.TELEGRAM_BOT_TOKEN),
            "has_chat_id": bool(settings.TELEGRAM_CHAT_ID),
            "database_url": settings.DATABASE_URL,
            "active_page": "settings",
        },
    )
