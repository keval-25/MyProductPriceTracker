import pytest
from app.scrapers.base import clean_price_string

def test_clean_price_string_variations():
    assert clean_price_string("₹1,899") == 1899.0
    assert clean_price_string("₹1,899.00") == 1899.0
    assert clean_price_string("1,899") == 1899.0
    assert clean_price_string("₹ 1,750") == 1750.0
    assert clean_price_string("Rs. 1,649.50") == 1649.5
    assert clean_price_string("INR 2,000") == 2000.0

def test_clean_price_string_invalid():
    assert clean_price_string(None) is None
    assert clean_price_string("") is None
    assert clean_price_string("Currently Unavailable") is None
    assert clean_price_string("Out of stock") is None
    assert clean_price_string("Free") is None
