from typing import Dict, Type
from app.scrapers.base import RetailerAdapter, ScrapingResult
from app.scrapers.amkette import AmketteAdapter
from app.scrapers.flipkart import FlipkartAdapter
from app.scrapers.amazon import AmazonAdapter

ADAPTER_REGISTRY: Dict[str, Type[RetailerAdapter]] = {
    "amkette": AmketteAdapter,
    "amkette official": AmketteAdapter,
    "flipkart": FlipkartAdapter,
    "amazon": AmazonAdapter,
    "amazon india": AmazonAdapter,
}

def get_adapter(retailer_name: str) -> RetailerAdapter:
    key = retailer_name.lower().strip()
    adapter_cls = ADAPTER_REGISTRY.get(key)
    if not adapter_cls:
        # Fallback keyword matching
        if "amkette" in key:
            adapter_cls = AmketteAdapter
        elif "flipkart" in key:
            adapter_cls = FlipkartAdapter
        elif "amazon" in key:
            adapter_cls = AmazonAdapter
        else:
            raise ValueError(f"No adapter registered for retailer: {retailer_name}")
    return adapter_cls()

__all__ = ["RetailerAdapter", "ScrapingResult", "AmketteAdapter", "FlipkartAdapter", "AmazonAdapter", "get_adapter"]
