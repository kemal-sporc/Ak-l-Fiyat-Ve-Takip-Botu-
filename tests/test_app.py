"""Functional and unit tests for Akıllı Fiyat ve Stok Takip Botu."""

import asyncio
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.database.db import Base, get_db
from app.database.models import (
    CrossPlatformOffer,
    NotificationLog,
    PriceHistory,
    Product,
)
from app.main import app
from app.scrapers.base import ScrapedProduct, clean_price
from app.scrapers.manager import detect_platform
from app.services.comparison_service import (
    clean_search_query,
    compute_title_similarity,
    is_offer_relevant,
    serialize_offers,
)
from app.services.scheduler import check_single_product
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


def test_clean_search_query():
    cleaned = clean_search_query(
        "Apple AirPods Pro (2. Nesil) Fiyatı Yorumları Trendyol Ücretsiz Kargo"
    )
    assert "AirPods" in cleaned
    assert "Trendyol" not in cleaned
    assert "Fiyatı" not in cleaned
    assert "2. Nesil" not in cleaned


def test_cross_platform_comparison_and_error_resilience(client: TestClient):
    mock_scraped = ScrapedProduct(
        name="Sony WH-1000XM5 Kablosuz Kulaklık",
        price=12500.0,
        in_stock=True,
        platform="trendyol",
    )
    with patch(
        "app.api.routes.scrape_product", new=AsyncMock(return_value=mock_scraped)
    ), patch(
        "app.api.routes.compare_product_prices", new=AsyncMock(return_value=[])
    ):
        res = client.post(
            "/api/products",
            json={
                "url": "https://www.trendyol.com/sony-wh-1000xm5-p-999",
                "target_price": 12000.0,
            },
        )
    assert res.status_code == 201
    product_id = res.json()["id"]

    async def fake_search_offer(platform: str, query: str):
        if platform == "hepsiburada":
            return {
                "platform": "hepsiburada",
                "title": "Sony WH-1000XM5",
                "price": 11900.0,
                "url": "https://www.hepsiburada.com/sony-p-1",
            }
        if platform == "amazon":
            return {
                "platform": "amazon",
                "title": "Sony WH-1000XM5 Siyah",
                "price": 12200.0,
                "url": "https://www.amazon.com.tr/dp/B001",
            }
        # Simulate 403/bot-block or exception on sahibinden
        raise RuntimeError("HTTP 403 Forbidden")

    with patch(
        "app.services.comparison_service.search_platform_offer",
        side_effect=fake_search_offer,
    ):
        cmp_res = client.post(f"/api/products/{product_id}/compare")

    assert cmp_res.status_code == 200
    offers = cmp_res.json()
    assert len(offers) == 2
    assert offers[0]["platform"] == "hepsiburada"
    assert offers[0]["price"] == 11900.0
    assert offers[0]["is_cheapest"] is True
    assert offers[1]["platform"] == "amazon"
    assert offers[1]["is_cheapest"] is False

    get_offers_res = client.get(f"/api/products/{product_id}/offers")
    assert get_offers_res.status_code == 200
    assert len(get_offers_res.json()) == 2


def test_price_analytics_endpoint(client: TestClient):
    override_db = app.dependency_overrides[get_db]
    db = next(override_db())
    try:
        product = Product(
            name="Logitech MX Master 3S",
            url="https://www.hepsiburada.com/mx-master-3s-p-1",
            platform="hepsiburada",
            current_price=3600.0,
            target_price=3500.0,
            in_stock=True,
        )
        db.add(product)
        db.commit()
        db.refresh(product)

        entries = [
            PriceHistory(
                product_id=product.id,
                price=4000.0,
                in_stock=True,
                recorded_at=datetime(2026, 12, 27, 23, 15, tzinfo=timezone.utc),
            ),
            PriceHistory(
                product_id=product.id,
                price=3500.0,
                in_stock=True,
                recorded_at=datetime(2026, 12, 28, 2, 30, tzinfo=timezone.utc),
            ),
            PriceHistory(
                product_id=product.id,
                price=3600.0,
                in_stock=True,
                recorded_at=datetime(2026, 12, 28, 10, 0, tzinfo=timezone.utc),
            ),
        ]
        db.add_all(entries)
        db.commit()
        product_id = product.id
    finally:
        db.close()

    res = client.get(f"/api/products/{product_id}/analytics")
    assert res.status_code == 200
    data = res.json()
    assert data["min_price"] == 3500.0
    assert data["max_price"] == 4000.0
    assert data["avg_price"] == 3700.0
    assert data["drop_count"] == 1
    assert data["increase_count"] == 1
    assert len(data["changes"]) == 2
    assert "00:00 - 06:00" in data["best_drop_window"]
    # Most recent change first (3500 -> 3600), second is drop (4000 -> 3500)
    drop_change = data["changes"][1]
    assert drop_change["direction"] == "drop"
    assert drop_change["diff_amount"] == -500.0
    assert drop_change["diff_percent"] == -12.5
    assert "27.12.2026 23:15 → 28.12.2026 02:30" in drop_change["summary"]

    # Detail page renders analytics and offers without error
    detail_res = client.get(f"/products/{product_id}")
    assert detail_res.status_code == 200


