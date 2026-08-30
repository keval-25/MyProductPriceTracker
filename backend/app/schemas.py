from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, ConfigDict, Field

# Base & Shared
class PriceObservationBase(BaseModel):
    price: Optional[float] = None
    mrp: Optional[float] = None
    availability: bool = True
    seller: Optional[str] = None
    currency: str = "INR"
    status: str = "SUCCESS"
    error_message: Optional[str] = None

class PriceObservationCreate(PriceObservationBase):
    listing_id: int

class PriceObservationOut(PriceObservationBase):
    id: int
    listing_id: int
    checked_at: datetime

    model_config = ConfigDict(from_attributes=True)

class RetailerBase(BaseModel):
    name: str
    base_url: str
    trust_level: str = "MARKETPLACE"
    active: bool = True

class RetailerCreate(RetailerBase):
    pass

class RetailerOut(RetailerBase):
    id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class ProductListingBase(BaseModel):
    retailer_id: int
    url: str
    variant: Optional[str] = None
    seller: Optional[str] = None
    active: bool = True

class ProductListingCreate(ProductListingBase):
    product_id: int

class ProductListingOut(ProductListingBase):
    id: int
    product_id: int
    created_at: datetime
    updated_at: datetime
    retailer: RetailerOut
    latest_observation: Optional[PriceObservationOut] = None

    model_config = ConfigDict(from_attributes=True)

class ProductBase(BaseModel):
    name: str
    brand: Optional[str] = None
    model: Optional[str] = None
    target_price: float
    max_price: float
    currency: str = "INR"
    image_url: Optional[str] = None
    active: bool = True

class ProductCreate(ProductBase):
    pass

class ProductUpdate(BaseModel):
    name: Optional[str] = None
    brand: Optional[str] = None
    model: Optional[str] = None
    target_price: Optional[float] = None
    max_price: Optional[float] = None
    currency: Optional[str] = None
    image_url: Optional[str] = None
    active: Optional[bool] = None

class ProductOut(ProductBase):
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

class ProductDetailOut(ProductOut):
    listings: List[ProductListingOut] = []
    current_lowest_price: Optional[float] = None
    historical_low: Optional[float] = None
    historical_high: Optional[float] = None
    average_price: Optional[float] = None
    decision_status: str = "UNAVAILABLE"
    recommendation_reason: str = ""

    model_config = ConfigDict(from_attributes=True)

class QuickAddRequest(BaseModel):
    input: str = Field(..., description="Product link or product name")
    target_price: Optional[float] = None
    max_price: Optional[float] = None

# Settings & Telegram
class TelegramSettings(BaseModel):
    bot_token: str
    chat_id: str
    notifications_enabled: bool = True

class TelegramTestResponse(BaseModel):
    success: bool
    message: str

# Scheduler Info
class SchedulerInfo(BaseModel):
    timezone: str
    check_times: List[str]
    next_check: Optional[str] = None
    last_check: Optional[str] = None
    last_failed_check: Optional[str] = None
    checks_today: int = 0

# Check Execution Output
class ListingCheckResult(BaseModel):
    retailer: str
    status: str
    price: Optional[float] = None
    mrp: Optional[float] = None
    seller: Optional[str] = None
    availability: bool = False
    message: str = ""

class CheckNowResponse(BaseModel):
    product_id: int
    product_name: str
    timestamp: datetime
    results: List[ListingCheckResult]
    lowest_price: Optional[float] = None
    decision_status: str = "WAIT"
    telegram_alert_sent: bool = False

# Notification Event Output
class NotificationEventOut(BaseModel):
    id: int
    product_id: int
    listing_id: Optional[int] = None
    type: str
    message: str
    price: Optional[float] = None
    sent_at: datetime
    success: bool
    error_message: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)
