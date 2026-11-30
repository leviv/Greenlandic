"""Build data/mono/kl.txt: Greenlandic sentences from Leipzig, Wikipedia (HF snapshot),
FineWeb-2, GlotCC and the kl side of the aligned parallel sources. Sentence-split,
whitespace-normalized, >=3 words, language-checked with textutils.is_kl, deduplicated.
Usage: uv run --with pyarrow python -I scripts/build_mono.py <data_dir> [out_path]
Prints per-source counts (sentences contributed first, in source order).
"""
import glob, os, re, sys, json
import pyarrow.parquet as pq
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from textutils import norm, is_kl, split_sentences

DATA = sys.argv[1]
R = os.path.join(DATA, "raw")
URL = re.compile(r"https?://|www\.|@\w+\.")


def from_docs(texts):
    for t in texts:
        for line in (t or "").split("\n"):
            line = norm(line)
            if len(line) < 10:
                continue
            for s in split_sentences(line):
                yield s


def sources():
    yield "leipzig", (l.split("\t", 1)[1] for l in open(os.path.join(R, "leipzig", "kal_newscrawl_2011_30K-sentences.txt"), encoding="utf-8"))
    yield "wikipedia", from_docs(pq.read_table(os.path.join(R, "klwiki", "hf_20231101_kl.parquet"), columns=["text"]).column("text").to_pylist())
    for name, sub in (("naalakkersuisut", "naalakkersuisut"), ("knr", "knr"), ("nalunaarutit-laws", "greenland_laws"), ("inatsisartut", "inatsisartut"), ("sullissivik", "sullissivik")):
        p = os.path.join(R, sub, "pairs.tsv")
        if os.path.exists(p):
            yield name, (l.split("\t", 1)[0] for l in open(p, encoding="utf-8"))
    for f in sorted(glob.glob(os.path.join(R, "fineweb2", "*.parquet"))):
        yield "fineweb2", from_docs(pq.read_table(f, columns=["text"]).column("text").to_pylist())
    yield "glotcc", from_docs(pq.read_table(os.path.join(R, "glotcc", "kal-Latn_0.parquet"), columns=["content"]).column("content").to_pylist())


def main():
    seen = set()
    counts = {}
    os.makedirs(os.path.join(DATA, "mono"), exist_ok=True)
    out_path = sys.argv[2] if len(sys.argv) > 2 else os.path.join(DATA, "mono", "kl.txt")
    with open(out_path, "w", encoding="utf-8") as out:
        for name, it in sources():
            n = 0
            for s in it:
                s = norm(s)
                if len(s.split()) < 3 or len(s) > 1000 or URL.search(s):
                    continue
                if sum(ch.isalpha() for ch in s) < 0.6 * len(s):
                    continue
                key = re.sub(r"\W+", "", s.lower())
                if key in seen or not is_kl(s, min_words=3):
                    continue
                seen.add(key)
                out.write(s + "\n")
                n += 1
            counts[name] = counts.get(name, 0) + n
            print(name, counts[name], flush=True)
    json.dump(counts, open(out_path + ".counts.json", "w"), indent=1)
    print("total", sum(counts.values()))


if __name__ == "__main__":
    main()
