"""Generates src/core/kal-tags.generated.js: English glosses for lang-kal derivation tags.

lang-kal names each derivational suffix with an uppercase tag (LIR, PASIP, ...).
Its lexc source pairs each tag with surface forms (+LIR+Der/vv:ler ...), which we
match against the glossed suffixes in data/lexicon. Hand glosses below take
precedence for the common suffixes, where the dictionary gloss is Danish or vague.

Usage: python3 scripts/build_kal_tags.py <lang-kal checkout>
"""
import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LEXC = Path(sys.argv[1]) / "src/fst/morphology/affixes"

HAND = {
    "TUQ": "one who [verb]s; that [verb]s (participle)",
    "NIQ": "the [verb]ing; -ness (nominalizer)",
    "HTR": "(half-transitive: no specific object)",
    "SSAQ": "future, intended, to-be",
    "VIK/vn": "place or time of [verb]ing",
    "VIK/nn": "real, proper [noun]",
    "TAQ/vn": "thing that is [verb]ed",
    "TAQ/nn": "one belonging to, contents of [noun]",
    "TIP": "makes / lets (someone) [verb] (causative)",
    "QAR": "has [noun]; there is [noun]",
    "UTE/vn": "means or instrument for [verb]ing",
    "TAR": "habitually, usually [verb]s",
    "GE": "has (it) as [noun]",
    "NIQAR": "is [verb]ed (passive)",
    "NNGIT": "not",
    "NIAR": "tries to, intends to; will",
    "SSA": "will, is going to (future)",
    "SIMA": "has [verb]ed (perfect); apparently",
    "NAR": "causes [verb]ing, is [verb]-inducing; -able",
    "SSUSIQ": "-ness, quality of being",
    "LIR/vv": "begins to, is about to",
    "LIR/nv": "provides with [noun]",
    "SUAQ": "big [noun]",
    "SINNAA": "can, is able to",
    "LIK": "provided with [noun]",
    "NIR": "says/thinks that (someone) [verb]s",
    "RIAR": "goes and [verb]s, [verb]s once",
    "QQU": "asks / wants (someone) to [verb]",
    "NNGUR": "becomes [noun]",
    "NGAAR": "[verb]s a lot, very much",
    "GALUAR": "although, actually; in vain",
    "SAR": "usually, habitually",
    "QATE": "fellow, co-, companion in",
    "USIQ": "way of [verb]ing",
    "NIRU": "more, -er (comparative)",
    "NIRPAAQ": "most, -est (superlative)",
    "NIKUQ": "having been [verb]ed, former",
    "LLUAR": "well, properly, thoroughly",
    "LIUR": "makes [noun]",
    "LIAQ": "something made, product",
    "GUMA": "wants to",
    "GIIP": "are [noun] to each other",
    "SIUR": "looks for, gets [noun]",
    "LAAR": "a little, gently, a bit",
    "GUNNAIR": "no longer, stops [verb]ing",
    "TUSSAA": "will surely, is expected to",
    "TARIAQAR": "must, has to",
    "QQIP": "again",
    "LLUINNAR": "completely, totally",
    "INNAR": "just, only, merely",
    "GUSUP": "wants to, feels like [verb]ing",
    "ARAQ": "little [noun] (diminutive)",
    "TUAR": "keeps on, continuously",
    "RIIR": "already, beforehand",
    "QQAAR": "first (before something else)",
    "GUNNAR": "almost, nearly",
    "U": "is [noun], is a [noun]",
    "PASIP": "seems to, apparently",
    "VALLAAR": "too much",
    "MIU": "inhabitant of [noun]",
    "MIUQ": "inhabitant of [noun]",
    "KKUT": "[noun] and family / group",
    "INNAQ": "just a, only a",
    "GIARTUR": "goes to [verb]",
    "SIUT": "instrument for [noun]",
    "RUJUK": "big, awful [noun]",
    "TUUR": "repeatedly, keeps on",
    "NNGUAQ": "little, dear, model [noun]",
    "NNGUAQ/nn": "little, dear, model [noun]",
    "SSAANNGIT": "will not; must not",
    "JUAR": "always, constantly",
    "LLAR": "very, really",
    "RUJOOR": "terribly, awfully",
    "ALLAP": "suddenly",
    "ALLATTAAR": "suddenly, again and again",
    "TSIAR": "nicely, rather well",
    "RUJUSSUAQ": "huge, terrible [noun]",
}


def surface_forms():
    """tag (and tag/class) -> set of plain surface forms found in lexc."""
    forms = {}
    pattern = re.compile(r"\+([A-Z]{1,14})\+Der/(\w\w)[^:\s]*:(\S+)")
    for path in LEXC.glob("*.lexc"):
        for line in open(path, encoding="utf-8"):
            line = line.split("!", 1)[0]
            for tag, cls, surface in pattern.findall(line):
                plain = re.sub(r"@[^@]*@|%.|\^[A-Z]+|[A-Z0-9]|[^a-zæøå]", "", surface)
                if len(plain) >= 2:
                    forms.setdefault(tag, set()).add(plain)
                    forms.setdefault(f"{tag}/{cls}", set()).add(plain)
    return forms


def affix_glosses():
    glosses = {}
    for line in open(ROOT / "data/lexicon/lexicon.jsonl", encoding="utf-8"):
        entry = json.loads(line)
        if entry.get("kind") != "affix":
            continue
        en = [g for g in entry.get("en") or [] if g.strip()][:2]
        if not en:
            continue
        for form in [entry["kl"], *(entry.get("allomorphs") or [])]:
            glosses.setdefault(form.strip("-"), "; ".join(en)[:90])
    return glosses


def main():
    forms = surface_forms()
    affixes = affix_glosses()
    table = {}
    for tag, plains in sorted(forms.items()):
        for plain in sorted(plains, key=len, reverse=True):
            if plain in affixes:
                table[tag] = affixes[plain]
                break
    # A bare hand gloss beats any automatic per-class gloss for the same tag.
    for tag in HAND:
        if "/" not in tag:
            for key in [key for key in table if key.startswith(tag + "/")]:
                del table[key]
    table.update(HAND)
    out = ROOT / "src/core/kal-tags.generated.js"
    out.write_text(
        "// Generated by scripts/build_kal_tags.py from lang-kal and data/lexicon. Do not edit.\n"
        "export const DERIVATION_GLOSSES = "
        + json.dumps(table, ensure_ascii=False, sort_keys=True, indent=0)
        + ";\n",
        encoding="utf-8",
    )
    print(len(table), "derivation glosses;", len(HAND), "hand-written")


main()
