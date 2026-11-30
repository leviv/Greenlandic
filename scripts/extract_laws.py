"""Align kl/da law sections from the endomorphosis/ipfs_greenland_laws HF dataset
(nalunaarutit.gl). Pairs sections by (instrument key, article number), then aligns
paragraphs inside each section.
Usage: uv run --with pyarrow python -I scripts/extract_laws.py <data_dir>
"""
import os, re, sys
import pyarrow.parquet as pq
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from textutils import norm, align_page

D = os.path.join(sys.argv[1], "raw", "greenland_laws")


def paras(t):
    return [norm(x) for x in re.split(r"\n\s*\n", t or "") if norm(x)]


def main():
    rows = pq.read_table(os.path.join(D, "articles-00001.parquet"), columns=["law_id", "article_number", "text", "language"]).to_pylist()
    by = {}
    for r in rows:
        key = re.sub(r"-(da|kl)$", "", r["law_id"])
        by.setdefault((key, r["article_number"]), {})[r["language"]] = r["text"]
    laws = pq.read_table(os.path.join(D, "laws-00001.parquet"), columns=["id", "title", "language"]).to_pylist()
    titles = {}
    for r in laws:
        titles.setdefault(re.sub(r"-(da|kl)$", "", r["id"]), {})[r["language"]] = r["title"]
    stats = {}
    with open(os.path.join(D, "pairs.tsv"), "w") as out:
        for k, v in titles.items():
            if "kl" in v and "da" in v:
                for a, b, lang in align_page([norm(v["kl"])], [norm(v["da"])], stats):
                    out.write(f"{a}\t{b}\tnalunaarutit-laws\t{lang}\n")
        for k, v in by.items():
            if "kl" not in v or "da" not in v:
                continue
            for a, b, lang in align_page(paras(v["kl"]), paras(v["da"]), stats):
                out.write(f"{a}\t{b}\tnalunaarutit-laws\t{lang}\n")
                stats["pairs"] = stats.get("pairs", 0) + 1
    print(stats)


if __name__ == "__main__":
    main()
