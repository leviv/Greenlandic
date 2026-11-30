"""Combine all sources into data/parallel/kl-en.tsv and kl-da.tsv, hold out a kl-en test
set (data/parallel/test-kl-en.tsv), and remove test items (exact + near-duplicates) from
training files and data/mono/kl.txt.
Usage: uv run --with pyarrow python -I scripts/build_parallel.py <data_dir>
"""
import json, os, random, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from textutils import norm, is_kl, is_da, is_en

DATA = sys.argv[1]
R = os.path.join(DATA, "raw")
P = os.path.join(DATA, "parallel")
random.seed(13)


def clean(s):
    return norm((s or "").replace("\t", " "))


def opus(corpus, pair, other):
    d = os.path.join(R, "opus", f"{corpus}-{pair}")
    a = open(os.path.join(d, f"{corpus}.{pair}.kl"), encoding="utf-8").read().split("\n")
    b = open(os.path.join(d, f"{corpus}.{pair}.{other}"), encoding="utf-8").read().split("\n")
    for k, o in zip(a, b):
        yield k, o


def tsv(path, want_lang):
    if not os.path.exists(path):
        return
    for line in open(path, encoding="utf-8"):
        f = line.rstrip("\n").split("\t")
        if len(f) >= 4 and f[3] == want_lang:
            yield f[0], f[1]


def smol(kind):
    for fn in (f"{kind}_en_kl.jsonl", f"{kind}_kl_en.jsonl"):
        for line in open(os.path.join(R, "smol", fn), encoding="utf-8"):
            r = json.loads(line)
            trgs = r.get("trgs") or [r.get("trg")]
            for t in trgs:
                if r["sl"] == "en":
                    yield t, r["src"]
                else:
                    yield r["src"], t


def sources(lang):
    if lang == "en":
        # OPUS QED en-kl is excluded: its "kl" side is mislabeled Greek subtitles.
        for c in ("Tatoeba", "Ubuntu", "translatewiki", "wikimedia"):
            yield f"opus-{c.lower()}", opus(c, "en-kl", "en"), {}
        yield "smol-smolsent", smol("smolsent"), {}
        yield "smol-gatitos", smol("gatitos"), {"lexicon": True}
        yield "udhr", tsv(os.path.join(R, "udhr", "pairs.tsv"), "en"), {}
        yield "naalakkersuisut", tsv(os.path.join(R, "naalakkersuisut", "pairs.tsv"), "en"), {}
        yield "inatsisartut", tsv(os.path.join(R, "inatsisartut", "pairs.tsv"), "en"), {"min_words": 3}
        yield "statbank", tsv(os.path.join(R, "statbank", "pairs.tsv"), "en"), {"lexicon": True}
    else:
        for c in ("Tatoeba", "Ubuntu"):
            yield f"opus-{c.lower()}", opus(c, "da-kl", "da"), {}
        yield "udhr", tsv(os.path.join(R, "udhr", "pairs.tsv"), "da"), {}
        yield "naalakkersuisut", tsv(os.path.join(R, "naalakkersuisut", "pairs.tsv"), "da"), {}
        yield "knr", tsv(os.path.join(R, "knr", "pairs.tsv"), "da"), {}
        yield "nalunaarutit-laws", tsv(os.path.join(R, "greenland_laws", "pairs.tsv"), "da"), {}
        yield "inatsisartut", tsv(os.path.join(R, "inatsisartut", "pairs.tsv"), "da"), {"min_words": 3}
        yield "sullissivik", tsv(os.path.join(R, "sullissivik", "pairs.tsv"), "da"), {}
        yield "statbank", tsv(os.path.join(R, "statbank", "pairs.tsv"), "da"), {"lexicon": True}


UI_JUNK = re.compile(r"%[sdbaAeHMmYyuiS0-9]|%\(|\{\{|\}\}|\$\d|<[a-z/]|\\[nt]|^\W*$|_{2,}|\.{4,}")


def keep(k, o, lang, opts):
    if not k or not o or k == o or len(k) > 1500 or len(o) > 1500:
        return False
    if UI_JUNK.search(k) or UI_JUNK.search(o):
        return False
    mw = opts.get("min_words", 1)
    if len(k.split()) < mw or len(o.split()) < mw:
        return False
    if not opts.get("lexicon"):
        if not is_kl(k) or is_kl(o):
            return False
        if lang == "en" and is_da(o) and not is_en(o):
            return False
        if lang == "da" and is_en(o) and not is_da(o):
            return False
        if max(len(k), len(o)) > 25 and not (0.4 <= len(k) / len(o) <= 3.5):
            return False
    elif not re.search(r"[a-z]", k.lower()) or not re.search(r"[a-z]", o.lower()):
        return False
    return True


