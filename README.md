# Greenlandic Translate

Greenlandic (Kalaallisut) → English translation, live at **[leviv.cool/Greenlandic](https://leviv.cool/Greenlandic/)**, plus a Chrome extension that finds Greenlandic on any page and adds a **Translate** button under it.

## How it works

Greenlandic is polysynthetic: one word is often a whole English clause (`Nuummukarusuppunga` = Nuuk-to-go-want-I = "I want to go to Nuuk"), and there is very little parallel text to learn from. So the translator doesn't rely on one model memorizing the language. It combines:

1. **A large open dictionary** (~98k headwords, ~41k with English or Danish glosses, ~700 glossed suffixes) merged from the Oqaasileriffik 2018 Greenlandic–English dictionary, GiellaLT's Greenlandic–Danish and Greenlandic–English dictionaries and morphology, and Wiktionary.
2. **A morphological segmenter** (`src/core/lexicon.js`) that splits each word into stem + suffixes + ending and looks each piece up.
3. **Retrieval of real parallel sentences** (`src/core/examples.js`) that share stems with the input, from Government of Greenland and Inatsisartut texts, OPUS, Tatoeba and more, in English and Danish.
4. **Claude Opus 5.5** (`src/core/claude.js`, `src/core/prompt.js`), given a cached Greenlandic grammar reference plus the analyses and examples above, translating with a Danish pivot when it helps.
5. **An on-device model** for free/offline use: `Helsinki-NLP/opus-mt-kl-en`, fine-tuned on the parallel data and on Claude-made translations of Greenlandic text (distillation), quantized to ONNX and run in the browser with transformers.js.

### Results

chrF on held-out Greenlandic→English sentences (higher is better):

| System | chrF |
| --- | --- |
| `Helsinki-NLP/opus-mt-kl-en` (starting point) | 23.9 (300 sentences) |
| Our on-device model, round 3 (8.6k human + 20.2k Claude-distilled pairs) | 27.7 (300 sentences) |
| **Our on-device model, round 4** (+ 80k Danish→English pivoted pairs, 4.6k Claude-made everyday and chat pairs) | **29.9** (300 sentences) |
| Claude (plain prompt) | 44.5 (first 100) |
| **Claude + grammar reference + dictionary analyses + retrieved examples** | **44.7** (first 100) |

The test set is mostly Google's SMOL sentences (English web text translated into Greenlandic), which are harder than everyday or government text; e.g. the on-device model went from "I lived in the bank" to "I live in Greenland" for *Kalaallit Nunaanni najugaqarpunga*. Distillation used two routes: Claude translating the **Danish** side of 19.6k Greenlandic–Danish government/law sentence pairs into English (the Greenlandic→Danish→English chain), and Claude translating 600 Greenlandic news sentences directly with the full dictionary-guided prompt.

The site uses Claude when it has an Anthropic API key (stored only in your browser) or a translation server URL, and the on-device model otherwise. The **Word by word** panel shows the dictionary breakdown either way.

## Chrome extension

1. Download `greenlandic-translate-extension.zip` from the [latest release](https://github.com/leviv/Greenlandic/releases/latest) and unzip it (or build it: `npm install && npm run build` → `extension/dist`).
2. Open `chrome://extensions`, turn on **Developer mode**, click **Load unpacked**, pick the unzipped folder.
3. Optional: open the extension's options to add an Anthropic API key for Claude-quality translations.

Greenlandic paragraphs get a small **Translate** button; right-click a selection for **Translate Greenlandic selection**.

## Shared translation server (optional)

`server/worker.js` is a Cloudflare Worker that holds an Anthropic API key so visitors don't need one (model-locked, size-capped, rate-limited per IP):

```bash
cd server && npx wrangler deploy && npx wrangler secret put ANTHROPIC_API_KEY
```

Put the worker URL in `site/config.json` as `proxyUrl`, rebuild, and push.

## Development

```bash
npm install
python3 scripts/build_site_data.py   # data/ → build/data/{lexicon,examples}.json
npm run build                        # → docs/ (GitHub Pages) and extension/dist/
```

Training (Apple Silicon or CUDA): see `train/` — `train.py` fine-tunes, `export_onnx.py` exports the quantized model transformers.js loads.

## Data and licenses

See `data/lexicon/README.md` and `data/CORPORA.md` for every source, its license and attribution. The merged dictionary is CC BY-SA 4.0 (GiellaLT morphology parts GPL-3.0). Code is MIT.
