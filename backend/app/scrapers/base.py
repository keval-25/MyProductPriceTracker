import re
from datetime import datetime, timezone
from typing import Optional
from pydantic import BaseModel, Field

def clean_price_string(raw_val: Optional[str]) -> Optional[float]:
    """
    Parses currency strings like '₹1,899', '₹1,899.00', '1,899', '₹ 1,750', 'Rs. 1,649.50'
    Strictly avoids returning invalid or negative numbers.
    """
    if not raw_val:
        return None
    
    s = str(raw_val).strip()
    
    # Match standard number formats like 1,899 or 1,649.50 or 1750
    match = re.search(r"(\d+(?:,\d+)*(?:\.\d+)?)", s)
    if not match:
        return None
    
    num_str = match.group(1).replace(",", "")
    try:
        val = float(num_str)
        return val if val > 0 else None
    except ValueError:
        return None

class ScrapingResult(BaseModel):
    price: Optional[float] = None
    mrp: Optional[float] = None
    currency: str = "INR"
    availability: bool = True
    seller: Optional[str] = None
    product_name: Optional[str] = None
    url: str
    checked_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    status: str = "SUCCESS"  # SUCCESS, FETCH_FAILED, UNAVAILABLE
    error_message: Optional[str] = None
    rating: Optional[float] = None
    review_count: Optional[int] = None

class RetailerAdapter:
    """Base interface for retailer scraping adapters."""
    name: str = "BaseAdapter"

    async def fetch_price(self, url: str, variant: Optional[str] = None) -> ScrapingResult:
        raise NotImplementedError("Adapters must implement fetch_price")
