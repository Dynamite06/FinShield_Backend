"""
Fine-tunes XLM-RoBERTa on the fraud detection dataset.
Run from finshield-ai/: python training/train.py
"""
import pandas as pd
import numpy as np
from datasets import Dataset
from sklearn.model_selection import train_test_split
from transformers import (
    AutoTokenizer,
    AutoModelForSequenceClassification,
    Trainer,
    TrainingArguments,
)
import torch

MODEL_NAME = "prajjwal1/bert-tiny"   # 4.4MB vs 1GB — trains in ~10min on CPU
SAVE_PATH  = "./saved_model"
DATA_PATH  = "training/dataset.csv"

# ── Load & clean ──────────────────────────────────────────────
df = pd.read_csv(DATA_PATH)
df["label"] = df["label"].map({"safe": 0, "scam": 1})
df = df.dropna(subset=["text", "label"])
df["label"] = df["label"].astype(int)
df["text"]  = df["text"].astype(str).str.strip()
df = df[df["text"].str.len() > 3]   # drop empty/junk rows

print(f"Total samples : {len(df)}")
print(f"  scam (1)    : {df['label'].sum()}")
print(f"  safe (0)    : {(df['label'] == 0).sum()}")

# ── Train / eval split (stratified) ──────────────────────────
train_df, eval_df = train_test_split(
    df, test_size=0.1, random_state=42, stratify=df["label"]
)

train_dataset = Dataset.from_pandas(train_df[["text", "label"]].reset_index(drop=True))
eval_dataset  = Dataset.from_pandas(eval_df[["text", "label"]].reset_index(drop=True))

# ── Tokenize ──────────────────────────────────────────────────
tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)

def tokenize(batch):
    return tokenizer(
        batch["text"],
        padding="max_length",
        truncation=True,
        max_length=128,
    )

train_dataset = train_dataset.map(tokenize, batched=True, remove_columns=["text"])
eval_dataset  = eval_dataset.map(tokenize,  batched=True, remove_columns=["text"])

# ── Class weights (handles imbalance) ────────────────────────
n_safe = (train_df["label"] == 0).sum()
n_scam = (train_df["label"] == 1).sum()
total  = n_safe + n_scam
weight_safe = total / (2 * n_safe)
weight_scam = total / (2 * n_scam)
class_weights = torch.tensor([weight_safe, weight_scam], dtype=torch.float)
print(f"\nClass weights → safe: {weight_safe:.3f} | scam: {weight_scam:.3f}")

# ── Model with weighted loss ──────────────────────────────────
class WeightedTrainer(Trainer):
    def compute_loss(self, model, inputs, return_outputs=False, **kwargs):
        labels  = inputs.pop("labels")
        outputs = model(**inputs)
        logits  = outputs.logits
        loss_fn = torch.nn.CrossEntropyLoss(weight=class_weights.to(logits.device))
        loss    = loss_fn(logits, labels)
        return (loss, outputs) if return_outputs else loss

model = AutoModelForSequenceClassification.from_pretrained(MODEL_NAME, num_labels=2)

# ── Metrics ───────────────────────────────────────────────────
def compute_metrics(eval_pred):
    logits, labels = eval_pred
    preds  = np.argmax(logits, axis=-1)
    acc    = (preds == labels).mean()
    tp     = int(((preds == 1) & (labels == 1)).sum())
    fp     = int(((preds == 1) & (labels == 0)).sum())
    fn     = int(((preds == 0) & (labels == 1)).sum())
    prec   = tp / (tp + fp + 1e-8)
    recall = tp / (tp + fn + 1e-8)
    f1     = 2 * prec * recall / (prec + recall + 1e-8)
    print(f"\n  acc={acc:.3f}  prec={prec:.3f}  recall={recall:.3f}  f1={f1:.3f}")
    return {"accuracy": acc, "precision": prec, "recall": recall, "f1": f1}

# ── Training args ─────────────────────────────────────────────
training_args = TrainingArguments(
    output_dir=SAVE_PATH,
    per_device_train_batch_size=16,
    per_device_eval_batch_size=16,
    num_train_epochs=3,
    eval_strategy="epoch",
    save_strategy="epoch",
    load_best_model_at_end=True,
    metric_for_best_model="f1",
    greater_is_better=True,
    logging_steps=50,
    warmup_steps=100,
    weight_decay=0.01,
    fp16=torch.cuda.is_available(),   # auto-enables on GPU, safe on CPU
    report_to="none",           # disables wandb/tensorboard noise
)

trainer = WeightedTrainer(
    model=model,
    args=training_args,
    train_dataset=train_dataset,
    eval_dataset=eval_dataset,
    compute_metrics=compute_metrics,
)

print("\nStarting training on full dataset...")
trainer.train()

model.save_pretrained(SAVE_PATH)
tokenizer.save_pretrained(SAVE_PATH)
print(f"\n✅ Model saved to {SAVE_PATH}")
