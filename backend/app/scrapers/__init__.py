import logging
import httpx
import re
from bs4 import BeautifulSoup
from app.scrapers.base import RetailerAdapter, ScrapingResult, clean_price_string
from app.scrapers.amkette import AmketteAdapter
from app.scrapers.flipkart import FlipkartAdapter
from app.scrapers.amazon import AmazonAdapter

logger = logging.getLogger(__name__)

class GenericEcommerceAdapter(RetailerAdapter):
    name = "Generic"

    async def fetch_price(self, url: str, variant: str = None) -> ScrapingResult:
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/122.0.0.0 Safari/537.36"
            )
        }
        try:
            async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
                resp = await client.get(url, headers=headers)
            
            if resp.status_code == 200:
                soup = BeautifulSoup(resp.text, "lxml")
                
                # Extract page title
                title_el = soup.find("h1") or soup.find("title")
                title = title_el.get_text().strip() if title_el else None

                # Search for price patterns (e.g. ₹2,195 or Rs. 2,195)
                price_match = re.search(r"(?:₹|Rs\.?|INR)\s*([\d,]+(?:\.\d{2})?)", resp.text, re.IGNORECASE)
                price_val = None
                if price_match:
                    price_val = clean_price_string(price_match.group(1))

                return ScrapingResult(
                    price=price_val,
                    currency="INR",
                    availability=True,
                    product_name=title,
                    seller=self.name,
                    url=url,
                    status="SUCCESS" if price_val else "PRICE_NOT_FOUND"
                )
        except Exception as e:
            logger.debug(f"Generic adapter error for {url}: {e}")

        return ScrapingResult(
            price=None,
            currency="INR",
            availability=False,
            url=url,
            status="UNAVAILABLE",
            error_message="Generic extraction failed"
        )

ADAPTER_MAP = {
    "amkette": AmketteAdapter(),
    "flipkart": FlipkartAdapter(),
    "amazon": AmazonAdapter(),
}

generic_adapter = GenericEcommerceAdapter()

def get_adapter(retailer_name: str) -> RetailerAdapter:
    key = retailer_name.lower().strip()
    for k, adapter in ADAPTER_MAP.items():
        if k in key:
            return adapter
    return generic_adapter
