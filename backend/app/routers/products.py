from typing import List, Optional
from datetime import datetime, timezone, timedelta
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database import get_db
from app.models import Product, Retailer, ProductListing, PriceObservation
from app.schemas import (
    ProductOut, ProductDetailOut, ProductCreate, ProductUpdate,
    ProductListingOut, ProductListingCreate, PriceObservationOut, CheckNowResponse
)
from app.engine import evaluate_price_status
from app.scheduler import price_scheduler

router = APIRouter(prefix="/api/products", tags=["Products"])

@router.get("", response_model=List[ProductDetailOut])
def get_products(db: Session = Depends(get_db)):
    products = db.query(Product).filter(Product.active == True).all()
    results = []
    
    for prod in products:
        detail = build_product_detail(db, prod)
        results.append(detail)

    return results

@router.post("", response_model=ProductOut, status_code=status.HTTP_201_CREATED)
def create_product(payload: ProductCreate, db: Session = Depends(get_db)):
    product = Product(**payload.model_dump())
    db.add(product)
    db.commit()
    db.refresh(product)
    return product

@router.post("/quick-add", response_model=ProductDetailOut, status_code=status.HTTP_201_CREATED)
async def quick_add_product(payload: QuickAddRequest, db: Session = Depends(get_db)):
    inp = payload.input.strip()
    if not inp:
        raise HTTPException(status_code=400, detail="Input cannot be empty")

    is_url = inp.startswith("http://") or inp.startswith("https://")
    
    if is_url:
        # Detect Retailer
        url_lower = inp.lower()
        retailer_name = "Marketplace"
        if "amkette.com" in url_lower:
            retailer_name = "Amkette"
        elif "flipkart.com" in url_lower:
            retailer_name = "Flipkart"
        elif "amazon" in url_lower:
            retailer_name = "Amazon"
            
        ret = db.query(Retailer).filter(func.lower(Retailer.name) == retailer_name.lower()).first()
        if not ret:
            ret = Retailer(name=retailer_name, base_url=inp, trust_level="MAJOR_RETAILER")
            db.add(ret)
            db.commit()
            db.refresh(ret)

        # Scrape details
        from app.scrapers import get_adapter
        try:
            adapter = get_adapter(retailer_name)
            res = await adapter.fetch_price(inp)
        except Exception as e:
            res = None

        prod_name = (res.product_name if res and res.product_name else None) or inp.split("/")[-1].replace("-", " ").title()
        extracted_price = res.price if res and res.price else 1800.0

        t_price = payload.target_price or round(extracted_price * 0.95, -1)
        m_price = payload.max_price or round(extracted_price * 1.10, -1)

        product = Product(
            name=prod_name,
            brand=retailer_name,
            model="Standard",
            target_price=max(100.0, t_price),
            max_price=max(t_price + 100.0, m_price),
            currency="INR",
            active=True
        )
        db.add(product)
        db.commit()
        db.refresh(product)

        listing = ProductListing(
            product_id=product.id,
            retailer_id=ret.id,
            url=inp,
            variant="Default",
            seller=res.seller if res else None,
            active=True
        )
        db.add(listing)
        db.commit()
        db.refresh(listing)

        if res:
            obs = PriceObservation(
                listing_id=listing.id,
                price=res.price,
                mrp=res.mrp,
                availability=res.availability,
                seller=res.seller,
                currency=res.currency,
                checked_at=datetime.now(timezone.utc),
                status=res.status,
                error_message=res.error_message
            )
            db.add(obs)
            db.commit()

        return build_product_detail(db, product)

    else:
        # Product Name setup
        t_price = payload.target_price or 1800.0
        m_price = payload.max_price or 2200.0

        product = Product(
            name=inp,
            brand="Custom",
            model="Generic",
            target_price=t_price,
            max_price=m_price,
            currency="INR",
            active=True
        )
        db.add(product)
        db.commit()
        db.refresh(product)
        return build_product_detail(db, product)

@router.get("/{product_id}", response_model=ProductDetailOut)
def get_product(product_id: int, db: Session = Depends(get_db)):
    prod = db.query(Product).filter(Product.id == product_id).first()
    if not prod:
        raise HTTPException(status_code=404, detail="Product not found")
    return build_product_detail(db, prod)

