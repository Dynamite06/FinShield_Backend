import os
import torch
from transformers import AutoTokenizer, AutoModelForSequenceClassification

MODEL_PATH = "./saved_model"

# Lazy load — only load once
_tokenizer = None
_model = None


def _load_model():
    global _tokenizer, _model
    if _tokenizer is None or _model is None:
        if not os.path.exists(MODEL_PATH) or not os.listdir(MODEL_PATH):
            raise FileNotFoundError(
                "No trained model found in ./saved_model. "
                "Run: python training/train.py first."
            )
        _tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH)
        _model = AutoModelForSequenceClassification.from_pretrained(MODEL_PATH)
        _model.eval()


def predict(text: str) -> dict:
    _load_model()

    inputs = _tokenizer(
        text,
        return_tensors="pt",
        truncation=True,
        padding=True,
        max_length=256
    )

    with torch.no_grad():
        outputs = _model(**inputs)

    probs = torch.nn.functional.softmax(outputs.logits, dim=1)
    scam_score = probs[0][1].item()
    safe_score = probs[0][0].item()

    if scam_score > 0.85:
        label = "scam"
    elif scam_score > 0.6:
        label = "cautious"
    else:
        label = "safe"

    return {
        "label": label,
        "scam_score": round(scam_score, 4),
        "safe_score": round(safe_score, 4),
    }
