"""Shared helpers: whitespace normalization, a simple kl/da/en language heuristic,
sentence splitting and a length-based (Gale-Church style) block aligner."""
import html
import re
import unicodedata

DA_STOP = set("og i at det er en til på af for med som de den ikke har der et var vil kan om fra sig skal ved også men blev efter så han hun eller være bliver have være nu får jeg vi kommer meget mellem under samt hvor hvis dette disse".split())
EN_STOP = set("the and of to is in that for with on are was be by this it as from at an or have has not will which their they were been can we you he she".split())
KL_SUFFIX = re.compile(r"(ip|up|mmi|mmik|mmut|poq|pput|voq|vut|mik|mut|nut|mi|ni|mit|nit|tut|lu|llu|luni|lugu|lugit|gaa|vaa|paa|saaq|suaq|ssaq|nik|tsit|toq|sut|tit|neq|nerit|ngit|sa|va|vaa|vai|put)$")
WORD = re.compile(r"[A-Za-zÆØÅæøåÄÖÜäöüéÉ'’-]+")


def norm(s):
    s = html.unescape(s)
    s = unicodedata.normalize("NFC", s)
    s = s.replace("­", "").replace("​", "").replace("﻿", "")
    s = re.sub(r"\s+", " ", s).strip()
    return s


def lang_scores(s):
    words = [w.lower().strip("'’-") for w in WORD.findall(s)]
    words = [w for w in words if w]
    if not words:
        return 0.0, 0.0, 0.0, 0
    n = len(words)
    da = sum(w in DA_STOP for w in words) / n
    en = sum(w in EN_STOP for w in words) / n
    # Proper names (capitalized, non-initial) carry little language signal for kl.
    raw = [w.strip("'’-") for w in WORD.findall(s)]
    low = [w.lower() for i, w in enumerate(raw) if w and (i == 0 or not w[0].isupper())]
    klw = low if len(low) >= 2 else words
    klf = 0
    for w in klw:
        if len(w) >= 3 and (("q" in w and not w.startswith("qu")) or KL_SUFFIX.search(w) or re.search(r"(aa|ii|uu)", w)):
            klf += 1
    kl = klf / len(klw)
    return kl, da, en, n


def is_kl(s, min_words=1):
    kl, da, en, n = lang_scores(s)
    if n < min_words:
        return False
    if re.search(r"[æøåÆØÅ]", s) and kl < 0.5:
        return False
    if n <= 2:
        return kl >= 0.5 and da == 0 and en == 0
    return kl >= 0.35 and da < 0.12 and en < 0.12


def is_da(s):
    kl, da, en, n = lang_scores(s)
    if n <= 3:
        return da > 0 or bool(re.search(r"[æøå]", s)) or kl < 0.5
    return da >= 0.08 and kl < 0.5


def is_en(s):
    kl, da, en, n = lang_scores(s)
    if n <= 3:
        return kl < 0.5 and da == 0
    return en >= 0.08 and kl < 0.5 and da < en + 0.05


SENT_SPLIT = re.compile(r"(?<=[.!?])[\"”»)]?\s+(?=[\"“«(]?[A-ZÆØÅ0-9])")
ABBR = re.compile(r"(?:\b(?:nr|f\.eks|bl\.a|ca|mv|jf|kr|mio|mia|pkt|stk|dvs|nal|tlf|st|sml|ass|jan|feb|aug|sept|okt|nov|dec|Hr|Dr|Mr|Mrs|ilaq|assersuutigalugu)\.|\b[A-ZÆØÅ]\.)$")


def split_sentences(p):
    parts = SENT_SPLIT.split(p)
    out = []
    for x in parts:
        if out and ABBR.search(out[-1]):
            out[-1] = out[-1] + " " + x
        else:
            out.append(x)
    return [x.strip() for x in out if x.strip()]


def _cost(a, b, ratio):
    # a, b are char lengths; penalize deviation from expected ratio (kl ≈ ratio * other).
    import math
    if a == 0 and b == 0:
        return 0.0
    exp = b * ratio
    return abs(math.log((a + 10) / (exp + 10))) * 4


