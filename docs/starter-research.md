# ESPN Scoreboards Scraper starter: research and verification notes

Checked on 2026-12-17 against the live Apify API, the live Actor build, the Actor source, ESPN's public scoreboard endpoint and live Actor runs.

## Product facts

- Actor: `benthepythondev/espn-scoreboards-scraper` (id `kr1F73tyUX0XYTeWC`), page https://apify.com/benthepythondev/espn-scoreboards-scraper
- Live title: "ESPN Scoreboards Scraper"
- Description: "Collect ESPN Scoreboard API records and export id, type id, competitions id, name, type name, description as structured JSON, CSV or Excel data."
- Actor stats from the live API on 2026-12-17: 131 total runs including this job's two verification runs, 2 total users, 1 user in the last 7, 30 and 90 days, 29 of 29 public runs succeeded in the last 30 days, 0 ratings, 0 written reviews, 0 bookmarks
- Created 2026-07-22T01:45:12.212Z, last modified 2026-11-17T21:27:49.326Z; `totalBuilds` is 3 and the tagged `latest` build is `1.0.3` (`kYMz95lveLsWlfiyd`), finished 2026-08-06T18:39:48.572Z, SUCCEEDED
- Default run options on the Actor: build `latest`, timeout 300 seconds, memory 512 MB (the starter pins `memory=512` so the start event is charged once)
- Input schema: `sport` (enum football, basketball, baseball, hockey; default and prefill `baseball`), `league` (string; default and prefill `mlb`), `maxResults` (integer 1 to 1000; default and prefill 3). `required` is empty.
- Live sample run used for example rows: run `t4gFWc45TSYOWIf6C`, dataset `xVtwtk6wtaxZpg3rg`, started 2026-12-17T06:46:34.205Z, finished 2026-12-17T06:46:37.459Z, build `1.0.3` (`kYMz95lveLsWlfiyd`), SUCCEEDED, 3 rows for `{"sport":"baseball","league":"mlb","maxResults":3}`
- First verification run: run `cBUmXDzmon8EEI1sx`, dataset `GBwVw1yQcjbII3cHf`, started 2026-12-17T06:46:01.884Z, finished 2026-12-17T06:46:07.671Z, build `1.0.3`, SUCCEEDED, 3 rows
- The package README text and dataset schema list older field names (`type_id`, `competitions_id`, `type_name`, `description`, `slug`, `shortname`, `year`, `number`) and mention football/nfl defaults. Build `1.0.3` actually returns the fields listed in `src/main.py` and in the live rows used here. This starter documents the observed fields and leaves the Store listing text unchanged.

### Live pricing (pay per event, per plan)

| Event | Free | Bronze | Silver | Gold | Platinum | Diamond |
| --- | --- | --- | --- | --- | --- | --- |
| `apify-actor-start` | $0.00005 | $0.000045 | $0.0000425 | $0.00004 | $0.0000375 | $0.000035 |
| `apify-default-dataset-item` | $0.0025 | $0.00225 | $0.002125 | $0.002 | $0.001875 | $0.00175 |

The Free plan price is $2.50 per 1,000 results. The Store page lists "from $2.00 / 1,000 results", which is the Gold plan rate; the Diamond plan rate is $1.75 per 1,000 results. The start event is charged once per GB of memory, minimum one event. The pricing info latest entry uses the `actorChargeEvents` structure with tiered prices for all six plans.

## Source behavior verified from espn-scoreboards-scraper/apify-actor/src/main.py

