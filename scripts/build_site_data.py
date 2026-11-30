"""Builds the compact data files the site and extension load.

Writes build/data/lexicon.json  [[kl, en, da, kind], ...]  kind: "s" stem/word, "a" affix
       build/data/examples.json [[kl, en, da], ...]
"""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "build" / "data"
OUT.mkdir(parents=True, exist_ok=True)


def clean(glosses, limit=3):
    out = []
    for gloss in glosses or []:
        gloss = re.sub(r"\s+", " ", gloss.replace("*", "")).strip(" ;,")
        if gloss and gloss not in out:
            out.append(gloss)
        if len(out) >= limit:
            break
    return "; ".join(out)


def build_lexicon():
    rows = {}
    for line in open(ROOT / "data/lexicon/lexicon.jsonl", encoding="utf-8"):
        entry = json.loads(line)
        en, da = clean(entry.get("en")), clean(entry.get("da"))
        if not en and not da:
            continue
        kind = "a" if entry.get("kind") == "affix" else "s"
        forms = [entry["kl"]]
        if kind == "a":
            forms += entry.get("allomorphs") or []
        for form in forms:
            form = form.strip("-").lower()
            if not form or (kind == "a" and len(form) < 2):
                continue
            key = (form, kind)
            if key in rows:
                continue
            rows[key] = [form, en, da, kind]
    data = sorted(rows.values(), key=lambda row: (row[3], row[0]))
    path = OUT / "lexicon.json"
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("lexicon", len(data), "entries", round(path.stat().st_size / 1e6, 1), "MB")


def read_tsv(name):
    path = ROOT / "data/parallel" / name
    if not path.exists():
        return []
    rows = []
    for line in open(path, encoding="utf-8"):
        parts = line.rstrip("\n").split("\t")
        if len(parts) >= 2 and parts[0].strip() and parts[1].strip():
            rows.append(parts)
    return rows


def build_examples(max_pairs=30000):
    """Parallel examples for retrieval: human English pairs first, then
    Danish-pivot pairs with Claude English, then other Danish pairs; laws last."""
    test = {row[0] for row in read_tsv("test-kl-en.tsv")}
    # KNR news is copyrighted with no open licence: train on it, never publish it.
    unpublishable = {row[0] for row in read_tsv("kl-da.tsv") if row[2:3] == ["knr"]}
    pairs = {}

    def add(kl, en="", da="", priority=9):
        if kl in test or kl in unpublishable or len(kl) > 400 or len(kl.split()) < 2:
            return
        row = pairs.setdefault(kl, {"en": "", "da": "", "priority": priority})
        row["en"] = row["en"] or en
        row["da"] = row["da"] or da
        row["priority"] = min(row["priority"], priority)

    for kl, en, *rest in read_tsv("kl-en.tsv"):
        add(kl, en=en, priority=0)
    for kl, en, *rest in read_tsv("distilled-da-pivot.tsv"):
        add(kl, en=en, priority=1)
    for kl, da, *rest in read_tsv("kl-da.tsv"):
        add(kl, da=da, priority=3 if rest and rest[0] == "nalunaarutit-laws" else 2)

    ranked = sorted(pairs.items(), key=lambda item: (item[1]["priority"], len(item[0])))
    rows = [[kl, row["en"], row["da"]] for kl, row in ranked[:max_pairs]]
    path = OUT / "examples.json"
    path.write_text(json.dumps(rows, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("examples", len(rows), "pairs", round(path.stat().st_size / 1e6, 1), "MB")


build_lexicon()
build_examples()
