# Greenlandic (kl) corpora

Built by `scripts/` (crawl_*.py, parse_*.py, extract_*.py, build_mono.py, build_parallel.py, write_corpora_md.py). Raw downloads live in `data/raw/<source>/`. All text is whitespace-normalized (NFC), deduplicated, and tab-free.

## Output files

| File | Lines | Format |
|---|---:|---|
| `parallel/kl-en.tsv` | 8745 | kl \t en \t source |
| `parallel/kl-da.tsv` | 90176 | kl \t da \t source |
| `parallel/test-kl-en.tsv` | 300 | kl \t en \t source (held out) |
| `parallel/kl-en.new.tsv` | 5007 | new pairs from crawls that finished after kl-en.tsv was frozen (disjoint from kl-en.tsv and test) |
| `parallel/kl-da.new.tsv` | 57183 | new pairs, disjoint from kl-da.tsv, test-leak filtered |
| `mono/kl.txt` | 1034309 | one kl sentence per line |
| `mono/kl.new.txt` | 37677 | new kl sentences not in kl.txt (from later crawls) |

`kl-*.tsv`, `test-kl-en.tsv` and `mono/kl.txt` were frozen at the first build (in use for experiments); later crawl output only goes to the `.new` files. Use `cat kl-da.tsv kl-da.new.tsv` for the full set. Note: the frozen kl-en.tsv contains 13 `opus-qed` rows (junk; QED's kl side is mislabeled Greek) — drop that source.

## kl-en by source

| Source | Pairs | What | URL | Licence |
|---|---:|---|---|---|
| smol-gatitos | 7784 | Google SMOL: GATITOS en<->kl word/phrase lexicon (short entries) | https://huggingface.co/datasets/google/smol (gatitos/en_kl, kl_en) | CC BY 4.0 |
| smol-smolsent | 574 | Google SMOL: SmolSent en<->kl professionally translated sentences | https://huggingface.co/datasets/google/smol (smolsent/en_kl, kl_en) | CC BY 4.0 |
| opus-translatewiki | 168 | translatewiki.net via OPUS (moses); MediaWiki UI strings | https://object.pouta.csc.fi/OPUS-translatewiki/v2026-07-01/moses/en-kl.txt.zip | CC BY 3.0 |
| opus-ubuntu | 90 | Ubuntu localization via OPUS (moses); UI strings, filtered | https://object.pouta.csc.fi/OPUS-Ubuntu/v14.10/moses/ | Same as original Launchpad sources (mostly GPL/BSD-style) |
| udhr | 53 | Universal Declaration of Human Rights, kl vs en/da aligned per article | https://github.com/eric-muller/udhr (udhr_kal/eng/dan.xml) | UDHR text is free to reproduce (OHCHR). |
| inatsisartut | 28 | Parliament of Greenland website, kl pages + linked DANSK/ENGLISH versions (HTML only, no PDFs), block aligned (partial BFS crawl) | https://ina.gl/ | No explicit licence; public-sector content. Check before redistribution. |
| opus-tatoeba | 24 | Tatoeba via OPUS (moses) | https://object.pouta.csc.fi/OPUS-Tatoeba/v2026-07-08/moses/ | CC BY 2.0 FR |
| opus-qed | 13 | (junk, see note) | https://object.pouta.csc.fi/OPUS-QED/v2.0a/moses/en-kl.txt.zip | QED: research only |
| opus-wikimedia | 11 | Wikimedia content translation via OPUS (moses) | https://object.pouta.csc.fi/OPUS-wikimedia/v20260327/moses/en-kl.txt.zip | CC BY-SA 4.0 |

## kl-da by source

| Source | Pairs | What | URL | Licence |
|---|---:|---|---|---|
| nalunaarutit-laws | 84714 | Greenland laws/executive orders (nalunaarutit.gl), kl and da sections paired by instrument + section number, paragraph aligned. Via HF dataset endomorphosis/ipfs_greenland_laws | https://huggingface.co/datasets/endomorphosis/ipfs_greenland_laws | Dataset licence 'other' (greenland-official-source-terms; no explicit open licence on nalunaarutit.gl). Statutes are generally exempt from copyright under Danish/Greenlandic copyright law §9. |
| naalakkersuisut | 3265 | Government of Greenland news/press releases, kl-GL and da versions of the same Sitecore item, paragraph/sentence aligned | https://naalakkersuisut.gl/Nyheder | No explicit licence; official government publications. Check before redistribution. |
| knr | 1349 | KNR (national broadcaster) news, kl article + hreflang-linked da translation, paragraph/sentence aligned (partial crawl, newest articles only) | https://knr.gl/kl/nutaarsiassat | Copyright KNR, no open licence. Research/internal use only unless KNR grants permission. |
| inatsisartut | 673 | Parliament of Greenland website, kl pages + linked DANSK/ENGLISH versions (HTML only, no PDFs), block aligned (partial BFS crawl) | https://ina.gl/ | No explicit licence; public-sector content. Check before redistribution. |
| opus-ubuntu | 100 | Ubuntu localization via OPUS (moses); UI strings, filtered | https://object.pouta.csc.fi/OPUS-Ubuntu/v14.10/moses/ | Same as original Launchpad sources (mostly GPL/BSD-style) |
| udhr | 52 | Universal Declaration of Human Rights, kl vs en/da aligned per article | https://github.com/eric-muller/udhr (udhr_kal/eng/dan.xml) | UDHR text is free to reproduce (OHCHR). |
| opus-tatoeba | 23 | Tatoeba via OPUS (moses) | https://object.pouta.csc.fi/OPUS-Tatoeba/v2026-07-08/moses/ | CC BY 2.0 FR |

## kl-en.new by source

| Source | Pairs | What | URL | Licence |
|---|---:|---|---|---|
| statbank | 4940 | Statistics Greenland Statbank PxWeb API folder/table titles and variable/value labels in kl/da/en, paired by id (short labels, lexicon-like) | https://bank.stat.gl/api/v1/kl/Greenland | Statistics Greenland terms (free reuse with attribution). |
| smol-smolsent | 49 | Google SMOL: SmolSent en<->kl professionally translated sentences | https://huggingface.co/datasets/google/smol (smolsent/en_kl, kl_en) | CC BY 4.0 |
| opus-ubuntu | 8 | Ubuntu localization via OPUS (moses); UI strings, filtered | https://object.pouta.csc.fi/OPUS-Ubuntu/v14.10/moses/ | Same as original Launchpad sources (mostly GPL/BSD-style) |
| inatsisartut | 5 | Parliament of Greenland website, kl pages + linked DANSK/ENGLISH versions (HTML only, no PDFs), block aligned (partial BFS crawl) | https://ina.gl/ | No explicit licence; public-sector content. Check before redistribution. |
| opus-translatewiki | 2 | translatewiki.net via OPUS (moses); MediaWiki UI strings | https://object.pouta.csc.fi/OPUS-translatewiki/v2026-07-01/moses/en-kl.txt.zip | CC BY 3.0 |
| opus-wikimedia | 2 | Wikimedia content translation via OPUS (moses) | https://object.pouta.csc.fi/OPUS-wikimedia/v20260327/moses/en-kl.txt.zip | CC BY-SA 4.0 |
| opus-tatoeba | 1 | Tatoeba via OPUS (moses) | https://object.pouta.csc.fi/OPUS-Tatoeba/v2026-07-08/moses/ | CC BY 2.0 FR |

## kl-da.new by source

| Source | Pairs | What | URL | Licence |
|---|---:|---|---|---|
| sullissivik | 18489 | Public citizen-services portal, kl-GL and da versions from its sitemap, block aligned | https://www.sullissivik.gl/sitemap.xml | No explicit licence; public-sector content. Check before redistribution. |
| naalakkersuisut | 13219 | Government of Greenland news/press releases, kl-GL and da versions of the same Sitecore item, paragraph/sentence aligned | https://naalakkersuisut.gl/Nyheder | No explicit licence; official government publications. Check before redistribution. |
| knr | 11968 | KNR (national broadcaster) news, kl article + hreflang-linked da translation, paragraph/sentence aligned (partial crawl, newest articles only) | https://knr.gl/kl/nutaarsiassat | Copyright KNR, no open licence. Research/internal use only unless KNR grants permission. |
| inatsisartut | 8080 | Parliament of Greenland website, kl pages + linked DANSK/ENGLISH versions (HTML only, no PDFs), block aligned (partial BFS crawl) | https://ina.gl/ | No explicit licence; public-sector content. Check before redistribution. |
| statbank | 4364 | Statistics Greenland Statbank PxWeb API folder/table titles and variable/value labels in kl/da/en, paired by id (short labels, lexicon-like) | https://bank.stat.gl/api/v1/kl/Greenland | Statistics Greenland terms (free reuse with attribution). |
| nalunaarutit-laws | 1059 | Greenland laws/executive orders (nalunaarutit.gl), kl and da sections paired by instrument + section number, paragraph aligned. Via HF dataset endomorphosis/ipfs_greenland_laws | https://huggingface.co/datasets/endomorphosis/ipfs_greenland_laws | Dataset licence 'other' (greenland-official-source-terms; no explicit open licence on nalunaarutit.gl). Statutes are generally exempt from copyright under Danish/Greenlandic copyright law §9. |
| opus-ubuntu | 3 | Ubuntu localization via OPUS (moses); UI strings, filtered | https://object.pouta.csc.fi/OPUS-Ubuntu/v14.10/moses/ | Same as original Launchpad sources (mostly GPL/BSD-style) |
| udhr | 1 | Universal Declaration of Human Rights, kl vs en/da aligned per article | https://github.com/eric-muller/udhr (udhr_kal/eng/dan.xml) | UDHR text is free to reproduce (OHCHR). |

## Test set (`parallel/test-kl-en.tsv`)

300 kl-en pairs sampled with per-source quotas from full-sentence sources only (no Ubuntu, translatewiki, GATITOS or Statbank labels); kl >= 3 words, en >= 4 words ending in . ! or ?. By source: smol-smolsent 234, udhr 27, opus-tatoeba 9, inatsisartut 9, opus-wikimedia 21.
Every test kl and en string, plus near-duplicates (token Jaccard >= 0.7), was removed from kl-en.tsv; test kl strings were also removed from kl-da.tsv and mono/kl.txt (49 mono lines) to avoid leakage. Note: SmolSent is the largest clean kl-en sentence source, so the test set takes a sizable share of it.

## mono/kl.txt by source (sentences contributed, in build order, before test-leak removal)

Counts for the frozen kl.txt; kl.new.txt adds sentences from sources crawled later (mainly sullissivik, more naalakkersuisut/KNR/ina.gl).

| Source | Sentences | What | URL | Licence |
|---|---:|---|---|---|
| leipzig | 22627 | Leipzig Corpora Collection kal_newscrawl_2011_30K (sentences from knr.gl) | https://downloads.wortschatz-leipzig.de/corpora/kal_newscrawl_2011_30K.tar.gz | Leipzig Corpora Collection terms (CC BY 4.0) |
| wikipedia | 2153 | Greenlandic Wikipedia snapshot 2023-11-01 (kl.wikipedia is closed now; live dumps contain 1 article) | https://huggingface.co/datasets/wikimedia/wikipedia (20231101.kl) | CC BY-SA 4.0 / GFDL |
| naalakkersuisut | 3102 | kl side of the aligned parallel source | https://naalakkersuisut.gl/Nyheder | No explicit licence; official government publications. Check before redistribution. |
| knr | 1291 | kl side of the aligned parallel source | https://knr.gl/kl/nutaarsiassat | Copyright KNR, no open licence. Research/internal use only unless KNR grants permission. |
| nalunaarutit-laws | 79651 | kl side of the aligned parallel source | https://huggingface.co/datasets/endomorphosis/ipfs_greenland_laws | Dataset licence 'other' (greenland-official-source-terms; no explicit open licence on nalunaarutit.gl). Statutes are generally exempt from copyright under Danish/Greenlandic copyright law §9. |
| fineweb2 | 857417 | FineWeb-2 kal_Latn (Common Crawl, filtered) | https://huggingface.co/datasets/HuggingFaceFW/fineweb-2 (data/kal_Latn/train) | ODC-By 1.0 (+ Common Crawl terms) |
| glotcc | 68117 | GlotCC-V1 kal-Latn (Common Crawl) | https://huggingface.co/datasets/cis-lmu/GlotCC-V1 (v1.0/kal-Latn) | CC0 for the dataset (underlying web text: original rights) |

Filters: sentence split, >= 3 words, no URLs/e-mails, >= 60% letters, heuristic kl language check (`scripts/textutils.py::is_kl`: Greenlandic morphology cues — q, long vowels, common suffixes — and few Danish/English stop words; Danish/English lines and pre-1973 orthography lines are mostly rejected).

## Alignment method (web sources)

Same document in two languages → text blocks (title, lead, paragraphs, list items) → 1:1 by order when block counts match, else a Gale-Church-style length DP (1-1, 1-2, 2-1, skips; expected kl/da char ratio 1.35). Pages whose median alignment cost is high are dropped; pairs with char-length ratio outside 0.65–2.6 are dropped; aligned paragraphs are further split into sentence pairs when sentence counts match (or a confident sentence DP covers >= 60%). Pages whose 'kl' version is really Danish (Sitecore fallback) are skipped.

## Known issues / failures

- OPUS QED en-kl: the 'kl' side is mislabeled Greek (Turkish TV subtitles); excluded entirely.
- kl.wikipedia.org was closed: current dumps contain only the front page, so the 2023-11-01 HF snapshot is used (its articles include low-quality/machine-translated text).
- ebible.org has no Greenlandic Bible; no openly licensed kl Bible found (Bible Society 2000 text and JW.org NWT are copyrighted). No Bible data included.
- naalakkersuisut.gl has no English news (sc_lang=en errors); its pairs are kl-da only.
- facebook/bouquet has kal_Latn-eng/deu benchmark data (CC BY 4.0) but is gated on Hugging Face (requires accepting terms with an account) — not downloaded; a good extra eval set if you accept the terms.
- AmericasNLP 2024 kl-da KNR benchmark and Jones (2022) web-crawled kl-da data: no public download link found.
- KNR and ina.gl crawls are partial (time-limited, newest first); re-run the crawl scripts to extend (they resume).
- Statbank and GATITOS entries are short labels/lexicon entries; filter by source if you need sentences only.
