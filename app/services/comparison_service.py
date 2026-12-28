"""Cross-platform product search and price comparison service."""

import asyncio
from contextvars import ContextVar
from datetime import datetime, timezone
from difflib import SequenceMatcher
import logging
import re
from typing import Any, Optional
from urllib.parse import quote_plus, urljoin

from bs4 import BeautifulSoup
from sqlalchemy.orm import Session

from app.database.db import SessionLocal
from app.database.models import CrossPlatformOffer, Product
from app.scrapers.base import BaseScraper, ScrapedProduct, clean_price, get_default_headers

logger = logging.getLogger(__name__)

SUPPORTED_PLATFORMS = ("trendyol", "hepsiburada", "amazon", "sahibinden")

_NOISE_WORDS = {
    "trendyol",
    "hepsiburada",
    "amazon",
    "sahibinden",
    "fiyatı",
    "fiyati",
    "yorumları",
    "yorumlari",
    "özellikleri",
    "ozellikleri",
    "ücretsiz",
    "ucretsiz",
    "kargo",
    "hızlı",
    "hizli",
    "teslimat",
    "orijinal",
    "garantili",
    "resmi",
    "distribütör",
    "distributor",
}


class _SearchFetcher(BaseScraper):
    """Lightweight BaseScraper wrapper to reuse httpx + curl_cffi fetching."""

    platform = "search"

    async def scrape(self, url: str) -> ScrapedProduct:
        return ScrapedProduct(platform=self.platform)


_fetcher = _SearchFetcher()

_comparison_context: ContextVar[Optional[tuple[str, Optional[float]]]] = ContextVar(
    "_comparison_context", default=None
)


def clean_search_query(title: str, max_words: int = 7) -> str:
    """Normalize a product title into a concise search query."""
    if not title or not isinstance(title, str):
        return ""

    text = re.sub(r"\([^)]*\)|\[[^\]]*\]", " ", title)
    text = re.sub(r"[^\w\s\-+./]", " ", text, flags=re.UNICODE)
    words = []
    for token in text.split():
        lowered = token.lower()
        if lowered in _NOISE_WORDS:
            continue
        if len(token) == 1 and not token.isalnum():
            continue
        words.append(token)
        if len(words) >= max_words:
            break

    return " ".join(words).strip()[:90]


def _normalize_tokens(text: str) -> list[str]:
    if not text or not isinstance(text, str):
        return []
    cleaned = re.sub(r"\([^)]*\)|\[[^\]]*\]", " ", text.lower())
    tokens = re.findall(r"[^\W_]+", cleaned, flags=re.UNICODE)
    return [t for t in tokens if t not in _NOISE_WORDS and len(t) > 1]


def compute_title_similarity(source_title: str, candidate_title: str) -> float:
    """Return a [0, 1] similarity score combining token overlap and SequenceMatcher."""
    src_tokens = _normalize_tokens(source_title)
    cand_tokens = _normalize_tokens(candidate_title)
    if not src_tokens or not cand_tokens:
        return 0.0

    src_set = set(src_tokens)
    cand_set = set(cand_tokens)
    union = src_set | cand_set
    jaccard = len(src_set & cand_set) / len(union) if union else 0.0

    seq_ratio = SequenceMatcher(
        None, " ".join(src_tokens), " ".join(cand_tokens)
    ).ratio()
    return (jaccard + seq_ratio) / 2.0


def is_offer_relevant(
    source_title: str,
    candidate_title: str,
    source_price: Optional[float] = None,
    candidate_price: Optional[float] = None,
    min_similarity: float = 0.45,
) -> bool:
    """Check title similarity threshold and reject >2x price deviations."""
    if not candidate_title or candidate_price is None or candidate_price <= 0:
        return False

    similarity = compute_title_similarity(source_title, candidate_title)
    if similarity < min_similarity:
        return False

    if source_price is not None and source_price > 0:
        if candidate_price > source_price * 2.0 or candidate_price * 2.0 < source_price:
            return False

    return True


