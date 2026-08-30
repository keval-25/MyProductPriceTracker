import logging
from datetime import datetime, timezone, timedelta
from app.database import SessionLocal, Base, engine
from app.models import Product, Retailer, ProductListing, PriceObservation

logger = logging.getLogger(__name__)

def seed_database():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    try:
        # Check if DB already populated
        if db.query(Product).count() > 0:
            logger.info("Database already seeded. Skipping.")
            return

        # Attempt restoration from JSON backup
        from app.json_storage import restore_db_from_json, dump_db_to_json
        if restore_db_from_json(db):
            logger.info("Database state restored from JSON backup.")
            return

        logger.info("Seeding initial data for EvoFox Katana X2 TKL Mechanical Gaming Keyboard White...")

        # 1. Product
        product = Product(
            name="EvoFox Katana X2 TKL Wired Mechanical Gaming Keyboard — White",
            brand="EvoFox / Amkette",
            model="Katana X2 TKL White",
            target_price=1750.0,
            max_price=2000.0,
            currency="INR",
            image_url="https://www.amkette.com/cdn/shop/files/White1.jpg",
            active=True
        )
        db.add(product)
        db.commit()
        db.refresh(product)

        # 2. Retailers
        r_amkette = Retailer(
            name="Amkette",
            base_url="https://www.amkette.com",
            trust_level="OFFICIAL",
            active=True
        )
        r_flipkart = Retailer(
            name="Flipkart",
            base_url="https://www.flipkart.com",
            trust_level="MAJOR_RETAILER",
            active=True
        )
        r_amazon = Retailer(
            name="Amazon",
            base_url="https://www.amazon.in",
            trust_level="MAJOR_RETAILER",
            active=True
        )

        db.add_all([r_amkette, r_flipkart, r_amazon])
        db.commit()
        db.refresh(r_amkette)
        db.refresh(r_flipkart)
        db.refresh(r_amazon)

        # 3. Product Listings
        l_amkette = ProductListing(
            product_id=product.id,
            retailer_id=r_amkette.id,
            url="https://www.amkette.com/products/evofox-katana-x2-tkl-wired-mechanical-gaming-keyboard-white",
            variant="White / Red Switch",
            seller="Amkette Official",
            active=True
        )
        l_flipkart = ProductListing(
            product_id=product.id,
            retailer_id=r_flipkart.id,
            url="https://www.flipkart.com/evofox-katana-x2-tkl-backlit-mechanical-gaming-keyboard-white-red-switches/p/itm5e4905a5a1f28",
            variant="White / Red Switch",
            seller="Amkette",
            active=True
        )
        l_amazon = ProductListing(
            product_id=product.id,
            retailer_id=r_amazon.id,
            url="https://www.amazon.in/EvoFox-Backlighting-Replaceable-Anti-Ghosting-Multifunction/dp/B0DDV1GWP7",
            variant="White / Red Switch",
            seller="Amkette",
            active=True
        )

        db.add_all([l_amkette, l_flipkart, l_amazon])
        db.commit()
        db.refresh(l_amkette)
        db.refresh(l_flipkart)
        db.refresh(l_amazon)

        # 4. Initial historical observations for initial baseline chart
        now = datetime.now(timezone.utc)
        historical_samples = [
            (now - timedelta(days=7), l_amkette.id, 1899.0, 2499.0, "SUCCESS", "Amkette Official"),
            (now - timedelta(days=7), l_flipkart.id, 1899.0, 2499.0, "SUCCESS", "Amkette"),
            (now - timedelta(days=7), l_amazon.id, 1899.0, 2499.0, "SUCCESS", "Amkette"),
            
            (now - timedelta(days=3), l_amkette.id, 1899.0, 2499.0, "SUCCESS", "Amkette Official"),
            (now - timedelta(days=3), l_flipkart.id, 1799.0, 2499.0, "SUCCESS", "Amkette"),
            (now - timedelta(days=3), l_amazon.id, 1899.0, 2499.0, "SUCCESS", "Amkette"),

            (now - timedelta(hours=12), l_amkette.id, 1899.0, 2499.0, "SUCCESS", "Amkette Official"),
            (now - timedelta(hours=12), l_flipkart.id, 1749.0, 2499.0, "SUCCESS", "Amkette"),
            (now - timedelta(hours=12), l_amazon.id, None, None, "UNAVAILABLE", "Amkette"),
        ]

        for dt, listing_id, price, mrp, status_val, seller_name in historical_samples:
            obs = PriceObservation(
                listing_id=listing_id,
                price=price,
                mrp=mrp,
                availability=True if price else False,
                seller=seller_name,
                currency="INR",
                checked_at=dt,
                status=status_val
            )
            db.add(obs)
            
        db.commit()
        logger.info("Successfully seeded product, retailers, and initial observations.")

    except Exception as e:
        logger.error(f"Error seeding database: {e}", exc_info=True)
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    seed_database()
