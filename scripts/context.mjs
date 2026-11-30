// Prints, for each Greenlandic line in a file, the same dictionary analyses and
// retrieved examples the site sends to Claude. Used to build distillation and
// evaluation batches.
//
//   node scripts/context.mjs <input.txt> [examples-per-line] > batch.md

import fs from "node:fs";
import { ExampleIndex } from "../src/core/examples.js";
import { Lexicon } from "../src/core/lexicon.js";
import { describeCG } from "../src/core/kal-analysis.js";
import { buildUserMessage } from "../src/core/prompt.js";

const [input, perLine = "4"] = process.argv.slice(2);
const lexicon = new Lexicon(
  JSON.parse(fs.readFileSync("build/data/lexicon.json", "utf8")),
);
const examples = new ExampleIndex(
  JSON.parse(fs.readFileSync("build/data/examples.json", "utf8")),
);
const exclude = new Set(
  fs.existsSync("data/parallel/test-kl-en.tsv")
    ? fs
        .readFileSync("data/parallel/test-kl-en.tsv", "utf8")
        .split("\n")
        .map((line) => line.split("\t")[0])
    : [],
);

// Optional: CG analyses from the lang-kal analyzer, one block per input line,
// separated by "=====LINE=====" (see analyzer/).
const cgBlocks = process.env.CG_FILE
  ? fs.readFileSync(process.env.CG_FILE, "utf8").split("=====LINE=====")
  : null;

const lines = fs
  .readFileSync(input, "utf8")
  .split("\n")
  .filter((line) => line.trim());
lines.forEach((text, index) => {
  const found = examples
    .search(text, Number(perLine) + 2)
    .filter(([kl]) => !exclude.has(kl) && kl !== text)
    .slice(0, Number(perLine));
  const message = buildUserMessage({
    text,
    target: "en",
    lexicon,
    examples: found,
    analyses: cgBlocks ? describeCG(cgBlocks[index], lexicon) : null,
  }).replace(
    /\n\nTranslate the Greenlandic text into English\. Output only the translation\.$/,
    "",
  );
  console.log(`### ${index + 1}\n${message}\n`);
});
