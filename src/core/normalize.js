// Text normalization shared by the site, the extension and the build scripts.

// Old (pre-1973) orthography used kra (ĸ) for q and accents for long sounds.
const OLD_ORTHOGRAPHY = [
  [/ĸ/g, "q"],
  [/[’‘`´]/g, "'"],
];

export function normalizeText(text) {
  let out = text.normalize("NFC");
  for (const [pattern, replacement] of OLD_ORTHOGRAPHY) {
    out = out.replace(pattern, replacement);
  }
  return out;
}

// Splits text into word tokens (letters, apostrophes and inner hyphens).
export function words(text) {
  return normalizeText(text).match(/[\p{L}][\p{L}'-]*/gu) ?? [];
}

export function foldWord(word) {
  return normalizeText(word)
    .toLowerCase()
    .replace(/^[-']+|[-']+$/g, "")
    .normalize("NFD")
    .replace(/[̀-ͯ]/g, "")
    .normalize("NFC");
}