def _parse_trendyol_search(html_text: str) -> list[dict[str, Any]]:
    soup = BeautifulSoup(html_text, "html.parser")
    base_url = "https://www.trendyol.com"
    results: list[dict[str, Any]] = []

    cards = soup.select("div.p-card-wrppr, div.product-card")
    for card in cards[:8]:
        link = card.select_one("a[href]")
        if not link:
            continue
        href = link.get("href", "").strip()
        if not href:
            continue
        url = urljoin(base_url, href)

        title_el = card.select_one(
            "span.prdct-desc-cntnr-name, div.prdct-desc-cntnr-ttl-w, h3.prdct-desc-cntnr-ttl"
        )
        brand_el = card.select_one("span.prdct-desc-cntnr-ttl")
        title_parts = []
        if brand_el and brand_el.get_text(strip=True):
            title_parts.append(brand_el.get_text(strip=True))
        if title_el and title_el.get_text(strip=True):
            t = title_el.get_text(strip=True)
            if t not in title_parts:
                title_parts.append(t)
        title = " ".join(title_parts).strip() or link.get("title", "").strip()
        if not title:
            continue

        price_el = card.select_one(
            "div.prc-box-dscntd, div.prc-box-sllng, span.prc-box-dscntd"
        )
        price = clean_price(price_el.get_text(" ", strip=True)) if price_el else None
        if price is None:
            continue

        results.append(
            {
                "platform": "trendyol",
                "title": title[:480],
                "price": price,
                "url": url[:2000],
            }
        )
    return results


def _parse_hepsiburada_search(html_text: str) -> list[dict[str, Any]]:
    soup = BeautifulSoup(html_text, "html.parser")
    base_url = "https://www.hepsiburada.com"
    results: list[dict[str, Any]] = []

    cards = soup.select("li[class*='productListContent'], div[data-test-id='product-card']")
    for card in cards[:8]:
        link = card.select_one("a[href]")
        if not link:
            continue
        href = link.get("href", "").strip()
        if not href or "adservice" in href:
            continue
        url = urljoin(base_url, href)

        title_el = card.select_one(
            "h2[data-test-id^='title-'], h3[data-test-id='product-card-name'], "
            "span[data-test-id='product-card-name'], h2, h3"
        )
        title = (
            title_el.get_text(" ", strip=True)
            if title_el
            else (link.get("title") or "").strip()
        )
        if not title:
            continue

        price_el = card.select_one(
            "div[data-test-id^='final-price-'], span[data-test-id^='final-price-'], "
            "[class*='finalPrice'], div[data-test-id='price-current-price'], "
            "span[data-test-id='price-current-price']"
        )
        price = clean_price(price_el.get_text(" ", strip=True)) if price_el else None
        if price is None:
            continue

        results.append(
            {
                "platform": "hepsiburada",
                "title": title[:480],
                "price": price,
                "url": url[:2000],
            }
        )
    return results


def _parse_amazon_search(html_text: str) -> list[dict[str, Any]]:
    soup = BeautifulSoup(html_text, "html.parser")
    base_url = "https://www.amazon.com.tr"
    results: list[dict[str, Any]] = []

    cards = soup.select("div[data-component-type='s-search-result']")
    for card in cards[:8]:
        link = card.select_one("h2 a[href], a.a-link-normal.s-no-outline[href]")
        if not link:
            continue
        href = link.get("href", "").strip()
        if not href or "/sspa/" in href:
            continue
        url = urljoin(base_url, href.split("?")[0])

        title_el = card.select_one("h2 span, h2")
        title = title_el.get_text(" ", strip=True) if title_el else ""
        if not title:
            continue

        price_el = card.select_one("span.a-price span.a-offscreen")
        price = clean_price(price_el.get_text(" ", strip=True)) if price_el else None
        if price is None:
            whole = card.select_one("span.a-price-whole")
            frac = card.select_one("span.a-price-fraction")
            if whole:
                raw = f"{whole.get_text(strip=True)},{frac.get_text(strip=True) if frac else '00'}"
                price = clean_price(raw)
        if price is None:
            continue

        results.append(
            {
                "platform": "amazon",
                "title": title[:480],
                "price": price,
                "url": url[:2000],
            }
        )
    return results


