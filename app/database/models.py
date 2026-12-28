"""SQLAlchemy ORM models for tracked products and price history."""

from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from app.database.db import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Product(Base):
    """Tracked e-commerce product or classified listing."""

    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(500), nullable=False)
    url = Column(String(2048), unique=True, nullable=False, index=True)
    platform = Column(String(50), nullable=False, index=True)
    current_price = Column(Float, nullable=True)
    target_price = Column(Float, nullable=True)
    in_stock = Column(Boolean, default=True, nullable=False)
    image_url = Column(String(2048), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    last_checked = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=_utcnow, nullable=False)

    price_history = relationship(
        "PriceHistory",
        back_populates="product",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="PriceHistory.recorded_at.desc()",
    )
    cross_platform_offers = relationship(
        "CrossPlatformOffer",
        back_populates="product",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="CrossPlatformOffer.price.asc()",
    )
    notification_logs = relationship(
        "NotificationLog",
        back_populates="product",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="NotificationLog.created_at.desc()",
    )


class PriceHistory(Base):
    """Historical price and stock snapshot for a tracked product."""

    __tablename__ = "price_history"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(
        Integer,
        ForeignKey("products.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    price = Column(Float, nullable=True)
    in_stock = Column(Boolean, default=True, nullable=False)
    recorded_at = Column(DateTime, default=_utcnow, nullable=False)

    product = relationship("Product", back_populates="price_history")


class CrossPlatformOffer(Base):
    """Matched product offer found on another e-commerce platform."""

    __tablename__ = "cross_platform_offers"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(
        Integer,
        ForeignKey("products.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    platform = Column(String(50), nullable=False, index=True)
    title = Column(String(500), nullable=False)
    price = Column(Float, nullable=True)
    url = Column(String(2048), nullable=False)
    last_checked_at = Column(DateTime, default=_utcnow, nullable=False)

    product = relationship("Product", back_populates="cross_platform_offers")


class NotificationLog(Base):
    """Audit log of Telegram notification attempts and errors."""

    __tablename__ = "notification_logs"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(
        Integer,
        ForeignKey("products.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    product_name = Column(String(500), nullable=True)
    platform = Column(String(50), nullable=True)
    event_type = Column(String(50), default="alert", nullable=False)
    reason = Column(String(500), nullable=False)
    success = Column(Boolean, nullable=False)
    error_message = Column(String(1000), nullable=True)
    created_at = Column(DateTime, default=_utcnow, nullable=False)

    product = relationship("Product", back_populates="notification_logs")
