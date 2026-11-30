# Greenlandic (Kalaallisut, kl/kal) lexicon

`lexicon.jsonl` holds one JSON object per headword, merged across open sources.
`stats.txt` has the counts by source, kind and POS. To rebuild:

```sh
uv run --with pandas --with odfpy python -I scripts/ods_to_csv.py \
  "data/raw/oqaasileriffik/dicts/2018 Chicago" data/raw/oqaasileriffik/chicago_csv
curl -sL https://kaikki.org/dictionary/English/kaikki.org-dictionary-English.jsonl \
  | python3 -I scripts/filter_kaikki_translations.py data/raw/kaikki/english_kl_translations.jsonl
python3 -I scripts/build_lexicon.py
```

## Record format

| field                           | meaning                                                                                                              |
| ------------------------------- | -------------------------------------------------------------------------------------------------------------------- |
| `kl`                            | headword, lowercase. Affixes have no hyphens and use modern spelling (`ler`, `nngit`, `toq`)                         |
| `pos`                           | primary POS: noun, verb, name, particle, pron, num, adv, conj, intj, phrase, suffix, enclitic, prefix, root, or null |
| `pos_alt`                       | other POS values that sources gave                                                                                   |
| `en`, `da`                      | English and Danish glosses, deduplicated, in source-priority order                                                   |
| `kind`                          | `word` (citation form), `stem` (a GiellaLT verb stem not linked to a dictionary headword), or `affix`                |
| `forms`                         | inflected or related forms (Wiktionary declension tables, principal parts from the 2018 dictionary)                  |
| `display`                       | original spelling or label, such as `-ler`, `LIR`, `Kalaallit Nunaat`, or `affaq (avippoq)`                          |
| `tag`                           | GiellaLT affix tag (`QAR`, `NNGIT`, `TUQ`)                                                                           |
| `der`                           | GiellaLT derivation classes: nv = noun→verb, vv = verb→verb, nn = noun→noun, vn = verb→noun                          |
| `allomorphs`                    | surface strings seen in GiellaLT single-affix entries. These are approximate and can include stem-final material     |
| `stem`                          | GiellaLT verb stem for a verb headword                                                                               |
| `valency`                       | intr / tr / half-tr / refl                                                                                           |
| `analysis`                      | GiellaLT analysis for a lexicalised derived or inflected form                                                        |
| `examples`                      | `[kl, en]` example pairs from the 2018 dictionary                                                                    |
| `archaic`, `loanword`, `number` | flags taken from the sources                                                                                         |
| `src`                           | the sources that contributed to this entry                                                                           |

Merge rules:

- Words merge on the normalised lowercase headword.
- Affixes merge on a key that ignores spelling differences (e→i, o→u, ï→i, ĸ→q). This lets Wiktionary `-ler`, GiellaLT `LIR` and the Danish `LIR` gloss become one entry.
- GiellaLT verb stems are turned into candidate 3sg forms (-voq/-poq/-vaa/-paa, and so on). A stem that matches a dictionary headword is attached to that headword as `stem`. A stem with no match is kept as `kind: "stem"`.

## Sources

| src id                        | source                                                                                                                                                  | what was used                                                                                                                                      | license                                                                |
| ----------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------- |
| `wiktionary`                  | English Wiktionary, Greenlandic entries, through kaikki.org (wiktextract), `kaikki.org-dictionary-Greenlandic.jsonl`, downloaded 2026-11-30             | lemmas, POS, glosses, declension forms, and about 245 suffix entries                                                                               | CC BY-SA 4.0 (also GFDL)                                               |
| `wiktionary-translations`     | English Wiktionary translation tables (kaikki English JSONL, 3.4 GB streamed). Only `kl` translations were kept                                         | English word → Greenlandic word                                                                                                                    | CC BY-SA 4.0 (also GFDL)                                               |
| `oqaasileriffik-2018-kal-eng` | Oqaasileriffik, _2018 Greenlandic–English dictionary_ ("2018 Chicago"), github.com/Oqaasileriffik/dicts @52dc546                                        | headwords, POS, valency, English glosses, some Danish, principal parts, examples                                                                   | CC BY-SA 4.0                                                           |
| `giellalt-dict-kal-eng`       | GiellaLT dict-kal-eng, github.com/giellalt/dict-kal-eng @5761d99 (`src/kaleng.xml`)                                                                     | about 20k kl→en entries, including many phrases. The English is older in style                                                                     | CC BY 4.0                                                              |
| `giellalt-dict-kal-dan`       | GiellaLT dict-kal-dan, github.com/giellalt/dict-kal-dan @ebc1487 (`src/kaldan.lexc`)                                                                    | about 50.7k kl→da entries (24k have no gloss, `nil`) and 522 affix and affix-chain glosses in Danish                                               | CC BY 4.0                                                              |
| `giellalt-lang-kal`           | GiellaLT lang-kal FST, github.com/giellalt/lang-kal @3157f7a (`src/fst/morphology/stems/*.lexc`, `affixes/*.lexc`; POS hints from `dev/kaldan-lex.txt`) | noun, particle, pronoun and proper-noun lemmas, verb stems, 402 derivational affix tags with derivation class and allomorphs. There are no glosses | GPL-3.0-or-later, with an app-store exception (`LICENSE.exception.md`) |

### Attribution lines

- Contains material from Wiktionary (https://www.wiktionary.org/), by Wiktionary contributors, licensed under CC BY-SA 4.0. Extracted by kaikki.org / wiktextract (Tatu Ylonen).
- Contains material from the Oqaasileriffik 2018 Greenlandic–English dictionary (https://ordbog.gl/2018-kal-eng/), © Oqaasileriffik, licensed under CC BY-SA 4.0.
- Contains material from the GiellaLT dictionaries dict-kal-eng and dict-kal-dan (https://github.com/giellalt), licensed under CC BY 4.0.
- Contains data derived from GiellaLT lang-kal (https://github.com/giellalt/lang-kal), © the GiellaLT / Oqaasileriffik contributors, licensed under GPL-3.0-or-later.

### Licensing note

CC BY-SA 4.0 is the most restrictive of the content licenses, so the merged file as a whole should be treated as CC BY-SA 4.0. The fields that come from lang-kal (`stem`, `tag`, `der`, `allomorphs`, `analysis`, and entries whose only source is `giellalt-lang-kal`) are derived from GPL-3.0 sources. If that matters for distribution, filter on `src`.

## Not used

- The Danish Wiktionary: kaikki.org has no extract of it. The English-edition Greenlandic entries are already included.
- Apertium: there is no Greenlandic (kal) pair.
- Glosbe and ordbog.gl web scraping: not openly licensed. Only the CC-licensed spreadsheet release was used.
- Oqaasileriffik `katersat` and `taaguutit`: these repositories contain code only, with no lexical data.
