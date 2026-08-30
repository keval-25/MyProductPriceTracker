import pytest
from app.engine import evaluate_price_status

def test_decision_engine_thresholds():
    target = 1750.0
    max_price = 2000.0

    # 1. Price <= Target (1750) -> BUY_NOW
    status, text = evaluate_price_status(1649.0, target, max_price)
    assert status == "BUY_NOW"
    assert "BUY NOW" in text

    status, text = evaluate_price_status(1750.0, target, max_price)
    assert status == "BUY_NOW"

    # 2. 1750 < Price <= 1800 -> GOOD_PRICE
    status, text = evaluate_price_status(1751.0, target, max_price)
    assert status == "GOOD_PRICE"

    status, text = evaluate_price_status(1800.0, target, max_price)
    assert status == "GOOD_PRICE"

    # 3. 1800 < Price <= 1900 -> NEAR_TARGET
    status, text = evaluate_price_status(1801.0, target, max_price)
    assert status == "NEAR_TARGET"

    status, text = evaluate_price_status(1900.0, target, max_price)
    assert status == "NEAR_TARGET"

    # 4. 1900 < Price <= 2000 -> WAIT
    status, text = evaluate_price_status(1901.0, target, max_price)
    assert status == "WAIT"

    status, text = evaluate_price_status(2000.0, target, max_price)
    assert status == "WAIT"

    # 5. Price > 2000 -> ABOVE_BUDGET
    status, text = evaluate_price_status(2001.0, target, max_price)
    assert status == "ABOVE_BUDGET"

    status, text = evaluate_price_status(2500.0, target, max_price)
    assert status == "ABOVE_BUDGET"

def test_decision_engine_null_price():
    status, text = evaluate_price_status(None, 1750.0, 2000.0)
    assert status == "FETCH_FAILED"
