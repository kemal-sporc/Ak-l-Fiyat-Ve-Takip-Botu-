"""Functional and unit tests for Akıllı Fiyat ve Stok Takip Botu."""

import asyncio
from pathlib import Path
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.database.db import Base, get_db
from app.main import app
from app.scrapers.base import ScrapedProduct, clean_price
from app.scrapers.manager import detect_platform
from app.services.telegram_service import send_price_alert, send_telegram_message


@pytest.fixture()
def client(tmp_path: Path):
    """Provide a FastAPI TestClient backed by an isolated temporary SQLite database."""
    db_file = tmp_path / "test_fiyat_takip.db"
    test_engine = create_engine(
        f"sqlite:///{db_file}", connect_args={"check_same_thread": False}
    )
    TestingSessionLocal = sessionmaker(
        autocommit=False, autoflush=False, bind=test_engine
    )
    Base.metadata.create_all(bind=test_engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with patch("app.main.init_db"), patch("app.main.start_scheduler"), patch(
        "app.main.shutdown_scheduler"
    ):
        with TestClient(app) as test_client:
            yield test_client

    app.dependency_overrides.clear()
    test_engine.dispose()


def test_detect_platform():
    assert detect_platform("https://www.trendyol.com/marka/urun-p-123") == "trendyol"
    assert detect_platform("https://ty.gl/abc123") == "trendyol"
    assert detect_platform("https://www.hepsiburada.com/urun-p-HB123") == "hepsiburada"
    assert detect_platform("https://www.amazon.com.tr/dp/B000123") == "amazon"
    assert detect_platform("https://www.sahibinden.com/ilan/12345/detay") == "sahibinden"
    assert detect_platform("https://www.example.com/product") is None
    assert detect_platform("") is None


def test_clean_price():
    assert clean_price("1.299,90 TL") == 1299.90
    assert clean_price("499 TL") == 499.0
    assert clean_price("25.000 TL") == 25000.0
    assert clean_price("12,50") == 12.50
    assert clean_price("1,299.90") == 1299.90
    assert clean_price("") is None
    assert clean_price(None) is None
    assert clean_price("Fiyat belirtilmemiş") is None


def test_telegram_returns_false_when_unconfigured(monkeypatch):
    monkeypatch.setattr(settings, "TELEGRAM_BOT_TOKEN", "")
    monkeypatch.setattr(settings, "TELEGRAM_CHAT_ID", "")

    result_msg = asyncio.run(send_telegram_message("Test mesajı"))
    result_alert = asyncio.run(
        send_price_alert(
            product_name="Test Ürün",
            platform="trendyol",
            old_price=1000.0,
            new_price=850.0,
            url="https://www.trendyol.com/test-p-1",
            reason="Fiyat Düştü",
        )
    )
    assert result_msg is False
    assert result_alert is False


def test_api_crud_and_edge_cases(client: TestClient):
    # Unsupported URL -> 400
    bad_res = client.post(
        "/api/products",
        json={"url": "https://www.bilinmeyensite.com/urun/1", "target_price": 500},
    )
    assert bad_res.status_code == 400

    # Non-existent ID -> 404
    assert client.put("/api/products/9999", json={"target_price": 300}).status_code == 404
    assert client.delete("/api/products/9999").status_code == 404
    assert client.post("/api/products/9999/check").status_code == 404
    assert client.get("/api/products/9999/history").status_code == 404

    mock_scraped = ScrapedProduct(
        name="Örnek Kulaklık",
        price=1250.0,
        in_stock=True,
        image_url="https://cdn.example.com/img.jpg",
        platform="trendyol",
    )

    with patch(
        "app.api.routes.scrape_product", new=AsyncMock(return_value=mock_scraped)
    ):
        create_res = client.post(
            "/api/products",
            json={
                "url": "https://www.trendyol.com/ornek-kulaklik-p-12345",
                "target_price": 1100.0,
            },
        )
    assert create_res.status_code == 201
    created = create_res.json()
    product_id = created["id"]
    assert created["name"] == "Örnek Kulaklık"
    assert created["platform"] == "trendyol"
    assert created["current_price"] == 1250.0
    assert created["target_price"] == 1100.0

    # List products
    list_res = client.get("/api/products")
    assert list_res.status_code == 200
    assert len(list_res.json()) == 1

    # History created on initial scrape
    hist_res = client.get(f"/api/products/{product_id}/history")
    assert hist_res.status_code == 200
    assert len(hist_res.json()) == 1
    assert hist_res.json()[0]["price"] == 1250.0

    # Update target_price and is_active
    upd_res = client.put(
        f"/api/products/{product_id}",
        json={"target_price": 999.0, "is_active": False},
    )
    assert upd_res.status_code == 200
    assert upd_res.json()["target_price"] == 999.0
    assert upd_res.json()["is_active"] is False

    # Dashboard & detail & settings HTML pages render
    assert client.get("/").status_code == 200
    assert client.get(f"/products/{product_id}").status_code == 200
    assert client.get("/settings").status_code == 200

    # Delete product
    del_res = client.delete(f"/api/products/{product_id}")
    assert del_res.status_code == 200
    assert client.get("/api/products").json() == []
