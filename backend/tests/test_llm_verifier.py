import pytest
from app.scrapers.llm_verifier import verify_product_match_strict

def test_strict_verifier_rejects_accessories():
    query = "Casio MTP-VT06L-7B"
    
    # Watch strap accessory -> REJECT
    is_match, conf, reason = verify_product_match_strict(query, "Leather Watch Strap Band for Casio MTP-VT06L-7B")
    assert is_match is False
    assert "accessory" in reason.lower()

    # Screen protector -> REJECT
    is_match, conf, reason = verify_product_match_strict("EvoFox Katana X2 White", "Keyboard Dust Cover for EvoFox Katana X2")
    assert is_match is False

def test_strict_verifier_accepts_exact_products():
    query = "Casio MTP-VT06L-7B"
    is_match, conf, reason = verify_product_match_strict(query, "Casio Enticer Men MTP-VT06L-7B Analog Watch - White Dial")
    assert is_match is True

    query = "EvoFox Katana X2 TKL White"
    is_match, conf, reason = verify_product_match_strict(query, "EvoFox Katana X2 TKL Wired Mechanical Gaming Keyboard — White")
    assert is_match is True
