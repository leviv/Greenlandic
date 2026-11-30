"""Extract and align kl/da paragraphs from crawled naalakkersuisut.gl news pages.

Usage: python3 -I scripts/parse_naalakkersuisut.py <data_dir>
Writes data/raw/naalakkersuisut/pairs.tsv (kl, other, source, other_lang).
"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from textutils import norm, align_page

D = os.path.join(sys.argv[1], "raw", "naalakkersuisut")
BLOCK_TAGS = re.compile(r"(?is)</?(p|li|h[1-6]|div|tr|td|blockquote|ul|ol|table)\b[^>]*>|<br\s*/?>\s*(<br\s*/?>)+")


def html_blocks(body):
    body = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", body)
    body = BLOCK_TAGS.sub("\n", body)
    body = re.sub(r"<br\s*/?>", " ", body)
    body = re.sub(r"<[^>]+>", " ", body)
    return [t for t in (norm(x) for x in body.split("\n")) if len(t) >= 2]


def blocks(htmltext):
    m = re.search(r'(?s)<h1[^>]*>(.*?)</h1>', htmltext)
    title = norm(re.sub(r"<[^>]+>", " ", m.group(1))) if m else ""
    m2 = re.search(r'(?s)</h1>\s*<p class="pb-5 text-lg">(.*?)</p>', htmltext)
    lead = norm(re.sub(r"<[^>]+>", " ", m2.group(1))) if m2 else ""
    out = [x for x in (title, lead) if x]
    for body in re.findall(r'(?s)<div class="[^"]*richtext-editor[^"]*">(.*?)</div>\s*</section>', htmltext):
        out += html_blocks(body)
    return out


def main():
    kd, dd = os.path.join(D, "html", "kl-GL"), os.path.join(D, "html", "da")
    stats = {}
    with open(os.path.join(D, "pairs.tsv"), "w") as out:
        for fn in sorted(os.listdir(kd)):
            dp = os.path.join(dd, fn)
            if not fn.endswith(".html") or not os.path.exists(dp):
                continue
            kb = blocks(open(os.path.join(kd, fn), encoding="utf-8", errors="replace").read())
            db = blocks(open(dp, encoding="utf-8", errors="replace").read())
            for a, b, lang in align_page(kb, db, stats):
                out.write(f"{a}\t{b}\tnaalakkersuisut\t{lang}\n")
                stats["pairs"] = stats.get("pairs", 0) + 1
    print(stats)


if __name__ == "__main__":
    main()
