// Service worker: runs translations for content scripts, streaming results
// back over a port.

import { createClient, translateWithClaude } from "../core/claude.js";
import { ExampleIndex } from "../core/examples.js";
import { Lexicon } from "../core/lexicon.js";
import { activeEngine, getSettings } from "./settings.js";

let dataPromise = null;
function loadData() {
  if (!dataPromise) {
    dataPromise = Promise.all([
      fetch(chrome.runtime.getURL("data/lexicon.json")).then((response) => response.json()),
      fetch(chrome.runtime.getURL("data/examples.json")).then((response) => response.json()),
    ]).then(([entries, pairs]) => ({ lexicon: new Lexicon(entries), examples: new ExampleIndex(pairs) }));
  }
  return dataPromise;
}

// ---------- on-device engine via the offscreen document ----------

const localJobs = new Map();
let nextLocalJob = 0;

async function ensureOffscreen() {
  const contexts = await chrome.runtime.getContexts({ contextTypes: ["OFFSCREEN_DOCUMENT"] });
  if (contexts.length > 0) {
    return;
  }
  await chrome.offscreen.createDocument({
    url: "offscreen.html",
    reasons: ["WORKERS"],
    justification: "Runs the on-device Greenlandic translation model.",
  });
}

async function translateLocally(text, onText) {
  await ensureOffscreen();
  return new Promise((resolve, reject) => {
    const jobId = ++nextLocalJob;
    localJobs.set(jobId, { resolve, reject, onText });
    chrome.runtime.sendMessage({ target: "offscreen", type: "translate", jobId, text });
  });
}

chrome.runtime.onMessage.addListener((message) => {
  if (message.type === "open-options") {
    chrome.runtime.openOptionsPage();
    return;
  }
  if (message.target !== "background") {
    return;
  }
  if (message.type === "local-progress") {
    for (const job of localJobs.values()) {
      job.onText(null, `Downloading model… ${Math.round(message.progress)}%`);
    }
    return;
  }
  const job = localJobs.get(message.jobId);
  if (!job) {
    return;
  }
  if (message.kind === "partial") {
    job.onText(message.text);
  } else if (message.kind === "done") {
    localJobs.delete(message.jobId);
    job.resolve(message.text);
  } else if (message.kind === "error") {
    localJobs.delete(message.jobId);
    job.reject(new Error(message.message));
  }
});

// ---------- requests from content scripts ----------

chrome.runtime.onConnect.addListener((port) => {
  if (port.name !== "translate") {
    return;
  }
  const controller = new AbortController();
  port.onDisconnect.addListener(() => controller.abort());
  port.onMessage.addListener(async ({ text }) => {
    const send = (message) => {
      if (!controller.signal.aborted) {
        port.postMessage(message);
      }
    };
    try {
      const settings = await getSettings();
      const engine = activeEngine(settings);
      let result;
      if (engine === "claude") {
        const data = await loadData();
        result = await translateWithClaude({
          client: createClient({ apiKey: settings.apiKey, proxyUrl: settings.proxyUrl }),
          text,
          lexicon: data.lexicon,
          exampleIndex: data.examples,
          signal: controller.signal,
          onText: (partial) => send({ type: "partial", text: partial }),
        });
      } else {
        result = await translateLocally(text, (partial, status) => send({ type: "partial", text: partial, status }));
      }
      send({ type: "done", text: result, engine });
    } catch (error) {
      send({ type: "error", message: String(error?.message ?? error) });
    }
  });
});

chrome.action.onClicked.addListener(() => {
  chrome.tabs.create({ url: "https://leviv.cool/Greenlandic/" });
});

chrome.runtime.onInstalled.addListener(() => {
  chrome.contextMenus.create({ id: "translate-selection", title: "Translate Greenlandic selection", contexts: ["selection"] });
});

chrome.contextMenus.onClicked.addListener((info, tab) => {
  if (info.menuItemId === "translate-selection" && tab?.id) {
    chrome.tabs.sendMessage(tab.id, { type: "translate-selection", text: info.selectionText });
  }
});
