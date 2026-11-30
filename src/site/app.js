import { createClient, translateWithClaude } from "../core/claude.js";
import { ExampleIndex } from "../core/examples.js";
import { Lexicon, gloss } from "../core/lexicon.js";
import { words } from "../core/normalize.js";

const $ = (id) => document.getElementById(id);
const source = $("source");
const output = $("output");
const status = $("status");
const target = $("target");
const settingsDialog = $("settings");

const STORAGE_KEY = "greenlandic-translate";
const settings = {
  engine: "",
  apiKey: "",
  proxyUrl: "",
  ...JSON.parse(localStorage.getItem(STORAGE_KEY) ?? "{}"),
};
let config = { proxyUrl: "" };

function saveSettings() {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(settings));
}

function proxyUrl() {
  return settings.proxyUrl || config.proxyUrl;
}

function claudeAvailable() {
  return Boolean(settings.apiKey || proxyUrl());
}

function activeEngine() {
  if (settings.engine === "local") {
    return "local";
  }
  return claudeAvailable() ? "claude" : "local";
}

// ---------- data ----------

let lexiconPromise = null;
let examplesPromise = null;

function loadLexicon() {
  if (!lexiconPromise) {
    lexiconPromise = fetch("data/lexicon.json")
      .then((response) => response.json())
      .then((entries) => new Lexicon(entries));
  }
  return lexiconPromise;
}

// Parallel examples are only needed by the Claude engine.
function loadExamples() {
  if (!examplesPromise) {
    examplesPromise = fetch("data/examples.json")
      .then((response) => response.json())
      .then((pairs) => new ExampleIndex(pairs));
  }
  return examplesPromise;
}

async function loadData(engine) {
  const lexicon = await loadLexicon();
  const examples = engine === "claude" ? await loadExamples() : null;
  return { lexicon, examples };
}

// ---------- on-device engine ----------

let worker = null;
let nextJob = 0;
const jobs = new Map();

function localWorker() {
  if (worker) {
    return worker;
  }
  worker = new Worker(new URL("local-worker.js", import.meta.url), {
    type: "module",
  });
  worker.onmessage = ({ data }) => {
    if (data.type === "progress") {
      setStatus(
        `Downloading on-device model… ${Math.round(data.progress)}%`,
        true,
      );
      return;
    }
    const job = jobs.get(data.id);
    if (!job) {
      return;
    }
    if (data.type === "partial") {
      job.onText(data.text);
    } else if (data.type === "done" || data.type === "ready") {
      jobs.delete(data.id);
      job.resolve(data.text);
    } else if (data.type === "error") {
      jobs.delete(data.id);
      job.reject(new Error(data.message));
    }
  };
  return worker;
}

function translateLocally(text, onText) {
  const base = new URL(".", location.href).href;
  return new Promise((resolve, reject) => {
    const id = ++nextJob;
    jobs.set(id, { resolve, reject, onText });
    localWorker().postMessage({
      id,
      type: "translate",
      text,
      modelBase: `${base}model/`,
      wasmBase: `${base}wasm/`,
    });
  });
}

// ---------- translation flow ----------

let current = null;
let debounceTimer = 0;

function setStatus(text, busy = false) {
  status.innerHTML = "";
  if (busy) {
    const spinner = document.createElement("span");
    spinner.className = "spinner";
    status.append(spinner);
  }
  status.append(text);
}

function showOutput(text, { draft = false } = {}) {
  output.classList.toggle("draft", draft);
  if (!text) {
    output.innerHTML = '<span class="placeholder">Translation</span>';
    $("copy").hidden = true;
    return;
  }
  output.textContent = text;
  $("copy").hidden = false;
}

async function translate() {
  const text = source.value.trim();
  current?.abort();
  updateHash(text);
  if (!text) {
    showOutput("");
    setStatus("");
    $("breakdown").hidden = true;
    return;
  }

  const controller = new AbortController();
  current = controller;
  const engine = activeEngine();
  output.classList.add("draft");
  setStatus(
    engine === "claude" ? "Translating with Claude…" : "Translating on-device…",
    true,
  );

  try {
    const data = await loadData(engine);
    if (controller.signal.aborted) {
      return;
    }
    renderBreakdown(text, data.lexicon);
    let result;
    if (engine === "claude") {
      const client = createClient({
        apiKey: settings.apiKey,
        proxyUrl: proxyUrl(),
      });
      result = await translateWithClaude({
        client,
        text,
        target: target.value,
        lexicon: data.lexicon,
        exampleIndex: data.examples,
        signal: controller.signal,
        onText: (partial) => {
          if (!controller.signal.aborted) {
            showOutput(partial, { draft: true });
          }
        },
      });
    } else {
      result = await translateLocally(text, (partial) => {
        if (!controller.signal.aborted) {
          showOutput(partial, { draft: true });
        }
      });
    }
    if (controller.signal.aborted) {
      return;
    }
    showOutput(result);
    setStatus(engine === "claude" ? "Claude" : "On-device model");
  } catch (error) {
    if (controller.signal.aborted) {
      return;
    }
    output.classList.remove("draft");
    console.error(error);
    setStatus(engine === "claude" ? friendlyError(error) : "The on-device model couldn't run in this browser.");
  }
}

