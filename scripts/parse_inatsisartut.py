"""Extract and align kl/da and kl/en blocks from crawled ina.gl pages.
Usage: python3 -I scripts/parse_inatsisartut.py <data_dir>
Writes data/raw/inatsisartut/pairs.tsv (kl, other, source, other_lang)."""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from textutils import align_page
from parse_naalakkersuisut import html_blocks

D = os.path.join(sys.argv[1], "raw", "inatsisartut")


def blocks(h):
    m = re.search(r"(?s)<main>.*?(<h1.*?)</main>", h)
    if not m:
        return []
    body = re.sub(r'(?s)<input[^>]*>|<svg.*?</svg>', " ", m.group(1))
    return html_blocks(body)


def main():
    stats = {}
    seen = set()
    with open(os.path.join(D, "pairs.tsv"), "w") as out:
        for fn in sorted(os.listdir(os.path.join(D, "html", "kl"))):
            kb = blocks(open(os.path.join(D, "html", "kl", fn), encoding="utf-8", errors="replace").read())
            for lang in ("da", "en"):
                p = os.path.join(D, "html", lang, fn)
                if not os.path.exists(p):
                    continue
                ob = blocks(open(p, encoding="utf-8", errors="replace").read())
                for a, b, pl in align_page(kb, ob, stats):
                    if pl != lang or (a, b) in seen:
                        continue
                    seen.add((a, b))
                    out.write(f"{a}\t{b}\tinatsisartut\t{lang}\n")
                    stats["pairs_" + lang] = stats.get("pairs_" + lang, 0) + 1
    print(stats)


if __name__ == "__main__":
    main()
