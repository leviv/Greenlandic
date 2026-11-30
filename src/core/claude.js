// Streams a translation from Claude, either straight from the browser with the
// user's own API key, or through a proxy that holds the key (server/worker.js).

import Anthropic from "@anthropic-ai/sdk";
import { buildSystemPrompt, buildUserMessage } from "./prompt.js";

export const MODEL = "claude-opus-5-5";

export function createClient({ apiKey, proxyUrl }) {
  if (proxyUrl) {
    return new Anthropic({
      apiKey: "proxy",
      baseURL: proxyUrl.replace(/\/$/, ""),
      dangerouslyAllowBrowser: true,
      maxRetries: 1,
    });
  }
  return new Anthropic({
    apiKey,
    dangerouslyAllowBrowser: true,
    maxRetries: 1,
  });
}

// Returns the full translation; calls onText with the text so far while streaming.
export async function translateWithClaude({
  client,
  text,
  target = "en",
  lexicon,
  exampleIndex,
  onText,
  signal,
}) {
  const examples = exampleIndex ? exampleIndex.search(text, 10) : [];
  const stream = client.beta.messages.stream(
    {
      model: MODEL,
      max_tokens: 16000,
      betas: ["server-side-fallback-2026-07-01"],
      fallbacks: "default",
      output_config: { effort: "medium" },
      system: [
        {
          type: "text",
          text: buildSystemPrompt(target),
          cache_control: { type: "ephemeral", ttl: "1h" },
        },
      ],
      messages: [
        {
          role: "user",
          content: buildUserMessage({ text, target, lexicon, examples }),
        },
      ],
    },
    { signal },
  );

  let output = "";
  stream.on("text", (delta) => {
    output += delta;
    onText?.(output);
  });
  const message = await stream.finalMessage();
  if (message.stop_reason === "refusal") {
    throw new Error("Claude declined to translate this text.");
  }
  return output.trim();
}
