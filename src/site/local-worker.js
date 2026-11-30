// Web Worker that runs the on-device Greenlandic→English model.

import { env, pipeline } from "@huggingface/transformers";
import { MODEL_ID } from "../core/model-version.js";

let translatorPromise = null;

function load(modelBase, wasmBase) {
  if (translatorPromise) {
    return translatorPromise;
  }
  // Served as a "remote" hub so transformers.js discovers the tokenizer files.
  env.allowLocalModels = false;
  env.allowRemoteModels = true;
  env.remoteHost = modelBase;
  env.remotePathTemplate = "{model}/";
  env.backends.onnx.wasm.wasmPaths = wasmBase;
  translatorPromise = pipeline("translation", MODEL_ID, {
    dtype: "q8",
    device: "wasm",
    progress_callback: (event) => {
      if (event.status === "progress" && event.file?.endsWith(".onnx")) {
        self.postMessage({
          type: "progress",
          file: event.file,
          progress: event.progress,
        });
      }
    },
  });
  return translatorPromise;
}

const EMOJI = /((?:\p{Extended_Pictographic}|\p{Emoji_Modifier}|\u200D|\uFE0F)+)/u;

// Translates sentence by sentence so long inputs stay within the model's window.
// Emoji end a sentence and are copied through, since the model can't output them.
function splitSentences(text) {
  const out = [];
  for (const line of text.split(/\n/)) {
    if (!line.trim()) {
      out.push({ text: "", newline: true });
      continue;
    }
    const pieces = [];
    for (const chunk of line.split(EMOJI)) {
      if (!chunk.trim()) {
        continue;
      }
      if (EMOJI.test(chunk)) {
        pieces.push({ keep: chunk.trim() });
        continue;
      }
      for (const part of chunk.match(/[^.!?]+[.!?]*\s*/g) ?? [chunk]) {
        if (part.trim()) {
          pieces.push({ text: part.trim() });
        }
      }
    }
    pieces.forEach((piece, index) =>
      out.push({ ...piece, newline: index === pieces.length - 1 }),
    );
  }
  return out;
}

self.onmessage = async (event) => {
  const { id, type, text, modelBase, wasmBase } = event.data;
  try {
    const translator = await load(modelBase, wasmBase);
    if (type === "warmup") {
      self.postMessage({ id, type: "ready" });
      return;
    }
    let output = "";
    for (const piece of splitSentences(text)) {
      if (piece.keep) {
        output += ` ${piece.keep}`;
      } else if (piece.text) {
        const [result] = await translator(piece.text, {
          num_beams: 3, no_repeat_ngram_size: 3, repetition_penalty: 1.15,
          max_new_tokens: 256,
        });
        output +=
          (output && !output.endsWith("\n") ? " " : "") +
          result.translation_text.replace(/\s+([.,!?;:])/g, "$1");
      }
      if (piece.newline) {
        output += "\n";
      }
      self.postMessage({ id, type: "partial", text: output.trim() });
    }
    self.postMessage({ id, type: "done", text: output.trim() });
  } catch (error) {
    self.postMessage({
      id,
      type: "error",
      message: String(error?.message ?? error),
    });
  }
};
