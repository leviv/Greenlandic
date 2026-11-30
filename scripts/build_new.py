"""Append-only update: collect all sources again and write only pairs that are NOT already
in data/parallel/kl-{en,da}.tsv or test-kl-en.tsv (and are not near-duplicates of test
items) to data/parallel/kl-{en,da}.new.tsv. New mono sentences (not in mono/kl.txt and not
leaking test items) go to data/mono/kl.new.txt. Existing files are never modified.
Usage: uv run --with pyarrow python -I scripts/build_new.py <data_dir> <mono_candidates_txt>
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_parallel as B

DATA = sys.argv[1]
P = os.path.join(DATA, "parallel")


def read_tsv(path):
    rows = []
    for line in open(path, encoding="utf-8"):
        f = line.rstrip("\n").split("\t")
        if len(f) >= 3:
            rows.append((f[0], f[1], f[2]))
    return rows


def main():
    test = read_tsv(os.path.join(P, "test-kl-en.tsv"))
    leak = B.Leak(test)
    report = {}
    for lang in ("en", "da"):
        existing = read_tsv(os.path.join(P, f"kl-{lang}.tsv"))
        have = {(B.key(k), B.key(o)) for k, o, _ in existing}
        if lang == "en":
            have |= {(B.key(k), B.key(o)) for k, o, _ in test}
        rows, _ = B.collect(lang)
        new = []
        for k, o, s in rows:
            if (B.key(k), B.key(o)) in have:
                continue
            if leak.hit(k) or (lang == "en" and leak.hit(o)):
                continue
            new.append((k, o, s))
        B.write(os.path.join(P, f"kl-{lang}.new.tsv"), new)
        c = {}
        for _, _, s in new:
            c[s] = c.get(s, 0) + 1
        report[f"kl-{lang}.new"] = {"total": len(new), "by_source": c}
        report[f"kl-{lang}"] = {"total": len(existing)}
    report["test-kl-en"] = {"total": len(test)}
    old = {B.key(l.rstrip("\n")) for l in open(os.path.join(DATA, "mono", "kl.txt"), encoding="utf-8")}
    n = 0
    with open(os.path.join(DATA, "mono", "kl.new.txt"), "w", encoding="utf-8") as out:
        for l in open(sys.argv[2], encoding="utf-8"):
            s = l.rstrip("\n")
            if B.key(s) in old or leak.hit(s):
                continue
            out.write(s + "\n")
            n += 1
    report["mono/kl.new"] = {"total": n}
    report["mono/kl"] = {"total": len(old)}
    json.dump(report, open(os.path.join(DATA, "build_new_report.json"), "w"), indent=1)
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
