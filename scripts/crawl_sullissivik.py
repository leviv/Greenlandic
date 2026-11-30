"""Fetch every sullissivik.gl page listed in its sitemap in kl-GL and da (Sitecore sc_lang).
Saves data/raw/sullissivik/html/{kl-GL,da}/<slug>.html. Polite: 1 req/s (3 threads, shared limiter).
Usage: python3 -I scripts/crawl_sullissivik.py <data_dir> <minutes>
"""
import os, re, sys, threading, time, urllib.request

UA = "Mozilla/5.0 (compatible; research-corpus-client/1.0)"
OUT = os.path.join(sys.argv[1], "raw", "sullissivik")
DEADLINE = time.time() + 60 * float(sys.argv[2])
_last = [0.0]
_lock = threading.Lock()


def get(url):
    with _lock:
        wait = 1.05 - (time.time() - _last[0])
        if wait > 0:
            time.sleep(wait)
        _last[0] = time.time()
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=60) as r:
            return r.status, r.read()
    except Exception:
        return 0, b""


def main():
    s = open(os.path.join(OUT, "sitemap.xml"), encoding="utf-8-sig").read()
    locs = sorted(set(re.findall(r"<loc>([^<]+)</loc>", s)))
    for l in ("kl-GL", "da"):
        os.makedirs(os.path.join(OUT, "html", l), exist_ok=True)
    queue = list(reversed(locs))

    def worker():
        while time.time() < DEADLINE:
            with _lock:
                if not queue:
                    return
                u = queue.pop()
            path, _, lang = u.partition("?sc_lang=")
            slug = re.sub(r"[^A-Za-z0-9_-]+", "_", path.split("sullissivik.gl", 1)[1].strip("/")) or "home"
            fp = os.path.join(OUT, "html", lang, slug + ".html")
            if os.path.exists(fp):
                continue
            st, body = get(u)
            if st == 200:
                open(fp, "wb").write(body)

    ts = [threading.Thread(target=worker) for _ in range(3)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    print("done, remaining", len(queue), flush=True)


if __name__ == "__main__":
    main()
