// Retrieves parallel example sentences that share stems with the input.
// Greenlandic words begin with their stem, so word prefixes are a cheap,
// strong proxy for "uses the same stem".

import { foldWord, words } from "./normalize.js";

// pair: [kl, en, da]
export class ExampleIndex {
  constructor(pairs) {
    this.pairs = pairs;
    this.postings = new Map();
    pairs.forEach((pair, id) => {
      for (const key of new Set(keysFor(pair[0]))) {
        let list = this.postings.get(key);
        if (!list) {
          list = [];
          this.postings.set(key, list);
        }
        list.push(id);
      }
    });
  }

  search(text, limit = 8) {
    const total = this.pairs.length;
    const scores = new Map();
    for (const key of new Set(keysFor(text))) {
      const list = this.postings.get(key);
      if (!list || list.length > total * 0.05) {
        continue;
      }
      const weight =
        Math.log(total / list.length) * (key.startsWith("=") ? 1.5 : 1);
      for (const id of list) {
        scores.set(id, (scores.get(id) ?? 0) + weight);
      }
    }
    const ranked = [...scores.entries()]
      .map(([id, score]) => {
        const [kl, en] = this.pairs[id];
        // Prefer English pairs and short, focused sentences.
        const lengthPenalty = Math.log(2 + kl.length / 60);
        return { id, score: (score * (en ? 1.2 : 1)) / lengthPenalty };
      })
      .sort((a, b) => b.score - a.score);

    const chosen = [];
    const seen = new Set();
    for (const { id } of ranked) {
      const pair = this.pairs[id];
      const signature = foldWord(pair[0]).slice(0, 40);
      if (seen.has(signature)) {
        continue;
      }
      seen.add(signature);
      chosen.push(pair);
      if (chosen.length >= limit) {
        break;
      }
    }
    return chosen;
  }
}

function keysFor(text) {
  const keys = [];
  for (const raw of words(text)) {
    const word = foldWord(raw);
    if (word.length < 3) {
      continue;
    }
    keys.push(`=${word}`);
    if (word.length >= 5) {
      keys.push(word.slice(0, 4));
    }
    if (word.length >= 7) {
      keys.push(word.slice(0, 6));
    }
  }
  return keys;
}