- Reads `sport` (default `baseball`), `league` (default `mlb`) and `maxResults` clamped to 1 to 1000 (default 3).
- Builds the league list starting with the requested pair, then appends fallbacks in this order: `baseball/mlb`, `basketball/nba`, `hockey/nhl`, `football/nfl`, `football/college-football`, `basketball/mens-college-basketball`. It skips duplicates of the requested pair.
- Requests `https://site.api.espn.com/apis/site/v2/sports/{sport}/{league}/scoreboard` with `curl_cffi` Chrome TLS impersonation, headers `Accept`, `Accept-Language`, `Origin: https://www.espn.com` and `Referer: https://www.espn.com/`, and a 45 second timeout.
- Retries HTTP 403, 408, 425, 429, 500, 502, 503 and 504 and request exceptions up to 3 attempts with 1 and 2 second sleeps. Non-retriable statuses stop that league attempt.
- Chooses the first league whose response contains a non-empty `events` list. Rows are normalized with the actual `sport` and `league` that returned events, so fallback rows carry the fallback league rather than the requested one.
- If every league returns zero events, logs a warning and finishes with an empty dataset. There is no sentinel row and no failure. The README text says a zero-row response fails, which does not match the build 1.0.3 source.
- Normalizes one row per event with 33 fields: `id`, `uid`, `name`, `short_name`, `date`, `status_id`, `status_name`, `status_description`, `status_state`, `season_year`, `season_type`, `season_slug`, `week_number`, `competition_id`, `venue`, `neutral_site`, `attendance`, `sport`, `league`, `source`, `scraped_at`, `home_team_id`, `home_team`, `home_team_abbr`, `home_score`, `home_winner`, `home_records`, `away_team_id`, `away_team`, `away_team_abbr`, `away_score`, `away_winner` and `away_records`.
- Slices events to `events[:maxResults]` and pushes each row separately to the default dataset. `source` is the constant `ESPN Scoreboard API`; `scraped_at` is a UTC ISO timestamp.
- Uses no proxy, no upstream key, no ESPN account and no pagination. It does not fetch box scores, play-by-play, rosters, standings, odds or historical dates.

## Observed field values on build 1.0.3

- All three live sample rows carried `status_state: "pre"`, `status_name: "STATUS_SCHEDULED"`, `status_description: "Scheduled"`, `season_year: 2027`, `season_type: 1`, `season_slug: "preseason"`, `week_number: null`, `neutral_site: false`, `attendance: 0`, `home_score: "0"`, `away_score: "0"`, `home_winner: null`, `away_winner: null`, `home_records: null` and `away_records: null`.
- Scores arrive as strings, so the starter adds `home_score_number`, `away_score_number` and signed `score_margin` while preserving the original strings.
- On December 17, 2026 the default input returned three MLB preseason games: Cleveland Guardians at Cincinnati Reds (venue Goodyear Ballpark), Toronto Blue Jays at Pittsburgh Pirates (venue LECOM Park) and Philadelphia Phillies at Detroit Tigers (venue Publix Field at Joker Marchant Stadium).

## Live upstream probes (2026-12-17)

- Plain `curl` requests with a browser User-Agent to `https://site.api.espn.com/apis/site/v2/sports/baseball/mlb/scoreboard` returned HTTP 403 with an `Access Denied` CloudFront page from this server. The Actor's Chrome TLS impersonation is why the same endpoint works inside Apify.
- `https://www.espn.com/robots.txt` answered HTTP 200. It disallows several AI crawlers (including GPTBot, Google-Extended, CCBot, ChatGPT-User and anthropic-ai) and paths such as `*/boxscore?`, `*/playbyplay?` and `*/print?id`, while allowing general public scoreboard pages.
- `https://www.espn.com/mlb/scoreboard` answered HTTP 200 with about 517 KB of HTML in one probe. `https://www.espn.com/` answered HTTP 200 in one probe and HTTP 403 on a later probe from the same server, so ESPN edge rules are inconsistent for plain requests from this host.
- `https://www.espn.com/espn/story/_/page/espn_terms_of_use/espn-terms-of-use` and `https://www.espn.com/terms-of-use` answered HTTP 403 to this server. The README therefore points to the public ESPN home page and robots.txt and states that ESPN data remains subject to ESPN's terms.

## Adjacent and competing Store listings (Apify Store API and pages, 2026-12-17)

