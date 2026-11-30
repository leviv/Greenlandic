"""Merges translation-agent outputs into training pairs.

Reads build/batches/{da,kl}-XX.en.txt ("<id>\t<english>") and writes
data/parallel/distilled-da-pivot.tsv and data/parallel/distilled-kl.tsv
(kl \t en \t source). Lines whose id is unknown or whose output looks broken are dropped.
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BATCHES = ROOT / "build/batches"


def read_ids(path):
    rows = {}
    if not path.exists():
        return rows
    for line in open(path, encoding="utf-8"):
        parts = line.rstrip("\n").split("\t")
        if len(parts) >= 2 and parts[0].isdigit():
            rows[int(parts[0])] = parts[1].strip()
    return rows


def plausible(src, out):
    if not out or len(out) < 2:
        return False
    ratio = len(out) / max(1, len(src))
    return 0.35 <= ratio <= 3.5 and not re.search(r"(?i)\b(translation|cannot translate|i'm sorry)\b", out)


def merge(mode, sources, name):
    pairs = []
    for out_file in sorted(BATCHES.glob(f"{mode}-[0-9][0-9].en.txt")):
        outputs = read_ids(out_file)
        inputs = read_ids(out_file.with_name(out_file.name.replace(".en.txt", ".txt")))
        for key, english in outputs.items():
            if key not in inputs:
                continue
            kl = sources(key, inputs[key])
            if kl and plausible(inputs[key], english):
                pairs.append((kl, english))
    path = ROOT / "data/parallel" / name
    path.write_text("".join(f"{kl}\t{en}\t{mode}-distilled\n" for kl, en in pairs), encoding="utf-8")
    print(name, len(pairs))


da_source = {}
source_file = BATCHES / "da-source.tsv"
if source_file.exists():
    for line in open(source_file, encoding="utf-8"):
        i, kl, da = line.rstrip("\n").split("\t")[:3]
        da_source[int(i)] = kl

merge("da", lambda key, _: da_source.get(key), "distilled-da-pivot.tsv")
merge("kl", lambda _, text: text, "distilled-kl.tsv")
