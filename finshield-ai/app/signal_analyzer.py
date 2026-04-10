"""
Multi-signal analyzer: URL fetching, phone validation, sender analysis, pattern detection.
"""
import re
import socket
import requests
from urllib.parse import urlparse

# ── Phone number analysis ─────────────────────────────────────
KNOWN_LEGIT_TOLLFREE = {
    "18001234", "1800111109", "18002586161", "18001800",
    "1800110001", "18004190", "1800103333", "18001801234",
}

def analyze_phone_numbers(text: str) -> list[dict]:
    # Match Indian phone patterns: 10-digit, toll-free 1800x, short codes
    patterns = [
        r'\b(1800[\s\-]?\d{3,7})\b',   # toll-free
        r'\b(\+91[\s\-]?\d{10})\b',     # +91 mobile
        r'\b(0\d{10})\b',               # 0 + 10 digit
        r'\b([6-9]\d{9})\b',            # 10-digit mobile
    ]
    found = []
    for pat in patterns:
        for match in re.finditer(pat, text):
            raw = match.group(1)
            clean = re.sub(r'[\s\-]', '', raw)
            result = _check_phone(clean, raw)
            found.append(result)
    return found


def _check_phone(clean: str, raw: str) -> dict:
    # Toll-free check
    if clean.startswith("1800"):
        digits = re.sub(r'\D', '', clean)
        known = digits[:8] in KNOWN_LEGIT_TOLLFREE or digits in KNOWN_LEGIT_TOLLFREE
        return {
            "number": raw,
            "type": "toll_free",
            "status": "legitimate" if known else "unverified",
            "reason": "Known bank helpline" if known else "Toll-free but not in known list — verify independently",
        }
    # Mobile number
    if re.match(r'^(\+91)?[6-9]\d{9}$', clean):
        return {
            "number": raw,
            "type": "mobile",
            "status": "suspicious",
            "reason": "Personal mobile number in financial message is a red flag — banks never use personal numbers",
        }
    return {
        "number": raw,
        "type": "unknown",
        "status": "unverified",
        "reason": "Could not classify this number",
    }


# ── Sender ID analysis ────────────────────────────────────────
KNOWN_LEGIT_SENDERS = {
    # Banks
    "sbi", "sbipsg", "sbiinb", "hdfcbk", "hdfcbank", "icicib", "icicibank",
    "axisbk", "axisbank", "kotakb", "kotakbank", "pnbsms", "bobsms",
    # Payments
    "paytm", "gpay", "phonepe", "bhimupi", "npci",
    # Telecom
    "jio", "airtel", "bsnl", "vodafone", "vi",
    # E-commerce
    "amazon", "flipkrt", "myntra", "swiggy", "zomato",
    # Government
    "uidai", "incometax", "irctc", "cowin",
}

def analyze_sender(sender: str) -> dict:
    if not sender or sender.strip() == "":
        return {"sender": sender, "status": "unknown", "reason": "No sender info provided"}

    s = sender.lower().strip()

    # Numeric sender = personal number = suspicious in financial context
    if re.match(r'^[\+\d\s\-]+$', s):
        return {
            "sender": sender,
            "status": "suspicious",
            "reason": "Numeric sender ID — legitimate banks use alphabetic sender IDs like SBIINB or HDFCBK",
        }

    # Check against known legit senders
    for legit in KNOWN_LEGIT_SENDERS:
        if legit in s:
            return {
                "sender": sender,
                "status": "legitimate",
                "reason": f"Matches known legitimate sender pattern '{legit}'",
            }

    # Looks like it's trying to impersonate
    impersonation_keywords = ["bank", "sbi", "hdfc", "icici", "axis", "paytm", "upi", "rbi", "gov"]
    for kw in impersonation_keywords:
        if kw in s:
            return {
                "sender": sender,
                "status": "suspicious",
                "reason": f"Contains '{kw}' but doesn't match known official sender IDs — possible impersonation",
            }

    return {
        "sender": sender,
        "status": "unverified",
        "reason": "Sender not in known list — treat with caution",
    }


# ── URL deep analysis ─────────────────────────────────────────
URL_SHORTENERS = {
    "bit.ly", "tinyurl.com", "t.co", "goo.gl", "ow.ly",
    "rebrand.ly", "short.io", "cutt.ly", "t.jio", "tiny.cc",
}