def test_scheduler_passes_cheapest_offer_to_telegram(client: TestClient):
    override_db = app.dependency_overrides[get_db]
    db = next(override_db())
    try:
        product = Product(
            name="Samsung SSD 1TB",
            url="https://www.trendyol.com/samsung-ssd-p-77",
            platform="trendyol",
            current_price=3000.0,
            target_price=2800.0,
            in_stock=True,
        )
        db.add(product)
        db.commit()
        db.refresh(product)

        db.add(
            CrossPlatformOffer(
                product_id=product.id,
                platform="amazon",
                title="Samsung SSD 1TB",
                price=2650.0,
                url="https://www.amazon.com.tr/dp/B099",
            )
        )
        db.commit()
        product_id = product.id

        scraped = ScrapedProduct(
            name="Samsung SSD 1TB",
            price=2750.0,
            in_stock=True,
            platform="trendyol",
        )
        mock_alert = AsyncMock(return_value=True)
        with patch(
            "app.services.scheduler.scrape_product",
            new=AsyncMock(return_value=scraped),
        ), patch("app.services.scheduler.send_price_alert", new=mock_alert):
            result = asyncio.run(check_single_product(product_id, db=db))

        assert result["ok"] is True
        assert result["alert_sent"] is True
        assert mock_alert.await_count == 1
        call_kwargs = mock_alert.call_args.kwargs
        assert call_kwargs["cheapest_offer"]["platform"] == "amazon"
        assert call_kwargs["cheapest_offer"]["price"] == 2650.0
    finally:
        db.close()


def test_serialize_offers_cheapest_and_more_expensive_badges():
    offer_expensive = CrossPlatformOffer(
        id=1,
        product_id=1,
        platform="amazon",
        title="Sneaker",
        price=2961.69,
        url="https://www.amazon.com.tr/dp/1",
        last_checked_at=datetime.now(timezone.utc),
    )
    offer_also_expensive = CrossPlatformOffer(
        id=2,
        product_id=1,
        platform="hepsiburada",
        title="Sneaker",
        price=1200.0,
        url="https://www.hepsiburada.com/1",
        last_checked_at=datetime.now(timezone.utc),
    )
    # Main product is 860.45 -> neither offer is cheaper, so is_cheapest MUST be False
    serialized = serialize_offers(
        [offer_expensive, offer_also_expensive], product_price=860.45
    )
    assert all(o["is_cheapest"] is False for o in serialized)
    assert all(o["is_more_expensive"] is True for o in serialized)

    # Now add a genuinely cheaper offer (799.0 < 860.45)
    offer_cheaper = CrossPlatformOffer(
        id=3,
        product_id=1,
        platform="sahibinden",
        title="Sneaker",
        price=799.0,
        url="https://www.sahibinden.com/1",
        last_checked_at=datetime.now(timezone.utc),
    )
    serialized2 = serialize_offers(
        [offer_expensive, offer_also_expensive, offer_cheaper], product_price=860.45
    )
    assert serialized2[0]["platform"] == "sahibinden"
    assert serialized2[0]["is_cheapest"] is True
    assert serialized2[0]["is_cheaper_than_main"] is True
    assert serialized2[0]["is_more_expensive"] is False
    assert serialized2[1]["is_cheapest"] is False
    assert serialized2[1]["is_more_expensive"] is True


