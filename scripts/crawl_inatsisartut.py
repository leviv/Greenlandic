"""BFS-crawl Greenlandic pages of ina.gl (Inatsisartut) and fetch the DANSK/ENGLISH
versions linked from each page's language dropdown. HTML pages only (no PDFs).
Saves data/raw/inatsisartut/html/{kl,da,en}/<n>.html and index.tsv. Polite: 1 req/s.
Usage: python3 -I scripts/crawl_inatsisartut.py <data_dir> <max_kl_pages> <minutes>
"""
import os, re, sys, time, urllib.request, urllib.error
from urllib.parse import urljoin, urlparse

UA = "Mozilla/5.0 (compatible; research-corpus-client/1.0)"
OUT = os.path.join(sys.argv[1], "raw", "inatsisartut")
MAXP = int(sys.argv[2])
DEADLINE = time.time() + 60 * float(sys.argv[3])
SKIP_EXT = re.compile(r"\.(pdf|docx?|xlsx?|pptx?|jpe?g|png|gif|svg|zip|mp3|mp4|ics)$", re.I)
_last = [0.0]


def get(url):
    wait = 1.05 - (time.time() - _last[0])
    if wait > 0:
        time.sleep(wait)
    _last[0] = time.time()
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=60) as r:
            if "html" not in r.headers.get("Content-Type", ""):
                return 0, b""
            return r.status, r.read()
    except Exception:
        return 0, b""


def main():
    for l in ("kl", "da", "en"):
        os.makedirs(os.path.join(OUT, "html", l), exist_ok=True)
    queue, seen, n = ["https://ina.gl/"], {"https://ina.gl/"}, 0
    idx = open(os.path.join(OUT, "index.tsv"), "w")
    while queue and n < MAXP and time.time() < DEADLINE:
        url = queue.pop(0)
        st, body = get(url)
        if st != 200:
            continue
        h = body.decode("utf-8", "replace")
        n += 1
        open(os.path.join(OUT, "html", "kl", f"{n}.html"), "w").write(h)
        alts = {}
        for lang, label in (("da", "DANSK"), ("en", "ENGLISH")):
            m = re.search(r'<a class="dropdown-item" href="([^"#][^"]*)">\s*<div class="d-flex">\s*<p class="ms-2">' + label, h)
            if m:
                alts[lang] = urljoin(url, m.group(1))
        for lang, au in alts.items():
            st2, b2 = get(au)
            if st2 == 200:
                open(os.path.join(OUT, "html", lang, f"{n}.html"), "wb").write(b2)
        idx.write(f"{n}\t{url}\t{alts.get('da','')}\t{alts.get('en','')}\n")
        idx.flush()
        for href in re.findall(r'href="([^"#]+)"', h):
            u = urljoin(url, href.replace("&amp;", "&")).split("#")[0]
            p = urlparse(u)
            if p.netloc not in ("ina.gl", "www.ina.gl") or p.query or SKIP_EXT.search(p.path):
                continue
            if p.path.startswith(("/da/", "/en/", "/media/", "/umbraco")):
                continue
            u = "https://ina.gl" + p.path
            if u not in seen:
                seen.add(u)
                queue.append(u)
    print("done kl pages", n, "queue", len(queue), flush=True)


if __name__ == "__main__":
    main()