SUSPICIOUS_TLDS = {".xyz", ".tk", ".ml", ".ga", ".cf", ".top", ".click", ".loan", ".work", ".gq"}

LEGIT_BANK_DOMAINS = {
    "sbi.co.in", "onlinesbi.sbi", "hdfcbank.com", "icicibank.com",
    "axisbank.com", "kotakbank.com", "pnbindia.in", "bankofbaroda.in",
    "paytm.com", "phonepe.com", "gpay.app", "upi.npci.org.in",
    "amazon.in", "flipkart.com", "irctc.co.in",
}


def analyze_url_deep(url: str) -> dict:
    result = {
        "url": url,
        "status": "unknown",
        "is_shortener": False,
        "resolved_url": None,
        "domain": None,
        "tld_suspicious": False,
        "reachable": False,
        "page_title": None,
        "reason": "",
    }

    try:
        parsed = urlparse(url)
        domain = parsed.netloc.lower().replace("www.", "")
        result["domain"] = domain

        # Check shortener
        if domain in URL_SHORTENERS:
            result["is_shortener"] = True
            result["status"] = "suspicious"
            result["reason"] = f"URL shortener ({domain}) hides real destination — treat as suspicious"
            # Try to resolve
            try:
                resp = requests.head(url, allow_redirects=True, timeout=5)
                resolved = resp.url
                result["resolved_url"] = resolved
                result["reason"] += f" → resolves to: {resolved}"
                # Re-analyze resolved URL
                resolved_parsed = urlparse(resolved)
                domain = resolved_parsed.netloc.lower().replace("www.", "")
                result["domain"] = domain
            except Exception:
                return result

        # Check TLD
        for tld in SUSPICIOUS_TLDS:
            if domain.endswith(tld):
                result["tld_suspicious"] = True
                result["status"] = "phishing"
                result["reason"] = f"Suspicious TLD '{tld}' — commonly used in phishing campaigns"
                return result

        # Check legit domains
        for legit in LEGIT_BANK_DOMAINS:
            if domain == legit or domain.endswith("." + legit):
                result["status"] = "legitimate"
                result["reason"] = f"Domain matches known legitimate service: {legit}"
                return result

        # Check for brand impersonation (misspelled domains)
        brands = ["sbi", "hdfc", "icici", "axis", "paytm", "amazon", "flipkart", "phonepe"]
        for brand in brands:
            if brand in domain and domain not in [d for d in LEGIT_BANK_DOMAINS if brand in d]:
                result["status"] = "phishing"
                result["reason"] = f"Domain contains '{brand}' but is NOT the official domain — likely impersonation"
                return result

        # Try to reach the URL and get page title
        try:
            resp = requests.get(url, timeout=6, headers={"User-Agent": "Mozilla/5.0"}, allow_redirects=True)
            result["reachable"] = True
            result["resolved_url"] = resp.url

            # Extract title
            title_match = re.search(r'<title[^>]*>(.*?)</title>', resp.text, re.IGNORECASE | re.DOTALL)
            if title_match:
                result["page_title"] = title_match.group(1).strip()[:100]

            # Check if page asks for login/OTP/personal info
            page_lower = resp.text.lower()
            danger_keywords = ["enter otp", "verify your account", "login to continue",
                               "enter password", "confirm your details", "update kyc"]
            for kw in danger_keywords:
                if kw in page_lower:
                    result["status"] = "phishing"
                    result["reason"] = f"Page contains '{kw}' — credential harvesting page"
                    return result

            result["status"] = "suspicious" if result["status"] == "unknown" else result["status"]
            if result["status"] == "unknown":
                result["status"] = "suspicious"
                result["reason"] = "URL is reachable but domain is unrecognized"

        except requests.exceptions.ConnectionError:
            result["reachable"] = False
            result["status"] = "suspicious"
            result["reason"] = "URL is unreachable — domain may not exist or is taken down"
        except Exception:
            result["status"] = "suspicious"
            result["reason"] = "Could not fully analyze URL"

    except Exception as e:
        result["reason"] = f"URL parse error: {str(e)}"

    return result


def analyze_all_urls(text: str) -> list[dict]:
    urls = re.findall(r'(https?://\S+)', text)
    return [analyze_url_deep(url) for url in urls]
