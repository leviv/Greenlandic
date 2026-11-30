"""Build data/lexicon/lexicon.jsonl from the raw sources in data/raw/.

Run from the repo root:  python3 -I scripts/build_lexicon.py
Raw inputs are treated as data only (parsed, never executed).
"""
import collections
import csv
import glob
import json
import os
import re
import sys
import unicodedata
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw")
OUT = os.path.join(ROOT, "data", "lexicon")

SRC_WIKT = "wiktionary"
SRC_WIKT_TR = "wiktionary-translations"
SRC_KALENG = "giellalt-dict-kal-eng"
SRC_KALDAN = "giellalt-dict-kal-dan"
SRC_LANGKAL = "giellalt-lang-kal"
SRC_CHICAGO = "oqaasileriffik-2018-kal-eng"

# Lower priority number wins when picking the primary POS.
POS_PRIORITY = {SRC_CHICAGO: 0, SRC_WIKT: 1, SRC_LANGKAL: 2, SRC_KALDAN: 3, SRC_KALENG: 4, SRC_WIKT_TR: 5}

csv.field_size_limit(10_000_000)


# ---------------------------------------------------------------- helpers

def nfc(s):
    return unicodedata.normalize("NFC", s)


def clean_space(s):
    return re.sub(r"\s+", " ", s or "").strip()


def norm_word(s):
    s = nfc(clean_space(s)).lower()
    s = s.replace("’", "'").replace("‘", "'").replace("´", "'")
    s = s.strip(" .,;:!?")
    return s


def affix_surface(s):
    """Lowercase, no hyphens/boundary marks; keep orthography."""
    s = nfc(s).lower().strip()
    s = re.sub(r"[-+\s]", "", s)
    return s


def affix_key(s):
    """Orthography-neutral key so '-ler' (Wiktionary) == LIR (GiellaLT)."""
    s = affix_surface(s)
    s = s.replace("_", "")
    s = s.replace("ï", "i").replace("ĸ", "q").replace("e", "i").replace("o", "u")
    return s


def lower_vowels(s):
    """GiellaLT tag spelling -> modern orthography: i/u runs lower to e/o before q/r."""
    s = re.sub(r"(i+)(?=[qr])", lambda m: "e" * len(m.group(1)), s)
    s = re.sub(r"(u+)(?=[qr])", lambda m: "o" * len(m.group(1)), s)
    return s


def split_outside_parens(s, seps):
    parts, depth, cur = [], 0, []
    for ch in s:
        if ch in "([":
            depth += 1
        elif ch in ")]" and depth:
            depth -= 1
        if depth == 0 and ch in seps:
            parts.append("".join(cur))
            cur = []
            continue
        cur.append(ch)
    parts.append("".join(cur))
    return [clean_space(p) for p in parts if clean_space(p)]


def clean_gloss(g):
    g = clean_space(g)
    g = g.strip(" ;,")
    if g and g[0] in "'\"" and g.count(g[0]) % 2 == 1:
        g = g[1:].strip()
    if g.endswith(".") and not g.endswith("..") and g.count(".") == 1:
        g = g[:-1].strip()
    return g


BAD_GLOSSES = {"", "xxx", "nil", "-", "?", "??"}


# ---------------------------------------------------------------- store

