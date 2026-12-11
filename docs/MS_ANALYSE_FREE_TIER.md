# MS Analyse - free data safety and honest evidence

- Football-Data: free 10 requests/min, app guard 8/min.
- TheSportsDB: free v1 key 123 and 30 requests/min, app guard 24/min.
- NewsAPI Developer: free only for development/testing; disabled by default.
- Shared Redis atomic sliding-window quota; fail closed without Redis.
- Historical form uses eligible finished games strictly before the target kickoff.
  A four-hour post-kickoff buffer is only a conservative result-availability PROXY,
  not proof of result publication or valid data for strict walk-forward backtests.
- League season appearances are kept separate from 10-game recent form.
- Deprecated undocumented TheSportsDB injuries/team-player/events calls are not
  made by the match collector. Missing injury data does NOT prove no injuries.
- This is foundational work, not the full MS Analyse model. Tactical comparable
  opponents, two calibrated match scenarios, six goal windows, late substitutions,
  and returning players need verified data not provided by the free feed.
- Shots on target may be used for context, never as a recommended market.
- Betting odds never determine forecast probabilities.
