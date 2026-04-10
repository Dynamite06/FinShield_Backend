# FinShield AI — Scam Message Detector

Detects scam, phishing, and fraud messages using a fine-tuned XLM-RoBERTa model
cross-verified by Groq (LLaMA 3.3 70B) for accurate, context-aware results.

---

## How It Works

```
📩 Message Input
      ↓
🧠 XLM-RoBERTa  →  scam score
      ↓
🔍 Signal Analyzer
   ├── Sender ID check
   ├── URL fetch + analysis
   └── Phone number validation
      ↓
🤖 Groq (LLaMA 3.3 70B)  →  cross-checks all signals
      ↓
⚖️ Final Verdict: SCAM / SUSPICIOUS / SAFE
      ↓
🔔 User alert  +  📄 Detailed report saved
```

---

## Project Structure

```
finshield-ai/
│
├── app/                        # Core backend logic
│   ├── main.py                 # FastAPI server (POST /scan)
│   ├── model.py                # XLM-RoBERTa loader + predictor
│   ├── signal_analyzer.py      # URL fetch, sender check, phone validation
│   ├── gemini_verify.py        # Groq LLM cross-verification layer
│   ├── phishing.py             # URL phishing pattern detector
│   ├── utils.py                # Feature extraction helpers
│   └── __init__.py
│
├── training/                   # Model training pipeline
│   ├── train.py                # Fine-tune XLM-RoBERTa (run on Colab GPU)
│   └── generate_data.py        # Generate 10,000+ synthetic training samples
│
├── saved_model/                # Trained model weights (auto-loaded)
│   ├── model.safetensors
│   ├── config.json
│   ├── tokenizer.json
│   └── tokenizer_config.json
│
├── android/                    # Android SMS listener (Kotlin)
│   └── app/src/main/
│       ├── SMSReceiver.kt      # Intercepts incoming SMS
│       ├── AlertManager.kt     # Voice + notification alerts
│       └── AndroidManifest.xml
│
├── reports/                    # Auto-generated scan reports (gitignored)
│
├── chat_test.py                # Interactive CLI tester
├── requirements.txt
├── .env                        # API keys (never commit this)
├── .gitignore
└── README.md
```

---

## Quick Start

### 1. Setup
```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Add your Groq API key
Get a free key at [console.groq.com/keys](https://console.groq.com/keys)
```
# .env
GROQ_API_KEY=gsk_your_key_here
```

### 3. Train the model (Google Colab recommended)
```bash
python training/generate_data.py     # creates training/dataset.csv
# Upload dataset.csv to Colab, run training/train.py, download saved_model/
```

### 4. Run interactive tester
```bash
python chat_test.py
```

### 5. Run FastAPI backend
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
# Swagger UI: http://127.0.0.1:8000/docs
```

---

## Usage

```
📩 Enter message: Urgent! Your SBI account blocked. Verify: http://sbi-kyc.xyz

🚨  SCAM detected. Do not click links or share any info.
   Open  reports/report_20260410_143022.txt  for full details.
```

With sender prefix:
```
📩 Enter message: [SBI-ALERTS] Your OTP is 482910. Do not share.

✅  Message looks safe.
```

---

## What Gets Analyzed

| Signal | What it checks |
|---|---|
| XLM-RoBERTa model | Scam probability from message text |
| Sender ID | Matches against known bank/service sender IDs |
| URL (live fetch) | Opens URL, checks domain, TLD, page content for credential harvesting |
| Phone numbers | Validates toll-free helplines vs personal mobile numbers |
| Groq LLaMA 3.3 70B | Combines all signals, understands context, overrides model if needed |

---

## API

```
POST /scan
{ "text": "your message here" }
```

Response includes verdict, scam score, URL analysis, and alert message.

---

## Android Integration

1. Open `android/` in Android Studio
2. Set your backend IP in `SMSReceiver.kt`
3. Run backend with `--host 0.0.0.0`
4. Install APK — SMS alerts fire automatically