class Lexicon:
    def __init__(self):
        self.entries = {}
        self.per_source = collections.Counter()
        self.per_source_kind = collections.Counter()

    def key(self, kl, kind):
        if kind == "affix":
            return ("affix", affix_key(kl))
        return ("word", norm_word(kl))

    def add(self, kl, src, kind="word", pos=None, en=(), da=(), forms=(), display=None,
            **extra):
        if not kl:
            return None
        k = self.key(kl, kind)
        if not k[1]:
            return None
        e = self.entries.get(k)
        if e is None:
            e = {
                "kl": affix_surface(kl) if kind == "affix" else norm_word(kl),
                "kind": kind,
                "pos": {},
                "en": [],
                "da": [],
                "forms": [],
                "display": [],
                "src": [],
            }
            self.entries[k] = e
        if kind == "affix" and src == SRC_WIKT:
            e["kl"] = affix_surface(kl)  # prefer Wiktionary's orthographic form
        # word beats stem when both are present
        if e["kind"] == "stem" and kind == "word":
            e["kind"] = "word"
        if pos:
            prio = POS_PRIORITY.get(src, 9)
            if pos not in e["pos"] or e["pos"][pos] > prio:
                e["pos"][pos] = prio
        for field, vals in (("en", en), ("da", da)):
            have = {v.lower() for v in e[field]}
            for v in vals:
                v = clean_gloss(v)
                if v.lower() in BAD_GLOSSES or v.lower() in have:
                    continue
                e[field].append(v)
                have.add(v.lower())
        for f in forms:
            f = norm_word(f)
            if f and f != e["kl"] and f not in e["forms"]:
                e["forms"].append(f)
        if display and display not in e["display"] and display != e["kl"]:
            e["display"].append(display)
        if src not in e["src"]:
            e["src"].append(src)
            self.per_source[src] += 1
            self.per_source_kind[(src, kind)] += 1
        for ek, ev in extra.items():
            if ev in (None, "", [], ()):
                continue
            if isinstance(ev, list):
                cur = e.setdefault(ek, [])
                for x in ev:
                    if x not in cur:
                        cur.append(x)
            else:
                e.setdefault(ek, ev)
        return e


LEX = Lexicon()
REPORT = collections.OrderedDict()


# ---------------------------------------------------------------- 1. Wiktionary (kaikki)

KAIKKI_POS = {
    "noun": "noun", "name": "name", "verb": "verb", "suffix": "suffix", "prefix": "prefix",
    "affix": "suffix", "num": "num", "intj": "intj", "pron": "pron", "particle": "particle",
    "adv": "adv", "conj": "conj", "phrase": "phrase", "root": "root", "character": "letter",
}
SKIP_FORM_TAGS = {"table-tags", "inflection-template", "class", "error-unrecognized-form",
                  "canonical", "lowercase", "uppercase", "romanization"}


def load_kaikki():
    path = os.path.join(RAW, "kaikki", "greenlandic.jsonl")
    n = 0
    for line in open(path, encoding="utf-8"):
        d = json.loads(line)
        word = d.get("word") or ""
        pos = KAIKKI_POS.get(d.get("pos"), d.get("pos"))
        if pos == "letter":
            continue
        is_affix = pos in ("suffix", "prefix") or word.startswith("-") or word.endswith("-")
        kind = "affix" if is_affix else "word"
        glosses = []
        for s in d.get("senses") or []:
            for g in s.get("glosses") or []:
                glosses.append(g)
        forms = []
        for f in d.get("forms") or []:
            tags = set(f.get("tags") or [])
            if tags & SKIP_FORM_TAGS:
                continue
            form = f.get("form") or ""
            if not form or " " in form and len(form.split()) > 3:
                continue
            forms.append(form)
        if is_affix:
            LEX.add(word, SRC_WIKT, kind="affix", pos=pos if pos in ("suffix", "prefix") else "suffix",
                    en=glosses, forms=[], display=word)
        else:
            LEX.add(word, SRC_WIKT, kind=kind, pos=pos, en=glosses, forms=forms,
                    display=word if word != word.lower() else None)
        n += 1
    REPORT[SRC_WIKT] = n


def load_kaikki_translations():
    path = os.path.join(RAW, "kaikki", "english_kl_translations.jsonl")
    if not os.path.exists(path) or os.path.getsize(path) == 0:
        REPORT[SRC_WIKT_TR] = "missing"
        return
    n = 0
    for line in open(path, encoding="utf-8"):
        d = json.loads(line)
        kl = d.get("kl") or ""
        en = d.get("en_word") or ""
        if not kl or not en:
            continue
        sense = clean_space(d.get("sense") or "")
        gloss = f"{en} ({sense})" if sense and len(sense) < 60 else en
        pos = {"noun": "noun", "verb": "verb", "adj": "verb", "adv": "adv", "name": "name",
               "intj": "intj", "pron": "pron", "num": "num"}.get(d.get("pos"))
        if kl.startswith("-") or kl.endswith("-"):
            LEX.add(kl, SRC_WIKT_TR, kind="affix", pos="suffix", en=[gloss], display=kl)
        else:
            LEX.add(kl, SRC_WIKT_TR, kind="word", pos=pos, en=[gloss])
        n += 1
    REPORT[SRC_WIKT_TR] = n


