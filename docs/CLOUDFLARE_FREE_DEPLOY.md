# Cloudflare Workers free frontend - recovery and deployment

## Confirmed repo mismatch

The Cloudflare Worker connected to GitHub is called match-predictor.
The repository has Next.js 14 under frontend and Python FastAPI under backend,
but previously had no Wrangler configuration, root build, or Worker entry point.
Cloudflare Workers cannot execute the Python FastAPI service as-is.
GitHub reports that Cloudflare Workers Builds fails, but does not expose the
private Cloudflare build log. The exact prior error is not verified.

## What this branch does

- Adds the matching root wrangler.jsonc and a tiny static-assets Worker.
- Exports Next.js 14 pages as HTML/JS instead of using an unsupported modern
  OpenNext adapter or forcing a major Next.js version upgrade.
- Changes dynamic match route to /match/?id=123 for static export.
- Worker redirects old /match/123 links to the static query route.
- Keeps normal Next.js dev/Node/Docker builds unchanged by default.
- Proxies GET /api/* to a separately hosted FastAPI backend via HTTPS.
- Provides a useful 503 when the backend URL is not configured or reachable.
- Uses no paid models, providers or sports API calls during builds and tests.

## Dashboard settings to verify in Cloudflare Worker match-predictor

Repository: simojawi77-dot/match_predictor
Root directory: repository root (recommended); frontend/ is also supported with its own Wrangler config.
Build command: npm run build
Deploy command: npx wrangler deploy
Production branch: main after review; test in preview beforehand.
Wrangler config: /wrangler.jsonc (name matches match-predictor).

Wrangler also executes its build.command during deploy, so a separately
configured build command may repeat the export. This costs no provider calls.

## Required backend configuration

Set Worker runtime variable API_BACKEND_URL to the PUBLIC HTTPS origin of the
existing FastAPI service, e.g. https://your-backend.example (illustrative only).
Never use localhost or a Football-Data API endpoint here. The FastAPI server
and API key must be deployed separately; a Cloudflare Worker cannot execute
the Python app as-is. The Worker proxies GET/HEAD; POST is blocked to keep
the CPU-heavy MS Brain experiment private.

Never expose provider API keys in NEXT_PUBLIC_* build variables or GitHub.
With no backend URL the pages are static and /api returns 503. A local
/api/matches/data-status diagnostic shows backend_configured:false.
Thus frontend deployment alone does not make match data available.

## Offline tests and limitations

GitHub CI tests Worker routing and proxying with mock requests, runs a Next.js
static export and Wrangler --dry-run, and validates exported HTML pages.
No external football-data request occurs, and no Cloudflare token is needed.

This PR is based on Draft PR #3 (data fixes). Draft PR #1 (provider free-tier
rate limiting) is separate. The branch must not be merged until reviewed.
An accessible HTTPS FastAPI backend and private Cloudflare build settings
remain externally managed; check the account dashboard for deployment errors.

Cloudflare Free plans have quotas, and availability must be verified before
any production rollout. Do not assume unlimited requests or resources.

## Alternative Cloudflare root: frontend/

If the existing Cloudflare Git Build root is configured as frontend/, the
frontend/wrangler.jsonc config uses the same Worker name match-predictor,
reads ../cloudflare/worker.mjs, exports Next.js with the static flag, and
serves frontend/out. Use build command npm run build and deploy command
npx wrangler deploy from frontend/. GitHub CI validates both root positions.

This covers root-directory differences in the repository; it cannot solve
missing Cloudflare account permissions, invalid build tokens, or a backend
that is not yet deployed. If build checks fail, inspect the private build
logs and correct the account-side configuration.


## Preventing accidental free API quota exhaustion

The public Worker API proxy is **disabled by default**. Do not enable it unless
the Redis-backed provider quota guard from Draft PR #1 is deployed on FastAPI,
Redis is operational, and a reachable HTTPS FastAPI origin is configured.

To enable the gateway after those checks, set BOTH Cloudflare Worker runtime
variables:

    API_BACKEND_URL=https://your-actual-https-fastapi-origin
    API_PROXY_ENABLED=true

Only the actual deployed origin works; the example URL is not a live server.
The local /api/matches/data-status responds without provider requests and
reports backend_configured and proxy_enabled. The backend must separately
be protected against its own quotas; Cloudflare's free daily Worker request
limit is NOT a replacement for Football-Data's 10 requests/minute limit.

The Cloudflare Worker only passes GET/HEAD reads, and never takes betting odds,
coupon amounts or AI-training payloads from a public browser.
