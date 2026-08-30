import pytest
from datetime import datetime, timezone
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.database import Base
from app.models import Product, Retailer, ProductListing, NotificationEvent
from app.engine import is_duplicate_alert, record_notification_event

@pytest.fixture
def db_session():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()

def test_notification_deduplication(db_session):
    # Setup product and listing
    prod = Product(name="Test Keyboard", target_price=1750.0, max_price=2000.0)
    db_session.add(prod)
    db_session.commit()

    ret = Retailer(name="Test Store", base_url="https://test.com")
    db_session.add(ret)
    db_session.commit()

    listing = ProductListing(product_id=prod.id, retailer_id=ret.id, url="https://test.com/p1")
    db_session.add(listing)
    db_session.commit()

    # Initial check: no duplicate
    assert is_duplicate_alert(db_session, prod.id, listing.id, "TARGET_REACHED", 1699.0) is False

    # Record notification event
    record_notification_event(db_session, prod.id, listing.id, "TARGET_REACHED", "Test alert", 1699.0, True, None)

    # Second check: duplicate detected!
    assert is_duplicate_alert(db_session, prod.id, listing.id, "TARGET_REACHED", 1699.0) is True

    # Different price: not duplicate!
    assert is_duplicate_alert(db_session, prod.id, listing.id, "TARGET_REACHED", 1649.0) is False
