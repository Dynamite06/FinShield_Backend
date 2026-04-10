from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from app.model import predict
from app.phishing import analyze_urls
from app.utils import extract_features, preprocess_text

app = FastAPI(
    title="FinShield AI",
    description="Production-grade AI fraud detection for SMS/WhatsApp messages",
    version="1.0.0"
)


class Message(BaseModel):
    text: str


class ScanResponse(BaseModel):
    message: str
    prediction: str
    scam_score: float
    safe_score: float
    alert: str | None
    urls: list[str]
    phishing_urls: list[str]
    features: dict


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/scan", response_model=ScanResponse)
def scan_message(msg: Message):
    if not msg.text or not msg.text.strip():
        raise HTTPException(status_code=400, detail="Message text cannot be empty.")

    text = preprocess_text(msg.text)

    # URL analysis
    url_analysis = analyze_urls(text)

    # Feature extraction
    features = extract_features(text)

    # Model prediction
    try:
        model_result = predict(text)
    except FileNotFoundError as e:
        raise HTTPException(status_code=503, detail=str(e))

    prediction = model_result["label"]

    # Phishing URL overrides model if confident
    if url_analysis["phishing_detected"]:
        prediction = "scam"

    # Build alert message
    alert_map = {
        "scam": "🚨 Scam detected! Do NOT click any links or share personal info.",
        "cautious": "⚠️ Suspicious message. Verify before taking any action.",
        "safe": None
    }

    return ScanResponse(
        message=text,
        prediction=prediction,
        scam_score=model_result["scam_score"],
        safe_score=model_result["safe_score"],
        alert=alert_map[prediction],
        urls=url_analysis["urls_found"],
        phishing_urls=url_analysis["flagged_urls"],
        features=features
    )
