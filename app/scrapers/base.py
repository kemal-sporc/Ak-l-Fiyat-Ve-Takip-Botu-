"""Base scraper abstraction, data container, headers, and price cleaning utilities."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
import json
import random
import re
from typing import Any, Optional

import httpx
from bs4 import BeautifulSoup

CHROME_PROFILES = [
    {
        "user_agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/131.0.0.0 Safari/537.36"
        ),
        "sec_ch_ua": '"Google Chrome";v="131", "Chromium";v="131", "Not_A Brand";v="24"',
        "platform": '"Windows"',
    },
    {
        "user_agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/132.0.0.0 Safari/537.36"
        ),
        "sec_ch_ua": '"Not A(Brand";v="8", "Chromium";v="132", "Google Chrome";v="132"',
        "platform": '"Windows"',
    },
    {
        "user_agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/131.0.0.0 Safari/537.36"
        ),
        "sec_ch_ua": '"Google Chrome";v="131", "Chromium";v="131", "Not_A Brand";v="24"',
        "platform": '"macOS"',
    },
]

USER_AGENTS = [profile["user_agent"] for profile in CHROME_PROFILES]


@dataclass
class ScrapedProduct:
    """Normalized result returned by all platform scrapers."""

    name: Optional[str] = None
    price: Optional[float] = None
    in_stock: bool = True
    image_url: Optional[str] = None
    platform: str = ""
    error: Optional[str] = None


def get_default_headers(referer: str = "https://www.google.com/") -> dict[str, str]:
    """Return realistic desktop Chrome HTTP headers."""
    profile = random.choice(CHROME_PROFILES)
    return {
        "User-Agent": profile["user_agent"],
        "Accept": (
            "text/html,application/xhtml+xml,application/xml;q=0.9,"
            "image/avif,image/webp,image/apng,*/*;q=0.8,"
            "application/signed-exchange;v=b3;q=0.7"
        ),
        "Accept-Language": "tr-TR,tr;q=0.9,en-US;q=0.8,en;q=0.7",
        "Accept-Encoding": "gzip, deflate, br",
        "Sec-Ch-Ua": profile["sec_ch_ua"],
        "Sec-Ch-Ua-Mobile": "?0",
        "Sec-Ch-Ua-Platform": profile["platform"],
        "Sec-Fetch-Dest": "document",
        "Sec-Fetch-Mode": "navigate",
        "Sec-Fetch-Site": "none",
        "Sec-Fetch-User": "?1",
        "Referer": referer,
        "Cache-Control": "max-age=0",
        "Upgrade-Insecure-Requests": "1",
    }


def clean_price(raw_text: Optional[str]) -> Optional[float]:
    """Parse a raw price string (e.g. '1.299,90 TL' or '499 TL') into a float."""
    if not raw_text or not isinstance(raw_text, str):
        return None

    text = raw_text.strip()
    if not text:
        return None

    match = re.search(r"\d[\d.,\s]*", text)
    if not match:
        return None

    numeric = re.sub(r"\s+", "", match.group(0)).strip(".,")
    if not numeric:
        return None

    if "," in numeric and "." in numeric:
        # Decide decimal separator by whichever appears last
        if numeric.rfind(",") > numeric.rfind("."):
            # Turkish format: 1.299,90
            numeric = numeric.replace(".", "").replace(",", ".")
        else:
            # US format: 1,299.90
            numeric = numeric.replace(",", "")
    elif "," in numeric:
        parts = numeric.split(",")
        # If multiple commas or 3 digits after single comma -> thousands separator
        if len(parts) > 2 or (len(parts[-1]) == 3 and len(parts[0]) >= 1):
            numeric = numeric.replace(",", "")
        else:
            numeric = numeric.replace(",", ".")
    elif "." in numeric:
        parts = numeric.split(".")
        # If multiple dots or 3 digits after dot -> thousands separator (e.g. 25.000)
        if len(parts) > 2 or (len(parts[-1]) == 3 and len(parts[0]) >= 1):
            numeric = numeric.replace(".", "")

    try:
        value = float(numeric)
    except ValueError:
        return None

    if value < 0:
        return None
    return round(value, 2)


def extract_json_ld_product(soup: BeautifulSoup) -> dict[str, Any]:
    """Extract first schema.org Product object from JSON-LD script tags if present."""
    for script in soup.find_all("script", type="application/ld+json"):
        raw = script.string or script.get_text()
        if not raw:
            continue
        try:
            data = json.loads(raw)
        except Exception:
            continue

        candidates = data if isinstance(data, list) else [data]
        for item in candidates:
            if not isinstance(item, dict):
                continue
            if item.get("@type") == "Product":
                return item
            graph = item.get("@graph")
            if isinstance(graph, list):
                for node in graph:
                    if isinstance(node, dict) and node.get("@type") == "Product":
                        return node
    return {}


class BaseScraper(ABC):
    """Abstract base class for platform-specific scrapers."""

    platform: str = ""

    @abstractmethod
    async def scrape(self, url: str) -> ScrapedProduct:
        """Scrape product details from the given URL."""

    async def fetch_html(
        self,
        url: str,
        timeout: float = 15.0,
        extra_headers: Optional[dict[str, str]] = None,
    ) -> tuple[Optional[str], Optional[str]]:
        """Fetch page HTML with httpx, falling back to curl_cffi on 403/429."""
        headers = get_default_headers()
        if extra_headers:
            headers.update(extra_headers)

        try:
            async with httpx.AsyncClient(
                headers=headers,
                follow_redirects=True,
                timeout=timeout,
            ) as client:
                response = await client.get(url)
                if response.status_code in (403, 429):
                    cffi_html, cffi_err = await self.fetch_with_curl_cffi(
                        url, timeout=timeout, headers=headers
                    )
                    if cffi_html is not None and not cffi_err:
                        return cffi_html, None
                    return (
                        None,
                        cffi_err
                        or f"Bot koruması veya erişim engeli (HTTP {response.status_code}).",
                    )
                if response.status_code >= 400:
                    return (
                        None,
                        f"Sayfa alınamadı (HTTP {response.status_code}).",
                    )
                return response.text, None
        except httpx.TimeoutException:
            return None, "İstek zaman aşımına uğradı."
        except httpx.RequestError as exc:
            return None, f"Bağlantı hatası: {exc}"
        except Exception as exc:
            return None, f"Beklenmeyen indirme hatası: {exc}"

    async def fetch_with_curl_cffi(
        self,
        url: str,
        timeout: float = 15.0,
        headers: Optional[dict[str, str]] = None,
    ) -> tuple[Optional[str], Optional[str]]:
        """Fetch URL using curl_cffi Chrome TLS/HTTP2 impersonation."""
        try:
            from curl_cffi.requests import AsyncSession
        except ImportError:
            return None, None

        try:
            async with AsyncSession(impersonate="chrome124") as session:
                response = await session.get(
                    url,
                    headers=headers,
                    timeout=timeout,
                    allow_redirects=True,
                )
                if response.status_code in (403, 429):
                    return (
                        None,
                        f"Bot koruması veya erişim engeli (HTTP {response.status_code}).",
                    )
                if response.status_code >= 400:
                    return (
                        None,
                        f"Sayfa alınamadı (HTTP {response.status_code}).",
                    )
                return response.text, None
        except Exception as exc:
            return None, f"Tarayıcı benzeri bağlantı hatası: {exc}"
