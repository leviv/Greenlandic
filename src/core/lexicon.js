// Dictionary lookup and a light morphological segmenter for Greenlandic.
//
// Greenlandic is suffixing: every word starts with a stem, followed by
// derivational affixes and an inflectional ending. So the longest dictionary
// headword that the word starts with is usually its stem. Headwords are cited
// in dictionary form (nouns in the absolutive, verbs in the 3rd person
// singular), so we also try the citation endings a bare stem would carry.

import { foldWord } from "./normalize.js";

// Compact entry: [kl, english, danish, kind] where kind is "s" (stem/word) or "a" (affix).
export class Lexicon {
  constructor(entries) {
    this.words = new Map();
    this.affixes = new Map();
    for (const [kl, en, da, kind] of entries) {
      const target = kind === "a" ? this.affixes : this.words;
      const key = foldWord(kl);
      if (!key) {
        continue;
      }
      const existing = target.get(key);
      if (existing) {
        existing.en = mergeGloss(existing.en, en);
        existing.da = mergeGloss(existing.da, da);
        continue;
      }
      target.set(key, { kl, en: en || "", da: da || "" });
    }
    this.maxAffix = Math.max(
      1,
      ...[...this.affixes.keys()].map((key) => key.length),
    );
  }

  lookup(word) {
    return this.words.get(foldWord(word));
  }

  // Returns { word, stem, entry, affixes: [{ form, entry }], rest } or null.
  analyze(rawWord) {
    const word = foldWord(rawWord);
    if (word.length < 2) {
      return null;
    }
    const exact = this.words.get(word);
    if (exact) {
      return { word: rawWord, stem: word, entry: exact, affixes: [], rest: "" };
    }
    for (let end = word.length - 1; end >= 3; end -= 1) {
      const prefix = word.slice(0, end);
      for (const candidate of stemCandidates(prefix)) {
        const entry = this.words.get(candidate);
        if (!entry) {
          continue;
        }
        const tail = word.slice(end);
        const ending = inflectionOf(tail);
        const middle = ending ? tail.slice(0, -ending.form.length) : tail;
        const { affixes, rest } = this.segmentTail(middle);
        if (ending) {
          affixes.push(ending);
        }
        return { word: rawWord, stem: prefix, entry, affixes, rest };
      }
    }
    return null;
  }

  // Greedy longest-match over the affix list, skipping one letter when a
  // sound change at the morpheme boundary hides the next affix.
  segmentTail(tail) {
    const affixes = [];
    let index = 0;
    let skipped = "";
    while (index < tail.length) {
      const match = this.longestAffix(tail, index);
      if (!match) {
        skipped += tail[index];
        index += 1;
        continue;
      }
      affixes.push({
        form: tail.slice(index, index + match.length),
        entry: match.entry,
      });
      index += match.length;
    }
    return { affixes, rest: skipped };
  }

  longestAffix(tail, start) {
    const limit = Math.min(this.maxAffix, tail.length - start);
    for (let length = limit; length >= 2; length -= 1) {
      const entry = this.affixes.get(tail.slice(start, start + length));
      if (entry) {
        return { length, entry };
      }
    }
    return null;
  }
}

const CITATION_ENDINGS = ["", "q", "k", "t", "voq", "poq", "rpoq", "ppoq", "oq", "vaa", "paa", "rpaa", "aa", "ssuaq", "aq", "it"];

