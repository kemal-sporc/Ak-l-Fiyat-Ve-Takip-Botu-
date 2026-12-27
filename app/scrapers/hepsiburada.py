"""Hepsiburada product scraper using httpx and BeautifulSoup4."""

from typing import Optional
from bs4 import BeautifulSoup

from app.scrapers.base import (
    BaseScraper,
    ScrapedProduct,
    clean_price,
    extract_json_ld_product,
)


class HepsiburadaScraper(BaseScraper):
    """Scraper implementation for Hepsiburada product pages."""

    platform = "hepsiburada"

    async def scrape(self, url: str) -> ScrapedProduct:
        html_text, fetch_error = await self.fetch_html(url)
        if fetch_error or not html_text:
            return ScrapedProduct(
                platform=self.platform,
                error=fetch_error or "Sayfa içeriği boş döndü.",
            )

        lower_html = html_text.lower()
        if "captcha" in lower_html or "robot değilim" in lower_html:
            return ScrapedProduct(
                platform=self.platform,
                error="Hepsiburada bot doğrulaması (CAPTCHA) tespit edildi.",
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
                error="Hepsiburada ürün bilgileri alınamadı (bot engeli veya eksik veri).",
            )

        return ScrapedProduct(
            name=name or "Hepsiburada Ürünü",
            price=price,
            in_stock=in_stock,
            image_url=image_url,
            platform=self.platform,
        )

    def _extract_name(self, soup: BeautifulSoup, json_ld: dict) -> Optional[str]:
        selectors = [
            "h1#product-name",
            "h1[data-test-id='title']",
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
            "[data-test-id='price-current-price']",
            "span#offering-price",
            ".product-price-wrapper span[data-bind*='currentPrice']",
            ".price-value",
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
        out_el = soup.select_one(
            "[data-test-id='out-of-stock'], .out-of-stock-text"
        )
        if out_el:
            return False

        add_btn = soup.select_one("#addToCart, [data-test-id='addToCart']")
        if add_btn and add_btn.has_attr("disabled"):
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

        img = soup.select_one("#productDetailsCarousel img, picture img")
        if img and (img.get("src") or img.get("data-src")):
            return (img.get("src") or img.get("data-src")).strip()

        images = json_ld.get("image")
        if isinstance(images, list) and images:
            return str(images[0])
        if isinstance(images, str):
            return images
        return None
