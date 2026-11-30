"""Align UDHR kl with en and da by XML structure (titles, paragraphs, list items in order).
Usage: python3 -I scripts/extract_udhr.py <data_dir>
Writes data/raw/udhr/pairs.tsv (kl, other, source, other_lang)."""
import os, sys
import xml.etree.ElementTree as ET
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from textutils import norm

D = os.path.join(sys.argv[1], "raw", "udhr")
NS = "{http://efele.net/udhr}"


def units(path):
    """Map section key -> list of text units (titles/paras) in document order."""
    root = ET.parse(path).getroot()
    out = {}
    for i, sec in enumerate([root.find(NS + "preamble")] + root.findall(NS + "article")):
        if sec is None:
            continue
        key = "preamble" if sec.tag.endswith("preamble") else sec.get("number")
        out[key] = [norm("".join(e.itertext())) for e in sec.iter() if e.tag in (NS + "title", NS + "para")]
    t = root.find(NS + "title")
    out["_title"] = [norm("".join(t.itertext()))] if t is not None else []
    return out


kl = units(os.path.join(D, "kal.xml"))
with open(os.path.join(D, "pairs.tsv"), "w") as f:
    for lang, fn in (("en", "eng.xml"), ("da", "dan.xml")):
        o = units(os.path.join(D, fn))
        n = 0
        for k, ku in kl.items():
            ou = o.get(k, [])
            if len(ku) != len(ou):
                continue
            for a, b in zip(ku, ou):
                if a and b:
                    f.write(f"{a}\t{b}\tudhr\t{lang}\n")
                    n += 1
        print(lang, "pairs", n)
