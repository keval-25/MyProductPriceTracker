from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Retailer, ProductListing, Product
from app.schemas import RetailerOut, RetailerCreate, ProductListingOut, ProductListingCreate

router = APIRouter(prefix="/api/retailers", tags=["Retailers & Listings"])

@router.get("", response_model=List[RetailerOut])
def get_retailers(db: Session = Depends(get_db)):
    return db.query(Retailer).filter(Retailer.active == True).all()

@router.post("", response_model=RetailerOut, status_code=status.HTTP_201_CREATED)
def create_retailer(payload: RetailerCreate, db: Session = Depends(get_db)):
    existing = db.query(Retailer).filter(Retailer.name == payload.name).first()
    if existing:
        raise HTTPException(status_code=400, detail="Retailer already exists")
    
    retailer = Retailer(**payload.model_dump())
    db.add(retailer)
    db.commit()
    db.refresh(retailer)
    return retailer

@router.post("/listings", response_model=ProductListingOut, status_code=status.HTTP_201_CREATED)
def create_product_listing(payload: ProductListingCreate, db: Session = Depends(get_db)):
    prod = db.query(Product).filter(Product.id == payload.product_id).first()
    if not prod:
        raise HTTPException(status_code=404, detail="Product not found")
        
    ret = db.query(Retailer).filter(Retailer.id == payload.retailer_id).first()
    if not ret:
        raise HTTPException(status_code=404, detail="Retailer not found")

    listing = ProductListing(**payload.model_dump())
    db.add(listing)
    db.commit()
    db.refresh(listing)
    return listing

@router.delete("/listings/{listing_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_listing(listing_id: int, db: Session = Depends(get_db)):
    listing = db.query(ProductListing).filter(ProductListing.id == listing_id).first()
    if not listing:
        raise HTTPException(status_code=404, detail="Listing not found")
    
    db.delete(listing)
    db.commit()
    return None
