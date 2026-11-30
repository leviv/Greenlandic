"""Greenlandic→Danish→English pivot: translate the Danish side of the kl–da
corpora into English with Helsinki-NLP/opus-mt-da-en, giving synthetic kl–en
training pairs for the on-device model.

Skips pairs already pivoted by Claude (distilled-da-pivot.tsv) and held-out test
sentences, and caps the law corpus so it doesn't dominate.

Usage (from train/'s venv): python scripts/pivot_da_en.py [law_cap]
Writes data/parallel/pivot-mt.tsv: kl \t en \t source
"""
import random, sys, time
from pathlib import Path

import torch
from transformers import MarianMTModel, MarianTokenizer

ROOT = Path(__file__).resolve().parent.parent
P = ROOT / "data/parallel"
LAW_CAP = int(sys.argv[1]) if len(sys.argv) > 1 else 30000


def rows(name):
    path = P / name
    if not path.exists():
        return []
    return [line.rstrip("\n").split("\t") for line in open(path, encoding="utf-8")]


done = {r[0] for r in rows("distilled-da-pivot.tsv")} | {r[0] for r in rows("test-kl-en.tsv")}
test_kl = {r[0] for r in rows("test-kl-en.tsv")}
pairs, laws, seen = [], [], set()
for r in rows("kl-da.tsv") + rows("kl-da.new.tsv"):
    if len(r) < 3 or r[0] in done or r[0] in seen:
        continue
    if not (3 <= len(r[1]) <= 300) or len(r[0].split()) < 2:
        continue
    seen.add(r[0])
    (laws if r[2] == "nalunaarutit-laws" else pairs).append(r)
random.Random(0).shuffle(laws)
pairs += laws[:LAW_CAP]
pairs.sort(key=lambda r: len(r[1]))  # similar lengths batch faster
print(f"{len(pairs)} pairs to pivot ({min(LAW_CAP, len(laws))} laws)", flush=True)

device = "mps" if torch.backends.mps.is_available() else "cpu"
name = "Helsinki-NLP/opus-mt-da-en"
tokenizer = MarianTokenizer.from_pretrained(name)
model = MarianMTModel.from_pretrained(name).to(device).eval()

out_path = P / "pivot-mt.tsv"
start, batch_size = time.time(), 64
with open(out_path, "w", encoding="utf-8") as out, torch.no_grad():
    for i in range(0, len(pairs), batch_size):
        batch = pairs[i : i + batch_size]
        enc = tokenizer([r[1] for r in batch], return_tensors="pt", padding=True, truncation=True, max_length=256).to(device)
        gen = model.generate(**enc, num_beams=2, max_new_tokens=256)
        for r, en in zip(batch, tokenizer.batch_decode(gen, skip_special_tokens=True)):
            en = " ".join(en.split())
            if en and r[0] not in test_kl:
                out.write(f"{r[0]}\t{en}\tpivot-{r[2]}\n")
        if (i // batch_size) % 50 == 0:
            rate = (i + len(batch)) / (time.time() - start)
            print(f"{i + len(batch)}/{len(pairs)} {rate:.0f}/s", flush=True)
print("wrote", out_path, flush=True)
