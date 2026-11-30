// Turns lang-kal Constraint Grammar output (the analyzer server's response)
// into one readable line per word: stem gloss + suffix glosses + ending.

import { DERIVATION_GLOSSES } from "./kal-tags.generated.js";
import { describeAnalysis } from "./lexicon.js";

const INFLECTION_GLOSSES = {
  Ind: "statement",
  Int: "question",
  Imp: "command",
  Opt: "let/wish",
  Cau: "because/when (past)",
  Con: "if/when",
  Cont: "while/and (same clause chain)",
  Par: "that (participial)",
  Ite: "whenever",
  Neg: "without/not",
  Abs: "absolutive",
  Rel: "relative (of; transitive subject)",
  Ins: "with/a (instrumental)",
  All: "to",
  Lok: "in/at",
  Trm: "to (terminalis)",
  Abl: "from",
  Via: "through/via",
  Aeq: "like/as",
  Sg: "sg",
  Pl: "pl",
  Du: "dual",
  "1Sg": "I",
  "2Sg": "you",
  "3Sg": "he/she/it",
  "4Sg": "he/she (same as main subject)",
  "1Pl": "we",
  "2Pl": "you all",
  "3Pl": "they",
  "4Pl": "they (same as main subject)",
  "1SgO": "me",
  "2SgO": "you (object)",
  "3SgO": "him/her/it",
  "4SgO": "him/her (main subject)",
  "1PlO": "us",
  "2PlO": "you all (object)",
  "3PlO": "them",
  "4PlO": "them (main subject)",
  "1SgPoss": "my",
  "2SgPoss": "your",
  "3SgPoss": "his/her/its",
  "4SgPoss": "his/her own",
  "1PlPoss": "our",
  "2PlPoss": "your (pl)",
  "3PlPoss": "their",
  "4PlPoss": "their own",
  LU: "and",
  LI: "and/but",
  MI: "then/so",
  TAAQ: "also",
  GUUQ: "they say",
  AASIIT: "as usual",
  UNA: "it is because",
  QAAQ: "isn't it?",
  RLUNNIIT: "even/or",
  TUAQ: "only",
};

const WORD_CLASSES = new Set([
  "N",
  "V",
  "Adv",
  "Conj",
  "Pron",
  "Num",
  "Interj",
  "Prop",
  "Pali",
]);
// Parses CG stream format: "<word>" lines followed by indented reading lines.
export function parseCG(text) {
  const tokens = [];
  for (const line of text.split("\n")) {
    const word = line.match(/^"<(.*)>"/);
    if (word) {
      tokens.push({ word: word[1].trim(), readings: [] });
      continue;
    }
    const reading = line.match(/^\t+"(.*?)"\s*(.*)$/);
    if (reading && tokens.length > 0) {
      tokens
        .at(-1)
        .readings.push({
          lemma: reading[1],
          tags: reading[2].split(/\s+/).filter(Boolean),
        });
    }
  }
  return tokens.filter(
    (token) => /\p{L}/u.test(token.word) && token.word !== "¶",
  );
}

const VERB_ENDINGS = ["voq", "poq", "rpoq", "oq", "vaa", "paa", "rpaa", "aa"];
const TRANSITIVE_ENDINGS = ["vaa", "paa", "rpaa", "aa", "voq", "poq", "rpoq", "oq"];
const NOUN_ENDINGS = ["", "q", "k", "t", "it"];

// The analyzer's lemma is a bare stem (sinnattor, iter); dictionary headwords
// are citation forms (sinnattorpoq). Verb stems carry Gram/IV or Gram/TV
// before their first derivation.
function lemmaGloss(lexicon, lemma, tags) {
  if (!lexicon) {
    return null;
  }
  const firstDer = tags.findIndex((tag) => tag.startsWith("Der/"));
  const own = firstDer < 0 ? tags : tags.slice(0, firstDer);
  const verb = own.includes("Gram/IV") || own.includes("Gram/TV") || own.includes("V");
  const endings = !verb
    ? [...NOUN_ENDINGS, ...VERB_ENDINGS]
    : own.includes("Gram/TV")
      ? [...TRANSITIVE_ENDINGS, ...NOUN_ENDINGS]
      : [...VERB_ENDINGS, ...NOUN_ENDINGS];
  for (const ending of endings) {
    const entry = lexicon.lookup(lemma + ending);
    if (entry) {
      return entry;
    }
  }
  return null;
}

