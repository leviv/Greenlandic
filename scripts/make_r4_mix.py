"""Builds train/runs/train-r4.tsv, dev3.tsv and chat-test.tsv for on-device model round 4."""
import random
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
R = ROOT / "train/runs"
C = ROOT / "build/casual"

def tsv(path):
    return [l.rstrip("\n").split("\t") for l in open(path, encoding="utf-8") if "\t" in l]

chat = []
for i in range(1, 9):
    chat += [r[:2] for r in tsv(C / f"b{i:02d}.tsv") if len(r) >= 2 and r[0].strip() and r[1].strip()]
random.Random(4).shuffle(chat)
chat_test, chat_train = chat[:150], chat[150:]
everyday = []
for i in range(1, 9):
    kl = [l.rstrip("\n") for l in open(C / f"a{i:02d}.kl.txt", encoding="utf-8")]
    en = [l.rstrip("\n") for l in open(C / f"a{i:02d}.en.txt", encoding="utf-8")]
    everyday += [[k, e] for k, e in zip(kl, en) if k.strip() and e.strip()]

dev2 = tsv(R / "dev2.tsv")
held = {r[0] for r in dev2} | {r[0] for r in chat_test} | {r[0] for r in tsv(ROOT / "data/parallel/test-kl-en.tsv")}
rows = []
for r in tsv(R / "train-r3.tsv"):
    w = int(r[2]) if len(r) > 2 and r[2].isdigit() else 1
    rows.append((r[0], r[1], 2 * w))
# Machine-pivoted pairs: drop likely misalignments/truncations by length ratio.
rows += [
    (r[0], r[1], 1)
    for r in tsv(ROOT / "data/parallel/pivot-mt.tsv")
    if len(r[0]) <= 20 or 0.55 <= len(r[1]) / len(r[0]) <= 1.3
]
rows += [(k, e, 3) for k, e in everyday]
rows += [(k, e, 3) for k, e in chat_train]
seen, out = set(), []
for kl, en, w in rows:
    if kl in held or (kl, en) in seen:
        continue
    seen.add((kl, en))
    out.append(f"{kl}\t{en}\t{w}")
(R / "train-r4.tsv").write_text("\n".join(out) + "\n", encoding="utf-8")
(R / "chat-test.tsv").write_text("\n".join(f"{k}\t{e}" for k, e in chat_test) + "\n", encoding="utf-8")
(R / "dev3.tsv").write_text("\n".join("\t".join(r[:2]) for r in dev2) + "\n" + "\n".join(f"{k}\t{e}" for k, e in chat_test) + "\n", encoding="utf-8")
print(len(out), "rows;", sum(int(o.rsplit("\t", 1)[1]) for o in out), "weighted; chat test", len(chat_test), "everyday", len(everyday), "chat train", len(chat_train))
