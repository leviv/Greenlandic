// Fast heuristic Greenlandic detector, small enough for a content script.

import { foldWord, words } from "./normalize.js";

const ENDINGS = [
  "punga",
  "vunga",
  "putit",
  "vutit",
  "pugut",
  "vugut",
  "pusi",
  "vusi",
  "poq",
  "voq",
  "puq",
  "vuq",
  "put",
  "vut",
  "pput",
  "rput",
  "para",
  "vara",
  "paa",
  "vaa",
  "pai",
  "vai",
  "paat",
  "vaat",
  "mik",
  "nik",
  "mut",
  "nut",
  "mit",
  "nit",
  "kkut",
  "tigut",
  "tut",
  "soq",
  "toq",
  "sut",
  "ssaq",
  "ssat",
  "ssuaq",
  "rsuaq",
  "nngilaq",
  "nngilanga",
  "qarpoq",
  "qarput",
  "llunga",
  "lluni",
  "llutik",
  "llugu",
  "gami",
  "mmat",
  "guni",
  "ppat",
  "nni",
  "mini",
  "anni",
  "atsinni",
  "neq",
  "nerit",
  "fik",
  "vik",
  "mioq",
  "miut",
];

const FOREIGN_STOPWORDS = new Set([
  "the",
  "and",
  "of",
  "to",
  "is",
  "in",
  "that",
  "for",
  "with",
  "this",
  "are",
  "was",
  "og",
  "det",
  "er",
  "en",
  "til",
  "at",
  "af",
  "på",
  "med",
  "som",
  "har",
  "ikke",
  "der",
  "de",
]);

const GREENLANDIC_WORDS = new Set([
  "aap",
  "naamik",
  "qujanaq",
  "qujanarsuaq",
  "aamma",
  "kisianni",
  "taamaattumik",
  "ilaa",
  "naalakkersuisut",
  "inatsisartut",
  "kalaallit",
  "nunaat",
  "nunatsinni",
  "ullumi",
  "aqagu",
  "maani",
  "tamaani",
  "taanna",
  "tamanna",
  "imaluunniit",
  "ukiumi",
  "ukioq",
  "ukiut",
]);

// Returns a score in [0, 1]; ≥ 0.5 means "probably Greenlandic".
export function greenlandicScore(text) {
  const tokens = words(text)
    .map(foldWord)
    .filter((word) => word.length > 1);
  if (tokens.length < 2) {
    return 0;
  }
  let endingHits = 0;
  let knownHits = 0;
  let foreignHits = 0;
  let letters = 0;
  let qCount = 0;
  let foreignLetters = 0;
  for (const word of tokens) {
    letters += word.length;
    qCount += (word.match(/q(?!u)/g) ?? []).length;
    foreignLetters += (word.match(/[bcdhwxyzæøå]/g) ?? []).length;
    if (FOREIGN_STOPWORDS.has(word)) {
      foreignHits += 1;
    }
    if (GREENLANDIC_WORDS.has(word)) {
      knownHits += 1;
    }
    if (word.length >= 5 && ENDINGS.some((ending) => word.endsWith(ending))) {
      endingHits += 1;
    }
  }
  const n = tokens.length;
  const avgLength = letters / n;
  const features = [
    Math.min(1, endingHits / n / 0.35),
    Math.min(1, qCount / letters / 0.035),
    Math.min(1, Math.max(0, (avgLength - 5) / 4)),
    Math.min(1, (knownHits / n) * 4),
  ];
  let score =
    features[0] * 0.4 +
    features[1] * 0.3 +
    features[2] * 0.2 +
    features[3] * 0.1;
  score *= Math.max(0, 1 - (foreignHits / n) * 3);
  score *= Math.max(0, 1 - (foreignLetters / letters) * 8);
  return Math.max(0, Math.min(1, score));
}

export function isGreenlandic(text, threshold = 0.5) {
  return greenlandicScore(text) >= threshold;
}
