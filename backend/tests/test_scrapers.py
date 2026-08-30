import pytest
from app.scrapers import AmazonAdapter, FlipkartAdapter, AmketteAdapter

@pytest.mark.asyncio
async def test_amazon_adapter_graceful_failover():
    adapter = AmazonAdapter()
    # Invalid URL / blocked test
    res = await adapter.fetch_price("https://www.amazon.in/dp/INVALID_ASIN_99999999")
    assert res.status in ["UNAVAILABLE", "FETCH_FAILED"]
    assert res.price is None
    assert res.error_message is not None

@pytest.mark.asyncio
async def test_flipkart_adapter_graceful_failover():
    adapter = FlipkartAdapter()
    res = await adapter.fetch_price("https://www.flipkart.com/invalid-product-url-test-12345")
    assert res.status == "FETCH_FAILED"
    assert res.price is None

@pytest.mark.asyncio
async def test_amkette_adapter_graceful_failover():
    adapter = AmketteAdapter()
    res = await adapter.fetch_price("https://www.amkette.com/products/non-existent-product-test")
    assert res.status == "FETCH_FAILED"
    assert res.price is None
