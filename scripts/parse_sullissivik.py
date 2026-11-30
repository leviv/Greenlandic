"""Extract and align kl/da blocks from crawled sullissivik.gl pages.
Usage: python3 -I scripts/parse_sullissivik.py <data_dir>
Writes data/raw/sullissivik/pairs.tsv (kl, other, source, other_lang)."""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from textutils import align_page
from parse_naalakkersuisut import html_blocks

D = os.path.join(sys.argv[1], "raw", "sullissivik")


def blocks(h):
    i = h.find('id="textcontent"')
    if i < 0:
        return []
    j = h.find("<footer", i)
    body = h[i:j if j > 0 else len(h)]
    body = re.sub(r'(?s)<div class="martha-skip.*?</a>\s*</div>|<svg.*?</svg>|<button[^>]*>|</button>', "\n", body)
    return html_blocks(body)


def main():
    stats = {}
    kd, dd = os.path.join(D, "html", "kl-GL"), os.path.join(D, "html", "da")
    with open(os.path.join(D, "pairs.tsv"), "w") as out:
        for fn in sorted(os.listdir(kd)):
            dp = os.path.join(dd, fn)
            if not os.path.exists(dp):
                continue
            kb = blocks(open(os.path.join(kd, fn), encoding="utf-8", errors="replace").read())
            db = blocks(open(dp, encoding="utf-8", errors="replace").read())
            for a, b, lang in align_page(kb, db, stats):
                out.write(f"{a}\t{b}\tsullissivik\t{lang}\n")
                stats["pairs_" + lang] = stats.get("pairs_" + lang, 0) + 1
    print(stats)


if __name__ == "__main__":
    main()
