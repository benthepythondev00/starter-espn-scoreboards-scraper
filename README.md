# ESPN Scoreboards Scraper Starter: Python and Node.js CLI for Live and Scheduled Game Data

Fetch current ESPN scoreboard events and get clean game rows with the [ESPN Scoreboards Scraper Apify Actor](https://apify.com/benthepythondev/espn-scoreboards-scraper) in one terminal command. Each row returns `id`, `uid`, `name`, `short_name`, `date`, `status_id`, `status_name`, `status_description`, `status_state`, `season_year`, `season_type`, `season_slug`, `week_number`, `competition_id`, `venue`, `neutral_site`, `attendance`, `sport`, `league`, `source`, `scraped_at`, `home_team_id`, `home_team`, `home_team_abbr`, `home_score`, `home_winner`, `home_records`, `away_team_id`, `away_team`, `away_team_abbr`, `away_score`, `away_winner` and `away_records`, plus starter fields for fallback detection, status buckets, numeric scores, score margin, event day, source endpoint and run totals. Python 3.9+ and Node.js 18+ clients share the same flags and have no third-party dependencies. The Actor reads ESPN's public scoreboard feed, so you need only a free Apify API token.

The default input is `{"sport": "baseball", "league": "mlb", "maxResults": 3}` and returns 3 MLB scoreboard events. On December 17, 2026 build 1.0.3 returned three scheduled preseason games: Cleveland Guardians at Cincinnati Reds, Toronto Blue Jays at Pittsburgh Pirates and Philadelphia Phillies at Detroit Tigers. The starter summary line for that run reads `3 event(s) [baseball/mlb], 3 scheduled`. When the requested league has no events, the Actor automatically tries fallback leagues (baseball/mlb, basketball/nba, hockey/nhl, football/nfl, football/college-football, basketball/mens-college-basketball) and labels rows with the league it actually used. The starter marks those rows with `is_fallback: true` and prints the fallback in the summary line.

Last verified: December 17, 2026 against live Actor `kr1F73tyUX0XYTeWC`, build `1.0.3`, run `t4gFWc45TSYOWIf6C` (3 rows, dataset `xVtwtk6wtaxZpg3rg`).

## Quick start

1. Create a free Apify account and copy an API token from [Apify Console - API and Integrations](https://console.apify.com/settings/integrations). The Free plan includes $5 of monthly platform usage.
2. Export the token in your shell:

```bash
export APIFY_TOKEN="apify_api_..."
```

3. Fetch the default 3 MLB events with Python or Node.js:

```bash
python3 python/espn_scoreboards_cli.py
node node/espn_scoreboards_cli.mjs
```

4. Fetch 5 NBA events and write JSON plus CSV:

```bash
python3 python/espn_scoreboards_cli.py --sport basketball --league nba --max-results 5 --output games.json --csv games.csv
```

5. Preview the request and worst-case charge without calling Apify or reading a token:

```bash
node node/espn_scoreboards_cli.mjs --sport football --league nfl --max-results 20 --dry-run
```

Both commands print a JSON array of scoreboard rows. Add `--output games.json` to save the full rows or `--csv games.csv` to write a flat table for a spreadsheet, database or join.

### curl equivalent

```bash
curl -sS -X POST "https://api.apify.com/v2/acts/benthepythondev~espn-scoreboards-scraper/run-sync-get-dataset-items?maxTotalChargeUsd=0.00755&memory=512" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"sport":"baseball","league":"mlb","maxResults":3}'
```

For 20 events use `maxTotalChargeUsd=0.05005`. For 1,000 events use `maxTotalChargeUsd=2.50005`. The cap is computed from the Free plan event prices and covers the worst case of `maxResults` saved rows.

## What is included

| File | Purpose |
| --- | --- |
| `python/espn_scoreboards_cli.py` | Zero-dependency Python 3.9+ CLI for `run-sync-get-dataset-items`, with `--sport`, `--league`, `--max-results`, dry-run preview, computed charge cap, JSON and CSV output |
| `node/espn_scoreboards_cli.mjs` | Zero-dependency Node.js 18+ ESM CLI with the same flags, validation, charge cap and dry-run output |
| `examples/sample-input.json` | Ready input for the default 3 MLB events |
| `examples/sample-output.json` | Three real rows from live Actor run `t4gFWc45TSYOWIf6C` on December 17, 2026 (dataset `xVtwtk6wtaxZpg3rg`), plus starter derived fields |
| `tests/test_starter.py` | Offline unit tests for input normalization, cost caps, derived fields, CSV output, sample contracts and both CLIs in dry-run mode |
| `docs/starter-research.md` | Live pricing, adjacent listings, customer voice, upstream behavior, data rights and verification notes |
| `schema/input-schema.json` | Input schema copied from the Actor package |
| `schema/dataset-schema.json` | Dataset view schema copied from the Actor package |
| `schema/output-schema.json` | Output schema copied from the Actor package |
| `schema/actor-snapshot.json` | Live Actor identity, per-plan pricing, latest build and sample run snapshot |
| `skills/espn-scoreboards-scraper-starter/SKILL.md` | Agent Skill for coding assistants |
| `llms.txt` | Short machine-readable map for coding agents |

## CLI options

| Option | Python | Node.js | Description |
| --- | --- | --- | --- |
| Sport | `--sport basketball` | `--sport basketball` | ESPN sport family: `football`, `basketball`, `baseball` or `hockey`. Default `baseball`. |
| League | `--league nba` | `--league nba` | ESPN league slug such as `mlb`, `nfl`, `nba` or `nhl`, lowercased and trimmed. Default `mlb`. |
| Max results | `--max-results 3` | `--max-results 3` | Maximum events saved by the Actor, 1 to 1000 (default 3). Each saved row is charged as one result event. |
| Spending cap | `--max-charge 0.01` | `--max-charge 0.01` | Sent as Apify `maxTotalChargeUsd`. Default: computed worst case from `maxResults` and memory. |
| Timeout | `--timeout 300` | `--timeout 300` | Apify run timeout in seconds. |
| Memory | `--memory 512` | `--memory 512` | Apify run memory in MB, 512 to 1024 (default 512, keeps `apify-actor-start` at one event). |
| Token | `--token ...` | `--token ...` | Apify token. Default: `APIFY_TOKEN` environment variable. |
| JSON file | `--output games.json` | `--output games.json` | Write full rows to a file. |
| CSV file | `--csv games.csv` | `--csv games.csv` | Write the flat scoreboard table. |
| Dry run | `--dry-run` | `--dry-run` | Print the exact request, input and charge cap without calling Apify. |

## Inputs

| Field | Type | Notes |
| --- | --- | --- |
| `sport` | string | One of `football`, `basketball`, `baseball`, `hockey`. Actor schema default and prefill is `baseball`. |
| `league` | string | ESPN league slug. Actor schema default and prefill is `mlb`. |
| `maxResults` | integer | 1 to 1000. Actor schema default and prefill is 3. |

The Actor tries the requested `sport` and `league` first. If that scoreboard has no events, it walks the fallback list in order: `baseball/mlb`, `basketball/nba`, `hockey/nhl`, `football/nfl`, `football/college-football`, `basketball/mens-college-basketball`. Rows are labeled with the league that produced them. If every league returns zero events, the Actor finishes with an empty dataset rather than an error row.

## Output fields

Every Actor field is preserved. The starter never rewrites or drops Actor values.

| Field | Meaning |
| --- | --- |
| `id` | ESPN event identifier. |
| `uid` | ESPN global event UID, for example `s:1~l:10~e:401917876`. |
| `name` | Matchup name, for example `Cleveland Guardians at Cincinnati Reds`. |
| `short_name` | Short matchup label, for example `CLE @ CIN`. |
| `date` | ISO start time from ESPN. |
| `status_id`, `status_name`, `status_description`, `status_state` | ESPN status fields; `status_state` is `pre`, `in` or `post`. |
| `season_year`, `season_type`, `season_slug` | ESPN season fields. |
| `week_number` | Week number when ESPN supplies one. |
| `competition_id` | Competition identifier from the first competition. |
| `venue` | Venue full name. |
| `neutral_site` | Neutral site flag from ESPN. |
| `attendance` | Attendance value from ESPN, often 0 before a game starts. |
| `sport`, `league` | League the Actor actually queried, including fallback leagues. |
| `source` | Constant `ESPN Scoreboard API`. |
| `scraped_at` | UTC ISO timestamp when the Actor built the row. |
| `home_team_id`, `home_team`, `home_team_abbr`, `home_score`, `home_winner`, `home_records` | Home competitor fields as delivered by the Actor. Scores are strings, for example `"0"`. |
| `away_team_id`, `away_team`, `away_team_abbr`, `away_score`, `away_winner`, `away_records` | Away competitor fields as delivered by the Actor. |
| `requested_sport`, `requested_league` | Input values echoed on every row so fallback rows stay traceable. |
| `is_fallback` | `true` when the row `sport` or `league` differs from the requested pair. |
| `status_bucket` | `scheduled` for `pre`, `live` for `in`, `final` for `post`, else `unknown`. |
| `home_score_number`, `away_score_number` | Integer scores parsed from `home_score` and `away_score`, or `null`. |
| `score_margin` | `home_score_number - away_score_number`, or `null` when either score is missing. |
| `event_day_utc` | `YYYY-MM-DD` date portion of `date`, or `null` when `date` is missing or invalid. |
| `source_api_url` | `https://site.api.espn.com/apis/site/v2/sports/{sport}/{league}/scoreboard`, or `null` when the row lacks sport or league. |
| `records_returned` | Number of event rows in the run. |
| `unique_events` | Distinct non-empty event `id` values in the run. |
| `fallback_used` | `true` when any row in the run came from a fallback league. |
| `scheduled_count`, `live_count`, `final_count`, `unknown_status_count` | Row counts by status bucket. |
| `venue_count` | Rows with a non-empty venue string. |
| `total_attendance` | Sum of non-negative numeric attendance values, `0` when none are present. |

## How much does a run cost?

The Actor uses pay-per-event pricing. On the Free plan, `apify-actor-start` costs `$0.00005` per start event and `apify-default-dataset-item` costs `$0.0025` per saved row (`$2.50` per 1,000 results). Higher plans pay less: Bronze `$0.00225`, Silver `$0.002125`, Gold `$0.002` (`$1.60` per 1,000), Platinum `$0.001875` and Diamond `$0.00175` per result.

The starter computes the Free-plan worst-case cap as:

```
ceil(memory_mb / 1024) * $0.00005 + maxResults * $0.0025
```

Examples with the default 512 MB memory: `maxResults=3` caps at `$0.00755`; `maxResults=20` caps at `$0.05005`; `maxResults=1000` caps at `$2.50005`. Apify charges only for rows actually saved, so an empty run costs only the start event. Use `--dry-run` to inspect the request before spending.

## Limits and responsible use

- The Actor returns one row per scoreboard event for one sport and league. It does not fetch play-by-play, box scores, rosters, standings, odds or historical dates.
- The default run is small on purpose. Raise `--max-results` only after checking that the requested league returns the events you need.
- Plain Python HTTP clients can receive HTTP 403 from the ESPN site API from some cloud IPs. The Apify Actor handles this with browser TLS impersonation, which is why this starter calls the Actor instead of hitting `site.api.espn.com` directly.
- A zero-row run is possible when all leagues have no events or ESPN returns no events. The starter returns `[]` and prints `0 scoreboard events returned`; it does not invent rows.
- ESPN data remains subject to ESPN's terms and availability. Preserve `source`, `scraped_at` and event identifiers when you republish or join rows. This starter and the Actor are independent projects and are not affiliated with or endorsed by ESPN.

## FAQ

### What does the ESPN Scoreboards Scraper return?

One JSON row per scoreboard event with event id, matchup name, start time, status, season, venue, attendance, sport, league and home and away team fields (team id, name, abbreviation, score, winner and records). The starter adds fallback flags, status buckets, numeric scores, score margin, event day, source endpoint and run totals.

### Do I need an ESPN API key?

No. The Actor calls ESPN's public scoreboard feed. You only need a free Apify API token from [Apify Console](https://console.apify.com/settings/integrations).

### How do I get NFL, NBA or NHL scoreboards?

Pass the matching sport and league, for example `--sport football --league nfl`, `--sport basketball --league nba` or `--sport hockey --league nhl`. See [Apify Store](https://apify.com/benthepythondev/espn-scoreboards-scraper) for the live Actor page.

### Why do my rows show a different league than I requested?

The Actor falls back to other leagues when the requested scoreboard has no events. Check `is_fallback`, `requested_sport`, `requested_league` and the row's `sport` and `league` fields to see what happened.

### Can I export to CSV or Excel?

Yes. Add `--csv games.csv` to either CLI for a flat 51-column table. Open the default dataset in Apify Console to download JSON, CSV, Excel or JSONL from a specific run.

### How do I preview cost before running?

Run either CLI with `--dry-run`. It prints the exact Apify request URL, input, `maxTotalChargeUsd` cap and the computed Free-plan worst case without reading a token or calling Apify.

### How do I get support?

Open an issue on the Actor page or repository with the run id, a redacted input and the field you expected. Do not post API tokens or private credentials. For Actor issues, use the [ESPN Scoreboards Scraper page](https://apify.com/benthepythondev/espn-scoreboards-scraper).

## Attribution

Product: [ESPN Scoreboards Scraper](https://apify.com/benthepythondev/espn-scoreboards-scraper) by [benthepythondev](https://apify.com/benthepythondev). Data source: ESPN public scoreboard API at `https://site.api.espn.com/apis/site/v2/sports/{sport}/{league}/scoreboard`. This is an independent MIT-licensed starter, not an official ESPN or Apify product.
