"""Fine-tune Helsinki-NLP/opus-mt-kl-en on our Greenlandic→English pairs.

usage: python train.py <train.tsv> <dev.tsv> <out dir> [epochs]
TSV columns: kl \t en [\t weight]   (weight: integer repeat count, default 1)
"""

import os
import random
import sys
import time

import sacrebleu
import torch
from transformers import MarianMTModel, MarianTokenizer, get_linear_schedule_with_warmup

BASE = os.environ.get("INIT", "Helsinki-NLP/opus-mt-kl-en")
train_path, dev_path, out_dir = sys.argv[1:4]
epochs = int(sys.argv[4]) if len(sys.argv) > 4 else 6
device = "mps" if torch.backends.mps.is_available() else "cpu"
random.seed(0)
torch.manual_seed(0)


def read(path, weighted):
    rows = []
    for line in open(path, encoding="utf-8"):
        parts = line.rstrip("\n").split("\t")
        if len(parts) < 2 or not parts[0].strip() or not parts[1].strip():
            continue
        repeat = int(parts[2]) if weighted and len(parts) > 2 and parts[2].isdigit() else 1
        rows += [(parts[0].strip(), parts[1].strip())] * repeat
    return rows


train = read(train_path, True)
dev = read(dev_path, False)
print(f"train {len(train)} dev {len(dev)} device {device}", flush=True)

tokenizer = MarianTokenizer.from_pretrained(BASE)
model = MarianMTModel.from_pretrained(BASE).to(device)


def evaluate(limit=None):
    model.eval()
    rows = dev[:limit] if limit else dev
    hyps = []
    for i in range(0, len(rows), 32):
        batch = tokenizer([kl for kl, _ in rows[i : i + 32]], return_tensors="pt", padding=True, truncation=True, max_length=256).to(device)
        with torch.no_grad():
            out = model.generate(**batch, num_beams=4, max_new_tokens=200)
        hyps += tokenizer.batch_decode(out, skip_special_tokens=True)
    refs = [en for _, en in rows]
    model.train()
    return sacrebleu.corpus_chrf(hyps, [refs]).score, sacrebleu.corpus_bleu(hyps, [refs]).score, hyps


chrf, bleu, _ = evaluate()
print(f"baseline chrF {chrf:.1f} BLEU {bleu:.1f}", flush=True)
best = chrf

batch_size = 32
optimizer = torch.optim.AdamW(model.parameters(), lr=5e-5, weight_decay=0.01)
steps = epochs * ((len(train) + batch_size - 1) // batch_size)
scheduler = get_linear_schedule_with_warmup(optimizer, int(steps * 0.05), steps)
model.train()

for epoch in range(epochs):
    random.shuffle(train)
    # Bucket by length to reduce padding.
    chunks = [train[i : i + batch_size * 50] for i in range(0, len(train), batch_size * 50)]
    batches = []
    for chunk in chunks:
        chunk.sort(key=lambda row: len(row[0]))
        batches += [chunk[i : i + batch_size] for i in range(0, len(chunk), batch_size)]
    random.shuffle(batches)
    start, total = time.time(), 0.0
    for step, rows in enumerate(batches):
        enc = tokenizer([kl for kl, _ in rows], text_target=[en for _, en in rows], return_tensors="pt", padding=True, truncation=True, max_length=200).to(device)
        enc["labels"][enc["labels"] == tokenizer.pad_token_id] = -100
        loss = model(**enc).loss
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        optimizer.step()
        scheduler.step()
        optimizer.zero_grad()
        total += loss.item()
        if step % 200 == 0:
            print(f"epoch {epoch} step {step}/{len(batches)} loss {total / (step + 1):.3f} {time.time() - start:.0f}s", flush=True)
    chrf, bleu, hyps = evaluate()
    print(f"epoch {epoch} chrF {chrf:.1f} BLEU {bleu:.1f}", flush=True)
    for (kl, en), hyp in list(zip(dev, hyps))[:3]:
        print(f"  {kl}\n  ref: {en}\n  hyp: {hyp}", flush=True)
    if chrf > best:
        best = chrf
        model.save_pretrained(out_dir)
        tokenizer.save_pretrained(out_dir)
        print(f"saved best → {out_dir}", flush=True)

print(f"best chrF {best:.1f}")
