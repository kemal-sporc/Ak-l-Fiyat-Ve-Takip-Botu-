"""Trendyol product scraper using httpx/curl_cffi, BeautifulSoup4, and public API fallback."""

import json
import re
from typing import Optional
from bs4 import BeautifulSoup

from app.scrapers.base import (
    BaseScraper,
    ScrapedProduct,
    clean_price,
    extract_json_ld_product,
    get_default_headers,
)

_TRENDYOL_PRODUCT_ID_RE = re.compile(r"-p-(\d+)")


class TrendyolScraper(BaseScraper):
    """Scraper implementation for Trendyol product pages."""

    platform = "trendyol"

    async def scrape(self, url: str) -> ScrapedProduct:
        html_text, fetch_error = await self.fetch_html(
            url,
            extra_headers={"Referer": "https://www.trendyol.com/"},
        )
        if fetch_error or not html_text:
            api_product = await self._fetch_from_public_api(url)
            if api_product is not None:
                return api_product
            return ScrapedProduct(
                platform=self.platform,
                error=fetch_error or "Sayfa içeriği boş döndü.",
            )

        soup = BeautifulSoup(html_text, "html.parser")
        json_ld = extract_json_ld_product(soup)
        shared_props = self._extract_shared_props(soup)

        name = self._extract_name(soup, json_ld)
        price = self._extract_price(soup, json_ld, shared_props)
        in_stock = self._extract_stock(soup, json_ld)
        image_url = self._extract_image(soup, json_ld)

        if not name or price is None:
            api_product = await self._fetch_from_public_api(url)
            if api_product is not None:
                return ScrapedProduct(
                    name=name or api_product.name,
                    price=price if price is not None else api_product.price,
                    in_stock=in_stock if price is not None else api_product.in_stock,
                    image_url=image_url or api_product.image_url,
                    platform=self.platform,
                )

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

    async def _fetch_from_public_api(self, url: str) -> Optional[ScrapedProduct]:
        """Fallback to Trendyol's public product detail API using product ID."""
        match = _TRENDYOL_PRODUCT_ID_RE.search(url)
        if not match:
            return None

        product_id = match.group(1)
        api_url = (
            "https://apigw.trendyol.com/discovery-web-productgw-service/api/"
            f"productDetail/{product_id}"
            "?storefrontId=1&culture=tr-TR&linearVariants=true"
            "&isLegalRequirementConfirmed=false"
        )
        api_headers = {
            **get_default_headers(referer="https://www.trendyol.com/"),
            "Accept": "application/json, text/plain, */*",
            "Origin": "https://www.trendyol.com",
            "Sec-Fetch-Dest": "empty",
            "Sec-Fetch-Mode": "cors",
            "Sec-Fetch-Site": "same-site",
        }
        raw_text, err = await self.fetch_with_curl_cffi(
            api_url, timeout=15.0, headers=api_headers
        )
        if err or not raw_text:
            return None

        try:
            payload = json.loads(raw_text)
        except ValueError:
            return None

        result = payload.get("result")
        if not isinstance(result, dict):
            return None

        name = result.get("name")
        brand = result.get("brand", {})
        if isinstance(brand, dict) and brand.get("name") and name:
            brand_name = str(brand["name"]).strip()
            if brand_name and not str(name).lower().startswith(brand_name.lower()):
                name = f"{brand_name} {name}"

        price = self._extract_price_from_price_dict(result.get("price"))
        if price is None:
            merchant_listing = result.get("merchantListing")
            if isinstance(merchant_listing, dict):
                winner = merchant_listing.get("winnerVariant")
                if isinstance(winner, dict):
                    price = self._extract_price_from_price_dict(winner.get("price"))
        in_stock = bool(result.get("hasStock", True))

        images = result.get("images")
        image_url = None
        if isinstance(images, list) and images:
            first_img = str(images[0])
            image_url = (
                first_img
                if first_img.startswith("http")
                else f"https://cdn.dsmcdn.com{first_img}"
            )

        if not name and price is None:
            return None

        return ScrapedProduct(
            name=str(name).strip() if name else "Trendyol Ürünü",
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
                text = " ".join(el.get_text(" ", strip=True).split())
                if text:
                    return text

        if isinstance(json_ld.get("name"), str) and json_ld["name"].strip():
            return json_ld["name"].strip()

        og_title = soup.find("meta", property="og:title")
        if og_title and og_title.get("content"):
            return og_title["content"].strip()
        return None

    def _extract_shared_props(self, soup: BeautifulSoup) -> dict:
        """Extract embedded Trendyol product state JSON from script tags if present."""
        markers = ("__envoy__SHARED_PROPS", "__PRODUCT_DETAIL_APP_INITIAL_STATE__")
        decoder = json.JSONDecoder()
        for script in soup.find_all("script"):
            raw = script.string or script.get_text()
            if not raw or not any(marker in raw for marker in markers):
                continue
            idx = raw.find("{")
            if idx == -1:
                continue
            try:
                data, _ = decoder.raw_decode(raw, idx)
                if isinstance(data, dict):
                    return data
            except ValueError:
                continue
        return {}

    def _extract_price_from_price_dict(self, price_info: object) -> Optional[float]:
        """Parse price from Trendyol's structured price dictionary."""
        if not isinstance(price_info, dict):
            return None

        keys = (
            "discountedPrice",
            "sellingPrice",
            "originalPrice",
            "tyPlusCouponApplicablePrice",
            "couponApplicablePrice",
            "value",
        )
        for key in keys:
            entry = price_info.get(key)
            candidates = (
                (entry.get("value"), entry.get("text"))
                if isinstance(entry, dict)
                else (entry,)
            )
            for candidate in candidates:
                if candidate is None or isinstance(candidate, bool):
                    continue
                if isinstance(candidate, (int, float)):
                    if candidate >= 0:
                        return round(float(candidate), 2)
                    continue
                parsed = clean_price(str(candidate))
                if parsed is not None:
                    return parsed
        return None

    def _extract_price(
        self,
        soup: BeautifulSoup,
        json_ld: dict,
        shared_props: Optional[dict] = None,
    ) -> Optional[float]:
        selectors = [
            "[data-testid='normal-price'] span.discounted",
            ".price-container span.discounted",
            "[data-testid='price-current-price']",
            "span.prc-dsc",
            "span.prc-slg",
            "span.prc-org",
        ]
        for selector in selectors:
            el = soup.select_one(selector)
            if el:
                parsed = clean_price(el.get_text(strip=True))
                if parsed is not None:
                    return parsed

        if isinstance(shared_props, dict) and shared_props:
            product = shared_props.get("product")
            if isinstance(product, dict):
                merchant_listing = product.get("merchantListing")
                if isinstance(merchant_listing, dict):
                    winner = merchant_listing.get("winnerVariant")
                    if isinstance(winner, dict):
                        parsed = self._extract_price_from_price_dict(winner.get("price"))
                        if parsed is not None:
                            return parsed
                    variants = merchant_listing.get("variants")
                    if isinstance(variants, list):
                        for variant in variants:
                            if isinstance(variant, dict):
                                parsed = self._extract_price_from_price_dict(
                                    variant.get("price")
                                )
                                if parsed is not None:
                                    return parsed

                parsed = self._extract_price_from_price_dict(product.get("price"))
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
