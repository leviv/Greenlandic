// Finds Greenlandic text blocks and adds a small "Translate" button under each.

import { greenlandicScore } from "../core/detect.js";

const BLOCK_SELECTOR =
  "p, li, td, th, dd, dt, blockquote, figcaption, caption, h1, h2, h3, h4, h5, h6, article, section, div, span, a, label";
const MIN_LENGTH = 25;
const MAX_LENGTH = 6000;
const MAX_BLOCKS = 300;
const THRESHOLD = 0.45;
const marked = new WeakSet();
let blockCount = 0;

const STYLE = `
:host { all: initial; display: block; margin: 4px 0 8px; font: 14px/1.5 system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; }
button { all: unset; cursor: pointer; display: inline-flex; align-items: center; gap: 6px; padding: 3px 10px 3px 8px; border-radius: 999px; border: 1px solid #dde1e6; background: #fff; color: #1a66d6; font-size: 12.5px; line-height: 1.6; }
button:hover { background: #f1f5fd; }
button img { width: 14px; height: 14px; }
.box { margin-top: 6px; padding: 10px 12px; border-left: 3px solid #d00c33; background: #f6f8fa; color: #1f2328; border-radius: 0 8px 8px 0; white-space: pre-wrap; }
.box.pending { color: #69707a; }
.meta { margin-top: 4px; font-size: 11.5px; color: #69707a; }
.meta a { color: inherit; cursor: pointer; text-decoration: underline; }
@media (prefers-color-scheme: dark) {
  button { background: #1b1e22; border-color: #2d3237; color: #7cacf8; }
  button:hover { background: #22262b; }
  .box { background: #1b1e22; color: #e8eaed; }
}`;

function ownText(element) {
  return (element.innerText ?? element.textContent ?? "").trim();
}

// A candidate block holds the text directly, not through a child block that
// would also qualify (so we attach one button per paragraph).
function hasQualifyingChild(element) {
  for (const child of element.children) {
    if (
      child.matches(BLOCK_SELECTOR) &&
      ownText(child).length >= MIN_LENGTH &&
      getComputedStyle(child).display !== "inline"
    ) {
      return true;
    }
  }
  return false;
}

function isSkippable(element) {
  if (marked.has(element) || element.isContentEditable) {
    return true;
  }
  if (element.closest("textarea, input, script, style, noscript, code, pre, nav, greenlandic-translate")) {
    return true;
  }
  const style = getComputedStyle(element);
  return style.display === "none" || style.display === "inline" || style.visibility === "hidden";
}

function scan(root = document.body) {
  if (!root || blockCount >= MAX_BLOCKS) {
    return;
  }
  const candidates = root.querySelectorAll(BLOCK_SELECTOR);
  for (const element of candidates) {
    if (blockCount >= MAX_BLOCKS) {
      return;
    }
    if (isSkippable(element)) {
      continue;
    }
    const text = ownText(element);
    if (text.length < MIN_LENGTH || text.length > MAX_LENGTH) {
      continue;
    }
    if (hasQualifyingChild(element)) {
      continue;
    }
    if (element.parentElement?.closest("[data-greenlandic-done]")) {
      continue;
    }
    if (greenlandicScore(text) < THRESHOLD) {
      continue;
    }
    marked.add(element);
    element.setAttribute("data-greenlandic-done", "");
    attachButton(element);
    blockCount += 1;
  }
}

function attachButton(element) {
  const host = document.createElement("greenlandic-translate");
  const shadow = host.attachShadow({ mode: "closed" });
  const style = document.createElement("style");
  style.textContent = STYLE;
  const button = document.createElement("button");
  const icon = document.createElement("img");
  icon.src = chrome.runtime.getURL("icons/32.png");
  icon.alt = "";
  button.append(icon, "Translate");
  shadow.append(style, button);
  button.addEventListener("click", (event) => {
    event.preventDefault();
    event.stopPropagation();
    button.remove();
    showTranslation(shadow, ownText(element));
  });
  insertAfter(element, host);
}

function insertAfter(element, host) {
  // Table cells and list items keep the button inside so layout is unchanged.
  if (/^(TD|TH|LI|DD|DT|A|SPAN|H[1-6])$/.test(element.tagName)) {
    if (element.tagName === "A" || element.tagName === "SPAN") {
      element.after(host);
      return;
    }
    element.append(host);
    return;
  }
  element.after(host);
}

function showTranslation(shadow, text) {
  const box = document.createElement("div");
  box.className = "box pending";
  box.textContent = "Translating…";
  const meta = document.createElement("div");
  meta.className = "meta";
  shadow.append(box, meta);
  translate(text, {
    onPartial: (partial, status) => {
      box.textContent = partial || status || "Translating…";
    },
    onDone: (result, engine) => {
      box.classList.remove("pending");
      box.textContent = result;
      meta.textContent =
        engine === "claude"
          ? "Translated from Greenlandic by Claude · "
          : "Translated on-device · ";
      const link = document.createElement("a");
      link.textContent =
        engine === "claude" ? "Hide" : "Better quality: add a Claude API key";
      link.addEventListener("click", () => {
        if (engine === "claude") {
          box.remove();
          meta.remove();
          return;
        }
        chrome.runtime.sendMessage({ type: "open-options" });
      });
      meta.append(link);
    },
    onError: (message) => {
      box.classList.remove("pending");
      box.textContent = `Couldn't translate: ${message}`;
    },
  });
}

function translate(text, { onPartial, onDone, onError }) {
  const port = chrome.runtime.connect({ name: "translate" });
  port.onMessage.addListener((message) => {
    if (message.type === "partial") {
      onPartial(message.text, message.status);
    } else if (message.type === "done") {
      onDone(message.text, message.engine);
      port.disconnect();
    } else if (message.type === "error") {
      onError(message.message);
      port.disconnect();
    }
  });
  port.postMessage({ text });
}

// Context-menu translation of a selection.
chrome.runtime.onMessage.addListener((message) => {
  if (message.type !== "translate-selection") {
    return;
  }
  const selection = window.getSelection();
  if (!selection || selection.rangeCount === 0) {
    return;
  }
  const range = selection.getRangeAt(0);
  const anchor =
    range.endContainer.nodeType === Node.ELEMENT_NODE
      ? range.endContainer
      : range.endContainer.parentElement;
  const block =
    anchor?.closest("p, li, td, div, blockquote, h1, h2, h3, h4, h5, h6") ??
    anchor;
  const host = document.createElement("greenlandic-translate");
  const shadow = host.attachShadow({ mode: "closed" });
  const style = document.createElement("style");
  style.textContent = STYLE;
  shadow.append(style);
  block.after(host);
  showTranslation(shadow, message.text);
});

let scanTimer = 0;
function scheduleScan() {
  clearTimeout(scanTimer);
  scanTimer = setTimeout(() => scan(), 800);
}

chrome.storage.local.get({ auto: true }).then(({ auto }) => {
  if (!auto) {
    return;
  }
  scan();
  new MutationObserver(scheduleScan).observe(document.body, {
    childList: true,
    subtree: true,
  });
});
