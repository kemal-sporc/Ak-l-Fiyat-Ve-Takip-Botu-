"""Sahibinden listing scraper using Playwright (headless Chromium)."""

from typing import Optional

from app.scrapers.base import BaseScraper, ScrapedProduct, clean_price, get_default_headers


class SahibindenScraper(BaseScraper):
    """Playwright-backed scraper for Sahibinden.com listings."""

    platform = "sahibinden"

    async def scrape(self, url: str) -> ScrapedProduct:
        try:
            from playwright.async_api import async_playwright
        except ImportError:
            return ScrapedProduct(
                platform=self.platform,
                error="Playwright kurulu değil. 'pip install playwright && playwright install chromium' çalıştırın.",
            )

        headers = get_default_headers()
        try:
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True)
                context = await browser.new_context(
                    user_agent=headers["User-Agent"],
                    locale="tr-TR",
                    viewport={"width": 1366, "height": 768},
                )
                page = await context.new_page()
                try:
                    response = await page.goto(
                        url, wait_until="domcontentloaded", timeout=25000
                    )
                    if response and response.status in (403, 429):
                        return ScrapedProduct(
                            platform=self.platform,
                            error=f"Sahibinden erişim engeli (HTTP {response.status}).",
                        )

                    title_text = await page.title()
                    body_text = await page.inner_text("body")
                    lower_body = (title_text + " " + body_text).lower()
                    if (
                        "olağandışı bir durum" in lower_body
                        or "captcha" in lower_body
                        or "cloudflare" in lower_body
                    ):
                        return ScrapedProduct(
                            platform=self.platform,
                            error="Sahibinden bot koruması/doğrulama ekranı tespit edildi.",
                        )

                    name = await self._first_text(
                        page,
                        [
                            ".classifiedDetailTitle h1",
                            "h1",
                        ],
                    )
                    raw_price = await self._first_text(
                        page,
                        [
                            ".classifiedInfo h3",
                            ".classified-price-wrapper",
                            ".price-container",
                        ],
                    )
                    price = clean_price(raw_price)

                    in_stock = True
                    if (
                        "yayında değil" in lower_body
                        or "ilan yayından kaldırılmıştır" in lower_body
                        or "satıldı" in lower_body
                    ):
                        in_stock = False

                    image_url = await self._extract_image(page)

                    if not name and price is None:
                        return ScrapedProduct(
                            platform=self.platform,
                            error="Sahibinden ilan bilgileri ayrıştırılamadı.",
                        )

                    return ScrapedProduct(
                        name=name or "Sahibinden İlanı",
                        price=price,
                        in_stock=in_stock,
                        image_url=image_url,
                        platform=self.platform,
                    )
                finally:
                    await context.close()
                    await browser.close()
        except Exception as exc:
            message = str(exc)
            if "Executable doesn't exist" in message:
                return ScrapedProduct(
                    platform=self.platform,
                    error="Chromium tarayıcısı kurulu değil. 'playwright install chromium' komutunu çalıştırın.",
                )
            return ScrapedProduct(
                platform=self.platform,
                error=f"Sahibinden tarama hatası: {message}",
            )

    async def _first_text(self, page, selectors: list[str]) -> Optional[str]:
        for selector in selectors:
            locator = page.locator(selector).first
            if await locator.count() > 0:
                text = (await locator.inner_text()).strip()
                if text:
                    return " ".join(text.split())
        return None

    async def _extract_image(self, page) -> Optional[str]:
        selectors = [
            ".classifiedDetailMainPhoto img",
            "img.stdImg",
            "meta[property='og:image']",
        ]
        for selector in selectors:
            locator = page.locator(selector).first
            if await locator.count() > 0:
                if selector.startswith("meta"):
                    src = await locator.get_attribute("content")
                else:
                    src = await locator.get_attribute("src")
                if src and src.strip():
                    return src.strip()
        return None