# ---------------------------------------------------------------- 2a. GiellaLT dict-kal-eng

def load_kaleng():
    path = os.path.join(RAW, "giellalt", "dict-kal-eng", "src", "kaleng.xml")
    tree = ET.parse(path)
    n = 0
    for e in tree.getroot().iter("e"):
        l = e.find("l")
        if l is None or not (l.text or "").strip():
            continue
        lemma_raw = clean_space(l.text)
        glosses = []
        for t in e.iter("t"):
            if t.text and t.text.strip():
                text = re.sub(r"\.\s*,\s*", "; ", t.text)  # "is great, large. , thinks it large"
                glosses.extend(clean_gloss(g) for g in split_outside_parens(text, ";"))
        if not glosses:
            continue
        # "aajuna, aamanna" = variants; "affaq (avippoq)" = cross-reference
        lemma_main = re.sub(r"\s*\([^)]*\)", "", lemma_raw).strip()
        variants = [v for v in split_outside_parens(lemma_main, ",") if v]
        for v in variants or [lemma_main]:
            pos = "phrase" if " " in v else None
            LEX.add(v, SRC_KALENG, kind="word", pos=pos, en=glosses,
                    display=lemma_raw if lemma_raw != v else None)
            n += 1
    REPORT[SRC_KALENG] = n


# ---------------------------------------------------------------- 2b. GiellaLT dict-kal-dan

def lexc_unescape_split(line):
    """Return (upper, lower_rest) splitting at the first unescaped ':'; unescape %X."""
    upper, lower, cur, seen_colon, i = None, None, [], False, 0
    while i < len(line):
        ch = line[i]
        if ch == "%" and i + 1 < len(line):
            cur.append(line[i + 1])
            i += 2
            continue
        if ch == ":" and not seen_colon:
            upper = "".join(cur)
            cur = []
            seen_colon = True
            i += 1
            continue
        cur.append(ch)
        i += 1
    if seen_colon:
        lower = "".join(cur)
    else:
        upper = "".join(cur)
    return upper, lower


def load_kaldan_pos():
    """POS hints (_N/_V) from lang-kal/dev/kaldan-lex.txt (same material as dict-kal-dan)."""
    path = os.path.join(RAW, "giellalt", "lang-kal", "dev", "kaldan-lex.txt")
    pos = {}
    if not os.path.exists(path):
        return pos
    for line in open(path, encoding="utf-8", errors="replace"):
        if line.startswith("#") or "\t" not in line:
            continue
        head = line.split("\t", 1)[0]
        m = re.match(r"^(.*)_(N|V)$", head)
        if m:
            pos[norm_word(m.group(1).replace("=", " "))] = {"N": "noun", "V": "verb"}[m.group(2)]
    return pos


def load_kaldan():
    path = os.path.join(RAW, "giellalt", "dict-kal-dan", "src", "kaldan.lexc")
    posmap = load_kaldan_pos()
    n_words = n_affix = n_nil = 0
    for raw in open(path, encoding="utf-8"):
        line = raw.rstrip("\n")
        if not line.strip() or line.startswith("LEXICON") or line.startswith("!"):
            continue
        line = re.sub(r"\s*#\s*;\s*$", "", line)
        upper, lower = lexc_unescape_split(line)
        if upper is None:
            continue
        kl = upper.replace("=", " ").strip()
        rhs = (lower or "").replace("=", " ").strip()
        if rhs.startswith("<") and rhs.endswith(">"):
            # affix: AASIIT:<part:som_sædvanlig>
            body = rhs[1:-1]
            pos = "suffix"
            if body.startswith("part:"):
                body = body[5:]
                pos = "enclitic"
            glosses = [clean_space(g.replace("_", " ").replace("+", " + "))
                       for g in body.split("/")]
            surface = lower_vowels(kl.lower())
            LEX.add(surface, SRC_KALDAN, kind="affix", pos=pos, da=glosses, display=kl,
                    tag=kl)
            n_affix += 1
            continue
        if rhs == "nil" or not rhs:
            n_nil += 1
            glosses = []
        else:
            rhs = re.sub(r"\s*\(-[a-zæøå]+\)", "", rhs)  # Danish definite-ending hints
            glosses = split_outside_parens(rhs, ";")
        lemma = re.sub(r"\s*\([^)]*\)", "", kl).strip(" ,-")
        if not lemma:
            continue
        pos = posmap.get(norm_word(kl)) or ("phrase" if " " in lemma else None)
        LEX.add(lemma, SRC_KALDAN, kind="word", pos=pos, da=glosses,
                display=kl if kl != lemma else None)
        n_words += 1
    REPORT[SRC_KALDAN] = {"words": n_words, "affixes": n_affix, "unglossed": n_nil}