@router.put("/{product_id}", response_model=ProductOut)
def update_product(product_id: int, payload: ProductUpdate, db: Session = Depends(get_db)):
    prod = db.query(Product).filter(Product.id == product_id).first()
    if not prod:
        raise HTTPException(status_code=404, detail="Product not found")

    data = payload.model_dump(exclude_unset=True)
    for key, value in data.items():
        setattr(prod, key, value)

    db.commit()
    db.refresh(prod)
    return prod

@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_product(product_id: int, db: Session = Depends(get_db)):
    prod = db.query(Product).filter(Product.id == product_id).first()
    if not prod:
        raise HTTPException(status_code=404, detail="Product not found")
    
    prod.active = False
    db.commit()
    return None

@router.get("/{product_id}/prices", response_model=List[PriceObservationOut])
def get_product_price_history(
    product_id: int,
    days: str = Query("30", description="Timeframe: 7, 30, 90, all"),
    db: Session = Depends(get_db)
):
    query = (
        db.query(PriceObservation)
        .join(ProductListing)
        .filter(ProductListing.product_id == product_id, PriceObservation.status == "SUCCESS")
    )

    if days != "all":
        try:
            d = int(days)
            cutoff = datetime.now(timezone.utc) - timedelta(days=d)
            query = query.filter(PriceObservation.checked_at >= cutoff)
        except ValueError:
            pass

    return query.order_by(PriceObservation.checked_at.asc()).all()

@router.post("/{product_id}/check", response_model=CheckNowResponse)
async def trigger_product_check(product_id: int, db: Session = Depends(get_db)):
    prod = db.query(Product).filter(Product.id == product_id).first()
    if not prod:
        raise HTTPException(status_code=404, detail="Product not found")

    res_list = await price_scheduler.run_all_checks(is_scheduled_run=False)
    for r in res_list:
        if r["product_id"] == product_id:
            return CheckNowResponse(**r)

    raise HTTPException(status_code=500, detail="Failed to run check for product")


def build_product_detail(db: Session, prod: Product) -> ProductDetailOut:
    listings_out = []
    prices = []
    
    for listing in prod.listings:
        if not listing.active:
            continue
        latest_obs = (
            db.query(PriceObservation)
            .filter(PriceObservation.listing_id == listing.id)
            .order_by(PriceObservation.checked_at.desc())
            .first()
        )
        if latest_obs and latest_obs.status == "SUCCESS" and latest_obs.price:
            prices.append(latest_obs.price)

        listings_out.append(ProductListingOut(
            id=listing.id,
            product_id=listing.product_id,
            retailer_id=listing.retailer_id,
            url=listing.url,
            variant=listing.variant,
            seller=listing.seller,
            active=listing.active,
            created_at=listing.created_at,
            updated_at=listing.updated_at,
            retailer=listing.retailer,
            latest_observation=latest_obs
        ))

    all_obs_prices = [
        p[0] for p in db.query(PriceObservation.price)
        .join(ProductListing)
        .filter(ProductListing.product_id == prod.id, PriceObservation.status == "SUCCESS", PriceObservation.price.isnot(None))
        .all()
    ]

    lowest_price = min(prices) if prices else None
    historical_low = min(all_obs_prices) if all_obs_prices else lowest_price
    historical_high = max(all_obs_prices) if all_obs_prices else lowest_price
    avg_price = sum(all_obs_prices) / len(all_obs_prices) if all_obs_prices else lowest_price

    if lowest_price:
        decision_status, reason = evaluate_price_status(lowest_price, prod.target_price, prod.max_price)
    else:
        decision_status, reason = ("UNAVAILABLE", "No active prices could be retrieved from retailers.")

    return ProductDetailOut(
        id=prod.id,
        name=prod.name,
        brand=prod.brand,
        model=prod.model,
        target_price=prod.target_price,
        max_price=prod.max_price,
        currency=prod.currency,
        image_url=prod.image_url,
        active=prod.active,
        created_at=prod.created_at,
        updated_at=prod.updated_at,
        listings=listings_out,
        current_lowest_price=lowest_price,
        historical_low=historical_low,
        historical_high=historical_high,
        average_price=avg_price,
        decision_status=decision_status,
        recommendation_reason=reason
    )
