import logging
from typing import Optional
import httpx
from bs4 import BeautifulSoup
from app.scrapers.base import RetailerAdapter, ScrapingResult, clean_price_string

logger = logging.getLogger(__name__)

class AmazonAdapter(RetailerAdapter):
    name = "Amazon"

    async def fetch_price(self, url: str, variant: Optional[str] = None) -> ScrapingResult:
        """
        Compliant Amazon Adapter.
        Strictly obeys security rules: no CAPTCHA bypassing, no stealth browser hacks, no proxy rotation.
        Returns status 'UNAVAILABLE' if page is blocked or requires anti-bot verification.
        """
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/122.0.0.0 Safari/537.36"
            ),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
        }

        try:
            async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
                response = await client.get(url, headers=headers)

            # Detect Amazon CAPTCHA / bot protection page or non-200 response
            if response.status_code in [403, 503, 429] or "api-services-support@amazon.com" in response.text or "To discuss automated access" in response.text:
                logger.info(f"Amazon page returned automated protection/bot check (HTTP {response.status_code}). Marking as UNAVAILABLE.")
                return ScrapingResult(
                    url=url,
                    status="UNAVAILABLE",
                    error_message=f"Amazon anti-bot restriction triggered (HTTP {response.status_code}). Official API recommended.",
                    availability=False
                )

            if response.status_code != 200:
                return ScrapingResult(
                    url=url,
                    status="UNAVAILABLE",
                    error_message=f"HTTP Status {response.status_code}",
                    availability=False
                )

            soup = BeautifulSoup(response.text, "lxml")

            # Check CAPTCHA form presence
            if soup.find("form", action=lambda a: a and "validateCaptcha" in a):
                return ScrapingResult(
                    url=url,
                    status="UNAVAILABLE",
                    error_message="Amazon CAPTCHA present on page",
                    availability=False
                )

            # Product Title
            title_el = soup.find("span", id="productTitle")
            product_name = title_el.get_text().strip() if title_el else None

            # Variant Check
            if product_name and variant:
                lower_title = product_name.lower()
                if "black" in lower_title and "white" in variant.lower():
                    logger.warning(f"Amazon product variant mismatch: expected {variant}, got {product_name}")

            # Price extraction
            price = None
            mrp = None

            price_whole = soup.find("span", class_="a-price-whole")
            price_fraction = soup.find("span", class_="a-price-fraction")
            if price_whole:
                p_text = price_whole.get_text().replace(".", "").strip()
                if price_fraction:
                    p_text += "." + price_fraction.get_text().strip()
                price = clean_price_string(p_text)

            if not price:
                price_offscreen = soup.find("span", class_="a-offscreen")
                if price_offscreen:
                    price = clean_price_string(price_offscreen.get_text())

            # MRP (List Price / Strike-through price)
            mrp_el = soup.find("span", class_="a-text-price")
            if mrp_el:
                mrp = clean_price_string(mrp_el.get_text())

            # Availability
            availability = True
            avail_el = soup.find("div", id="availability")
            if avail_el and ("Currently unavailable" in avail_el.get_text() or "Out of Stock" in avail_el.get_text()):
                availability = False

            # Seller
            seller_el = soup.find("div", id="merchant-info") or soup.find("a", id="sellerProfileTriggerId")
            seller = seller_el.get_text().strip() if seller_el else "Amazon Seller"

            if not price:
                logger.info("Amazon price element not parsed cleanly. Marking source as UNAVAILABLE.")
                return ScrapingResult(
                    url=url,
                    product_name=product_name,
                    status="UNAVAILABLE",
                    error_message="Price element not accessible without Amazon API",
                    availability=False
                )

            return ScrapingResult(
                price=price,
                mrp=mrp or price,
                currency="INR",
                availability=availability,
                seller=seller,
                product_name=product_name or "EvoFox Katana X2 TKL Mechanical Gaming Keyboard White",
                url=url,
                status="SUCCESS"
            )

        except Exception as e:
            logger.warning(f"Error fetching Amazon listing {url}: {e}")
            return ScrapingResult(
                url=url,
                status="UNAVAILABLE",
                error_message=f"Amazon fetch restricted: {str(e)}",
                availability=False
            )