// Common inflectional endings, matched against the end of a word.
const INFLECTIONS = Object.entries({
  "I (indicative)": "punga vunga",
  "you (indicative)": "putit vutit",
  "he/she/it (indicative)": "poq voq",
  "we (indicative)": "pugut vugut",
  "you all (indicative)": "pusi vusi",
  "they (indicative)": "put vut",
  "you? (question)": "pit vit",
  "he/she/it? (question)": "pa va",
  "I … it": "para vara",
  "I … them": "pakka vakka",
  "he/she … it": "paa vaa",
  "he/she … them": "pai vai",
  "they … it": "paat vaat",
  "he/she … you": "paatit vaatit",
  "I … you": "patit vatit",
  "you … me": "parma varma",
  "he/she … me": "paanga vaanga",
  "we … it": "pagut vagut",
  "they … us": "paatigut vaatigut",
  "not; he/she/it does not": "nngilaq ngilaq",
  "not; I do not": "nngilanga",
  "not; they do not": "nngillat",
  "not; I … it not": "nngilara",
  "with / a (instrumental)": "mik",
  "with / some (instrumental plural)": "nik",
  "to (allative)": "mut",
  "to (allative plural)": "nut",
  "in, at (locative)": "mi",
  "in, at (locative plural / possessed)": "ni nni",
  "in his/her own": "mini",
  "in their own": "minni",
  "in our": "tsinni",
  "from (ablative)": "mit",
  "from (ablative plural)": "nit",
  "via, through": "kkut tigut",
  "like, as; in the language of": "tut",
  "one who; that (participle)": "soq toq",
  "those who (participle plural)": "sut",
  "and I; while I": "llunga",
  "and he/she; while (same subject)": "lluni",
  "and they; while they": "llutik",
  "… it (contemporative)": "llugu",
  "because I": "gama",
  "because he/she (same subject)": "gami",
  "because (other subject)": "mmat",
  "because they": "mmata",
  "if I": "guma",
  "if he/she (same subject)": "guni",
  "if (other subject)": "ppat",
  "if they": "ppata",
  "whenever": "gaangat gaangami",
  "let me": "langa",
  "let's": "lta",
})
  .flatMap(([meaning, forms]) => forms.split(" ").map((form) => ({ form, entry: { kl: form, en: meaning, da: "" } })))
  .sort((a, b) => b.form.length - a.form.length);

function inflectionOf(tail) {
  return INFLECTIONS.find((ending) => tail.length >= ending.form.length && tail.endsWith(ending.form)) ?? null;
}

function stemCandidates(prefix) {
  const out = CITATION_ENDINGS.map((ending) => prefix + ending);
  // Before uvulars i/u surface as e/o: qimmi- → qimmeq, illu- stays illu.
  const last = prefix.at(-1);
  if (last === "i") {
    const base = prefix.slice(0, -1);
    out.push(base + "eq", base + "erpoq", base + "erpaa", base + "eraa");
  }
  if (last === "u") {
    const base = prefix.slice(0, -1);
    out.push(base + "oq", base + "orpoq", base + "orpaa");
  }
  // Stem-final consonants assimilate: nuum- → nuuk, illoqarfimmi → illoqarfik.
  if (/[mn]$/.test(prefix)) {
    out.push(
      prefix.slice(0, -1) + "k",
      prefix.slice(0, -1) + "q",
      prefix.slice(0, -1) + "t",
    );
  }
  if (/(rr|r)$/.test(prefix)) {
    out.push(prefix.replace(/r+$/, "q"), prefix.replace(/r+$/, "") + "eq");
  }
  if (/g$/.test(prefix)) {
    out.push(prefix.slice(0, -1) + "k");
  }
  return out;
}

function mergeGloss(a, b) {
  if (!b || a === b) {
    return a;
  }
  if (!a) {
    return b;
  }
  return `${a}; ${b}`;
}

// One line per analyzed word, used both in the prompt and in the UI breakdown.
export function describeAnalysis(analysis) {
  const stemGloss = gloss(analysis.entry);
  const parts = [`${analysis.entry.kl} (${stemGloss})`];
  for (const affix of analysis.affixes) {
    parts.push(`-${affix.form}- (${gloss(affix.entry)})`);
  }
  return `${analysis.word}: ${parts.join(" + ")}`;
}

export function gloss(entry) {
  const en = trimGloss(entry.en);
  const da = trimGloss(entry.da);
  if (en && da) {
    return `${en} | da: ${da}`;
  }
  return en || (da ? `da: ${da}` : "?");
}

function trimGloss(text) {
  if (!text) {
    return "";
  }
  return text.length > 90 ? `${text.slice(0, 87)}…` : text;
}
