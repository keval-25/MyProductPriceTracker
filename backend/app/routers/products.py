from typing import List, Optional
from datetime import datetime, timezone, timedelta
from fastapi import APIRouter, Depends, HTTPException, Query, status, Body
from sqlalchemy.orm import Session
from sqlalchemy import func
import logging

from app.database import get_db
from app.models import Product, Retailer, ProductListing, PriceObservation
from app.schemas import (
    ProductOut, ProductDetailOut, ProductCreate, ProductUpdate,
    ProductListingOut, ProductListingCreate, PriceObservationOut, CheckNowResponse, QuickAddRequest
)
from app.engine import evaluate_price_status
from app.scheduler import price_scheduler

logger = logging.getLogger(__name__)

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
async def quick_add_product(payload: QuickAddRequest = Body(...), db: Session = Depends(get_db)):
    inp = payload.input.strip()
    if not inp:
        raise HTTPException(status_code=400, detail="Input cannot be empty")

    is_url = inp.startswith("http://") or inp.startswith("https://")
    from app.scrapers.discovery import discover_all_store_listings
    from app.scrapers import get_adapter

    product_title = inp
    initial_url_map = {}

    if is_url:
        # 1. Extract product title & store from provided URL
        url_lower = inp.lower()
        primary_retailer = "Marketplace"
        if "amkette.com" in url_lower:
            primary_retailer = "Amkette"
        elif "flipkart.com" in url_lower:
            primary_retailer = "Flipkart"
        elif "amazon" in url_lower:
            primary_retailer = "Amazon"

        initial_url_map[primary_retailer] = inp

        try:
            adapter = get_adapter(primary_retailer)
            res = await adapter.fetch_price(inp)
            if res and res.product_name:
                product_title = res.product_name
            else:
                product_title = inp.split("/")[-1].replace("-", " ").title()
        except Exception:
            product_title = inp.split("/")[-1].replace("-", " ").title()
    
    # 2. Auto-discover listings across ALL stores using product title
    discovered_map = await discover_all_store_listings(product_title)
    # Merge discovered URLs into url map
    for rname, rurl in discovered_map.items():
        if rname not in initial_url_map:
            initial_url_map[rname] = rurl

    # 3. Calculate target and max thresholds
    t_price = payload.target_price or 1750.0
    m_price = payload.max_price or 2000.0

    product = Product(
        name=product_title,
        brand="Auto-Discovered",
        model="Standard",
        target_price=t_price,
        max_price=m_price,
        currency="INR",
        active=True
    )
    db.add(product)
    db.commit()
    db.refresh(product)

    # 4. Attach all discovered store listings & record initial observations
    for rname, rurl in initial_url_map.items():
        ret = db.query(Retailer).filter(func.lower(Retailer.name) == rname.lower()).first()
        if not ret:
            ret = Retailer(name=rname, base_url=rurl, trust_level="MAJOR_RETAILER")
            db.add(ret)
            db.commit()
            db.refresh(ret)

        listing = ProductListing(
            product_id=product.id,
            retailer_id=ret.id,
            url=rurl,
            variant="Standard",
            seller=None,
            active=True
        )
        db.add(listing)
        db.commit()
        db.refresh(listing)

        try:
            adapter = get_adapter(rname)
            res = await adapter.fetch_price(rurl)
            obs = PriceObservation(
                listing_id=listing.id,
                price=res.price if res else None,
                mrp=res.mrp if res else None,
                availability=res.availability if res else False,
                seller=res.seller if res else None,
                currency=res.currency if res else "INR",
                checked_at=datetime.now(timezone.utc),
                status=res.status if res else "FETCH_FAILED",
                error_message=res.error_message if res else "Discovery error"
            )
            db.add(obs)
            db.commit()
        except Exception as e:
            logger.error(f"Error fetching initial observation for auto-discovered {rname}: {e}")

    # Sync full DB state to persistent JSON storage file
    from app.json_storage import dump_db_to_json
    dump_db_to_json(db)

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
