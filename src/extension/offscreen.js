// Offscreen document: hosts the on-device model worker for the service worker.

const MODEL_BASE = "https://leviv.cool/Greenlandic/model/";
const worker = new Worker(chrome.runtime.getURL("local-worker.js"), { type: "module" });
const pending = new Map();

worker.onmessage = ({ data }) => {
  if (data.type === "progress") {
    chrome.runtime.sendMessage({ target: "background", type: "local-progress", progress: data.progress });
    return;
  }
  const job = pending.get(data.id);
  if (!job) {
    return;
  }
  chrome.runtime.sendMessage({ target: "background", type: "local-result", jobId: job.jobId, kind: data.type, text: data.text, message: data.message });
  if (data.type !== "partial") {
    pending.delete(data.id);
  }
};

let next = 0;
chrome.runtime.onMessage.addListener((message) => {
  if (message.target !== "offscreen" || message.type !== "translate") {
    return;
  }
  const id = ++next;
  pending.set(id, { jobId: message.jobId });
  worker.postMessage({ id, type: "translate", text: message.text, modelBase: MODEL_BASE, wasmBase: chrome.runtime.getURL("wasm/") });
});
