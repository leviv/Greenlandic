"""Crawl KNR (knr.gl) news articles in kl with their hreflang-linked da translation.

Walks Drupal node ids downward from a start id; only follows /kl/nutaarsiassat/ articles.
Saves raw HTML to data/raw/knr/html/{kl,da}/<nid>.html. Polite: ~1 req/s, time-limited.
Usage: python3 -I scripts/crawl_knr.py <data_dir> <start_nid> <minutes> [stop_nid]
"""
import os, re, sys, threading, time, urllib.parse, urllib.request, urllib.error

UA = "Mozilla/5.0 (compatible; research-corpus-client/1.0)"
OUT = os.path.join(sys.argv[1], "raw", "knr")
START = int(sys.argv[2])
DEADLINE = time.time() + 60 * float(sys.argv[3])
_last = [0.0]
_lock = threading.Lock()


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


opener = urllib.request.build_opener(NoRedirect)


def get(url):
    # Global rate limit shared by all worker threads: at most 1 request/s.
    with _lock:
        wait = 1.05 - (time.time() - _last[0])
        if wait > 0:
            time.sleep(wait)
        _last[0] = time.time()
    url = urllib.parse.urljoin("https://knr.gl/", url)
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with opener.open(req, timeout=60) as r:
            return r.status, r.headers, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.headers, b""
    except Exception:
        return 0, {}, b""


def worker(nids, counter):
    while time.time() < DEADLINE:
        with _lock:
            if not nids:
                return
            nid = nids.pop()
        if os.path.exists(os.path.join(OUT, "html", "kl", f"{nid}.html")):
            continue
        st, h, _ = get(f"https://knr.gl/kl/node/{nid}")
        loc = h.get("Location", "") if st in (301, 302) else ""
        if "/kl/nutaarsiassat/" not in loc:
            continue
        st, _, kl = get(loc)
        if st != 200:
            continue
        m = re.search(rb'hreflang="da" href="([^"]+)"', kl)
        if not m:
            continue
        st, _, da = get(m.group(1).decode())
        if st != 200:
            continue
        open(os.path.join(OUT, "html", "kl", f"{nid}.html"), "wb").write(kl)
        open(os.path.join(OUT, "html", "da", f"{nid}.html"), "wb").write(da)
        counter.append(nid)
        if len(counter) % 25 == 0:
            print("nid", nid, "pairs", len(counter), flush=True)


def main():
    for l in ("kl", "da"):
        os.makedirs(os.path.join(OUT, "html", l), exist_ok=True)
    stop = int(sys.argv[4]) if len(sys.argv) > 4 else 0
    nids = list(range(stop, START))  # popped from the end: newest first
    counter = []
    threads = [threading.Thread(target=worker, args=(nids, counter)) for _ in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    print("done; remaining", len(nids), "pairs", len(counter), "lowest pending", nids[-1] if nids else None, flush=True)


if __name__ == "__main__":
    main()
