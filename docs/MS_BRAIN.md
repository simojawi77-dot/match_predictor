# MS Brain v0.1 — zero-cost miniature football model

**Experimental only**. This is a learned statistical Poisson goal model with
team attack, team defence, and home advantage, optimized locally from historical
match results. It is **not** a language model, chatbot or betting oracle.
There are no new paid dependencies and no runtime football API calls.

## How it integrates

- The existing live GET analysis pipeline stays unchanged.
- POST /api/ai/predict trains from historical snapshots supplied **in the request**;
  it must not be exposed as a publicly expensive open endpoint without auth,
  request limits or a local model-snapshot storage layer.
- GET /api/ai/capabilities explains its available and unsupported markets.
- Payload requires home/away IDs, target kickoff, the pre-match cutoff, and an array
  of <=800 historical matches with final goals, kickoff, publication timestamp and
  a nonempty source. Provenance is supplied by the caller, not independently
  verified by this prototype.

## Training gates and data leakage

- At least 40 finished historical matches, and at least six matches for each
  target team, are required before emitting any experimental numeric forecast.
  These are implementation minimums, **not evidence of calibration**.
- History is filtered by kickoff < target kickoff AND result
  available_at <= pre-match cutoff. Duplicated match IDs are rejected.
- Later results are excluded even when a fixture exists in a downloaded archive.
- Open/closed scenarios are computed **separately** only when each subset independently
  meets those training gates and has documented historical labels. **No +/-20%**
  invented multipliers. Do not infer regime probabilities or average them 50/50.
- Comparables require opponent strength rating with a source, and match the
  historical venue; known, sourced tactical style is also checked. The strength
  distance of 0.15 is an uncalibrated descriptive filtering threshold and
  **never** reweights a market probability. Similar-opponent training itself
  needs a later carefully evaluated feature model.
- Optional verified full goal-event timelines are grouped in six 15-minute bins.
  When events are incomplete or absent, time-market P remains unavailable.
- Important/regular absences, returning players, tactics, and first scorer:
  not yet trained, and never silently inferred from unavailable free data.

## Output

- An exploratory 1X2, BTTS, Over/Under 2.5, Over/Under 3.5 probability
  distribution, all from a coherent Poisson score matrix.
- Goal rates are learned from observed past match results and are not xG.
- R remains **Low**, upper bound 0.44, and calibrated=false, regardless of sample
  size. Future chronological walk-forward testing and calibration are required.
- No odds, no coupon, no Over 0.5, no Over 1.5, and no total-goals lines >3.5.
- Shots on target are descriptive only.

## Run tests

From repository root, run:

    PYTHONPATH=backend python -m pytest -q backend/app/tests

The GitHub Actions tests use local synthetic fixtures and blank external API keys.
Do not use synthetic fixtures as proof of real-world forecast accuracy.

## Next planned steps

1. Store historical snapshots and their real observed_at timestamp locally.
2. Schedule legally permitted batch collection within free API request limits.
3. Add a true chronological out-of-sample benchmark and Brier/log loss.
4. Integrate source-verified player status, match importance, and tactical
   opponent comparison as tested features; no arbitrary weights.
5. Train independent temporal/half models only after acquiring minute events,
   substitutions and lineups from free, permitted sources.
6. Surface all evidence and coverage in frontend without claiming certainty.

## CPU and free-host protection

- POST /api/ai/predict is **disabled by default** (MS_BRAIN_ENABLED=false).
- To test on a trusted local Docker backend, explicitly set MS_BRAIN_ENABLED=true
  and ensure Redis is reachable. The route reserves a global 4/min compute slot
  with an atomic Redis window. A Redis outage blocks work (fails closed).
- Do not expose this compute endpoint publicly without authentication and a
  per-user/request-body rate limit: the 4/min cap is only the initial cost guard.
- The request is bounded to 800 historical games and 40 goal events per game.