def align_blocks(src, tgt, ratio=1.1):
    """Align two lists of strings with 1-1, 1-2, 2-1, 1-0, 0-1 moves. Returns list of
    (src_joined, tgt_joined) for non-empty matches."""
    n, m = len(src), len(tgt)
    INF = float("inf")
    D = [[INF] * (m + 1) for _ in range(n + 1)]
    B = [[None] * (m + 1) for _ in range(n + 1)]
    D[0][0] = 0.0
    ls = [len(x) for x in src]
    lt = [len(x) for x in tgt]
    SKIP = 4.5
    for i in range(n + 1):
        for j in range(m + 1):
            if D[i][j] == INF:
                continue
            c0 = D[i][j]
            moves = []
            if i < n and j < m:
                moves.append((1, 1, _cost(ls[i], lt[j], ratio)))
            if i + 1 < n and j < m:
                moves.append((2, 1, _cost(ls[i] + ls[i + 1], lt[j], ratio) + 1.0))
            if i < n and j + 1 < m:
                moves.append((1, 2, _cost(ls[i], lt[j] + lt[j + 1], ratio) + 1.0))
            if i < n:
                moves.append((1, 0, SKIP))
            if j < m:
                moves.append((0, 1, SKIP))
            for di, dj, c in moves:
                if c0 + c < D[i + di][j + dj]:
                    D[i + di][j + dj] = c0 + c
                    B[i + di][j + dj] = (di, dj, c)
    out = []
    i, j = n, m
    while i > 0 or j > 0:
        di, dj, c = B[i][j]
        if di and dj:
            out.append((" ".join(src[i - di:i]), " ".join(tgt[j - dj:j]), c))
        i, j = i - di, j - dj
    return out[::-1]


def length_ok(a, b, lo=0.5, hi=2.2):
    la, lb = len(a), len(b)
    if la == 0 or lb == 0:
        return False
    r = la / lb
    return lo <= r <= hi


def sentence_pairs(k, d, ratio=1.35):
    """Split an aligned paragraph pair into sentence pairs when that can be done safely."""
    ks, ds = split_sentences(k), split_sentences(d)
    if len(ks) == len(ds) and len(ks) > 1:
        pairs = list(zip(ks, ds))
        if all(length_ok(a, b, 0.6, 2.8) for a, b in pairs):
            return pairs
    if len(ks) > 1 and len(ds) > 1:
        al = align_blocks(ks, ds, ratio=ratio)
        good = [(a, b) for a, b, c in al if c < 1.6 and length_ok(a, b, 0.65, 2.6)]
        if len(good) >= max(len(ks), len(ds)) * 0.6:
            return good
    return [(k, d)]


def align_page(kb, db, stats, ratio=1.35):
    """Align kl blocks kb with da/en blocks db of the same document.
    Returns list of (kl, other, other_lang). Updates stats counters."""
    def bump(k):
        stats[k] = stats.get(k, 0) + 1
    if not kb or not db:
        bump("page_empty")
        return []
    if kb == db or sum(is_kl(x) for x in kb) < len(kb) * 0.3:
        bump("page_kl_missing")
        return []
    long_db = [x for x in db if len(x.split()) >= 5]
    page_lang = "en" if long_db and sum(is_en(x) and not is_da(x) for x in long_db) > len(long_db) / 2 else "da"
    if len(kb) == len(db):
        al = [(a, b, _cost(len(a), len(b), ratio)) for a, b in zip(kb, db)]
    else:
        al = align_blocks(kb, db, ratio=ratio)
    costs = sorted(c for _, _, c in al)
    if not costs or costs[len(costs) // 2] > 1.0:
        bump("page_misaligned")
        return []
    bump("page_ok")
    out = []
    for k, d, c in al:
        if k == d:
            continue
        if not length_ok(k, d, 0.65, 2.6) or c > 2.0:
            bump("drop_len")
            continue
        for a, b in sentence_pairs(k, d, ratio):
            if not length_ok(a, b, 0.6, 2.8):
                bump("drop_len")
                continue
            if not is_kl(a) or is_kl(b):
                bump("drop_lang")
                continue
            if (page_lang == "en" and not is_en(b)) or (page_lang == "da" and is_en(b) and not is_da(b)):
                bump("drop_lang")
                continue
            out.append((a, b, page_lang))
    return out
