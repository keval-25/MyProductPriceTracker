from datetime import datetime, timezone
from sqlalchemy import (
    Column, Integer, String, Float, Boolean, DateTime, ForeignKey, Index, Text
)
from sqlalchemy.orm import relationship
from app.database import Base

def utcnow():
    return datetime.now(timezone.utc)

class Product(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    brand = Column(String(100), nullable=True)
    model = Column(String(100), nullable=True)
    target_price = Column(Float, nullable=False)
    max_price = Column(Float, nullable=False)
    currency = Column(String(10), default="INR")
    image_url = Column(Text, nullable=True)
    active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    listings = relationship("ProductListing", back_populates="product", cascade="all, delete-orphan")
    notifications = relationship("NotificationEvent", back_populates="product", cascade="all, delete-orphan")


class Retailer(Base):
    __tablename__ = "retailers"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False, unique=True)
    base_url = Column(String(255), nullable=False)
    trust_level = Column(String(50), default="MARKETPLACE")  # OFFICIAL, MAJOR_RETAILER, MARKETPLACE, UNKNOWN
    active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    listings = relationship("ProductListing", back_populates="retailer")


class ProductListing(Base):
    __tablename__ = "product_listings"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id", ondelete="CASCADE"), nullable=False)
    retailer_id = Column(Integer, ForeignKey("retailers.id", ondelete="CASCADE"), nullable=False)
    url = Column(Text, nullable=False)
    variant = Column(String(255), nullable=True)
    seller = Column(String(255), nullable=True)
    active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    product = relationship("Product", back_populates="listings")
    retailer = relationship("Retailer", back_populates="listings")
    observations = relationship("PriceObservation", back_populates="listing", cascade="all, delete-orphan")
    notifications = relationship("NotificationEvent", back_populates="listing")


class PriceObservation(Base):
    __tablename__ = "price_observations"

    id = Column(Integer, primary_key=True, index=True)
    listing_id = Column(Integer, ForeignKey("product_listings.id", ondelete="CASCADE"), nullable=False)
    price = Column(Float, nullable=True)
    mrp = Column(Float, nullable=True)
    availability = Column(Boolean, default=True)
    seller = Column(String(255), nullable=True)
    currency = Column(String(10), default="INR")
    checked_at = Column(DateTime(timezone=True), default=utcnow)
    status = Column(String(50), default="SUCCESS")  # SUCCESS, FETCH_FAILED, UNAVAILABLE
    error_message = Column(Text, nullable=True)

    listing = relationship("ProductListing", back_populates="observations")

    __table_args__ = (
        Index("idx_listing_checked", "listing_id", "checked_at"),
    )


class NotificationEvent(Base):
    __tablename__ = "notification_events"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id", ondelete="CASCADE"), nullable=False)
    listing_id = Column(Integer, ForeignKey("product_listings.id", ondelete="SET NULL"), nullable=True)
    type = Column(String(50), nullable=False)  # DAILY_REPORT, PRICE_DROP, TARGET_REACHED, EXCEPTIONAL_DEAL
    message = Column(Text, nullable=False)
    price = Column(Float, nullable=True)
    sent_at = Column(DateTime(timezone=True), default=utcnow)
    success = Column(Boolean, default=True)
    error_message = Column(Text, nullable=True)

    product = relationship("Product", back_populates="notifications")
    listing = relationship("ProductListing", back_populates="notifications")
