"""Trendyol product scraper using httpx and BeautifulSoup4."""

from typing import Optional
from bs4 import BeautifulSoup

from app.scrapers.base import (
    BaseScraper,
    ScrapedProduct,
    clean_price,
    extract_json_ld_product,
)


class TrendyolScraper(BaseScraper):
    """Scraper implementation for Trendyol product pages."""

    platform = "trendyol"

    async def scrape(self, url: str) -> ScrapedProduct:
        html_text, fetch_error = await self.fetch_html(url)
        if fetch_error or not html_text:
            return ScrapedProduct(
                platform=self.platform,
                error=fetch_error or "Sayfa içeriği boş döndü.",
            )

        soup = BeautifulSoup(html_text, "html.parser")
        json_ld = extract_json_ld_product(soup)

        name = self._extract_name(soup, json_ld)
        price = self._extract_price(soup, json_ld)
        in_stock = self._extract_stock(soup, json_ld)
        image_url = self._extract_image(soup, json_ld)

        if not name and price is None:
            return ScrapedProduct(
                platform=self.platform,
                error="Trendyol ürün bilgileri ayrıştırılamadı (sayfa yapısı veya engel).",
            )

        return ScrapedProduct(
            name=name or "Trendyol Ürünü",
            price=price,
            in_stock=in_stock,
            image_url=image_url,
            platform=self.platform,
        )

    def _extract_name(self, soup: BeautifulSoup, json_ld: dict) -> Optional[str]:
        selectors = [
            "h1.pr-new-br",
            "h1[data-testid='product-title']",
            "h1",
        ]
        for selector in selectors:
            el = soup.select_one(selector)
            if el:
                text = " ".join(el.get_text(strip=True).split())
                if text:
                    return text

        if isinstance(json_ld.get("name"), str) and json_ld["name"].strip():
            return json_ld["name"].strip()

        og_title = soup.find("meta", property="og:title")
        if og_title and og_title.get("content"):
            return og_title["content"].strip()
        return None

    def _extract_price(self, soup: BeautifulSoup, json_ld: dict) -> Optional[float]:
        selectors = [
            "span.prc-dsc",
            "span.prc-slg",
            "span.prc-org",
            "[data-testid='price-current-price']",
        ]
        for selector in selectors:
            el = soup.select_one(selector)
            if el:
                parsed = clean_price(el.get_text(strip=True))
                if parsed is not None:
                    return parsed

        offers = json_ld.get("offers")
        if isinstance(offers, list) and offers:
            offers = offers[0]
        if isinstance(offers, dict):
            raw_price = offers.get("price") or offers.get("lowPrice")
            if raw_price is not None:
                parsed = clean_price(str(raw_price))
                if parsed is not None:
                    return parsed
        return None

    def _extract_stock(self, soup: BeautifulSoup, json_ld: dict) -> bool:
        out_of_stock_el = soup.select_one(
            ".out-of-stock, .sold-out, button.add-to-basket[disabled]"
        )
        if out_of_stock_el:
            return False

        page_text = soup.get_text(" ", strip=True).lower()
        if "tükendi" in page_text or "stokta yok" in page_text:
            add_btn = soup.select_one("button.add-to-basket")
            if not add_btn or "tükendi" in add_btn.get_text(strip=True).lower():
                return False

        offers = json_ld.get("offers")
        if isinstance(offers, list) and offers:
            offers = offers[0]
        if isinstance(offers, dict):
            availability = str(offers.get("availability", "")).lower()
            if "outofstock" in availability:
                return False
        return True

    def _extract_image(self, soup: BeautifulSoup, json_ld: dict) -> Optional[str]:
        og_img = soup.find("meta", property="og:image")
        if og_img and og_img.get("content"):
            return og_img["content"].strip()

        img = soup.select_one(".product-slide img, .base-product-image img")
        if img and (img.get("src") or img.get("data-src")):
            return (img.get("src") or img.get("data-src")).strip()

        images = json_ld.get("image")
        if isinstance(images, list) and images:
            return str(images[0])
        if isinstance(images, str):
            return images
        return None