# ---------------------------------------------------------------- 3. Oqaasileriffik 2018 Chicago

CHI_POS = {
    "taggit": "noun", "t": "noun", "taggit qasseersiut": "noun", "t qass": "noun",
    "t king": "noun", "taggit atiusoq": "name", "proprium/egennavn": "name",
    "oqaluut susaatsoq": "verb", "o/i": "verb", "o": "verb", "oqaluut susaatsoq qasseersiut": "verb",
    "oqaluut susalik": "verb", "o/t": "verb", "oqaluut susaasalik": "verb",
    "oqaluut aappiuttartoq": "verb", "oqaluut": "verb", "oqaaseeraq": "particle",
    "loanword": None, "new entry - loanword": None, "xxx": None,
}
CHI_VAL = {
    "oqaluut susaatsoq": "intr", "o/i": "intr", "oqaluut susaatsoq qasseersiut": "intr",
    "oqaluut susalik": "tr", "o/t": "tr", "oqaluut susaasalik": "half-tr",
    "oqaluut aappiuttartoq": "refl",
}
CHI_NUMBER = {"taggit qasseersiut": "plural", "t qass": "plural",
              "oqaluut susaatsoq qasseersiut": "plural"}
COLMAP = {
    "kl": ["ujartugassaq", "kalaallisut", "word"],
    "pos": ["suussusaa", "suussusia", "part of speech", "ps"],
    "en": ["tuluttuua", "english gloss", "gloss"],
    "da": ["danish gloss"],
    "ex_kl": ["assersuut kalaallisut", "kalaallisut phrase", "example"],
    "ex_en": ["assersuut tuluttut", "english phrase", "example gloss"],
    "forms": ["intransitive participle", "relative sg (n)", "absolutive pl (n)",
              "half-transitive (tv)", "passive participle (tv)", "relative/participial",
              "plural forms", "plural form", "relative form", "iv part", "antip",
              "antip part", "pass part", "rel", "pl", "it part", "semi trans",
              "semi trans part"],
}
HEADERLESS = {"N__Ark1": ["kl", "pos", "en"], "I__Sheet2": ["kl", "pos", "da", "en"],
              "S__Sheet2": ["kl", "pos", "da", "en"]}
SKIP_SHEETS = {"K__Ark1", "T__Ark1"}


def map_header(row):
    cols = {}
    for i, h in enumerate(row):
        h = clean_space(h).lower()
        for field, names in COLMAP.items():
            if h in names:
                if field == "forms":
                    cols.setdefault("forms", []).append(i)
                elif field not in cols:
                    cols[field] = i
    return cols