The Store search for `espn` returned 25 listings, led by multi-league ESPN actors with 116 to 170 monthly users. Direct scoreboard listings had 1 to 18 monthly users. Our Actor had 1 monthly user and 2 total users while 29 of 29 public runs succeeded in the last 30 days, so discovery and first-run clarity are the main gaps.

| Actor | Price on Free plan | Users (total / 30d) | Rating | Notes |
| --- | --- | --- | --- | --- |
| https://apify.com/hgservices/apify-actor-espn | $0.00005 start plus $0.0035 per result or game detail (Gold $0.0019) | 748 / 170 | 5.0 from 2 reviews | Live scores, schedules, box scores, odds and injuries across many leagues; 6,834 runs; 1,070 succeeded and 1 aborted of 1,071 in 30 days; 25 builds |
| https://apify.com/scrapesage/espn-sports-scraper | $0.003 per game, $0.006 game summary, $0.003 odds line, $0.002 to $0.003 other events (Gold down to $0.00112) | 707 / 134 | No ratings | Scores, odds, stats and standings for 40+ leagues; 9,396 runs; 2,402 succeeded and 36 aborted of 2,438 in 30 days; 24 builds |
| https://apify.com/lergassy/espn-scores-api | $0.0028 per game, $0.005 game detail, $0.0018 to $0.0028 other events (Gold down to $0.00126) | 80 / 18 | 5.0 from 1 rating, no written review | Scores and schedules for 33 leagues; 862 runs; 48 of 48 succeeded in 30 days; 92 builds |
| https://apify.com/parseforge/espn-mlb-scoreboard-scraper | $0.005 start plus $0.0085 per result (Gold $0.005 start plus $0.0075) | 35 / 1 | No ratings | MLB scoreboard with innings, pitchers, batters, venue, weather and probables; 267 runs; 2 of 2 succeeded in 30 days; 25 builds |
| https://apify.com/bright_oven/espn-scoreboards | $0.00005 start plus $0.001 per result | 15 / 1 | No ratings | Live and historical scores for NBA, NFL, MLB, NHL and 8 soccer leagues; 189 runs; 1 succeeded and 2 failed of 3 in 30 days; 3 builds |
| https://apify.com/benthepythondev/espn-scoreboards-scraper (this Actor) | $0.00005 start plus $0.0025 per result ($2.50 per 1,000; Gold $2.00 per 1,000) | 2 / 1 | No ratings | Current scoreboard events with 33 fields, automatic league fallback and a starter CLI; 131 runs including this job's verification runs |

At $2.50 per 1,000 results on Free, our Actor is cheaper than hgservices ($3.50 per 1,000), scrapesage ($3.00 per game), parseforge ($8.50 per 1,000 result plus $0.005 start) and lergassy ($2.80 per game), and above bright_oven ($1.00 per 1,000). The starter's difference is a runnable Python and Node.js CLI with a `--dry-run` preview, a computed worst-case charge cap, explicit fallback labeling, status buckets, numeric score helpers and run totals, plus preservation of every Actor field.

## Voice of the customer and market context

