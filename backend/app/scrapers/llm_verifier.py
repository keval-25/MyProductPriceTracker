import os
import re
import json
import logging
from typing import Tuple, Optional, List, Dict
import httpx
from app.config import settings

logger = logging.getLogger(__name__)

# Keywords that indicate accessories/false positives
ACCESSORY_KEYWORDS = [
    "case", "cover", "strap", "band", "keycap", "keycaps", "skin",
    "protector", "tempered glass", "cable", "pouch", "bag", "stand",
    "film", "sleeve", "adapter", "charger", "replacement part"
]

def verify_product_match_strict(target_query: str, scraped_title: str) -> Tuple[bool, float, str]:
    """
    Rule-based strict product verification engine.
    Detects false positives like watch straps, keyboard keycaps, cases, covers, or model mismatches.
    """
    if not target_query or not scraped_title:
        return False, 0.0, "Missing title or query"

    q_lower = target_query.lower().strip()
    t_lower = scraped_title.lower().strip()

    # 1. Reject accessory false positives if target doesn't ask for accessory
    for kw in ACCESSORY_KEYWORDS:
        if kw in t_lower and kw not in q_lower:
            return False, 0.0, f"Rejected: Listed item is an accessory ('{kw}') instead of actual product."

    # 2. Extract alphanumeric model codes (e.g. 'vt06l', 'k552', 'katana x2')
    q_codes = set(re.findall(r"[a-z0-9]+", q_lower))
    t_codes = set(re.findall(r"[a-z0-9]+", t_lower))

    # Remove generic words
    stopwords = {"watch", "keyboard", "mouse", "gaming", "black", "white", "for", "with", "and", "the", "mens", "womens"}
    meaningful_q_codes = {c for c in q_codes if c not in stopwords and len(c) > 1}

    if not meaningful_q_codes:
        return True, 0.9, "Generic title match"

    # Count matching model tokens
    matched = meaningful_q_codes.intersection(t_codes)
    match_ratio = len(matched) / len(meaningful_q_codes)

    if match_ratio >= 0.6:
        return True, match_ratio, f"Verified match ({len(matched)}/{len(meaningful_q_codes)} key terms matched)"
    else:
        return False, match_ratio, f"Rejected: Title mismatch ({len(matched)}/{len(meaningful_q_codes)} key terms matched)"


async def verify_product_match_llm(target_query: str, scraped_title: str, price: Optional[float] = None) -> Tuple[bool, float, str]:
    """
    LLM-Powered Product Verification Engine.
    Uses Gemini API (if GEMINI_API_KEY environment variable is set) or strict verification engine.
    """
    gemini_key = os.getenv("GEMINI_API_KEY") or os.getenv("LLM_API_KEY")

    if not gemini_key:
        return verify_product_match_strict(target_query, scraped_title)

    prompt = (
        f"You are an expert e-commerce product verification AI.\n"
        f"Target Product Query: '{target_query}'\n"
        f"Scraped Store Title: '{scraped_title}'\n"
        f"Observed Price: ₹{price if price else 'N/A'}\n\n"
        f"Task: Is the Scraped Store Title the EXACT physical product requested in Target Query?\n"
        f"Reject accessories (e.g., watch straps, keycaps, cases, cables) if target is the main product.\n"
        f"Reject different model numbers.\n\n"
        f"Respond in ONLY JSON format:\n"
        f"{{\n"
        f'  "is_match": true/false,\n'
        f'  "confidence": 0.0 to 1.0,\n'
        f'  "reason": "Brief explanation"\n'
        f"}}\n"
    )

    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={gemini_key}"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.0, "responseMimeType": "application/json"}
    }

    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.post(url, json=payload)
        
        if resp.status_code == 200:
            res_json = resp.json()
            raw_text = res_json["candidates"][0]["content"]["parts"][0]["text"]
            parsed = json.loads(raw_text)
            is_match = bool(parsed.get("is_match", False))
            confidence = float(parsed.get("confidence", 0.8))
            reason = str(parsed.get("reason", "LLM Verified"))
            logger.info(f"LLM Verification Result for '{scraped_title[:30]}...': Match={is_match}, Reason={reason}")
            return is_match, confidence, reason
    except Exception as e:
        logger.warning(f"Gemini LLM verification request failed ({e}). Falling back to strict matcher.")

    return verify_product_match_strict(target_query, scraped_title)


async def get_llm_store_suggestions(product_name: str) -> List[Dict]:
    """
    Queries Gemini LLM to dynamically recommend genuine, trusted e-commerce stores
    specifically for the given product. Returns dynamic store metadata.
    """
    logger.info(f"Asking LLM for dynamic genuine store suggestions for: '{product_name}'...")
    gemini_key = os.getenv("GEMINI_API_KEY") or os.getenv("LLM_API_KEY")

    if gemini_key:
        prompt = (
            f"You are an e-commerce intelligence AI for India.\n"
            f"Target Product: '{product_name}'\n\n"
            f"Identify the top genuine, trustworthy online stores in India where this specific product is legitimately sold.\n"
            f"Exclude stores that do NOT carry this brand.\n\n"
            f"Respond in ONLY JSON format as an array of objects:\n"
            f"[\n"
            f"  {{\n"
            f'    "name": "Store Name",\n'
            f'    "domain": "store.com or store.in",\n'
            f'    "trust_score": 90 to 100,\n'
            f'    "category": "VERIFIED OFFICIAL or VERIFIED MAJOR RETAILER or REPUTABLE SPECIALIST",\n'
            f'    "badge": "🛡️ Official Store or ⭐ Major Retailer or ✅ Reputable Specialist"\n'
            f"  }}\n"
            f"]\n"
        )
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={gemini_key}"
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.1, "responseMimeType": "application/json"}
        }
        try:
            async with httpx.AsyncClient(timeout=8.0) as client:
                resp = await client.post(url, json=payload)
            if resp.status_code == 200:
                raw_text = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
                stores = json.loads(raw_text)
                if isinstance(stores, list) and len(stores) > 0:
                    logger.info(f"LLM dynamically suggested {len(stores)} genuine stores for '{product_name}': {[s.get('name') for s in stores]}")
                    return stores
        except Exception as e:
            logger.warning(f"LLM store suggestion query failed ({e}). Falling back to dynamic store evaluator.")

    # Dynamic Fallback based on Product Brand
    p_lower = product_name.lower()
    fallback_stores = [
        {"name": "Flipkart", "domain": "flipkart.com", "trust_score": 95, "category": "VERIFIED MAJOR RETAILER", "badge": "⭐ Major Retailer"},
        {"name": "Amazon India", "domain": "amazon.in", "trust_score": 95, "category": "VERIFIED MAJOR RETAILER", "badge": "⭐ Major Retailer"}
    ]

    if any(b in p_lower for b in ["amkette", "evofox", "katana"]):
        fallback_stores.insert(0, {"name": "Amkette Official", "domain": "amkette.com", "trust_score": 100, "category": "VERIFIED OFFICIAL", "badge": "🛡️ Official Store"})

    return fallback_stores
