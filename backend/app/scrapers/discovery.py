import urllib.parse
import logging
import httpx
from bs4 import BeautifulSoup
from typing import Dict, Optional

logger = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/122.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}

async def discover_amkette_listing(query: str) -> Optional[str]:
    try:
        encoded = urllib.parse.quote_plus(query)
        search_url = f"https://www.amkette.com/search?q={encoded}"
        async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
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
        async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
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
        async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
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

async def discover_all_store_listings(query: str) -> Dict[str, str]:
    """
    Given a product name or search query, auto-searches across stores
    and returns a dictionary mapping retailer names to discovered product URLs.
    """
    logger.info(f"Auto-discovering store listings for query: '{query}'...")
    results = {}
    
    # Run discoveries concurrently
    amk = await discover_amkette_listing(query)
    if amk:
        results["Amkette"] = amk

    fk = await discover_flipkart_listing(query)
    if fk:
        results["Flipkart"] = fk

    amz = await discover_amazon_listing(query)
    if amz:
        results["Amazon"] = amz

    logger.info(f"Discovered {len(results)} store listings for '{query}': {results}")
    return results
