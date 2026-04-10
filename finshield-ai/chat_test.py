"""
FinShield AI — Clean user-facing tester.
Run from finshield-ai/: python chat_test.py
"""
import os
import json
import torch
from datetime import datetime
from transformers import AutoTokenizer, AutoModelForSequenceClassification
from app.utils import extract_features
from app.signal_analyzer import analyze_sender, analyze_phone_numbers, analyze_all_urls
from app.gemini_verify import verify_with_gemini

MODEL_PATH  = "./saved_model"
REPORTS_DIR = "./reports"
os.makedirs(REPORTS_DIR, exist_ok=True)

print("Loading FinShield model...")
tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH)
model     = AutoModelForSequenceClassification.from_pretrained(MODEL_PATH)
model.eval()
print("✅ Ready\n")

RED    = "\033[91m"
YELLOW = "\033[93m"
GREEN  = "\033[92m"
BOLD   = "\033[1m"
RESET  = "\033[0m"

BANNER = """
╔══════════════════════════════════════════╗
║           FinShield AI Checker           ║
╚══════════════════════════════════════════╝
"""
print(BANNER)


def local_predict(text: str) -> dict:
    inputs = tokenizer(text, return_tensors="pt", truncation=True, padding=True, max_length=128)
    with torch.no_grad():
        outputs = model(**inputs)
    probs      = torch.nn.functional.softmax(outputs.logits, dim=1)
    scam_score = probs[0][1].item()
    safe_score = probs[0][0].item()
    if scam_score > 0.85:   label = "scam"
    elif scam_score > 0.6:  label = "cautious"
    else:                   label = "safe"
    return {"label": label, "scam_score": scam_score, "safe_score": safe_score}


def parse_input(raw: str):
    import re
    m = re.match(r'^\[([^\]]+)\]\s*(.*)', raw, re.DOTALL)
    if m:
        return m.group(1).strip(), m.group(2).strip()
    return "", raw.strip()


def save_report(sender, text, local, g, url_results, phone_results) -> str:
    ts       = datetime.now()
    filename = ts.strftime("report_%Y%m%d_%H%M%S.txt")
    path     = os.path.join(REPORTS_DIR, filename)

    lines = [
        "=" * 56,
        f"  FinShield AI — Scan Report",
        f"  {ts.strftime('%d %b %Y, %I:%M %p')}",
        "=" * 56,
        f"",
        f"MESSAGE  : {text}",
        f"SENDER   : {sender if sender else 'Not provided'}",
        f"",
        f"VERDICT  : {g.get('final_verdict','unknown').upper()}",
        f"CONFIDENCE: {g.get('confidence','').upper()}",
        f"",
        f"REASON   : {g.get('reason','')}",
        f"",
    ]

    scam_types = g.get("scam_types", [])
    if scam_types and scam_types != ["none"]:
        lines.append(f"SCAM TYPE: {', '.join(scam_types)}")

    tactics = g.get("social_engineering", [])
    if tactics and tactics != ["none"]:
        lines.append(f"TACTICS  : {', '.join(tactics)}")

    red_flags = g.get("red_flags", [])
    if red_flags:
        lines.append(f"RED FLAGS: {', '.join(red_flags)}")

    safe_inds = g.get("safe_indicators", [])
    if safe_inds:
        lines.append(f"SAFE SIGNS: {', '.join(safe_inds)}")

    if url_results:
        lines.append("")
        lines.append("URL ANALYSIS:")
        for u in url_results:
            lines.append(f"  {u['url']}")
            lines.append(f"  Status : {u.get('status','').upper()}")
            if u.get("resolved_url"):
                lines.append(f"  Resolves to: {u['resolved_url']}")
            if u.get("page_title"):
                lines.append(f"  Page title : {u['page_title']}")
            lines.append(f"  Reason : {u.get('reason','')}")

    if phone_results:
        lines.append("")
        lines.append("PHONE ANALYSIS:")
        for p in phone_results:
            lines.append(f"  {p['number']}  [{p['type']}] → {p['status'].upper()}")
            lines.append(f"  {p['reason']}")

    lines += [
        "",
        f"MODEL SCORE : {local['scam_score']:.1%} scam / {local['safe_score']:.1%} safe",
        f"GROQ CHECKED: {'Yes' if g.get('gemini_checked') else 'No'}",
        "=" * 56,
    ]

    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    return filename


def scan(raw_input: str):
    sender, text = parse_input(raw_input)
    if not text:
        return

    # Run all signals silently
    local         = local_predict(text)
    features      = extract_features(text)
    sender_result = analyze_sender(sender)
    url_results   = analyze_all_urls(text)
    phone_results = analyze_phone_numbers(text)

    g = verify_with_gemini(
        message=text,
        model_prediction=local["label"],
        scam_score=local["scam_score"],
        urls=[u["url"] for u in url_results],
        sender_result=sender_result,
        url_results=url_results,
        phone_results=phone_results,
        features=features,
    )

    final = g.get("final_verdict", local["label"])

    # ── User-facing output (minimal) ──────────────────────────
    if final == "safe":
        print(f"\n{GREEN}{BOLD}✅  Message looks safe.{RESET}\n")

    elif final == "cautious":
        filename = save_report(sender, text, local, g, url_results, phone_results)
        print(f"\n{YELLOW}{BOLD}⚠️  Suspicious message. Be careful.{RESET}")
        print(f"   Open  reports/{filename}  for full details.\n")

    elif final == "scam":
        filename = save_report(sender, text, local, g, url_results, phone_results)
        print(f"\n{RED}{BOLD}🚨  SCAM detected. Do not click links or share any info.{RESET}")
        print(f"   Open  reports/{filename}  for full details.\n")


while True:
    try:
        raw = input("📩 Enter message: ").strip()
        if not raw:
            continue
        if raw.lower() in ("quit", "exit", "q"):
            print("Bye!")
            break
        scan(raw)
    except KeyboardInterrupt:
        print("\nBye!")
        break