def _parse_sahibinden_search(html_text: str) -> list[dict[str, Any]]:
    soup = BeautifulSoup(html_text, "html.parser")
    base_url = "https://www.sahibinden.com"
    results: list[dict[str, Any]] = []

    rows = soup.select("tr.searchResultsItem")
    for row in rows[:8]:
        link = row.select_one("a.classifiedTitle[href]")
        if not link:
            continue
        href = link.get("href", "").strip()
        if not href:
            continue
        url = urljoin(base_url, href)

        title = link.get_text(" ", strip=True)
        if not title:
            continue

        price_el = row.select_one("td.searchResultsPriceValue")
        price = clean_price(price_el.get_text(" ", strip=True)) if price_el else None
        if price is None:
            continue

        results.append(
            {
                "platform": "sahibinden",
                "title": title[:480],
                "price": price,
                "url": url[:2000],
            }
        )
    return results


_SEARCH_CONFIG = {
    "trendyol": (
        "https://www.trendyol.com/sr?q={query}",
        _parse_trendyol_search,
    ),
    "hepsiburada": (
        "https://www.hepsiburada.com/ara?q={query}",
        _parse_hepsiburada_search,
    ),
    "amazon": (
        "https://www.amazon.com.tr/s?k={query}",
        _parse_amazon_search,
    ),
    "sahibinden": (
        "https://www.sahibinden.com/kelime-ile-arama?query_text={query}",
        _parse_sahibinden_search,
    ),
}


async def search_platform_offer(
    platform: str,
    query: str,
    reference_title: Optional[str] = None,
    reference_price: Optional[float] = None,
) -> Optional[dict[str, Any]]:
    """Search a single platform for the query and return the best matching offer."""
    if not query or platform not in _SEARCH_CONFIG:
        return None

    ctx = _comparison_context.get()
    if reference_title is None and ctx is not None:
        reference_title, reference_price = ctx

    url_template, parser = _SEARCH_CONFIG[platform]
    search_url = url_template.format(query=quote_plus(query))

    try:
        html_text: Optional[str] = None
        err: Optional[str] = None
        if platform in ("hepsiburada", "sahibinden", "trendyol"):
            html_text, err = await _fetcher.fetch_with_curl_cffi(
                search_url, timeout=10.0, headers=get_default_headers()
            )
            if html_text is None and err is None:
                html_text, err = await _fetcher.fetch_html(search_url, timeout=8.0)
        else:
            html_text, err = await _fetcher.fetch_html(search_url, timeout=8.0)

        if err or not html_text:
            logger.warning(
                "Çapraz platform araması atlandı (%s): %s", platform, err or "boş yanıt"
            )
            return None
        candidates = parser(html_text)
        if not candidates and platform not in ("hepsiburada", "sahibinden", "trendyol"):
            cffi_html, cffi_err = await _fetcher.fetch_with_curl_cffi(
                search_url, timeout=10.0, headers=get_default_headers()
            )
            if cffi_html and not cffi_err:
                candidates = parser(cffi_html)
        if not candidates:
            logger.info(
                "Çapraz platform aramasında sonuç bulunamadı (%s, sorgu=%r)",
                platform,
                query,
            )
            return None
        if reference_title:
            valid = [
                c
                for c in candidates
                if is_offer_relevant(
                    reference_title,
                    c.get("title", ""),
                    source_price=reference_price,
                    candidate_price=c.get("price"),
                )
            ]
            if not valid:
                logger.info(
                    "Çapraz platform adayları eşleşme/fiyat filtresinde elendi (%s, aday=%d, sorgu=%r)",
                    platform,
                    len(candidates),
                    query,
                )
                return None
            # Pick highest similarity (tie-break by lowest price)
            valid.sort(
                key=lambda c: (
                    -compute_title_similarity(reference_title, c.get("title", "")),
                    c.get("price") or 0.0,
                )
            )
            best = valid[0]
            logger.info(
                "Çapraz platform teklifi bulundu (%s): %s -> %.2f TL",
                platform,
                best.get("title", "")[:60],
                best.get("price") or 0.0,
            )
            return best
        return candidates[0]
    except Exception as exc:
        logger.warning("Çapraz platform araması hatası (%s): %s", platform, exc)
        return None


