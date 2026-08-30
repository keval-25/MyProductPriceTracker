import urllib.parse
import re
import logging
import httpx
from bs4 import BeautifulSoup
from typing import Dict, List, Optional
from pydantic import BaseModel

logger = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/122.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}

# Domain Trust & Genuineness Database
TRUSTED_STORES_DB = {
    "amkette.com": {"name": "Amkette Official", "trust_score": 100, "category": "VERIFIED OFFICIAL", "badge": "🛡️ Official Store"},
    "flipkart.com": {"name": "Flipkart", "trust_score": 95, "category": "VERIFIED MAJOR RETAILER", "badge": "⭐ Major Retailer"},
    "amazon.in": {"name": "Amazon India", "trust_score": 95, "category": "VERIFIED MAJOR RETAILER", "badge": "⭐ Major Retailer"},
    "croma.com": {"name": "Croma", "trust_score": 95, "category": "VERIFIED MAJOR RETAILER", "badge": "⭐ Major Retailer"},
    "reliancedigital.in": {"name": "Reliance Digital", "trust_score": 95, "category": "VERIFIED MAJOR RETAILER", "badge": "⭐ Major Retailer"},
    "tatacliq.com": {"name": "Tata CLiQ", "trust_score": 92, "category": "VERIFIED MAJOR RETAILER", "badge": "⭐ Major Retailer"},
    "mdcomputers.in": {"name": "MDComputers", "trust_score": 90, "category": "REPUTABLE SPECIALIST", "badge": "✅ Reputable Specialist"},
    "primeabgb.com": {"name": "PrimeABGB", "trust_score": 90, "category": "REPUTABLE SPECIALIST", "badge": "✅ Reputable Specialist"},
    "elitehubs.com": {"name": "EliteHubs", "trust_score": 88, "category": "REPUTABLE SPECIALIST", "badge": "✅ Reputable Specialist"},
    "vedantcomputers.com": {"name": "Vedant Computers", "trust_score": 88, "category": "REPUTABLE SPECIALIST", "badge": "✅ Reputable Specialist"},
}

class StoreOffer(BaseModel):
    store_name: str
    url: str
    price: Optional[float] = None
    mrp: Optional[float] = None
    trust_score: int
    genuineness_category: str
    badge: str
    is_available: bool = True
    seller: Optional[str] = None

async def discover_amkette_listing(query: str) -> Optional[str]:
    try:
        encoded = urllib.parse.quote_plus(query)
        search_url = f"https://www.amkette.com/search?q={encoded}"
        async with httpx.AsyncClient(timeout=8.0, follow_redirects=True) as client:
            resp = await client.get(search_url, headers=HEADERS)
        if resp.status_code == 200:
            soup = BeautifulSoup(resp.text, "lxml")
            link = soup.find("a", href=lambda h: h and "/products/" in h)
            if link and link.get("href"):
                href = link["href"]
                return f"https://www.amkette.com{href}" if href.startswith("/") else href
    except Exception as e:
        logger.debug(f"Amkette discovery search error: {e}")
    return None

async def discover_flipkart_listing(query: str) -> Optional[str]:
    try:
        encoded = urllib.parse.quote_plus(query)
        search_url = f"https://www.flipkart.com/search?q={encoded}"
        async with httpx.AsyncClient(timeout=8.0, follow_redirects=True) as client:
            resp = await client.get(search_url, headers=HEADERS)
        if resp.status_code == 200:
            soup = BeautifulSoup(resp.text, "lxml")
            link = soup.find("a", href=lambda h: h and ("/p/" in h or "/itm" in h))
            if link and link.get("href"):
                href = link["href"]
                clean_path = href.split("?")[0]
                return f"https://www.flipkart.com{clean_path}" if clean_path.startswith("/") else clean_path
    except Exception as e:
        logger.debug(f"Flipkart discovery search error: {e}")
    return None

async def discover_amazon_listing(query: str) -> Optional[str]:
    try:
        encoded = urllib.parse.quote_plus(query)
        search_url = f"https://www.amazon.in/s?k={encoded}"
        async with httpx.AsyncClient(timeout=8.0, follow_redirects=True) as client:
            resp = await client.get(search_url, headers=HEADERS)
        if resp.status_code == 200:
            soup = BeautifulSoup(resp.text, "lxml")
            link = soup.find("a", href=lambda h: h and ("/dp/" in h or "/gp/product/" in h))
            if link and link.get("href"):
                href = link["href"]
                clean_path = href.split("?")[0]
                return f"https://www.amazon.in{clean_path}" if clean_path.startswith("/") else clean_path
    except Exception as e:
        logger.debug(f"Amazon discovery search error: {e}")
    return None


async def find_top5_cheapest_genuine_stores(query: str) -> List[StoreOffer]:
    """
    Surfs web sources, evaluates domain genuineness & reviews,
    extracts live prices, and ranks the Top 5 Cheapest Genuine Stores.
    """
    logger.info(f"Surfing web for Top 5 Genuine Stores for: '{query}'...")
    from app.scrapers import get_adapter

    raw_discovered = {}
    
    # 1. Discover listings across stores
    amk = await discover_amkette_listing(query)
    if amk:
        raw_discovered["amkette.com"] = ("Amkette Official", amk)

    fk = await discover_flipkart_listing(query)
    if fk:
        raw_discovered["flipkart.com"] = ("Flipkart", fk)

    amz = await discover_amazon_listing(query)
    if amz:
        raw_discovered["amazon.in"] = ("Amazon India", amz)

    offers: List[StoreOffer] = []

    # 2. Extract, Score & LLM-Verify genuine offers
    from app.scrapers.llm_verifier import verify_product_match_llm

    for domain, (sname, surl) in raw_discovered.items():
        trust_info = TRUSTED_STORES_DB.get(domain, {
            "name": sname,
            "trust_score": 85,
            "category": "VERIFIED STORE",
            "badge": "✅ Verified Store"
        })

        try:
            adapter = get_adapter(sname)
            res = await adapter.fetch_price(surl)
            if res and res.price:
                # Run LLM / Strict Product Matcher to eliminate false positives
                target_title = res.product_name or query
                is_match, conf, reason = await verify_product_match_llm(query, target_title, res.price)

                if not is_match:
                    logger.warning(f"LLM Filtered False Positive on {sname}: '{target_title}' -> Reason: {reason}")
                    continue

                offers.append(StoreOffer(
                    store_name=trust_info["name"],
                    url=surl,
                    price=res.price,
                    mrp=res.mrp,
                    trust_score=trust_info["trust_score"],
                    genuineness_category=trust_info["category"],
                    badge=trust_info["badge"],
                    is_available=res.availability,
                    seller=res.seller
                ))
        except Exception as e:
            logger.error(f"Error extracting price from {sname}: {e}")

    # 3. Filter out unverified/zero-price stores and sort by price ascending
    valid_offers = [o for o in offers if o.price is not None and o.price > 0 and o.trust_score >= 80]
    
    # Sort primarily by price ascending, secondarily by trust_score descending
    valid_offers.sort(key=lambda x: (x.price, -x.trust_score))

    top5 = valid_offers[:5]
    logger.info(f"Top 5 Genuine Stores selected: {[(o.store_name, o.price) for o in top5]}")
    return top5


async def discover_all_store_listings(query: str) -> Dict[str, str]:
    top5 = await find_top5_cheapest_genuine_stores(query)
    return {o.store_name: o.url for o in top5}
