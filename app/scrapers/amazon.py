"""Amazon Türkiye (amazon.com.tr) product scraper."""

from typing import Optional
from bs4 import BeautifulSoup

from app.scrapers.base import BaseScraper, ScrapedProduct, clean_price


class AmazonScraper(BaseScraper):
    """Scraper implementation for Amazon Türkiye product pages."""

    platform = "amazon"

    async def scrape(self, url: str) -> ScrapedProduct:
        html_text, fetch_error = await self.fetch_html(url)
        if fetch_error or not html_text:
            return ScrapedProduct(
                platform=self.platform,
                error=fetch_error or "Sayfa içeriği boş döndü.",
            )

        lower_html = html_text.lower()
        if "validatecaptcha" in lower_html or "robot check" in lower_html:
            return ScrapedProduct(
                platform=self.platform,
                error="Amazon CAPTCHA doğrulaması istendi.",
            )

        soup = BeautifulSoup(html_text, "html.parser")

        name = self._extract_name(soup)
        price = self._extract_price(soup)
        in_stock = self._extract_stock(soup)
        image_url = self._extract_image(soup)

        if not name and price is None:
            return ScrapedProduct(
                platform=self.platform,
                error="Amazon ürün bilgileri bulunamadı (eksik veri veya engel).",
            )

        return ScrapedProduct(
            name=name or "Amazon Ürünü",
            price=price,
            in_stock=in_stock,
            image_url=image_url,
            platform=self.platform,
        )

    def _extract_name(self, soup: BeautifulSoup) -> Optional[str]:
        title_el = soup.select_one("#productTitle")
        if title_el:
            text = " ".join(title_el.get_text(strip=True).split())
            if text:
                return text
        return None

    def _extract_price(self, soup: BeautifulSoup) -> Optional[float]:
        whole_el = soup.select_one(
            ".a-price .a-price-whole, #corePrice_feature_div .a-price-whole"
        )
        fraction_el = soup.select_one(
            ".a-price .a-price-fraction, #corePrice_feature_div .a-price-fraction"
        )
        if whole_el:
            whole_text = whole_el.get_text(strip=True).rstrip(".,")
            fraction_text = (
                fraction_el.get_text(strip=True) if fraction_el else "00"
            )
            combined = f"{whole_text},{fraction_text}"
            parsed = clean_price(combined)
            if parsed is not None:
                return parsed

        offscreen_el = soup.select_one(
            "#corePrice_feature_div .a-offscreen, .a-price .a-offscreen"
        )
        if offscreen_el:
            return clean_price(offscreen_el.get_text(strip=True))
        return None

    def _extract_stock(self, soup: BeautifulSoup) -> bool:
        avail_el = soup.select_one("#availability")
        if avail_el:
            text = avail_el.get_text(" ", strip=True).lower()
            out_keywords = (
                "şu anda mevcut değil",
                "stokta yok",
                "tükendi",
                "currently unavailable",
                "out of stock",
            )
            if any(kw in text for kw in out_keywords):
                return False
        return True

    def _extract_image(self, soup: BeautifulSoup) -> Optional[str]:
        img_el = soup.select_one("#landingImage, #imgBlkFront")
        if img_el:
            return (
                img_el.get("data-old-hires")
                or img_el.get("src")
                or ""
            ).strip() or None
        return None
