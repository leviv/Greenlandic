// Cloudflare Worker that lets the site and extension use Claude without each
// visitor bringing an API key. It forwards /v1/messages to Anthropic with the
// key kept as a secret, only for the translation model, with size caps and a
// per-IP rate limit.
//
// Deploy:
//   cd server && npx wrangler deploy && npx wrangler secret put ANTHROPIC_API_KEY
// then put the worker URL in site/config.json ("proxyUrl") and rebuild.

const ALLOWED_MODELS = new Set(["claude-opus-5-5"]);
const ALLOWED_ORIGINS = [
  /^https:\/\/leviv\.cool$/,
  /^https:\/\/leviv\.github\.io$/,
  /^chrome-extension:\/\//,
  /^http:\/\/localhost(:\d+)?$/,
];
const MAX_BODY_BYTES = 200_000;
const MAX_TOKENS = 16000;
const REQUESTS_PER_HOUR = 120;

const buckets = new Map();

function rateLimited(ip) {
  const now = Date.now();
  const bucket = buckets.get(ip) ?? { start: now, count: 0 };
  if (now - bucket.start > 3_600_000) {
    bucket.start = now;
    bucket.count = 0;
  }
  bucket.count += 1;
  buckets.set(ip, bucket);
  return bucket.count > REQUESTS_PER_HOUR;
}

function corsHeaders(origin) {
  const allowed = ALLOWED_ORIGINS.some((pattern) => pattern.test(origin ?? ""));
  return {
    "access-control-allow-origin": allowed ? origin : "https://leviv.cool",
    "access-control-allow-methods": "POST, OPTIONS",
    "access-control-allow-headers": "*",
    "access-control-max-age": "86400",
    vary: "origin",
  };
}

function error(status, message, headers) {
  return new Response(
    JSON.stringify({ type: "error", error: { type: "proxy_error", message } }),
    {
      status,
      headers: { ...headers, "content-type": "application/json" },
    },
  );
}

export default {
  async fetch(request, env) {
    const origin = request.headers.get("origin");
    const cors = corsHeaders(origin);
    if (request.method === "OPTIONS") {
      return new Response(null, { headers: cors });
    }
    const url = new URL(request.url);
    if (request.method !== "POST" || !url.pathname.endsWith("/v1/messages")) {
      return error(404, "Not found", cors);
    }
    if (origin && !ALLOWED_ORIGINS.some((pattern) => pattern.test(origin))) {
      return error(403, "Origin not allowed", cors);
    }
    const ip = request.headers.get("cf-connecting-ip") ?? "unknown";
    if (rateLimited(ip)) {
      return error(429, "Rate limit reached, try again later", cors);
    }
    const raw = await request.text();
    if (raw.length > MAX_BODY_BYTES) {
      return error(413, "Text too long", cors);
    }
    let body;
    try {
      body = JSON.parse(raw);
    } catch {
      return error(400, "Invalid JSON", cors);
    }
    if (!ALLOWED_MODELS.has(body.model)) {
      return error(400, "Model not allowed", cors);
    }
    body.max_tokens = Math.min(
      Number(body.max_tokens) || MAX_TOKENS,
      MAX_TOKENS,
    );
    delete body.tools;
    delete body.mcp_servers;

    const headers = {
      "content-type": "application/json",
      "x-api-key": env.ANTHROPIC_API_KEY,
      "anthropic-version":
        request.headers.get("anthropic-version") ?? "2023-06-01",
    };
    const beta = request.headers.get("anthropic-beta");
    if (beta) {
      headers["anthropic-beta"] = beta;
    }
    const upstream = await fetch("https://api.anthropic.com/v1/messages", {
      method: "POST",
      headers,
      body: JSON.stringify(body),
    });
    const responseHeaders = new Headers(cors);
    responseHeaders.set(
      "content-type",
      upstream.headers.get("content-type") ?? "application/json",
    );
    return new Response(upstream.body, {
      status: upstream.status,
      headers: responseHeaders,
    });
  },
};
