"""Write data/CORPORA.md from data/build_report.json and data/mono/kl.counts.json.
Usage: python3 -I scripts/write_corpora_md.py <data_dir>"""
import json, os, sys

DATA = sys.argv[1]
P = os.path.join(DATA, "parallel")


def count(path):
    c = {}
    if not os.path.exists(path):
        return 0, c
    n = 0
    for line in open(path, encoding="utf-8"):
        f = line.rstrip("\n").split("\t")
        c[f[2]] = c.get(f[2], 0) + 1
        n += 1
    return n, c


def lines(path):
    return sum(1 for _ in open(path, encoding="utf-8")) if os.path.exists(path) else 0


rep = {}
for name in ("kl-en", "kl-da", "kl-en.new", "kl-da.new", "test-kl-en"):
    n, c = count(os.path.join(P, name + ".tsv"))
    rep[name] = {"total": n, "by_source": c}
rep["mono"] = {"total": lines(os.path.join(DATA, "mono", "kl.txt")), "new": lines(os.path.join(DATA, "mono", "kl.new.txt"))}
old_build = json.load(open(os.path.join(DATA, "build_report.json")))
rep["mono"]["removed_for_test_leakage"] = old_build["mono"]["removed_for_test_leakage"]
mono = json.load(open(os.path.join(DATA, "mono", "kl.txt.counts.json")))
mono_new_cand = os.path.join(DATA, "mono", "kl.new.candidates.txt.counts.json")
mono_all = json.load(open(mono_new_cand)) if os.path.exists(mono_new_cand) else {}

SRC = {
    "naalakkersuisut": ("Government of Greenland news/press releases, kl-GL and da versions of the same Sitecore item, paragraph/sentence aligned", "https://naalakkersuisut.gl/Nyheder", "No explicit licence; official government publications. Check before redistribution."),
    "knr": ("KNR (national broadcaster) news, kl article + hreflang-linked da translation, paragraph/sentence aligned (partial crawl, newest articles only)", "https://knr.gl/kl/nutaarsiassat", "Copyright KNR, no open licence. Research/internal use only unless KNR grants permission."),
    "nalunaarutit-laws": ("Greenland laws/executive orders (nalunaarutit.gl), kl and da sections paired by instrument + section number, paragraph aligned. Via HF dataset endomorphosis/ipfs_greenland_laws", "https://huggingface.co/datasets/endomorphosis/ipfs_greenland_laws", "Dataset licence 'other' (greenland-official-source-terms; no explicit open licence on nalunaarutit.gl). Statutes are generally exempt from copyright under Danish/Greenlandic copyright law §9."),
    "sullissivik": ("Public citizen-services portal, kl-GL and da versions from its sitemap, block aligned", "https://www.sullissivik.gl/sitemap.xml", "No explicit licence; public-sector content. Check before redistribution."),
    "inatsisartut": ("Parliament of Greenland website, kl pages + linked DANSK/ENGLISH versions (HTML only, no PDFs), block aligned (partial BFS crawl)", "https://ina.gl/", "No explicit licence; public-sector content. Check before redistribution."),
    "statbank": ("Statistics Greenland Statbank PxWeb API folder/table titles and variable/value labels in kl/da/en, paired by id (short labels, lexicon-like)", "https://bank.stat.gl/api/v1/kl/Greenland", "Statistics Greenland terms (free reuse with attribution)."),
    "udhr": ("Universal Declaration of Human Rights, kl vs en/da aligned per article", "https://github.com/eric-muller/udhr (udhr_kal/eng/dan.xml)", "UDHR text is free to reproduce (OHCHR)."),
    "smol-smolsent": ("Google SMOL: SmolSent en<->kl professionally translated sentences", "https://huggingface.co/datasets/google/smol (smolsent/en_kl, kl_en)", "CC BY 4.0"),
    "smol-gatitos": ("Google SMOL: GATITOS en<->kl word/phrase lexicon (short entries)", "https://huggingface.co/datasets/google/smol (gatitos/en_kl, kl_en)", "CC BY 4.0"),
    "opus-tatoeba": ("Tatoeba via OPUS (moses)", "https://object.pouta.csc.fi/OPUS-Tatoeba/v2026-07-08/moses/", "CC BY 2.0 FR"),
    "opus-ubuntu": ("Ubuntu localization via OPUS (moses); UI strings, filtered", "https://object.pouta.csc.fi/OPUS-Ubuntu/v14.10/moses/", "Same as original Launchpad sources (mostly GPL/BSD-style)"),
    "opus-translatewiki": ("translatewiki.net via OPUS (moses); MediaWiki UI strings", "https://object.pouta.csc.fi/OPUS-translatewiki/v2026-07-01/moses/en-kl.txt.zip", "CC BY 3.0"),
    "opus-wikimedia": ("Wikimedia content translation via OPUS (moses)", "https://object.pouta.csc.fi/OPUS-wikimedia/v20260327/moses/en-kl.txt.zip", "CC BY-SA 4.0"),
}
MONO = {
    "fineweb2": ("FineWeb-2 kal_Latn (Common Crawl, filtered)", "https://huggingface.co/datasets/HuggingFaceFW/fineweb-2 (data/kal_Latn/train)", "ODC-By 1.0 (+ Common Crawl terms)"),
    "glotcc": ("GlotCC-V1 kal-Latn (Common Crawl)", "https://huggingface.co/datasets/cis-lmu/GlotCC-V1 (v1.0/kal-Latn)", "CC0 for the dataset (underlying web text: original rights)"),
    "leipzig": ("Leipzig Corpora Collection kal_newscrawl_2011_30K (sentences from knr.gl)", "https://downloads.wortschatz-leipzig.de/corpora/kal_newscrawl_2011_30K.tar.gz", "Leipzig Corpora Collection terms (CC BY 4.0)"),
    "wikipedia": ("Greenlandic Wikipedia snapshot 2023-11-01 (kl.wikipedia is closed now; live dumps contain 1 article)", "https://huggingface.co/datasets/wikimedia/wikipedia (20231101.kl)", "CC BY-SA 4.0 / GFDL"),
}

