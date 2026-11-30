export const DEFAULTS = { engine: "", apiKey: "", proxyUrl: "", auto: true };

export async function getSettings() {
  const stored = await chrome.storage.local.get(Object.keys(DEFAULTS));
  return { ...DEFAULTS, ...stored };
}

export function activeEngine(settings) {
  if (settings.engine === "local") {
    return "local";
  }
  return settings.apiKey || settings.proxyUrl ? "claude" : "local";
}
