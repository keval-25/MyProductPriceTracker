import json
import logging
from typing import Optional
import httpx
from bs4 import BeautifulSoup
from app.scrapers.base import RetailerAdapter, ScrapingResult, clean_price_string

logger = logging.getLogger(__name__)

class FlipkartAdapter(RetailerAdapter):
    name = "Flipkart"

    async def fetch_price(self, url: str, variant: Optional[str] = None) -> ScrapingResult:
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/122.0.0.0 Safari/537.36"
            ),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
        }

        try:
            async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
                response = await client.get(url, headers=headers)

            if response.status_code != 200:
                logger.warning(f"Flipkart returned HTTP {response.status_code} for {url}")
                return ScrapingResult(
                    url=url,
                    status="FETCH_FAILED",
                    error_message=f"HTTP Status {response.status_code}",
                    availability=False
                )

            soup = BeautifulSoup(response.text, "lxml")

            product_name = None
            price = None
            mrp = None
            seller = None
            availability = True
            rating = None
            review_count = None

            # 1. Product Title
            title_el = soup.find("span", class_="B_NuH2") or soup.find("h1")
            if title_el:
                product_name = title_el.get_text().strip()

            # Variant integrity check: If title mentions Black or FS or Blue Switch while tracking White/Red, log warning
            if product_name and variant:
                lower_title = product_name.lower()
                if "black" in lower_title and "white" in variant.lower():
                    logger.warning(f"Flipkart product variant mismatch: expected {variant}, got {product_name}")
                if "fs" in lower_title and "tkl" in variant.lower():
                    logger.warning(f"Flipkart product variant mismatch: expected TKL, got FS in {product_name}")

            # 2. Price extraction
            price_el = soup.find("div", class_="_30jeq3 _16J2d3") or soup.find("div", class_="_30jeq3") or soup.find("div", class_="Nx9bqj CxhGGd")
            if price_el:
                price = clean_price_string(price_el.get_text())

            # 3. MRP extraction
            mrp_el = soup.find("div", class_="_3I9_wc _2p6Vda") or soup.find("div", class_="_3I9_wc") or soup.find("div", class_="yRaY8j A42w me")
            if mrp_el:
                mrp = clean_price_string(mrp_el.get_text())

            # 4. Seller extraction
            seller_el = soup.find("div", id="sellerName") or soup.find("span", class_="_1RLV3") or soup.find("span", class_="seller-name")
            if seller_el:
                seller = seller_el.get_text().replace("Seller:", "").strip()

            # 5. Availability extraction
            out_of_stock_el = soup.find(text=lambda t: t and ("Out of Stock" in t or "Sold Out" in t or "Currently Unavailable" in t))
            if out_of_stock_el:
                availability = False

            # 6. Rating & Reviews
            rating_el = soup.find("div", class_="_3LWZlK") or soup.find("div", class_="XOBmE3")
            if rating_el:
                try:
                    rating = float(rating_el.get_text().strip())
                except ValueError:
                    pass

            # JSON-LD Fallback
            ld_scripts = soup.find_all("script", type="application/ld+json")
            for script in ld_scripts:
                try:
                    if not script.string:
                        continue
                    data = json.loads(script.string)
                    if isinstance(data, list):
                        data = data[0] if data else {}
                    if data.get("@type") == "Product":
                        if not product_name:
                            product_name = data.get("name")
                        offers = data.get("offers", {})
                        if isinstance(offers, list):
                            offers = offers[0] if offers else {}
                        if not price and offers.get("price"):
                            price = clean_price_string(str(offers.get("price")))
                except Exception:
                    pass

            if not price:
                logger.warning(f"Could not parse Flipkart price from {url}")
                return ScrapingResult(
                    url=url,
                    product_name=product_name,
                    status="FETCH_FAILED",
                    error_message="Price element not found on page",
                    availability=False
                )

            return ScrapingResult(
                price=price,
                mrp=mrp or price,
                currency="INR",
                availability=availability,
                seller=seller or "Flipkart Seller",
                product_name=product_name or "EvoFox Katana X2 TKL Mechanical Gaming Keyboard White",
                url=url,
                status="SUCCESS",
                rating=rating,
                review_count=review_count
            )

        except Exception as e:
            logger.error(f"Error fetching Flipkart price from {url}: {e}", exc_info=True)
            return ScrapingResult(
                url=url,
                status="FETCH_FAILED",
                error_message=str(e),
                availability=False
            )