def key(s):
    return re.sub(r"\W+", "", s.lower())


def collect(lang):
    rows, seen, counts = [], set(), {}
    for name, it, opts in sources(lang):
        n = 0
        for k, o in it:
            k, o = clean(k), clean(o)
            if not keep(k, o, lang, opts):
                continue
            kk = (key(k), key(o))
            if kk in seen:
                continue
            seen.add(kk)
            rows.append((k, o, name))
            n += 1
        counts[name] = n
    return rows, counts


def toks(s):
    return set(re.findall(r"\w+", s.lower()))


def near(a, b):
    ta, tb = toks(a), toks(b)
    if not ta or not tb:
        return False
    return len(ta & tb) / len(ta | tb) >= 0.7


def pick_test(rows, n=300):
    quota = {"smol-smolsent": 190, "udhr": 25, "opus-tatoeba": 20, "naalakkersuisut": 30, "inatsisartut": 15, "opus-wikimedia": 20}
    by = {}
    for r in rows:
        k, o, s = r
        if s not in quota:
            continue
        if len(k.split()) < 3 or len(o.split()) < 4 or not re.search(r"[.!?]$", o):
            continue
        by.setdefault(s, []).append(r)
    test = []
    for s, q in quota.items():
        cand = by.get(s, [])
        random.shuffle(cand)
        test += cand[:q]
    rest = [r for s in by for r in by[s] if r not in test]
    random.shuffle(rest)
    test += rest[: max(0, n - len(test))]
    return test[:n]


class Leak:
    def __init__(self, test):
        self.keys = set()
        self.tok = []
        self.index = {}
        for k, o, _ in test:
            for s in (k, o):
                self.keys.add(key(s))
                t = toks(s)
                self.tok.append(t)
                for w in t:
                    self.index.setdefault(w, set()).add(len(self.tok) - 1)

    def hit(self, s):
        if key(s) in self.keys:
            return True
        t = toks(s)
        if len(t) < 3:
            return False
        cand = {}
        for w in t:
            for i in self.index.get(w, ()):
                cand[i] = cand.get(i, 0) + 1
        for i, c in cand.items():
            if c / len(t | self.tok[i]) >= 0.7:
                return True
        return False


def write(path, rows):
    with open(path, "w", encoding="utf-8") as f:
        for k, o, s in rows:
            f.write(f"{k}\t{o}\t{s}\n")


def main():
    os.makedirs(P, exist_ok=True)
    en, en_counts = collect("en")
    da, da_counts = collect("da")
    test = pick_test(en)
    leak = Leak(test)
    en_tr = [r for r in en if r not in test and not (leak.hit(r[0]) or leak.hit(r[1]))]
    da_tr = [r for r in da if not leak.hit(r[0])]
    write(os.path.join(P, "kl-en.tsv"), en_tr)
    write(os.path.join(P, "kl-da.tsv"), da_tr)
    write(os.path.join(P, "test-kl-en.tsv"), test)
    mono_p = os.path.join(DATA, "mono", "kl.txt")
    mono = [l.rstrip("\n") for l in open(mono_p, encoding="utf-8")]
    mono_kept = [s for s in mono if not leak.hit(s)]
    open(mono_p, "w", encoding="utf-8").write("\n".join(mono_kept) + "\n")

    def per_source(rows):
        c = {}
        for _, _, s in rows:
            c[s] = c.get(s, 0) + 1
        return c

    report = {
        "kl-en": {"total": len(en_tr), "by_source": per_source(en_tr), "accepted_before_split": en_counts},
        "kl-da": {"total": len(da_tr), "by_source": per_source(da_tr), "accepted_before_split": da_counts},
        "test-kl-en": {"total": len(test), "by_source": per_source(test)},
        "mono": {"total": len(mono_kept), "removed_for_test_leakage": len(mono) - len(mono_kept)},
    }
    json.dump(report, open(os.path.join(DATA, "build_report.json"), "w"), indent=1)
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
