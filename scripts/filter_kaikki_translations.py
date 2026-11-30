"""Stream a kaikki.org English-edition JSONL on stdin and keep Greenlandic (kl) translations.

Writes one JSON object per English sense with at least one kl translation:
{"en_word", "pos", "sense", "kl": [{"word", "tags", "sense"}]}
"""
import json
import sys

KL_CODES = {"kl", "kal"}


def main():
    out = open(sys.argv[1], "w", encoding="utf-8")
    n_in = n_out = 0
    for line in sys.stdin:
        n_in += 1
        if '"kl"' not in line and '"kal"' not in line:
            continue
        try:
            d = json.loads(line)
        except ValueError:
            continue
        if d.get("lang_code") != "en":
            continue
        trs = list(d.get("translations") or [])
        for s in d.get("senses") or []:
            trs.extend(s.get("translations") or [])
        kl = [t for t in trs if t.get("lang_code") in KL_CODES or t.get("code") in KL_CODES]
        if not kl:
            continue
        for t in kl:
            if not t.get("word"):
                continue
            rec = {
                "en_word": d.get("word"),
                "pos": d.get("pos"),
                "sense": t.get("sense"),
                "kl": t.get("word"),
                "tags": t.get("tags"),
            }
            out.write(json.dumps(rec, ensure_ascii=False) + "\n")
            n_out += 1
    out.close()
    print(f"lines={n_in} kept={n_out}", file=sys.stderr)


if __name__ == "__main__":
    main()
