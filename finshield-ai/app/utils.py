import re


URGENCY_WORDS = ["urgent", "immediately", "now", "hurry", "expire", "suspend", "blocked", "alert"]
MONEY_PATTERNS = ["₹", "rs", "inr", "cash", "prize", "reward", "lottery", "won", "earn"]
BRAND_NAMES = ["sbi", "hdfc", "icici", "jio", "amazon", "flipkart", "paytm", "gpay", "phonepe"]


def extract_features(text: str) -> dict:
    text_lower = text.lower()
    return {
        "has_link": bool(re.search(r'https?://', text)),
        "has_urgency": any(w in text_lower for w in URGENCY_WORDS),
        "has_money": any(p in text_lower for p in MONEY_PATTERNS),
        "has_brand_impersonation": any(b in text_lower for b in BRAND_NAMES),
        "has_otp_pattern": bool(re.search(r'\b\d{4,6}\b', text)),
        "char_count": len(text),
        "uppercase_ratio": sum(1 for c in text if c.isupper()) / max(len(text), 1),
    }


def preprocess_text(text: str) -> str:
    # Normalize whitespace
    text = re.sub(r'\s+', ' ', text).strip()
    return text
