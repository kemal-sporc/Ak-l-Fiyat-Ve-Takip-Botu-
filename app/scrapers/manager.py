"""Platform detection and scraper orchestration manager."""

from typing import Optional
from urllib.parse import urlparse

from app.scrapers.amazon import AmazonScraper
from app.scrapers.base import BaseScraper, ScrapedProduct
from app.scrapers.hepsiburada import HepsiburadaScraper
from app.scrapers.sahibinden import SahibindenScraper
from app.scrapers.trendyol import TrendyolScraper

_SCRAPERS: dict[str, BaseScraper] = {
    "trendyol": TrendyolScraper(),
    "hepsiburada": HepsiburadaScraper(),
    "amazon": AmazonScraper(),
    "sahibinden": SahibindenScraper(),
}


def detect_platform(url: str) -> Optional[str]:
    """Identify supported e-commerce platform from a product URL."""
    if not url or not isinstance(url, str):
        return None

    candidate = url.strip()
    if not candidate:
        return None
    if "://" not in candidate:
        candidate = f"https://{candidate}"

    parsed = urlparse(candidate)
    host = (parsed.netloc or "").lower()
    if not host:
        return None

    # Strip port if present
    host = host.split(":")[0]

    if host == "trendyol.com" or host.endswith(".trendyol.com") or host == "ty.gl":
        return "trendyol"
    if host == "hepsiburada.com" or host.endswith(".hepsiburada.com"):
        return "hepsiburada"
    if (
        host == "amazon.com.tr"
        or host.endswith(".amazon.com.tr")
        or host == "amzn.to"
    ):
        return "amazon"
    if host == "sahibinden.com" or host.endswith(".sahibinden.com"):
        return "sahibinden"

    return None


async def scrape_product(url: str) -> ScrapedProduct:
    """Route scraping request to the appropriate platform scraper."""
    platform = detect_platform(url)
    if not platform or platform not in _SCRAPERS:
        return ScrapedProduct(
            platform=platform or "unknown",
            error="Desteklenmeyen platform URL'si. Desteklenenler: Trendyol, Hepsiburada, Amazon Türkiye, Sahibinden.",
        )

    scraper = _SCRAPERS[platform]
    return await scraper.scrape(url)