def load_chicago():
    d = os.path.join(RAW, "oqaasileriffik", "chicago_csv")
    n = 0
    for path in sorted(glob.glob(os.path.join(d, "*.csv"))):
        name = os.path.basename(path)[:-4]
        if name in SKIP_SHEETS:
            continue
        rows = list(csv.reader(open(path, encoding="utf-8")))
        if not rows:
            continue
        if name in HEADERLESS:
            cols = {f: i for i, f in enumerate(HEADERLESS[name])}
            body = rows
        else:
            cols = map_header(rows[0])
            body = rows[1:]
            if "kl" not in cols:
                print("skip sheet (no kl column):", name, rows[0][:6], file=sys.stderr)
                continue

        def get(row, f):
            i = cols.get(f)
            if i is None or i >= len(row):
                return ""
            return clean_space(row[i])

        for row in body:
            kl = get(row, "kl")
            if not kl or kl.lower() in ("kalaallisut", "ujartugassaq", "word"):
                continue
            pos_raw = get(row, "pos").lower()
            en_raw = get(row, "en")
            # some rows are shifted: gloss sits in the POS column
            if pos_raw and pos_raw not in CHI_POS and not en_raw:
                en_raw, pos_raw = get(row, "pos"), ""
            pos = CHI_POS.get(pos_raw)
            if pos_raw and pos_raw not in CHI_POS:
                pos = None
            lemma = kl
            if " " in lemma and pos is None:
                pos = "phrase"
            en = [g for g in split_outside_parens(en_raw, ";,") if g.upper() != "XXX"]
            da_raw = re.sub(r"\s*\(-[a-zæøå]+\)", "", get(row, "da"))
            da = split_outside_parens(da_raw, ";,") if da_raw else []
            forms = []
            for i in cols.get("forms", []):
                if i < len(row):
                    for f in split_outside_parens(row[i], ",/;"):
                        if f and f.lower() not in ("nan", "-", "xxx"):
                            forms.append(f)
            ex = []
            exk, exe = get(row, "ex_kl"), get(row, "ex_en")
            if exk and exe and "XXX" not in exe:
                ex = [[exk, exe]]
            extra = {}
            if CHI_VAL.get(pos_raw):
                extra["valency"] = CHI_VAL[pos_raw]
            if CHI_NUMBER.get(pos_raw):
                extra["number"] = CHI_NUMBER[pos_raw]
            if "loanword" in pos_raw:
                extra["loanword"] = True
            if not en and not da and not forms:
                continue
            LEX.add(lemma, SRC_CHICAGO, kind="word", pos=pos, en=en, da=da, forms=forms,
                    examples=ex, **extra)
            n += 1
    REPORT[SRC_CHICAGO] = n


# ---------------------------------------------------------------- 4. GiellaLT lang-kal FST lexc

STEM_FILES = {
    "nouns.lexc": "noun", "verbs.lexc": "verb", "particles.lexc": "particle",
    "pronouns.lexc": "pron", "numerals.lexc": "num", "propernouns.lexc": "name",
}
TV_CLASS = re.compile(r"^(HTR|UDEN_HTR|TV)")


def iter_lexc_entries(path):
    for raw in open(path, encoding="utf-8", errors="replace"):
        line = raw.strip()
        if not line or line.startswith("!") or line.startswith("LEXICON") or line.startswith("<"):
            continue
        # strip comment at first unescaped '!'
        out, i = [], 0
        while i < len(line):
            if line[i] == "%" and i + 1 < len(line):
                out.append(line[i:i + 2])
                i += 2
                continue
            if line[i] == "!":
                break
            out.append(line[i])
            i += 1
        line = "".join(out).strip()
        if not line.endswith(";"):
            continue
        line = line[:-1].strip()
        parts = line.split()
        if len(parts) < 2:
            continue
        cont = parts[-1]
        form = " ".join(parts[:-1])
        upper, lower = lexc_unescape_split(form)
        yield upper, lower, cont


def strip_flags(s):
    return re.sub(r"@[^@]*@", "", s or "")


def verb_citations(stem, cont):
    """Candidate 3sg indicative citation forms (-voq/-poq, -vaa/-paa) for a GiellaLT verb stem."""
    s = stem
    tr = bool(TV_CLASS.match(cont))
    if not s:
        return [], tr
    last = s[-1]
    if last in "aeiou":
        cands = [s + "voq", s + "vaa", s + "vai"]
    elif last in "rq":
        cands = [s + "poq", s + "paa", s + "pai"]
    elif last in "ptk":
        cands = [s[:-1] + "ppoq", s[:-1] + "ppaa", s[:-1] + "ppai"]
    elif last == "g":
        cands = [s + "aa", s + "ai"]
    else:
        cands = [s + "poq"]
    cands += [c[:-3] + "pput" for c in cands if c.endswith("poq")]
    cands += [c[:-3] + "put" for c in cands if c.endswith("voq")]
    return list(dict.fromkeys(cands)), tr


