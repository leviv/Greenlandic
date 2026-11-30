import { activeEngine, getSettings } from "./settings.js";

const $ = (id) => document.getElementById(id);

const settings = await getSettings();
document.querySelector(`input[name=engine][value=${activeEngine(settings)}]`).checked = true;
$("api-key").value = settings.apiKey;
$("proxy-url").value = settings.proxyUrl;
$("auto").checked = settings.auto;

$("save").addEventListener("click", async () => {
  await chrome.storage.local.set({
    engine: document.querySelector("input[name=engine]:checked")?.value ?? "",
    apiKey: $("api-key").value.trim(),
    proxyUrl: $("proxy-url").value.trim(),
    auto: $("auto").checked,
  });
  $("saved").textContent = "Saved";
  setTimeout(() => ($("saved").textContent = ""), 1500);
});