L = []
L.append("# Greenlandic (kl) corpora\n")
L.append("Built by `scripts/` (crawl_*.py, parse_*.py, extract_*.py, build_mono.py, build_parallel.py, write_corpora_md.py). Raw downloads live in `data/raw/<source>/`. All text is whitespace-normalized (NFC), deduplicated, and tab-free.\n")
L.append("## Output files\n")
L.append("| File | Lines | Format |\n|---|---:|---|")
L.append(f"| `parallel/kl-en.tsv` | {rep['kl-en']['total']} | kl \\t en \\t source |")
L.append(f"| `parallel/kl-da.tsv` | {rep['kl-da']['total']} | kl \\t da \\t source |")
L.append(f"| `parallel/test-kl-en.tsv` | {rep['test-kl-en']['total']} | kl \\t en \\t source (held out) |")
L.append(f"| `parallel/kl-en.new.tsv` | {rep['kl-en.new']['total']} | new pairs from crawls that finished after kl-en.tsv was frozen (disjoint from kl-en.tsv and test) |")
L.append(f"| `parallel/kl-da.new.tsv` | {rep['kl-da.new']['total']} | new pairs, disjoint from kl-da.tsv, test-leak filtered |")
L.append(f"| `mono/kl.txt` | {rep['mono']['total']} | one kl sentence per line |")
L.append(f"| `mono/kl.new.txt` | {rep['mono']['new']} | new kl sentences not in kl.txt (from later crawls) |\n")
L.append("`kl-*.tsv`, `test-kl-en.tsv` and `mono/kl.txt` were frozen at the first build (in use for experiments); later crawl output only goes to the `.new` files. Use `cat kl-da.tsv kl-da.new.tsv` for the full set. Note: the frozen kl-en.tsv contains 13 `opus-qed` rows (junk; QED's kl side is mislabeled Greek) — drop that source.\n")
for pair in ("kl-en", "kl-da", "kl-en.new", "kl-da.new"):
    L.append(f"## {pair} by source\n")
    L.append("| Source | Pairs | What | URL | Licence |\n|---|---:|---|---|---|")
    for s, n in sorted(rep[pair]["by_source"].items(), key=lambda x: -x[1]):
        d, u, lic = SRC.get(s, ("(junk, see note)", "https://object.pouta.csc.fi/OPUS-QED/v2.0a/moses/en-kl.txt.zip", "QED: research only")) if s == "opus-qed" else SRC.get(s, ("", "", ""))
        L.append(f"| {s} | {n} | {d} | {u} | {lic} |")
    L.append("")
