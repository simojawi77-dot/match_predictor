# Match data loading: free and safe fixes

## Confirmed bugs

- The backend previously ignored FINISHED status if upcoming=true (the default).
- Football-Data uses TIMED for fixtures with a confirmed kick-off time. Fetching
  only status=SCHEDULED hid valid upcoming fixtures.
- Frontend builds hardcoded http://localhost:8000, which is the visitor's
  computer on a public deployment. The default is now same-origin /api with
  a Next.js server rewrite.
- Absent API keys were previously sent upstream as an empty token.
- Fixtures with no confirmed home-team name could make the full list fail.

## Docker/local verification

1. Store a private, valid FOOTBALL_API_KEY in the root .env file.
2. Run docker compose up --build after merging this PR.
3. Open http://localhost:3000 and test filters for upcoming, finished, all.
4. Open http://localhost:3000/api/matches/data-status: local diagnostics
   only, zero provider API requests and no secrets.
5. If Redis is down on a free-tier guarded branch, fresh provider calls stop
   to protect the free quota; cached responses may still be available.

Docker uses API_INTERNAL_URL=http://backend:8000 when compiling the
Next.js server rewrite; local Next dev defaults to http://localhost:8000.

## Cloudflare and other static deployments

Next.js server rewrites require a supported Next.js server runtime.
If hosting is truly static, supply NEXT_PUBLIC_API_URL containing the
**public HTTPS URL** of a working FastAPI backend at *frontend build time*;
also configure backend CORS to allow the specific production frontend.
Setting NEXT_PUBLIC_API_URL only at container runtime has no effect after
Next.js has already built the browser bundle.

This repository does not establish an externally accessible FastAPI URL.
A static frontend cannot host the Python FastAPI service itself.

## Free usage

- Each uncached match-list request still calls Football-Data once.
- Tests are offline and do not use external football APIs.
- This PR is based on main and independent of the ongoing MS Brain draft.
- It does not alter provider billing, add a paid service or publish secrets.
