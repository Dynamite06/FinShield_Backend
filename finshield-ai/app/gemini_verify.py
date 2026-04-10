"""
Groq verification layer — receives all pre-analyzed signals and gives final verdict.
"""
import json
import os
from groq import Groq
from dotenv import load_dotenv

load_dotenv()  # loads from .env file

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
if not GROQ_API_KEY:
    raise EnvironmentError("GROQ_API_KEY not set. Add it to your .env file.")

_client = Groq(api_key=GROQ_API_KEY)

SYSTEM_PROMPT = """You are an elite fraud detection expert for Indian digital scams.
You receive pre-analyzed signals (model score, sender check, URL analysis, phone check) 
and give the final accurate verdict. You understand how real banks, UPI apps, and services communicate.

KEY RULES:
- Real bank transaction alerts (debit/credit with partial A/C) from legit senders = SAFE
- Real OTP from known sender = SAFE  
- Any message asking to click link / call number / share OTP to "fix" something = SCAM
- Legitimate banks NEVER ask for OTP, PIN, password via SMS
- Personal mobile numbers in financial messages = RED FLAG
- Phishing/suspicious URLs = strong SCAM signal
- Unreachable URLs = suspicious

Respond with valid JSON only, no markdown."""

PROMPT_TEMPLATE = """Analyze this message using ALL the pre-computed signals below:

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
MESSAGE: "{message}"
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

SIGNAL 1 — LOCAL AI MODEL:
  Prediction : {model_prediction}
  Scam score : {scam_score:.1%}

SIGNAL 2 — SENDER ANALYSIS:
{sender_analysis}

SIGNAL 3 — URL ANALYSIS (live-fetched):
{url_analysis}

SIGNAL 4 — PHONE NUMBER ANALYSIS:
{phone_analysis}

SIGNAL 5 — MESSAGE FEATURES:
{features}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Using ALL signals above, give your final verdict. Consider:
1. Does the sender look legitimate?
2. Are the URLs safe or phishing?
3. Are phone numbers valid helplines or personal numbers?
4. What scam type is this (if any)?
5. Does the model prediction align with all other signals?
6. Override the model if signals clearly contradict it.

Respond ONLY in this JSON:
{{
  "final_verdict": "scam" | "cautious" | "safe",
  "confidence": "high" | "medium" | "low",
  "agree_with_model": true | false,
  "override_reason": "why you overrode the model, or null",
  "message_type": "transaction_alert | otp | promotional | warning | reward | delivery | unknown",
  "sender_legitimacy": "legitimate | impersonator | unknown",
  "scam_types": ["phishing | vishing | otp_theft | upi_fraud | kyc_fraud | lottery | fake_delivery | impersonation | none"],
  "social_engineering": ["urgency | fear | greed | authority | none"],
  "red_flags": ["specific red flags"],
  "safe_indicators": ["things suggesting legitimacy"],
  "reason": "clear 2-3 sentence explanation",
  "alert_message": "plain English warning for user, or null if safe"
}}"""


def _fmt(data) -> str:
    if not data:
        return "  None found"
    if isinstance(data, list):
        lines = []
        for item in data:
            for k, v in item.items():
                lines.append(f"  {k}: {v}")
            lines.append("")
        return "\n".join(lines)
    return str(data)


def verify_with_gemini(
    message: str,
    model_prediction: str,
    scam_score: float,
    urls: list,
    sender_result: dict = None,
    url_results: list = None,
    phone_results: list = None,
    features: dict = None,
) -> dict:
    try:
        prompt = PROMPT_TEMPLATE.format(
            message=message,
            model_prediction=model_prediction,
            scam_score=scam_score,
            sender_analysis=_fmt([sender_result] if sender_result else []),
            url_analysis=_fmt(url_results or []),
            phone_analysis=_fmt(phone_results or []),
            features=_fmt([features] if features else []),
        )

        response = _client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user",   "content": prompt},
            ],
            temperature=0.1,
            max_tokens=1024,
        )

        raw = response.choices[0].message.content.strip()
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        raw = raw.strip()

        result = json.loads(raw)
        result["gemini_checked"] = True
        return result

    except json.JSONDecodeError:
        return _fallback(model_prediction, "Groq response could not be parsed.")
    except Exception as e:
        return _fallback(model_prediction, str(e))


def _fallback(model_prediction: str, reason: str) -> dict:
    return {
        "final_verdict": model_prediction,
        "confidence": "low",
        "agree_with_model": True,
        "override_reason": None,
        "message_type": "unknown",
        "sender_legitimacy": "unknown",
        "scam_types": [],
        "social_engineering": [],
        "red_flags": [],
        "safe_indicators": [],
        "reason": f"Groq unavailable ({reason}). Using local model result.",
        "alert_message": None,
        "gemini_checked": False,
    }
