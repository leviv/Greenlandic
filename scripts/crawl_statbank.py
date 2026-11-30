"""Walk the Statistics Greenland PxWeb API tree in kl/da/en and pair folder and table
titles by id path. Also fetches table metadata (variable/value labels) for up to
--max-tables tables. Polite: 1 req/s.
Usage: python3 -I scripts/crawl_statbank.py <data_dir> <max_tables> <minutes>
Writes data/raw/statbank/tree_<lang>.json and pairs.tsv (kl, other, source, other_lang).
"""
import json, os, re, sys, time, urllib.request, urllib.parse

UA = "Mozilla/5.0 (compatible; research-corpus-client/1.0)"
OUT = os.path.join(sys.argv[1], "raw", "statbank")
MAXT = int(sys.argv[2])
DEADLINE = time.time() + 60 * float(sys.argv[3])
LANGS = ("kl", "da", "en")
_last = [0.0]


def get(path):
    wait = 1.05 - (time.time() - _last[0])
    if wait > 0:
        time.sleep(wait)
    _last[0] = time.time()
    url = "https://bank.stat.gl/api/v1/" + urllib.parse.quote(path)
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=60) as r:
            return json.loads(r.read().decode("utf-8-sig"))
    except Exception:
        return None


def main():
    os.makedirs(OUT, exist_ok=True)
    titles = {l: {} for l in LANGS}
    tables = []
    stack = [""]
    while stack and time.time() < DEADLINE:
        p = stack.pop()
        res = {l: get(f"{l}/Greenland{p}") for l in LANGS}
        if not isinstance(res["kl"], list):
            continue
        for l in LANGS:
            for it in res[l] or []:
                titles[l][p + "/" + it["id"]] = it["text"]
        for it in res["kl"]:
            q = p + "/" + it["id"]
            if it["type"] == "l":
                stack.append(q)
            elif it["type"] == "t":
                tables.append(q)
    meta = {l: {} for l in LANGS}
    for q in tables[:MAXT]:
        if time.time() >= DEADLINE:
            break
        for l in LANGS:
            m = get(f"{l}/Greenland{q}")
            if isinstance(m, dict):
                meta[l][q] = m
    for l in LANGS:
        json.dump({"titles": titles[l], "meta": meta[l]}, open(os.path.join(OUT, f"tree_{l}.json"), "w"), ensure_ascii=False)
    write_pairs(titles, meta)
    print("titles", len(titles["kl"]), "tables", len(tables), "meta", len(meta["kl"]), flush=True)


def clean(t):
    # Titles carry the table id as "<em>[BENSTD]</em>"; ids differ per language, so drop them.
    return re.sub(r"\s*<em>\[[^\]]*\]</em>\s*", " ", t).strip()


def write_pairs(titles, meta):
    with open(os.path.join(OUT, "pairs.tsv"), "w") as f:
        for q, kt in titles["kl"].items():
            for l in ("da", "en"):
                ot = titles[l].get(q)
                if ot and clean(ot) != clean(kt):
                    f.write(f"{clean(kt)}\t{clean(ot)}\tstatbank\t{l}\n")
        for q, km in meta["kl"].items():
            for l in ("da", "en"):
                om = meta[l].get(q)
                if not om:
                    continue
                if om.get("title") and km.get("title"):
                    f.write(f"{clean(km['title'])}\t{clean(om['title'])}\tstatbank\t{l}\n")
                kv, ov = km.get("variables", []), om.get("variables", [])
                for a, b in zip(kv, ov):
                    if a.get("code") != b.get("code"):
                        continue
                    if a.get("text") != b.get("text"):
                        f.write(f"{a['text']}\t{b['text']}\tstatbank\t{l}\n")
                    for x, y in zip(a.get("valueTexts", []), b.get("valueTexts", [])):
                        if x != y:
                            f.write(f"{x}\t{y}\tstatbank\t{l}\n")


if __name__ == "__main__":
    main()


def rebuild_from_cache(data_dir):
    """Re-derive pairs.tsv from saved tree_<lang>.json without re-crawling."""
    t = {l: json.load(open(os.path.join(data_dir, "raw", "statbank", f"tree_{l}.json"))) for l in LANGS}
    write_pairs({l: t[l]["titles"] for l in LANGS}, {l: t[l]["meta"] for l in LANGS})
