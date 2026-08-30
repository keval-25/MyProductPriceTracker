import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.database import Base, get_db, engine as prod_engine
from app.models import Product, Retailer, ProductListing, PriceObservation

# Setup SQLite In-Memory DB for API testing using StaticPool
test_engine = create_engine(
    "sqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)

def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

@pytest.fixture(autouse=True)
def setup_database():
    Base.metadata.create_all(bind=test_engine)
    db = TestingSessionLocal()
    
    # Seed test product
    p = Product(
        name="Test Gaming Keyboard White",
        brand="EvoFox",
        model="Katana X2 TKL",
        target_price=1750.0,
        max_price=2000.0,
        currency="INR"
    )
    db.add(p)
    db.commit()
    db.refresh(p)

    r = Retailer(name="Test Retailer", base_url="https://teststore.in", trust_level="MAJOR_RETAILER")
    db.add(r)
    db.commit()
    db.refresh(r)

    l = ProductListing(product_id=p.id, retailer_id=r.id, url="https://teststore.in/p/1")
    db.add(l)
    db.commit()
    db.refresh(l)

    obs = PriceObservation(listing_id=l.id, price=1799.0, mrp=2499.0, status="SUCCESS")
    db.add(obs)
    db.commit()
    
    yield
    
    db.close()
    Base.metadata.drop_all(bind=test_engine)

client = TestClient(app)

def test_api_get_products():
    response = client.get("/api/products")
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 1
    assert data[0]["name"] == "Test Gaming Keyboard White"
    assert data[0]["current_lowest_price"] == 1799.0
    assert data[0]["decision_status"] == "GOOD_PRICE"

def test_api_create_product():
    payload = {
        "name": "Redragon K552 RGB",
        "brand": "Redragon",
        "model": "K552",
        "target_price": 1800.0,
        "max_price": 2200.0,
        "currency": "INR"
    }
    response = client.post("/api/products", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["id"] is not None
    assert data["name"] == "Redragon K552 RGB"

def test_api_get_product_detail():
    response = client.get("/api/products/1")
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == 1
    assert len(data["listings"]) == 1

def test_api_get_price_history():
    response = client.get("/api/products/1/prices?days=30")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["price"] == 1799.0

def test_api_get_retailers():
    response = client.get("/api/retailers")
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 1

def test_api_settings_get_and_put():
    response = client.get("/api/settings")
    assert response.status_code == 200

    update_payload = {
        "bot_token": "123456789:ABCdefTEST",
        "chat_id": "999888777",
        "notifications_enabled": True
    }
    put_response = client.put("/api/settings", json=update_payload)
    assert put_response.status_code == 200
    data = put_response.json()
    assert "chat_id" in data
    assert data["chat_id"] == "999888777"

def test_api_quick_add_product():
    payload = {
        "input": "Casio MTP-VT06L-7B"
    }
    response = client.post("/api/products/quick-add", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["id"] is not None
    assert "Casio" in data["name"]

def test_api_get_scheduler_stats():
    response = client.get("/api/stats/scheduler")
    assert response.status_code == 200
    data = response.json()
    assert "timezone" in data
    assert "check_times" in data
