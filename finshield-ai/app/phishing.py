import re
import tldextract

SUSPICIOUS_KEYWORDS = [
    "verify", "login", "secure", "bank", "kyc", "update",
    "suspend", "blocked", "urgent", "claim", "winner", "free"
]

BLACKLISTED_DOMAINS = [
    "bit.ly", "verify-now.xyz", "secure-login.co",
    "fake-link.com", "phish.co", "scam-site.net"
]


def detect_urls(text: str) -> list[str]:
    return re.findall(r'(https?://\S+)', text)


def is_phishing(url: str) -> bool:
    extracted = tldextract.extract(url)
    domain = f"{extracted.domain}.{extracted.suffix}".lower()

    if domain in BLACKLISTED_DOMAINS:
        return True

    url_lower = url.lower()
    if any(kw in url_lower for kw in SUSPICIOUS_KEYWORDS):
        return True

    # Suspicious TLDs often used in phishing
    if extracted.suffix in ["xyz", "co", "tk", "ml", "ga", "cf"]:
        return True

    return False


def analyze_urls(text: str) -> dict:
    urls = detect_urls(text)
    flagged = [url for url in urls if is_phishing(url)]
    return {
        "urls_found": urls,
        "phishing_detected": len(flagged) > 0,
        "flagged_urls": flagged
    }
