"""Score a model or a hypothesis file on the held-out test set.

usage:
  python evaluate.py model <model dir or hub id> [limit] [test.tsv]
  python evaluate.py hyps <hyps.txt> [limit]      # one hypothesis per test line, in order
"""

import sys
from pathlib import Path

import sacrebleu

ROOT = Path(__file__).resolve().parent.parent
mode, target = sys.argv[1], sys.argv[2]
limit = int(sys.argv[3]) if len(sys.argv) > 3 else None
TEST = Path(sys.argv[4]) if len(sys.argv) > 4 else ROOT / "data/parallel/test-kl-en.tsv"
rows = [line.rstrip("\n").split("\t")[:2] for line in open(TEST, encoding="utf-8") if line.strip()]
rows = rows[:limit] if limit else rows

if mode == "model":
    import torch
    from transformers import MarianMTModel, MarianTokenizer

    device = "mps" if torch.backends.mps.is_available() else "cpu"
    tokenizer = MarianTokenizer.from_pretrained(target)
    model = MarianMTModel.from_pretrained(target).to(device).eval()
    hyps = []
    for i in range(0, len(rows), 32):
        batch = tokenizer([kl for kl, _ in rows[i : i + 32]], return_tensors="pt", padding=True, truncation=True, max_length=256).to(device)
        with torch.no_grad():
            out = model.generate(**batch, num_beams=4, max_new_tokens=200)
        hyps += tokenizer.batch_decode(out, skip_special_tokens=True)
else:
    hyps = [line.rstrip("\n") for line in open(target, encoding="utf-8")][: len(rows)]
    rows = rows[: len(hyps)]

refs = [en for _, en in rows]
print(f"n={len(rows)} chrF={sacrebleu.corpus_chrf(hyps, [refs]).score:.1f} BLEU={sacrebleu.corpus_bleu(hyps, [refs]).score:.1f}")
