/**
 * Free Cloudflare Workers frontend: static assets plus /api reverse proxy.
 *
 * FastAPI/MS Brain run separately. Cloudflare never receives provider secrets.
 * Set API_BACKEND_URL to the publicly reachable HTTPS FastAPI origin.
 */
const jsonHeaders = {
  "Content-Type": "application/json; charset=utf-8",
  "Cache-Control": "no-store",
};

function errorResponse(status, message) {
  return new Response(JSON.stringify({ detail: message }), {
    status, headers: jsonHeaders,
  });
}

function configuredBackend(env) {
  const raw = typeof env.API_BACKEND_URL === "string"
    ? env.API_BACKEND_URL.trim()
    : "";
  if (!raw) return null;
  try {
    const url = new URL(raw);
    if (
      url.protocol !== "https:" ||
      url.username || url.password ||
      url.search || url.hash ||
      (url.pathname !== "/" && url.pathname !== "")
    ) {
      return null;
    }
    return url;
  } catch {
    return null;
  }
}

export default {
  async fetch(request, env) {
    const incoming = new URL(request.url);
    const legacy = /^\/match\/(\d+)\/?$/.exec(incoming.pathname);
    if (legacy) {
      const to = new URL(
        "/match/?id=" + encodeURIComponent(legacy[1]), incoming.origin,
      );
      return Response.redirect(to, 308);
    }

    if (incoming.pathname.startsWith("/api/")) {
      const backend = configuredBackend(env);
      // Never expose an unprotected backend by accident. After the Redis
      // per-provider quota guard in PR #1 is deployed and verified, the
      // operator can opt in by setting API_PROXY_ENABLED=true.
      const enabled = env.API_PROXY_ENABLED === "true";
      if (incoming.pathname === "/api/matches/data-status") {
        return new Response(
          JSON.stringify({
            cloudflare: {
              backend_configured: Boolean(backend),
              proxy_enabled: enabled,
              external_football_api_requests: 0,
            },
            detail: backend && enabled
              ? "Gateway configured; upstream health not checked"
              : "Gateway disabled or backend not configured",
          }),
          { status: 200, headers: jsonHeaders },
        );
      }
      if (!backend || !enabled) {
        return errorResponse(
          503,
          "واجهة الموقع خدامة، ولكن FastAPI Proxy معطّل حتى تتفعّل حماية الحصة المجانية.",
        );
      }

      // The public site uses GET-only analysis. Blocking arbitrary writes
      // also protects the experimental MS Brain training endpoint.
      if (request.method !== "GET" && request.method !== "HEAD") {
        return errorResponse(
          405,
          "Cloudflare gateway allows read-only API requests only.",
        );
      }

      const destination = new URL(incoming.pathname + incoming.search, backend);
      const headers = new Headers({ Accept: "application/json" });
      try {
        const response = await fetch(destination, {
          method: request.method,
          headers,
          redirect: "manual",
        });
        if (response.status >= 300 && response.status < 400) {
          return errorResponse(502, "FastAPI returned an unexpected redirect.");
        }
        if (response.status >= 500 && response.status !== 503) {
          return errorResponse(502, "FastAPI backend returned an error.");
        }
        return response;
      } catch {
        return errorResponse(
          502,
          "تعذر الاتصال بـFastAPI. تأكد من نشر Backend على عنوان HTTPS قابل للوصول.",
        );
      }
    }

    return env.ASSETS.fetch(request);
  },
};