def load_langkal_stems(dict_heads):
    base = os.path.join(RAW, "giellalt", "lang-kal", "src", "fst", "morphology", "stems")
    counts = collections.Counter()
    for fname, pos in STEM_FILES.items():
        path = os.path.join(base, fname)
        for upper, lower, cont in iter_lexc_entries(path):
            upper = strip_flags(upper)
            lower = strip_flags(lower)
            if not upper or "Err/" in upper or "OLang/" in upper or "Use/NG" in upper:
                continue
            lemma = upper.split("+", 1)[0].strip()
            if not re.match(r"^[A-Za-zÆØÅæøåĸïÏ'’\-]+$", lemma):
                continue
            tags = upper[len(lemma):]
            derived = "+Der/" in tags
            if "+N+" in tags or "+V+" in tags or "+Pron+" in tags:
                # fully inflected listing (e.g. avapput) – index the surface as a word
                surf = re.sub(r"[^a-zæøåA-ZÆØÅ]", "", lower or "")
                if surf:
                    LEX.add(surf, SRC_LANGKAL, kind="word", pos=pos, analysis=upper)
                    counts[f"{fname}:inflected"] += 1
                continue
            arch = "Orth/Arch" in tags
            if pos == "verb":
                stem = lower if (derived and lower) else lemma
                stem = re.sub(r"[^a-zæøåA-ZÆØÅ]", "", stem)
                if not stem:
                    continue
                cands, tr = verb_citations(stem.lower(), cont)
                hit = [c for c in cands if c in dict_heads]
                extra = {"stem": stem.lower()}
                if derived:
                    extra["analysis"] = upper
                if arch:
                    extra["archaic"] = True
                if hit:
                    for c in hit:
                        LEX.add(c, SRC_LANGKAL, kind="word", pos="verb", **extra)
                    counts[f"{fname}:linked"] += 1
                else:
                    LEX.add(stem.lower(), SRC_LANGKAL, kind="stem", pos="verb",
                            valency="tr" if tr else None, **{k: v for k, v in extra.items() if k != "stem"})
                    counts[f"{fname}:stem-only"] += 1
                continue
            word = lemma
            extra = {}
            if derived:
                surf = re.sub(r"[^a-zæøåA-ZÆØÅ]", "", lower or "")
                if not surf:
                    continue
                word = surf
                extra["analysis"] = upper
            if arch:
                extra["archaic"] = True
            display = word if word != word.lower() else None
            LEX.add(word, SRC_LANGKAL, kind="word", pos=pos, display=display, **extra)
            counts[fname] += 1
    return counts


AFFIX_FILES = ["derivations-inflections.lexc", "noun_to_noun.lexc", "nv_and_vn.lexc",
               "numerals.lexc", "propernouns.lexc"]
DER_NAMES = {"nv": "noun→verb", "vv": "verb→verb", "nn": "noun→noun", "vn": "verb→noun"}


def load_langkal_affixes():
    base = os.path.join(RAW, "giellalt", "lang-kal", "src", "fst", "morphology")
    tag_der = collections.defaultdict(set)
    tag_allo = collections.defaultdict(list)
    single = re.compile(r"^\+([A-Z][A-Z_0-9]*)\+Der/([a-z]{2})((?:\+(?:Gram|Sem)/[A-Za-z0-9-]+)*)$")
    anywhere = re.compile(r"\+([A-Z][A-Z_0-9]*)\+Der/([a-z]{2})")
    files = [os.path.join(base, "affixes", f) for f in AFFIX_FILES]
    files += glob.glob(os.path.join(base, "stems", "*.lexc"))
    for path in files:
        if not os.path.exists(path):
            continue
        for upper, lower, cont in iter_lexc_entries(path):
            upper = strip_flags(upper or "")
            for m in anywhere.finditer(upper):
                tag_der[m.group(1)].add(m.group(2))
            m = single.match(upper)
            if m and lower is not None:
                surf = re.sub(r"\^[A-Za-z]+", "", strip_flags(lower))
                surf = re.sub(r"[^a-zæøå]", "", surf)
                if surf and surf not in tag_allo[m.group(1)] and len(tag_allo[m.group(1)]) < 12:
                    tag_allo[m.group(1)].append(surf)
    n = 0
    for tag, ders in sorted(tag_der.items()):
        if tag in ("N", "V", "Num", "Pron", "Prop"):
            continue
        surface = lower_vowels(tag.lower().replace("_", ""))
        der = sorted(ders)
        LEX.add(surface, SRC_LANGKAL, kind="affix", pos="suffix", display=tag, tag=tag,
                der=der, allomorphs=tag_allo.get(tag, []))
        n += 1
    return n


