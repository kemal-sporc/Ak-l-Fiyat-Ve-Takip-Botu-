"""Price history analytics and time-interval trend service."""

from collections import Counter
from datetime import datetime
from typing import Any, Optional

from sqlalchemy.orm import Session

from app.database.models import PriceHistory

_TURKISH_DAYS = [
    "Pazartesi",
    "Salı",
    "Çarşamba",
    "Perşembe",
    "Cuma",
    "Cumartesi",
    "Pazar",
]


def _format_tl(value: float) -> str:
    return f"{value:,.2f} TL".replace(",", "X").replace(".", ",").replace("X", ".")


def _format_signed_tl(diff: float) -> str:
    sign = "+" if diff > 0 else "-"
    return f"{sign}{_format_tl(abs(diff))}"


def _format_signed_pct(pct: float) -> str:
    sign = "+" if pct > 0 else "-"
    formatted = f"{abs(pct):.1f}".replace(".", ",")
    return f"{sign}%{formatted}"


def _time_bucket(dt: datetime) -> str:
    hour = dt.hour
    if hour < 6:
        return "00:00 - 06:00"
    if hour < 12:
        return "06:00 - 12:00"
    if hour < 18:
        return "12:00 - 18:00"
    return "18:00 - 24:00"


def analyze_price_history(product_id: int, db: Session) -> dict[str, Any]:
    """Compute price min/max/avg, exact change intervals, and drop time trends."""
    records = (
        db.query(PriceHistory)
        .filter(PriceHistory.product_id == product_id)
        .order_by(PriceHistory.recorded_at.asc())
        .all()
    )

    priced_records = [r for r in records if r.price is not None]
    if not priced_records:
        return {
            "product_id": product_id,
            "total_records": len(records),
            "min_price": None,
            "min_price_date": None,
            "max_price": None,
            "max_price_date": None,
            "avg_price": None,
            "drop_count": 0,
            "increase_count": 0,
            "best_drop_window": "Henüz yeterli fiyat verisi yok",
            "changes": [],
        }

    min_rec = min(priced_records, key=lambda r: r.price)
    max_rec = max(priced_records, key=lambda r: r.price)
    avg_price = round(
        sum(r.price for r in priced_records) / len(priced_records), 2
    )

    changes: list[dict[str, Any]] = []
    drop_windows: Counter[tuple[str, str]] = Counter()
    drop_count = 0
    increase_count = 0

    for prev, curr in zip(priced_records, priced_records[1:]):
        if curr.price == prev.price:
            continue

        diff_amount = round(curr.price - prev.price, 2)
        diff_percent = (
            round((diff_amount / prev.price) * 100, 1) if prev.price > 0 else 0.0
        )
        direction = "drop" if diff_amount < 0 else "increase"

        if direction == "drop":
            drop_count += 1
            day_name = _TURKISH_DAYS[curr.recorded_at.weekday()]
            bucket = _time_bucket(curr.recorded_at)
            drop_windows[(day_name, bucket)] += 1
        else:
            increase_count += 1

        from_str = prev.recorded_at.strftime("%d.%m.%Y %H:%M")
        to_str = curr.recorded_at.strftime("%d.%m.%Y %H:%M")
        summary = (
            f"{from_str} → {to_str}: "
            f"{_format_signed_tl(diff_amount)} ({_format_signed_pct(diff_percent)})"
        )

        changes.append(
            {
                "from_date": prev.recorded_at.isoformat(),
                "to_date": curr.recorded_at.isoformat(),
                "from_date_str": from_str,
                "to_date_str": to_str,
                "old_price": prev.price,
                "new_price": curr.price,
                "diff_amount": diff_amount,
                "diff_percent": diff_percent,
                "direction": direction,
                "summary": summary,
            }
        )

    best_drop_window = "Henüz düşüş trendi tespit edilmedi"
    if drop_windows:
        (best_day, best_bucket), count = drop_windows.most_common(1)[0]
        best_drop_window = f"{best_day} günleri {best_bucket} arası ({count} düşüş)"

    return {
        "product_id": product_id,
        "total_records": len(records),
        "min_price": min_rec.price,
        "min_price_date": min_rec.recorded_at.strftime("%d.%m.%Y %H:%M"),
        "max_price": max_rec.price,
        "max_price_date": max_rec.recorded_at.strftime("%d.%m.%Y %H:%M"),
        "avg_price": avg_price,
        "drop_count": drop_count,
        "increase_count": increase_count,
        "best_drop_window": best_drop_window,
        "changes": list(reversed(changes)),
    }
