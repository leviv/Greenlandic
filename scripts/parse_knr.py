"""Extract and align kl/da paragraphs from crawled KNR (knr.gl) article pairs.

Usage: python3 -I scripts/parse_knr.py <data_dir>
Writes data/raw/knr/pairs.tsv (kl, other, source, other_lang).
"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from textutils import norm, align_page
from parse_naalakkersuisut import html_blocks

D = os.path.join(sys.argv[1], "raw", "knr")


def blocks(h):
    out = []
    m = re.search(r'(?s)<h1[^>]*>(.*?)</h1>', h)
    if m:
        out.append(norm(re.sub(r"<[^>]+>", " ", m.group(1))))
    m = re.search(r'(?s)<div class="page__manchet">(.*?)</div>', h)
    if m:
        out.append(norm(re.sub(r"<[^>]+>", " ", m.group(1))))
    m = re.search(r'(?s)<div property="schema:text">(.*?)<div class="layout__container', h)
    if m:
        body = m.group(1)
        # Drop embedded "read also" teasers and other entity embeds.
        body = re.sub(r'(?s)<div data-entity-type=.*?</article>\s*</div>', " ", body)
        body = re.sub(r'(?s)<div class="simple-teaser">.*?</div>', " ", body)
        out += html_blocks(body)
    return [x for x in out if x and not x.lower().startswith(("aamma atuaruk", "læs også"))]


def main():
    stats = {}
    kd, dd = os.path.join(D, "html", "kl"), os.path.join(D, "html", "da")
    with open(os.path.join(D, "pairs.tsv"), "w") as out:
        for fn in sorted(os.listdir(kd)):
            dp = os.path.join(dd, fn)
            if not fn.endswith(".html") or not os.path.exists(dp):
                continue
            kb = blocks(open(os.path.join(kd, fn), encoding="utf-8", errors="replace").read())
            db = blocks(open(dp, encoding="utf-8", errors="replace").read())
            for a, b, lang in align_page(kb, db, stats):
                out.write(f"{a}\t{b}\tknr\t{lang}\n")
                stats["pairs"] = stats.get("pairs", 0) + 1
    print(stats)


if __name__ == "__main__":
    main()