L.append("## Test set (`parallel/test-kl-en.tsv`)\n")
L.append("300 kl-en pairs sampled with per-source quotas from full-sentence sources only (no Ubuntu, translatewiki, GATITOS or Statbank labels); kl >= 3 words, en >= 4 words ending in . ! or ?. By source: " + ", ".join(f"{k} {v}" for k, v in rep["test-kl-en"]["by_source"].items()) + ".")
L.append("Every test kl and en string, plus near-duplicates (token Jaccard >= 0.7), was removed from kl-en.tsv; test kl strings were also removed from kl-da.tsv and mono/kl.txt (" + str(rep["mono"]["removed_for_test_leakage"]) + " mono lines) to avoid leakage. Note: SmolSent is the largest clean kl-en sentence source, so the test set takes a sizable share of it.\n")
L.append("## mono/kl.txt by source (sentences contributed, in build order, before test-leak removal)\n")
L.append("Counts for the frozen kl.txt; kl.new.txt adds sentences from sources crawled later (mainly sullissivik, more naalakkersuisut/KNR/ina.gl).\n")
L.append("| Source | Sentences | What | URL | Licence |\n|---|---:|---|---|---|")
for s, n in mono.items():
    d, u, lic = MONO.get(s) or SRC.get(s, ("kl side of the parallel source", "", ""))
    if s in SRC:
        d = "kl side of the aligned parallel source"
    L.append(f"| {s} | {n} | {d} | {u} | {lic} |")
L.append("\nFilters: sentence split, >= 3 words, no URLs/e-mails, >= 60% letters, heuristic kl language check (`scripts/textutils.py::is_kl`: Greenlandic morphology cues — q, long vowels, common suffixes — and few Danish/English stop words; Danish/English lines and pre-1973 orthography lines are mostly rejected).\n")
L.append("## Alignment method (web sources)\n")
L.append("Same document in two languages → text blocks (title, lead, paragraphs, list items) → 1:1 by order when block counts match, else a Gale-Church-style length DP (1-1, 1-2, 2-1, skips; expected kl/da char ratio 1.35). Pages whose median alignment cost is high are dropped; pairs with char-length ratio outside 0.65–2.6 are dropped; aligned paragraphs are further split into sentence pairs when sentence counts match (or a confident sentence DP covers >= 60%). Pages whose 'kl' version is really Danish (Sitecore fallback) are skipped.\n")
L.append("## Known issues / failures\n")
for x in [
    "OPUS QED en-kl: the 'kl' side is mislabeled Greek (Turkish TV subtitles); excluded entirely.",
    "kl.wikipedia.org was closed: current dumps contain only the front page, so the 2023-11-01 HF snapshot is used (its articles include low-quality/machine-translated text).",
    "ebible.org has no Greenlandic Bible; no openly licensed kl Bible found (Bible Society 2000 text and JW.org NWT are copyrighted). No Bible data included.",
    "naalakkersuisut.gl has no English news (sc_lang=en errors); its pairs are kl-da only.",
    "facebook/bouquet has kal_Latn-eng/deu benchmark data (CC BY 4.0) but is gated on Hugging Face (requires accepting terms with an account) — not downloaded; a good extra eval set if you accept the terms.",
    "AmericasNLP 2024 kl-da KNR benchmark and Jones (2022) web-crawled kl-da data: no public download link found.",
    "KNR and ina.gl crawls are partial (time-limited, newest first); re-run the crawl scripts to extend (they resume).",
    "Statbank and GATITOS entries are short labels/lexicon entries; filter by source if you need sentences only.",
]:
    L.append("- " + x)
open(os.path.join(DATA, "CORPORA.md"), "w").write("\n".join(L) + "\n")
print("wrote CORPORA.md")
