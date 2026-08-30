import json
import logging
from pathlib import Path
from datetime import datetime
from sqlalchemy.orm import Session
from app.models import Product, Retailer, ProductListing, PriceObservation, NotificationEvent
from app.config import DATA_DIR

logger = logging.getLogger(__name__)

BACKUP_FILE = DATA_DIR / "prices_backup.json"

def dump_db_to_json(db: Session):
    """
    Serializes full database state into prices_backup.json.
    Ensures complete historical insights persist across container redeployments.
    """
    try:
        products = db.query(Product).all()
        prod_list = []
        for p in products:
            listings = []
            for l in p.listings:
                obs_list = []
                for ob in l.observations:
                    obs_list.append({
                        "price": ob.price,
                        "mrp": ob.mrp,
                        "availability": ob.availability,
                        "seller": ob.seller,
                        "currency": ob.currency,
                        "checked_at": ob.checked_at.isoformat() if ob.checked_at else None,
                        "status": ob.status,
                        "error_message": ob.error_message
                    })
                listings.append({
                    "retailer_name": l.retailer.name if l.retailer else "Store",
                    "retailer_base_url": l.retailer.base_url if l.retailer else "",
                    "retailer_trust": l.retailer.trust_level if l.retailer else "MARKETPLACE",
                    "url": l.url,
                    "variant": l.variant,
                    "seller": l.seller,
                    "active": l.active,
                    "observations": obs_list
                })
            prod_list.append({
                "name": p.name,
                "brand": p.brand,
                "model": p.model,
                "target_price": p.target_price,
                "max_price": p.max_price,
                "currency": p.currency,
                "image_url": p.image_url,
                "active": p.active,
                "listings": listings
            })

        data = {
            "version": "1.0",
            "updated_at": datetime.utcnow().isoformat(),
            "products": prod_list
        }

        with open(BACKUP_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

        logger.info(f"Database successfully backed up to {BACKUP_FILE}")

    except Exception as e:
        logger.error(f"Failed to dump database state to JSON: {e}")


def restore_db_from_json(db: Session) -> bool:
    """
    Restores product history and observations from prices_backup.json if DB is empty.
    """
    if not BACKUP_FILE.exists():
        return False

    try:
        with open(BACKUP_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)

        products_data = data.get("products", [])
        if not products_data:
            return False

        logger.info(f"Restoring database state from {BACKUP_FILE}...")

        for pdata in products_data:
            # Avoid duplicate product insertion
            existing_p = db.query(Product).filter(Product.name == pdata["name"]).first()
            if existing_p:
                continue

            product = Product(
                name=pdata["name"],
                brand=pdata.get("brand"),
                model=pdata.get("model"),
                target_price=pdata["target_price"],
                max_price=pdata["max_price"],
                currency=pdata.get("currency", "INR"),
                image_url=pdata.get("image_url"),
                active=pdata.get("active", True)
            )
            db.add(product)
            db.commit()
            db.refresh(product)

            for ldata in pdata.get("listings", []):
                rname = ldata.get("retailer_name", "Marketplace")
                ret = db.query(Retailer).filter(Retailer.name == rname).first()
                if not ret:
                    ret = Retailer(
                        name=rname,
                        base_url=ldata.get("retailer_base_url", "https://example.com"),
                        trust_level=ldata.get("retailer_trust", "MAJOR_RETAILER")
                    )
                    db.add(ret)
                    db.commit()
                    db.refresh(ret)

                listing = ProductListing(
                    product_id=product.id,
                    retailer_id=ret.id,
                    url=ldata["url"],
                    variant=ldata.get("variant"),
                    seller=ldata.get("seller"),
                    active=ldata.get("active", True)
                )
                db.add(listing)
                db.commit()
                db.refresh(listing)

                for odata in ldata.get("observations", []):
                    dt = datetime.fromisoformat(odata["checked_at"]) if odata.get("checked_at") else datetime.utcnow()
                    obs = PriceObservation(
                        listing_id=listing.id,
                        price=odata.get("price"),
                        mrp=odata.get("mrp"),
                        availability=odata.get("availability", True),
                        seller=odata.get("seller"),
                        currency=odata.get("currency", "INR"),
                        checked_at=dt,
                        status=odata.get("status", "SUCCESS"),
                        error_message=odata.get("error_message")
                    )
                    db.add(obs)
                db.commit()

        logger.info("Database successfully restored from JSON backup.")
        return True

    except Exception as e:
        logger.error(f"Failed to restore database from JSON: {e}")
        return False