function shortGloss(entry) {
  const en = (entry.en || "").split(/[;|]/).slice(0, 2).join(";").trim();
  if (en) {
    return en;
  }
  const da = (entry.da || "").split(/[;|]/)[0].trim();
  return da ? `da: ${da}` : "";
}

// Describes one word, e.g. "itilerpunga: iterpoq (wakes up) + LIR (begins to) + V Ind 1Sg (statement, I)".
// Long compounds come back from the analyzer split into parts (tag Hyb/k-n);
// describeCG folds those parts into one line.
function describeParts(reading, lexicon) {
  const parts = [];
  const entry = lemmaGloss(lexicon, reading.lemma, reading.tags);
  parts.push(entry ? `${entry.kl} (${shortGloss(entry)})` : reading.lemma);
  const ending = [];
  const { tags } = reading;
  for (let i = 0; i < tags.length; i++) {
    const tag = tags[i];
    const der = tags[i + 1]?.match(/^Der\/(\w\w)$/);
    if (der) {
      const gloss =
        DERIVATION_GLOSSES[`${tag}/${der[1]}`] ?? DERIVATION_GLOSSES[tag];
      parts.push(gloss ? `${tag} (${gloss})` : tag);
      ending.length = 0;
      i++;
      continue;
    }
    if (WORD_CLASSES.has(tag)) {
      ending.length = 0;
      ending.push(tag);
      continue;
    }
    if (
      /^(Gram|Sem|Orth|Use|Err|Hyb|Dial|Heur|Der)\//.test(tag) ||
      /^[<@#&%]/.test(tag)
    ) {
      continue;
    }
    ending.push(tag);
  }
  if (ending.length > 0) {
    const glosses = ending
      .map((tag) => INFLECTION_GLOSSES[tag])
      .filter(Boolean);
    parts.push(
      glosses.length > 0
        ? `${ending.join(" ")} (${glosses.join(", ")})`
        : ending.join(" "),
    );
  }
  return { parts, entry };
}

function hybridPart(reading) {
  const tag = reading?.tags.find((t) => t.startsWith("Hyb/"));
  return tag ? Number(tag.match(/^Hyb\/(\d+)/)?.[1] ?? 1) : 1;
}

export function describeCG(text, lexicon) {
  const seen = new Set();
  const words = [];
  for (const token of parseCG(text)) {
    const reading = token.readings[0];
    if (hybridPart(reading) > 1 && words.length > 0) {
      words.at(-1).parts.push(...describeParts(reading, lexicon).parts);
      continue;
    }
    if (!reading || reading.tags.includes("?") || reading.tags.length === 0) {
      const guess = lexicon?.analyze(token.word);
      words.push({
        token,
        text: guess
          ? `${describeAnalysis(guess)} [analyzer didn't recognize it; dictionary guess]`
          : `${token.word}: (not recognized)`,
      });
      continue;
    }
    const { parts, entry } = describeParts(reading, lexicon);
    words.push({ token, parts, entry, lemma: reading.lemma });
  }
  const lines = [];
  for (const word of words) {
    const key = word.token.word.toLowerCase();
    if (seen.has(key)) {
      continue;
    }
    seen.add(key);
    if (word.text) {
      lines.push(word.text);
      continue;
    }
    // Lexicalized derivations (ilisimatusarfik "university") are often in the
    // dictionary as whole words: mention the longest dictionary stem too.
    const longer = lexicon?.analyze(word.token.word);
    if (
      longer &&
      longer.entry !== word.entry &&
      longer.entry.kl.length > word.lemma.length + 2
    ) {
      word.parts.push(
        `[dictionary word: ${longer.entry.kl} (${shortGloss(longer.entry)})]`,
      );
    }
    const alternatives =
      word.token.readings.length > 1
        ? ` [${word.token.readings.length - 1} other reading(s)]`
        : "";
    lines.push(`${word.token.word}: ${word.parts.join(" + ")}${alternatives}`);
  }
  return lines;
}
