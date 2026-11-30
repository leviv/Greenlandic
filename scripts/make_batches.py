"""Splits sentences into numbered batch files for translation agents.

usage:
  python3 scripts/make_batches.py da  <n_batches> <per_batch>   # Danish side of kl-da pairs → build/batches/da-XX.txt
  python3 scripts/make_batches.py kl  <n_batches> <per_batch>   # monolingual Greenlandic      → build/batches/kl-XX.txt

Each line: "<id>\t<text>". Batch files never include test-set sentences.
"""

import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "build/batches"
OUT.mkdir(parents=True, exist_ok=True)
mode, n_batches, per_batch = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
random.seed(7)

test = set()
test_path = ROOT / "data/parallel/test-kl-en.tsv"
if test_path.exists():
    test = {line.split("\t")[0] for line in open(test_path, encoding="utf-8")}

have_en = set()
en_path = ROOT / "data/parallel/kl-en.tsv"
if en_path.exists():
    have_en = {line.split("\t")[0] for line in open(en_path, encoding="utf-8")}


def good(text):
    words = text.split()
    if not 4 <= len(words) <= 45 or len(text) > 400:
        return False
    if sum(ch.isdigit() for ch in text) > len(text) * 0.15:
        return False
    return not re.search(r"https?://|www\.|@", text)


items = []
if mode == "da":
    for line in open(ROOT / "data/parallel/kl-da.tsv", encoding="utf-8"):
        parts = line.rstrip("\n").split("\t")
        if len(parts) < 2:
            continue
        kl, da = parts[0], parts[1]
        if kl in test or kl in have_en or not good(kl) or not good(da):
            continue
        source = parts[2] if len(parts) > 2 else ""
        items.append((0 if source != "nalunaarutit-laws" else 1, random.random(), kl, da))
    # Government and news text first (closest to what people translate), then laws.
    items.sort()
    items = [(kl, da) for _, _, kl, da in items[: n_batches * per_batch]]
    random.shuffle(items)
    (OUT / "da-source.tsv").write_text("".join(f"{i}\t{kl}\t{da}\n" for i, (kl, da) in enumerate(items)), encoding="utf-8")
    texts = [da for _, da in items]
else:
    lines = [line.strip() for line in open(ROOT / "data/mono/kl.txt", encoding="utf-8")]
    lines = [line for line in lines if good(line) and line not in test and line not in have_en]
    random.shuffle(lines)
    texts = lines[: n_batches * per_batch]

for b in range(n_batches):
    chunk = texts[b * per_batch : (b + 1) * per_batch]
    if not chunk:
        break
    start = b * per_batch
    (OUT / f"{mode}-{b:02d}.txt").write_text("".join(f"{start + i}\t{t}\n" for i, t in enumerate(chunk)), encoding="utf-8")
print(f"{min(len(texts), n_batches * per_batch)} {mode} lines in {OUT}")