- No written reviews exist on our Actor at check time.
- Adjacent ESPN listing review on https://apify.com/hgservices/apify-actor-espn/reviews, 5 stars by ahmed_jasarevic on 2026-04-15: "Great actor for live sports data. No API key needed is a huge plus. The results are clean, and it handles filters (team/date) perfectly. Five stars for the ease of use!"
- Adjacent ESPN odds listing review on https://apify.com/zinin/nfl-mlb-odds-movement-tracker/reviews, 5 stars by pebbly_tang on 2026-10-06: "NFL & MLB Odds Movement Tracker had a solid opening game. My run completed without a hitch, and I was pleased with the output. Odds movement is an interesting layer of sports data to explore, and this actor gave me a useful starting point. Left the session happy with the results and ready to put it back in the lineup."
- Apify buyer preferences recorded in the engine playbook: buyers value clean data, per-run spending caps and easy API or n8n use, and dislike costs that climb at scale and runs without a cost estimate (https://www.trustpilot.com/review/apify.com?page=3).
- The available written reviews contain no complaints about ESPN actors. The measurable friction signals are run failures in the Store stats (2 failed of 3 for bright_oven in 30 days, 36 aborted of 2,438 for scrapesage) and higher per-result prices than our Free rate. No competitor's marketing copy, code, branding or review text was copied into the package.

The starter answers these signals with a computed `maxTotalChargeUsd` cap, a `--dry-run` preview, zero-dependency CLIs, explicit fallback flags and a plain statement that the Actor reads one scoreboard feed per run. Exact category revenue and conversion rates are not public, so this research makes no revenue claim.

## Data rights and attribution

- The Actor calls ESPN's public scoreboard endpoint at `https://site.api.espn.com/apis/site/v2/sports/{sport}/{league}/scoreboard` without a key, login or ESPN account. The starter calls the Apify Actor, not ESPN directly.
- ESPN content, including scoreboard data, remains subject to ESPN's terms and availability. ESPN's robots.txt disallows several AI crawlers and certain path patterns. The terms pages returned HTTP 403 to this server, so no clause is quoted here as verified.
- Every row preserves `source`, `scraped_at`, `sport`, `league` and event identifiers. The starter links only to Apify pages, Apify API documentation, ESPN's home page and ESPN's robots.txt. It copies no competitor code, branding, listing text or review content into the package.
- The Actor package metadata paths in `.actor/actor.json` were changed from `./Dockerfile` and `./README.md` to `../Dockerfile` and `../README.md` so apify-cli accepts the package layout. The Actor source and Store listing text were not changed.

## Why a starter for this Actor

- No public starter repository existed for this actor: `gh api repos/benthepythondev00/starter-espn-scoreboards-scraper` returned 404 on 2026-12-17, and no espn starter directory existed under `_marketing/ecosystem/`.
- The Actor had 1 monthly user and 2 total users while 29 of 29 public runs succeeded in the last 30 days. Direct scoreboard listings had 1 to 18 monthly users, so the gap is discovery and a clear first run rather than reliability.
- The Actor silently falls back to another league when the requested scoreboard is empty. The starter makes that behavior visible with `requested_sport`, `requested_league`, `is_fallback`, `fallback_used` and the summary line, and keeps the actual league on every row.
- The Actor returns 33 fields and string scores. The starter adds `status_bucket`, integer score copies, signed `score_margin`, `event_day_utc`, `source_api_url` and run totals so joins, freshness checks and spreadsheet exports need less glue code.

## What the starter adds beyond the raw Actor

| Field | Rule |
| --- | --- |
| `requested_sport`, `requested_league` | Normalized input pair echoed on every row |
| `is_fallback` | `true` when the row has both sport and league and either differs from the requested pair; `false` otherwise |
| `status_bucket` | `pre` maps to `scheduled`, `in` to `live`, `post` to `final`, anything else to `unknown` |
| `home_score_number`, `away_score_number` | Integer parsed from the score string when it is a whole number, else `null` |
| `score_margin` | `home_score_number - away_score_number`, or `null` when either score is missing |
| `event_day_utc` | Valid `YYYY-MM-DD` prefix of `date`, or `null` when `date` is missing or invalid |
| `source_api_url` | `https://site.api.espn.com/apis/site/v2/sports/{sport}/{league}/scoreboard`, or `null` |
| `records_returned` | Number of event rows in the run |
| `unique_events` | Distinct non-empty alphanumeric event `id` values |
| `fallback_used` | `true` when any row in the run has `is_fallback: true` |
| `scheduled_count`, `live_count`, `final_count`, `unknown_status_count` | Row counts per status bucket |
| `venue_count` | Rows with a non-empty venue string |
| `total_attendance` | Sum of non-negative numeric attendance values, `0` when none are present |
