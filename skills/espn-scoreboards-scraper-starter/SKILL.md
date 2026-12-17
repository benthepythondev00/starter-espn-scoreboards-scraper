---
name: espn-scoreboards-scraper-starter
description: Fetch current ESPN scoreboard events for football, basketball, baseball or hockey leagues with the ESPN Scoreboards Scraper Apify Actor, returning structured rows with event id, matchup, date, status, season, venue, attendance, sport, league, home and away team fields and derived fallback, status bucket, score and source URL fields. Use for sports scoreboards, schedules, live scores, game CSV exports and Apify API examples.
---

# ESPN Scoreboards Scraper Starter

## What this skill does

This skill runs the public [ESPN Scoreboards Scraper Apify Actor](https://apify.com/benthepythondev/espn-scoreboards-scraper) and returns structured rows for current ESPN scoreboard events. Each row carries `id`, `uid`, `name`, `short_name`, `date`, `status_id`, `status_name`, `status_description`, `status_state`, `season_year`, `season_type`, `season_slug`, `week_number`, `competition_id`, `venue`, `neutral_site`, `attendance`, `sport`, `league`, `source`, `scraped_at`, `home_team_id`, `home_team`, `home_team_abbr`, `home_score`, `home_winner`, `home_records`, `away_team_id`, `away_team`, `away_team_abbr`, `away_score`, `away_winner` and `away_records`. The starter adds `requested_sport`, `requested_league`, `is_fallback`, `status_bucket`, `home_score_number`, `away_score_number`, `score_margin`, `event_day_utc`, `source_api_url` and run totals. No ESPN account, login or API key is needed.

Use it when a task asks for current ESPN scoreboard data, game schedules, live or final scores, or a CSV of events for one sport and league. Do not use it for play-by-play, box scores, rosters, standings, betting odds or historical dates; the Actor reads one scoreboard feed per run.

## Setup

1. Get an Apify API token from [Apify Console](https://console.apify.com/settings/integrations) and export it as `APIFY_TOKEN`.
2. Run the bundled starter from this repository:

```bash
python3 python/espn_scoreboards_cli.py --sport baseball --league mlb --max-results 3 --output games.json --csv games.csv
```

3. Or call the Actor directly:

```bash
curl -sS -X POST "https://api.apify.com/v2/acts/benthepythondev~espn-scoreboards-scraper/run-sync-get-dataset-items?maxTotalChargeUsd=0.00755&memory=512" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"sport":"baseball","league":"mlb","maxResults":3}'
```

4. Or use the Node.js client with the same flags:

```bash
node node/espn_scoreboards_cli.mjs --sport baseball --league mlb --max-results 3 --output games.json --csv games.csv
```

## Inputs

| Field | Type | Notes |
| --- | --- | --- |
| `sport` | string | `football`, `basketball`, `baseball` or `hockey`; Actor default and prefill is `baseball` |
| `league` | string | ESPN league slug such as `mlb`, `nfl`, `nba` or `nhl`; Actor default and prefill is `mlb` |
| `maxResults` | integer | 1 to 1000 saved rows; Actor default and prefill is 3 |

When the requested league has no events, the Actor falls back through `baseball/mlb`, `basketball/nba`, `hockey/nhl`, `football/nfl`, `football/college-football` and `basketball/mens-college-basketball`. Rows keep the league actually used, and the starter sets `is_fallback: true` when it differs from the requested pair.

## Output fields

See [README.md](https://github.com/benthepythondev00/starter-espn-scoreboards-scraper/blob/main/README.md) for the full field table. Score strings such as `home_score: "0"` stay untouched; the starter adds integer copies in `home_score_number` and `away_score_number`, a signed `score_margin`, `status_bucket` (`scheduled`, `live`, `final` or `unknown`), `event_day_utc` and `source_api_url`.

## Cost rule

The Free Apify plan charges `$0.00005` per Actor Start event and `$0.0025` per saved result, so default `maxResults=3` at 512 MB caps at `$0.00755`. Higher plans pay between `$0.00175` and `$0.00225` per result. Pass `maxTotalChargeUsd`, keep `maxResults` small during exploration, and use `--dry-run` to inspect the request before spending.

## Files

- `python/espn_scoreboards_cli.py` and `node/espn_scoreboards_cli.mjs`: zero-dependency CLIs with `--dry-run`, `--output` and `--csv`
- `examples/sample-input.json` and `examples/sample-output.json`: default input and three real rows from live run `t4gFWc45TSYOWIf6C` on 2026-12-17
- `schema/`: Actor input, dataset and output schemas plus a live snapshot
- `docs/starter-research.md`: pricing, competitor listings, review quotes, source behavior and data rights
- `llms.txt`: machine-readable summary

## Limits

ESPN scoreboards change continuously, so rows from a past run expire once games finish or roll off the feed. The site API can answer HTTP 403 to plain cloud HTTP clients; the Actor uses browser TLS impersonation. Empty results return `[]` without a sentinel row. Preserve `source`, `scraped_at` and event identifiers, and do not imply ESPN endorsement.
