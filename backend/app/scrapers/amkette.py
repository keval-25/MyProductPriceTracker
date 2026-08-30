import json
import logging
from typing import Optional
import httpx
from bs4 import BeautifulSoup
from app.scrapers.base import RetailerAdapter, ScrapingResult, clean_price_string

logger = logging.getLogger(__name__)

class AmketteAdapter(RetailerAdapter):
    name = "Amkette"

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
                logger.warning(f"Amkette returned HTTP {response.status_code} for {url}")
                return ScrapingResult(
                    url=url,
                    status="FETCH_FAILED",
                    error_message=f"HTTP Status {response.status_code}",
                    availability=False
                )

            soup = BeautifulSoup(response.text, "lxml")

            price = None
            mrp = None
            product_name = None
            availability = True

            # Option A: Try extracting from JSON-LD microdata
            ld_scripts = soup.find_all("script", type="application/ld+json")
            for script in ld_scripts:
                try:
                    if not script.string:
                        continue
                    data = json.loads(script.string)
                    if isinstance(data, list):
                        data = data[0] if data else {}

                    if data.get("@type") in ["Product", "IndividualProduct"]:
                        product_name = data.get("name")
                        offers = data.get("offers", {})
                        if isinstance(offers, list):
                            offers = offers[0] if offers else {}
                        
                        raw_p = offers.get("price") or offers.get("lowPrice")
                        if raw_p:
                            price = clean_price_string(str(raw_p))
                        
                        avail_str = str(offers.get("availability", ""))
                        if "OutOfStock" in avail_str:
                            availability = False
                        break
                except Exception as e:
                    logger.debug(f"Error parsing JSON-LD in Amkette scraper: {e}")

            # Option B: Fallback to HTML price elements if JSON-LD price not found
            if not price:
                price_el = soup.find(class_=lambda c: c and "price-item--sale" in c) or soup.find(class_=lambda c: c and "price-item" in c)
                if price_el:
                    price = clean_price_string(price_el.get_text())

            # Try extracting MRP (regular price / compare at price)
            mrp_el = soup.find(class_=lambda c: c and ("price-item--regular" in c or "compare-at" in c))
            if mrp_el:
                mrp = clean_price_string(mrp_el.get_text())

            if not product_name:
                title_el = soup.find("h1") or soup.find("title")
                if title_el:
                    product_name = title_el.get_text().strip()

            if not price:
                logger.warning(f"Could not parse price from Amkette page: {url}")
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
                seller="Amkette Official",
                product_name=product_name or "EvoFox Katana X2 TKL Mechanical Gaming Keyboard White",
                url=url,
                status="SUCCESS"
            )

        except Exception as e:
            logger.error(f"Error fetching Amkette price from {url}: {e}", exc_info=True)
            return ScrapingResult(
                url=url,
                status="FETCH_FAILED",
                error_message=str(e),
                availability=False
            )
