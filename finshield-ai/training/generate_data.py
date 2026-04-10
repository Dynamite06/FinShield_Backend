"""
Generates 10,000+ synthetic training samples.
Run: python training/generate_data.py
"""
import random
import pandas as pd
import os

random.seed(42)

BRANDS = ["SBI", "HDFC", "ICICI", "Jio", "Amazon", "Flipkart", "PayTm", "PhonePe"]
LINKS = [
    "http://bit.ly/fake123",
    "http://verify-now.xyz/login",
    "http://secure-login.co/update",
    "http://sbi-kyc-update.tk",
    "http://hdfc-verify.ml",
    "http://claim-prize.ga",
]

SCAM_TEMPLATES = [
    "Urgent! Your {brand} account is suspended. Verify now: {link}",
    "Dear user, your {brand} KYC has expired. Update immediately: {link}",
    "You have won ₹{amount}! Claim your prize at {link}",
    "ALERT: Unauthorized login detected on {brand}. Secure now: {link}",
    "Your {brand} account will be blocked in 24 hours. Click {link}",
    "Congratulations! You are selected for {brand} cashback ₹{amount}. Visit {link}",
    "Final reminder: Update your {brand} details or lose access. {link}",
    "OTP expired. Re-verify your {brand} account: {link}",
    "Win iPhone 15! Register at {link} before offer ends.",
    "Your loan of ₹{amount} is approved. Collect now: {link}",
    # Hinglish scam templates
    "Aapka {brand} account band ho jayega. Abhi verify karein: {link}",
    "₹{amount} ka cashback mil raha hai! Claim karein: {link}",
]

SAFE_TEMPLATES = [
    "Your OTP is {otp}. Do not share with anyone.",
    "Your order #{order_id} has been shipped. Expected delivery: {day}.",
    "Meeting scheduled at {time} PM. Please be on time.",
    "Recharge of ₹{amount} successful. Balance updated.",
    "Your package will arrive by {day}.",
    "Transaction of ₹{amount} completed successfully.",
    "Your appointment is confirmed for {day} at {time} AM.",
    "Hi! Are you free this weekend?",
    "Please find the attached report for Q{quarter} review.",
    "Your subscription has been renewed successfully.",
    # Hinglish safe templates
    "Aapka OTP {otp} hai. Kisi ke saath share mat karein.",
    "Aapka order deliver ho gaya. Dhanyavaad!",
]

DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]


def gen_scam():
    template = random.choice(SCAM_TEMPLATES)
    return template.format(
        brand=random.choice(BRANDS),
        link=random.choice(LINKS),
        amount=random.randint(500, 50000),
        otp=random.randint(100000, 999999),
    )


def gen_safe():
    template = random.choice(SAFE_TEMPLATES)
    return template.format(
        otp=random.randint(100000, 999999),
        order_id=random.randint(10000, 99999),
        day=random.choice(DAYS),
        time=random.randint(6, 9),
        amount=random.randint(10, 5000),
        quarter=random.randint(1, 4),
    )


data = []

# 6000 scam
for _ in range(6000):
    data.append([gen_scam(), "scam"])

# 4000 safe
for _ in range(4000):
    data.append([gen_safe(), "safe"])

# Real-world examples (manually curated)
real_examples = [
    ("Your Sunday treat is waiting @ BATA. Use 300 bonus points on Rs.1000 shopping. Shop at rebrand.ly/gze64wh", "scam"),
    ("Dear User, You've earned AGEasy Cervical Pillow at ₹699! Claim: https://t.jio/JIOCPN/tqmwG9", "scam"),
    ("Your OTP is 482910. Valid for 10 minutes. Do not share.", "safe"),
    ("Hi, can we reschedule tomorrow's call to 3 PM?", "safe"),
    ("URGENT: SBI account blocked. Verify KYC at http://sbi-kyc.xyz or lose access.", "scam"),
    ("Your Flipkart order #FKT8821 is out for delivery.", "safe"),
    ("Congratulations! You won ₹25,000 in KBC lottery. Call 9876543210 to claim.", "scam"),
    ("Recharge of ₹199 done. Validity: 28 days.", "safe"),
]
for text, label in real_examples:
    data.append([text, label])

random.shuffle(data)
df = pd.DataFrame(data, columns=["text", "label"])

os.makedirs("training", exist_ok=True)
df.to_csv("training/dataset.csv", index=False)
print(f"✅ Generated {len(df)} samples → training/dataset.csv")
