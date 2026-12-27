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
from app.database.models import PriceHistory, Product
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

    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "products": products,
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

    return templates.TemplateResponse(
        request=request,
        name="product_detail.html",
        context={
            "product": product,
            "history": history,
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