function friendlyError(error) {
  const message = String(error?.message ?? error);
  if (/401|authentication|invalid x-api-key/i.test(message)) {
    return "Your Anthropic API key was rejected. Check it in settings.";
  }
  if (/429|rate/i.test(message)) {
    return "Too many requests right now. Try again in a moment.";
  }
  if (/fetch|network/i.test(message)) {
    return "Network error. Check your connection.";
  }
  return `Something went wrong: ${message}`;
}

function scheduleTranslate() {
  clearTimeout(debounceTimer);
  const text = source.value;
  $("clear").hidden = !text;
  $("count").textContent = text ? `${text.length.toLocaleString()}` : "";
  debounceTimer = setTimeout(
    translate,
    activeEngine() === "claude" ? 1000 : 350,
  );
}

// ---------- word breakdown ----------

function renderBreakdown(text, lexicon) {
  const list = $("breakdown-list");
  list.innerHTML = "";
  const seen = new Set();
  for (const word of words(text)) {
    const key = word.toLowerCase();
    if (seen.has(key) || seen.size >= 60) {
      continue;
    }
    seen.add(key);
    const analysis = lexicon.analyze(word);
    if (!analysis) {
      continue;
    }
    const item = document.createElement("li");
    const head = document.createElement("b");
    head.textContent = word;
    item.append(head, " ");
    const parts = [`${analysis.entry.kl} “${shortGloss(analysis.entry)}”`];
    for (const affix of analysis.affixes) {
      parts.push(`-${affix.form} “${shortGloss(affix.entry)}”`);
    }
    const detail = document.createElement("span");
    detail.className = "gloss";
    detail.textContent = parts.join(" + ");
    item.append(detail);
    list.append(item);
  }
  $("breakdown").hidden = list.children.length === 0;
}

function shortGloss(entry) {
  return gloss(entry).split(/[;|]/)[0].trim();
}

// ---------- settings, sharing, events ----------

function openSettings() {
  const form = settingsDialog.querySelector("form");
  form.engine.value = activeEngine();
  $("api-key").value = settings.apiKey;
  $("proxy-url").value = settings.proxyUrl;
  settingsDialog.showModal();
}

settingsDialog.addEventListener("close", () => {
  const form = settingsDialog.querySelector("form");
  settings.apiKey = $("api-key").value.trim();
  settings.proxyUrl = $("proxy-url").value.trim();
  settings.engine = form.engine.value || "";
  saveSettings();
  updateEngineNote();
  translate();
});

function updateEngineNote() {
  const note = $("engine-note");
  note.textContent = "";
  if (activeEngine() === "claude") {
    note.append(
      "Translating with Claude Opus 5.5, guided by a Greenlandic dictionary and real parallel texts. ",
    );
    return;
  }
  note.append("Using the free on-device model. For much better translations, ");
  const link = document.createElement("a");
  link.href = "#";
  link.textContent = "add an Anthropic API key";
  link.addEventListener("click", (event) => {
    event.preventDefault();
    openSettings();
  });
  note.append(link, ".");
}

function updateHash(text) {
  const hash = text ? `#q=${encodeURIComponent(text)}` : "";
  history.replaceState(null, "", hash || location.pathname + location.search);
}

function readHash() {
  const match = location.hash.match(/[#&]q=([^&]*)/);
  return match ? decodeURIComponent(match[1]) : "";
}

source.addEventListener("input", scheduleTranslate);
target.addEventListener("change", translate);
$("settings-button").addEventListener("click", openSettings);
$("clear").addEventListener("click", () => {
  source.value = "";
  scheduleTranslate();
  source.focus();
});
$("copy").addEventListener("click", async () => {
  await navigator.clipboard.writeText(output.textContent);
  setStatus("Copied");
});

fetch("config.json")
  .then((response) => (response.ok ? response.json() : {}))
  .catch(() => ({}))
  .then((loaded) => {
    config = { ...config, ...loaded };
    updateEngineNote();
    const initial = readHash();
    if (initial) {
      source.value = initial;
      scheduleTranslate();
    }
  });

loadLexicon();
if (activeEngine() === "claude") {
  loadExamples();
}
