# Greenlandic analyzer server

Wraps the GiellaLT `lang-kal` morphological analyzer and Constraint Grammar
disambiguator (GPL-3.0, installed from Apertium's nightly packages) in a small
HTTP server: `POST /analyse` with Greenlandic text returns the CG analysis.
`src/core/kal-analysis.js` turns that into the glossed per-word lines used in
prompts and the word-by-word panel.

```bash
docker build --platform linux/amd64 -t kal-analyzer analyzer
docker run --platform linux/amd64 -p 8080:8080 kal-analyzer
curl -X POST --data-binary 'Itilerpunga.' localhost:8080/analyse
```

The packages are amd64-only. `scripts/build_kal_tags.py <lang-kal checkout>`
regenerates the suffix-tag glosses.
