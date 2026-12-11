import test from "node:test";
import assert from "node:assert/strict";
import worker from "./worker.mjs";

const ASSETS = {
  fetch: async (request) =>
    new Response("asset:" + new URL(request.url).pathname),
};

test("static page stays available without a backend", async () => {
  const res = await worker.fetch(
    new Request("https://match-predictor.workers.dev/"), { ASSETS },
  );
  assert.equal(res.status, 200);
  assert.equal(await res.text(), "asset:/");
});

test("missing backend produces clear 503, without provider calls", async () => {
  const res = await worker.fetch(
    new Request("https://match-predictor.workers.dev/api/matches?status=TIMED"),
    { ASSETS },
  );
  assert.equal(res.status, 503);
  assert.match((await res.json()).detail, /FastAPI/);
});

test("local diagnostic uses zero external API requests", async () => {
  const res = await worker.fetch(
    new Request("https://match-predictor.workers.dev/api/matches/data-status"),
    { ASSETS },
  );
  assert.equal(res.status, 200);
  const body = await res.json();
  assert.equal(body.cloudflare.backend_configured, false);
  assert.equal(body.cloudflare.external_football_api_requests, 0);
});

test("legacy match URLs route to the static query page", async () => {
  const res = await worker.fetch(
    new Request("https://match-predictor.workers.dev/match/409826"),
    { ASSETS },
  );
  assert.equal(res.status, 308);
  assert.equal(
    res.headers.get("location"),
    "https://match-predictor.workers.dev/match/?id=409826",
  );
});

test("backend receives only the route and query; no browser secrets", async () => {
  const origFetch = globalThis.fetch;
  const received = [];
  globalThis.fetch = async (url, options) => {
    received.push({ url: String(url), options });
    return new Response(JSON.stringify({ count: 0, matches: [] }), {
      status: 200,
      headers: { "Content-Type": "application/json" },
    });
  };
  try {
    const req = new Request(
      "https://match-predictor.workers.dev/api/matches?status=FINISHED",
      { headers: { Authorization: "Bearer browser-secret", Cookie: "private=1" } },
    );
    const res = await worker.fetch(req, {
      ASSETS,
      API_BACKEND_URL: "https://my-backend.example.org/",
      API_PROXY_ENABLED: "true",
    });
    assert.equal(res.status, 200);
    assert.equal(
      received[0].url,
      "https://my-backend.example.org/api/matches?status=FINISHED",
    );
    assert.equal(received[0].options.headers.get("Authorization"), null);
    assert.equal(received[0].options.headers.get("Cookie"), null);
  } finally {
    globalThis.fetch = origFetch;
  }
});

test("writes are blocked, and insecure backend URLs rejected", async () => {
  let res = await worker.fetch(
    new Request("https://match-predictor.workers.dev/api/matches"),
    { ASSETS, API_BACKEND_URL: "http://localhost:8000" },
  );
  assert.equal(res.status, 503);
  res = await worker.fetch(
    new Request(
      "https://match-predictor.workers.dev/api/ai/predict",
      { method: "POST" },
    ),
    { ASSETS, API_BACKEND_URL: "https://my-backend.example.org/", API_PROXY_ENABLED: "true" },
  );
  assert.equal(res.status, 405);
});


test("configured backend stays off until provider rate guard is ready", async () => {
  const req = new Request("https://match-predictor.workers.dev/api/matches");
  const res = await worker.fetch(req, {
    ASSETS,
    API_BACKEND_URL: "https://my-backend.example.org/",
  });
  assert.equal(res.status, 503);
  assert.match((await res.json()).detail, /Proxy/);
  const status = await worker.fetch(
    new Request("https://match-predictor.workers.dev/api/matches/data-status"),
    { ASSETS, API_BACKEND_URL: "https://my-backend.example.org/" },
  );
  const info = await status.json();
  assert.equal(info.cloudflare.backend_configured, true);
  assert.equal(info.cloudflare.proxy_enabled, false);
});
