"""Crawl naalakkersuisut.gl news in kl-GL and da (same Sitecore item, different sc_lang).

Saves raw HTML to data/raw/naalakkersuisut/html/<lang>/<slug>.html. Polite: 1 req/s.
Usage: python3 -I scripts/crawl_naalakkersuisut.py <data_dir>
"""
import json, os, re, sys, threading, time, urllib.request, urllib.error

UA = "Mozilla/5.0 (compatible; research-corpus-client/1.0)"
BASE = "https://naalakkersuisut.gl"
OUT = os.path.join(sys.argv[1], "raw", "naalakkersuisut")
LANGS = ["kl-GL", "da"]
_last = [0.0]
_lock = threading.Lock()


def get(url):
    # Global rate limit shared by worker threads: at most 1 request/s.
    with _lock:
        wait = 1.05 - (time.time() - _last[0])
        if wait > 0:
            time.sleep(wait)
        _last[0] = time.time()
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            return e.code, b""
        except Exception:
            time.sleep(5)
    return 0, b""


def list_items():
    path = os.path.join(OUT, "newslist.json")
    if os.path.exists(path):
        return json.load(open(path))
    items, page = [], 1
    while True:
        st, body = get(f"{BASE}/api/NewsComponent/NewsListJson?subjects=&page={page}&dates=&sc_lang=da")
        if st != 200:
            break
        d = json.loads(body)
        batch = d["SearchResult"]["Items"]
        if not batch:
            break
        for it in batch:
            items.append({"id": it["Id"], "url": it["Url"].split("?")[0], "date": it["NewsDate"], "headline": it["Headline"]})
        print("page", page, len(items), d["SearchResult"]["TotalResults"], flush=True)
        if len(items) >= d["SearchResult"]["TotalResults"]:
            break
        page += 1
    json.dump(items, open(path, "w"), ensure_ascii=False, indent=0)
    return items


def fetch_item(it):
    slug = re.sub(r"[^A-Za-z0-9_-]+", "_", it["url"].strip("/"))
    for lang in LANGS:
        fp = os.path.join(OUT, "html", lang, slug + ".html")
        if os.path.exists(fp) or os.path.exists(fp + ".err"):
            continue
        st, body = get(f"{BASE}{it['url']}?sc_lang={lang}")
        if st == 200:
            open(fp, "wb").write(body)
        else:
            open(fp + ".err", "w").write(str(st))


def main():
    items = list_items()
    for lang in LANGS:
        os.makedirs(os.path.join(OUT, "html", lang), exist_ok=True)
    queue = list(reversed(items))  # popped from the end: newest first
    done = [0]

    def worker():
        while True:
            with _lock:
                if not queue:
                    return
                it = queue.pop()
            fetch_item(it)
            done[0] += 1
            if done[0] % 50 == 0:
                print("article", done[0], len(items), flush=True)

    threads = [threading.Thread(target=worker) for _ in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    print("done", flush=True)


if __name__ == "__main__":
    main()
