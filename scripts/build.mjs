// Builds the static site into docs/ (served by GitHub Pages) and the Chrome
// extension into extension/dist/.
//
//   node scripts/build.mjs            site + extension
//   MODEL_DIR=build/model-final ...   choose the on-device model to ship

import { build } from "esbuild";
import fs from "node:fs";
import path from "node:path";
import { MODEL_ID } from "../src/core/model-version.js";

const root = path.resolve(
  path.dirname(new URL(import.meta.url).pathname),
  "..",
);
const r = (...parts) => path.join(root, ...parts);
const modelDir = r(
  process.env.MODEL_DIR ??
    (fs.existsSync(r("build/model-final"))
      ? "build/model-final"
      : "build/model-baseline"),
);

const MODEL_FILES = [
  "config.json",
  "generation_config.json",
  "tokenizer.json",
  "tokenizer_config.json",
  "onnx/encoder_model_quantized.onnx",
  "onnx/decoder_model_merged_quantized.onnx",
];
const WASM_FILES = [
  "ort-wasm-simd-threaded.asyncify.mjs",
  "ort-wasm-simd-threaded.asyncify.wasm",
];

function copy(from, to) {
  fs.mkdirSync(path.dirname(to), { recursive: true });
  fs.copyFileSync(from, to);
}

function copyDir(from, to) {
  for (const entry of fs.readdirSync(from, { withFileTypes: true })) {
    const source = path.join(from, entry.name);
    const target = path.join(to, entry.name);
    if (entry.isDirectory()) {
      copyDir(source, target);
    } else {
      copy(source, target);
    }
  }
}

const shared = {
  bundle: true,
  format: "esm",
  minify: true,
  target: "es2022",
  legalComments: "none",
  logLevel: "warning",
};

// The site loads transformers.js from a pinned CDN build instead of bundling it.
const TRANSFORMERS_VERSION = JSON.parse(fs.readFileSync(r("node_modules/@huggingface/transformers/package.json"), "utf8")).version;
const transformersFromCdn = {
  name: "transformers-cdn",
  setup(builder) {
    builder.onResolve({ filter: /^@huggingface\/transformers$/ }, () => ({
      path: `https://cdn.jsdelivr.net/npm/@huggingface/transformers@${TRANSFORMERS_VERSION}/+esm`,
      external: true,
    }));
  },
};

async function buildSite() {
  const out = r("docs");
  fs.rmSync(out, { recursive: true, force: true });
  copyDir(r("site"), out);
  await build({
    ...shared,
    entryPoints: {
      app: r("src/site/app.js"),
      "local-worker": r("src/site/local-worker.js"),
    },
    outdir: out,
    plugins: [transformersFromCdn],
  });
  for (const file of ["lexicon.json", "examples.json"]) {
    copy(r("build/data", file), path.join(out, "data", file));
  }
  for (const file of MODEL_FILES) {
    copy(path.join(modelDir, file), path.join(out, `model/${MODEL_ID}`, file));
  }
  for (const file of WASM_FILES) {
    copy(
      r("node_modules/onnxruntime-web/dist", file),
      path.join(out, "wasm", file),
    );
  }
  fs.writeFileSync(path.join(out, ".nojekyll"), "");
  console.log(
    "site →",
    path.relative(root, out),
    "(model:",
    path.relative(root, modelDir) + ")",
  );
}

async function buildExtension() {
  const out = r("extension/dist");
  fs.rmSync(out, { recursive: true, force: true });
  copyDir(r("extension/static"), out);
  await build({
    ...shared,
    entryPoints: {
      content: r("src/extension/content.js"),
      background: r("src/extension/background.js"),
      offscreen: r("src/extension/offscreen.js"),
      options: r("src/extension/options.js"),
      "local-worker": r("src/site/local-worker.js"),
    },
    outdir: out,
  });
  // Content scripts cannot be ES modules; rebuild that one as an IIFE.
  await build({
    ...shared,
    format: "iife",
    entryPoints: [r("src/extension/content.js")],
    outfile: path.join(out, "content.js"),
  });
  for (const file of ["lexicon.json", "examples.json"]) {
    copy(r("build/data", file), path.join(out, "data", file));
  }
  for (const file of WASM_FILES) {
    copy(
      r("node_modules/onnxruntime-web/dist", file),
      path.join(out, "wasm", file),
    );
  }
  console.log("extension →", path.relative(root, out));
}

// A gist id inside a transformers.js warning trips GitHub's secret scanning.
function scrubBundles(dir) {
  for (const file of fs.readdirSync(dir)) {
    if (!file.endsWith(".js")) {
      continue;
    }
    const full = path.join(dir, file);
    const text = fs.readFileSync(full, "utf8");
    fs.writeFileSync(full, text.replace(/gist\.github\.com\/hollance\/[0-9a-f]+/g, "gist.github.com/hollance"));
  }
}

await buildSite();
scrubBundles(r("docs"));
if (fs.existsSync(r("src/extension/content.js"))) {
  await buildExtension();
  scrubBundles(r("extension/dist"));
}