def serialize_offers(
    offers: list[CrossPlatformOffer],
    product_price: Optional[float] = None,
) -> list[dict[str, Any]]:
    """Convert CrossPlatformOffer ORM objects to dicts with is_cheapest and comparison flags."""
    valid_prices = [o.price for o in offers if o.price is not None]
    min_price = min(valid_prices) if valid_prices else None

    result: list[dict[str, Any]] = []
    cheapest_marked = False
    for offer in sorted(
        offers, key=lambda o: (o.price is None, o.price if o.price is not None else 0.0)
    ):
        is_cheaper_than_main = (
            product_price is not None
            and offer.price is not None
            and offer.price < product_price
        )
        is_more_expensive = (
            product_price is not None
            and offer.price is not None
            and offer.price > product_price
        )
        is_cheapest = False
        if (
            not cheapest_marked
            and min_price is not None
            and offer.price is not None
            and offer.price == min_price
            and (product_price is None or offer.price < product_price)
        ):
            is_cheapest = True
            cheapest_marked = True

        result.append(
            {
                "id": offer.id,
                "product_id": offer.product_id,
                "platform": offer.platform,
                "title": offer.title,
                "price": offer.price,
                "url": offer.url,
                "last_checked_at": offer.last_checked_at,
                "is_cheapest": is_cheapest,
                "is_cheaper_than_main": is_cheaper_than_main,
                "is_more_expensive": is_more_expensive,
            }
        )
    return result


async def compare_product_prices(
    product_id: int, db: Optional[Session] = None
) -> list[dict[str, Any]]:
    """Search other supported platforms for a tracked product and persist offers."""
    owns_session = db is None
    session = db or SessionLocal()
    try:
        product = session.query(Product).filter(Product.id == product_id).first()
        if not product:
            return []

        # Remove any existing stale/irrelevant offers that fail current matching rules
        existing_offers = (
            session.query(CrossPlatformOffer)
            .filter(CrossPlatformOffer.product_id == product_id)
            .all()
        )
        for existing_offer in existing_offers:
            if not is_offer_relevant(
                product.name,
                existing_offer.title,
                source_price=product.current_price,
                candidate_price=existing_offer.price,
            ):
                session.delete(existing_offer)

        query = clean_search_query(product.name)
        if not query:
            session.commit()
            return serialize_offers(
                session.query(CrossPlatformOffer)
                .filter(CrossPlatformOffer.product_id == product_id)
                .all(),
                product_price=product.current_price,
            )

        target_platforms = [p for p in SUPPORTED_PLATFORMS if p != product.platform]
        token = _comparison_context.set((product.name, product.current_price))
        try:
            results = await asyncio.gather(
                *(search_platform_offer(p, query) for p in target_platforms),
                return_exceptions=True,
            )
        finally:
            _comparison_context.reset(token)

        now = datetime.now(timezone.utc)
        for item in results:
            if isinstance(item, Exception) or not item:
                continue
            if not is_offer_relevant(
                product.name,
                item.get("title", ""),
                source_price=product.current_price,
                candidate_price=item.get("price"),
            ):
                continue

            existing = (
                session.query(CrossPlatformOffer)
                .filter(
                    CrossPlatformOffer.product_id == product_id,
                    CrossPlatformOffer.platform == item["platform"],
                )
                .first()
            )
            if existing:
                existing.title = item["title"]
                existing.price = item["price"]
                existing.url = item["url"]
                existing.last_checked_at = now
            else:
                session.add(
                    CrossPlatformOffer(
                        product_id=product_id,
                        platform=item["platform"],
                        title=item["title"],
                        price=item["price"],
                        url=item["url"],
                        last_checked_at=now,
                    )
                )

        session.commit()
        offers = (
            session.query(CrossPlatformOffer)
            .filter(CrossPlatformOffer.product_id == product_id)
            .all()
        )
        return serialize_offers(offers, product_price=product.current_price)
    except Exception as exc:
        session.rollback()
        logger.warning(
            "Çapraz platform karşılaştırma hatası (product_id=%s): %s",
            product_id,
            exc,
        )
        return []
    finally:
        if owns_session:
            session.close()