# ---------------------------------------------------------------- output

def finalize():
    out = []
    for e in LEX.entries.values():
        pos_sorted = sorted(e["pos"].items(), key=lambda kv: kv[1])
        rec = collections.OrderedDict()
        rec["kl"] = e["kl"]
        rec["pos"] = pos_sorted[0][0] if pos_sorted else None
        if len(pos_sorted) > 1:
            rec["pos_alt"] = [p for p, _ in pos_sorted[1:]]
        rec["en"] = e["en"]
        rec["da"] = e["da"]
        rec["kind"] = e["kind"]
        if e["forms"]:
            rec["forms"] = e["forms"][:60]
        if e["display"]:
            rec["display"] = e["display"][0] if len(e["display"]) == 1 else e["display"]
        for k in ("tag", "der", "allomorphs", "stem", "valency", "number", "analysis",
                  "archaic", "loanword", "examples"):
            if k in e:
                rec[k] = e[k]
        rec["src"] = sorted(e["src"])
        out.append(rec)
    out.sort(key=lambda r: (r["kind"] != "affix", r["kl"]))
    return out


def write_stats(recs):
    lines = []
    lines.append(f"total headwords: {len(recs)}")
    kinds = collections.Counter(r["kind"] for r in recs)
    lines.append("by kind: " + ", ".join(f"{k}={v}" for k, v in kinds.most_common()))
    lines.append(f"with English gloss: {sum(1 for r in recs if r['en'])}")
    lines.append(f"with Danish gloss: {sum(1 for r in recs if r['da'])}")
    lines.append(f"with any gloss: {sum(1 for r in recs if r['en'] or r['da'])}")
    lines.append(f"with forms: {sum(1 for r in recs if r.get('forms'))}")
    lines.append(f"multi-source: {sum(1 for r in recs if len(r['src']) > 1)}")
    for k in ("affix",):
        a = [r for r in recs if r["kind"] == k]
        lines.append(f"affixes with English: {sum(1 for r in a if r['en'])}, with Danish: "
                     f"{sum(1 for r in a if r['da'])}, with any gloss: "
                     f"{sum(1 for r in a if r['en'] or r['da'])}")
    lines.append("")
    lines.append("headwords per source (entry contributed to by source):")
    src_c = collections.Counter(s for r in recs for s in r["src"])
    for s, v in src_c.most_common():
        lines.append(f"  {s}: {v}")
    lines.append("")
    lines.append("headwords per source x kind:")
    sk = collections.Counter((s, r["kind"]) for r in recs for s in r["src"])
    for (s, k), v in sorted(sk.items()):
        lines.append(f"  {s}\t{k}\t{v}")
    lines.append("")
    lines.append("POS (primary):")
    for p, v in collections.Counter(r["pos"] for r in recs).most_common():
        lines.append(f"  {p}: {v}")
    lines.append("")
    lines.append("raw records read per loader:")
    for k, v in REPORT.items():
        lines.append(f"  {k}: {v}")
    return "\n".join(lines) + "\n"


def main():
    load_chicago()
    load_kaikki()
    load_kaikki_translations()
    load_kaleng()
    load_kaldan()
    dict_heads = {k[1] for k in LEX.entries if k[0] == "word"}
    REPORT["giellalt-lang-kal stems"] = dict(load_langkal_stems(dict_heads))
    REPORT["giellalt-lang-kal affix tags"] = load_langkal_affixes()
    recs = finalize()
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "lexicon.jsonl"), "w", encoding="utf-8") as f:
        for r in recs:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    stats = write_stats(recs)
    with open(os.path.join(OUT, "stats.txt"), "w", encoding="utf-8") as f:
        f.write(stats)
    print(stats)


if __name__ == "__main__":
    main()