def test_title_similarity_and_offer_relevance():
    src_title = "mayback Erkek Günlük Ortopedik Sneaker Ayakkabı"
    bad_title = "Erkek Süet Bağcıklı Günlük Sneaker Yüksek Taban Ayakkabı Ortopedik Astarlı Kaymaz Konforlu Modern"
    good_title = "mayback Erkek Günlük Ortopedik Sneaker Ayakkabı Siyah"

    assert compute_title_similarity(src_title, bad_title) < 0.45
    assert compute_title_similarity(src_title, good_title) >= 0.45

    assert (
        is_offer_relevant(
            src_title, bad_title, source_price=860.45, candidate_price=2961.69
        )
        is False
    )
    # >2x price deviation rejected even with identical title
    assert (
        is_offer_relevant(
            src_title, good_title, source_price=860.45, candidate_price=2000.0
        )
        is False
    )
    # Matching title & reasonable price accepted
    assert (
        is_offer_relevant(
            src_title, good_title, source_price=860.45, candidate_price=820.0
        )
        is True
    )


def test_scheduler_notifies_on_cheaper_alternative_above_target_and_logs_error(
    client: TestClient,
):
    override_db = app.dependency_overrides[get_db]
    db = next(override_db())
    try:
        product = Product(
            name="Sony WH-1000XM5",
            url="https://www.trendyol.com/sony-wh-1000xm5-p-123",
            platform="trendyol",
            current_price=12000.0,
            target_price=10000.0,  # Above target!
            in_stock=True,
        )
        db.add(product)
        db.commit()
        db.refresh(product)

        db.add(
            CrossPlatformOffer(
                product_id=product.id,
                platform="amazon",
                title="Sony WH-1000XM5",
                price=11200.0,  # Cheaper than 12000.0 even though above 10000.0 target
                url="https://www.amazon.com.tr/dp/B099",
            )
        )
        db.commit()

        scraped = ScrapedProduct(
            name="Sony WH-1000XM5",
            price=12000.0,
            in_stock=True,
            platform="trendyol",
        )

        # 1. Verify cheaper alternative triggers notification
        mock_alert = AsyncMock(return_value=True)
        with patch(
            "app.services.scheduler.scrape_product",
            new=AsyncMock(return_value=scraped),
        ), patch("app.services.scheduler.send_price_alert", new=mock_alert):
            res = asyncio.run(check_single_product(product.id, db=db))

        assert res["ok"] is True
        assert res["alert_sent"] is True
        assert "Daha ucuz alternatif bulundu!" in res["reasons"]
        assert mock_alert.await_count == 1

        # 2. Verify Telegram failure is logged to NotificationLog and surfaced in result
        with patch(
            "app.services.scheduler.scrape_product",
            new=AsyncMock(return_value=scraped),
        ), patch(
            "app.services.scheduler.send_price_alert",
            new=AsyncMock(return_value=False),
        ), patch(
            "app.services.scheduler.get_last_telegram_error",
            return_value="Telegram API hatası (401): Unauthorized",
        ):
            fail_res = asyncio.run(check_single_product(product.id, db=db))

        assert fail_res["ok"] is True
        assert fail_res["alert_sent"] is False
        assert "401" in fail_res["alert_error"]
        assert "gönderilmedi" in fail_res["alert_status_message"]

        logs = (
            db.query(NotificationLog)
            .filter(NotificationLog.product_id == product.id)
            .order_by(NotificationLog.id.asc())
            .all()
        )
        assert len(logs) == 2
        assert logs[0].success is True
        assert logs[1].success is False
        assert "401" in logs[1].error_message

        # 3. Verify per-product test notification endpoint
        with patch(
            "app.api.routes.send_price_alert",
            new=AsyncMock(return_value=True),
        ):
            test_notif_res = client.post(
                f"/api/products/{product.id}/test-notification"
            )
        assert test_notif_res.status_code == 200
        assert test_notif_res.json()["ok"] is True
    finally:
        db.close()
