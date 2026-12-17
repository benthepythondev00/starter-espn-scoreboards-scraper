#!/usr/bin/env node
// Zero-dependency CLI starter for the ESPN Scoreboards Scraper Apify Actor.
//
// Usage:
//   export APIFY_TOKEN="apify_api_..."
//   node node/espn_scoreboards_cli.mjs
//   node node/espn_scoreboards_cli.mjs --sport basketball --league nba --max-results 5
//   node node/espn_scoreboards_cli.mjs --sport football --league nfl --csv games.csv
//   node node/espn_scoreboards_cli.mjs --dry-run

import { writeFileSync } from "node:fs";

const ACTOR_ID = "benthepythondev~espn-scoreboards-scraper";
const API_BASE = "https://api.apify.com/v2";
const PRODUCT_URL = "https://apify.com/benthepythondev/espn-scoreboards-scraper";
const TOKEN_URL = "https://console.apify.com/settings/integrations";
const SCOREBOARD_API_BASE = "https://site.api.espn.com/apis/site/v2/sports";
const DEFAULT_SPORT = "baseball";
const DEFAULT_LEAGUE = "mlb";
const DEFAULT_MAX_RESULTS = 3;
const MAX_RESULTS_LIMIT = 1000;
const SPORTS = ["football", "basketball", "baseball", "hockey"];
const START_EVENT_USD = 0.00005;
const RESULT_EVENT_USD = 0.0025;
const DEFAULT_MEMORY_MB = 512;
const MIN_MEMORY_MB = 512;
const MAX_MEMORY_MB = 1024;

const ACTOR_FIELDS = [
  "id",
  "uid",
  "name",
  "short_name",
  "date",
  "status_id",
  "status_name",
  "status_description",
  "status_state",
  "season_year",
  "season_type",
  "season_slug",
  "week_number",
  "competition_id",
  "venue",
  "neutral_site",
  "attendance",
  "sport",
  "league",
  "source",
  "scraped_at",
  "home_team_id",
  "home_team",
  "home_team_abbr",
  "home_score",
  "home_winner",
  "home_records",
  "away_team_id",
  "away_team",
  "away_team_abbr",
  "away_score",
  "away_winner",
  "away_records",
];

const DERIVED_FIELDS = [
  "requested_sport",
  "requested_league",
  "is_fallback",
  "status_bucket",
  "home_score_number",
  "away_score_number",
  "score_margin",
  "event_day_utc",
  "source_api_url",
  "records_returned",
  "unique_events",
  "fallback_used",
  "scheduled_count",
  "live_count",
  "final_count",
  "unknown_status_count",
  "venue_count",
  "total_attendance",
];

const CSV_COLUMNS = [...ACTOR_FIELDS, ...DERIVED_FIELDS];

const STATUS_BUCKETS = { pre: "scheduled", in: "live", post: "final" };
const EVENT_ID_RE = /^[0-9A-Za-z_-]+$/;
const DATE_RE = /^(\d{4})-(\d{2})-(\d{2})/;
const INT_RE = /^[+-]?\d+$/;

function normalizeSport(value = null) {
  if (value === null || value === undefined) return DEFAULT_SPORT;
  const text = String(value).trim().toLowerCase();
  if (!SPORTS.includes(text)) {
    throw new Error(`sport must be one of ${SPORTS.join(", ")}`);
  }
  return text;
}

function normalizeLeague(value = null) {
  if (value === null || value === undefined) return DEFAULT_LEAGUE;
  const text = String(value).trim().toLowerCase();
  if (!text) {
    throw new Error("league must be a non-empty slug such as mlb, nfl, nba or nhl");
  }
  return text;
}

function parseIntStrict(value, fallback) {
  if (typeof value === "number" && Number.isFinite(value)) return Math.trunc(value);
  if (typeof value === "string" && INT_RE.test(value.trim())) {
    return Number.parseInt(value.trim(), 10);
  }
  return fallback;
}

function buildInput(sport = DEFAULT_SPORT, league = DEFAULT_LEAGUE, maxResults = DEFAULT_MAX_RESULTS) {
  const sportText = normalizeSport(sport);
  const leagueText = normalizeLeague(league);
  const maxInt = parseIntStrict(maxResults, DEFAULT_MAX_RESULTS);
  return {
    sport: sportText,
    league: leagueText,
    maxResults: Math.max(1, Math.min(MAX_RESULTS_LIMIT, maxInt)),
  };
}

function estimateCap(actorInput, memoryMb = DEFAULT_MEMORY_MB) {
  const parsed = parseIntStrict(actorInput.maxResults, DEFAULT_MAX_RESULTS);
  const rows = Math.max(1, Math.min(MAX_RESULTS_LIMIT, parsed));
  const startEvents = Math.max(1, Math.ceil(Number(memoryMb) / 1024));
  return Number((startEvents * START_EVENT_USD + rows * RESULT_EVENT_USD).toFixed(6));
}

function buildRunUrl(maxChargeUsd = null, timeoutSecs = null, memoryMb = null, apiBase = API_BASE) {
  const params = new URLSearchParams();
  if (maxChargeUsd !== null) params.set("maxTotalChargeUsd", Number(maxChargeUsd).toFixed(5));
  if (timeoutSecs !== null) params.set("timeout", String(Number.parseInt(timeoutSecs, 10)));
  if (memoryMb !== null) params.set("memory", String(Number.parseInt(memoryMb, 10)));
  const query = params.toString();
  return `${apiBase}/acts/${ACTOR_ID}/run-sync-get-dataset-items${query ? `?${query}` : ""}`;
}

function numberOrNull(value) {
  if (value === null || value === undefined || typeof value === "boolean") return null;
  if (typeof value === "number") return Number.isFinite(value) ? value : null;
  const text = String(value).trim();
  if (!text) return null;
  const parsed = Number(text);
  return Number.isFinite(parsed) ? parsed : null;
}

function cleanSlug(value) {
  if (value === null || value === undefined) return "";
  return String(value).trim().toLowerCase();
}

function isFallback(row, requestedSport, requestedLeague) {
  const rowSport = cleanSlug(row.sport);
  const rowLeague = cleanSlug(row.league);
  if (!rowSport || !rowLeague) return false;
  return rowSport !== requestedSport || rowLeague !== requestedLeague;
}

function statusBucket(value) {
  return STATUS_BUCKETS[cleanSlug(value)] || "unknown";
}

function intScore(value) {
  if (value === null || value === undefined || typeof value === "boolean") return null;
  if (typeof value === "number") {
    return Number.isFinite(value) && Number.isInteger(value) ? value : null;
  }
  const text = String(value).trim();
  if (!text || !INT_RE.test(text)) return null;
  const parsed = Number.parseInt(text, 10);
  return Number.isSafeInteger(parsed) ? parsed : null;
}

function eventDayUtc(value) {
  if (value === null || value === undefined) return null;
  const match = DATE_RE.exec(String(value).trim());
  if (!match) return null;
  const year = Number.parseInt(match[1], 10);
  const month = Number.parseInt(match[2], 10);
  const day = Number.parseInt(match[3], 10);
  const date = new Date(Date.UTC(year, month - 1, day));
  if (
    date.getUTCFullYear() !== year ||
    date.getUTCMonth() !== month - 1 ||
    date.getUTCDate() !== day
  ) {
    return null;
  }
  return `${match[1]}-${match[2]}-${match[3]}`;
}

function sourceApiUrl(sport, league) {
  const sportSlug = cleanSlug(sport);
  const leagueSlug = cleanSlug(league);
  if (!sportSlug || !leagueSlug) return null;
  return `${SCOREBOARD_API_BASE}/${encodeURIComponent(sportSlug)}/${encodeURIComponent(leagueSlug)}/scoreboard`;
}

function rowFields(row, requestedSport, requestedLeague) {
  const homeScore = intScore(row.home_score);
  const awayScore = intScore(row.away_score);
  const margin = homeScore !== null && awayScore !== null ? homeScore - awayScore : null;
  return {
    requested_sport: requestedSport,
    requested_league: requestedLeague,
    is_fallback: isFallback(row, requestedSport, requestedLeague),
    status_bucket: statusBucket(row.status_state),
    home_score_number: homeScore,
    away_score_number: awayScore,
    score_margin: margin,
    event_day_utc: eventDayUtc(row.date),
    source_api_url: sourceApiUrl(row.sport, row.league),
  };
}

function eventId(row) {
  const value = row.id;
  if (value === null || value === undefined) return null;
  const text = String(value).trim();
  if (!text || !EVENT_ID_RE.test(text)) return null;
  return text;
}

function runStats(rows) {
  const ids = new Set(rows.map(eventId).filter((value) => value !== null));
  const buckets = rows.map((row) => statusBucket(row.status_state));
  const attendances = rows
    .map((row) => numberOrNull(row.attendance))
    .filter((value) => value !== null && value >= 0);
  const venues = rows.filter(
    (row) => typeof row.venue === "string" && row.venue.trim().length > 0,
  );
  return {
    records_returned: rows.length,
    unique_events: ids.size,
    fallback_used: rows.some((row) => Boolean(row.is_fallback)),
    scheduled_count: buckets.filter((bucket) => bucket === "scheduled").length,
    live_count: buckets.filter((bucket) => bucket === "live").length,
    final_count: buckets.filter((bucket) => bucket === "final").length,
    unknown_status_count: buckets.filter((bucket) => bucket === "unknown").length,
    venue_count: venues.length,
    total_attendance: attendances.length
      ? Math.trunc(attendances.reduce((sum, value) => sum + value, 0))
      : 0,
  };
}

function normalizeRows(
  rows,
  requestedSport = DEFAULT_SPORT,
  requestedLeague = DEFAULT_LEAGUE,
) {
  const sport = normalizeSport(requestedSport);
  const league = normalizeLeague(requestedLeague);
  const normalized = [];
  for (const row of rows) {
    if (row === null || typeof row !== "object" || Array.isArray(row)) continue;
    normalized.push({ ...row, ...rowFields(row, sport, league) });
  }
  const stats = runStats(normalized);
  return normalized.map((row) => ({ ...row, ...stats }));
}

function csvCell(value) {
  if (value === null || value === undefined) return "";
  if (typeof value === "boolean") return value ? "true" : "false";
  if (Array.isArray(value)) {
    return value
      .filter((item) => item !== null && item !== undefined)
      .map(csvCell)
      .join("; ");
  }
  if (typeof value === "object") return JSON.stringify(value);
  return String(value);
}

function csvValue(text) {
  if (/[",\r\n]/.test(text)) return `"${text.replaceAll('"', '""')}"`;
  return text;
}

function writeCsv(rows, path) {
  const lines = [CSV_COLUMNS.join(",")];
  for (const row of rows) {
    lines.push(
      CSV_COLUMNS.map((column) => csvValue(csvCell(row[column]))).join(","),
    );
  }
  writeFileSync(path, `${lines.join("\n")}\n`, "utf8");
}

function summarize(rows) {
  if (!rows.length) return "0 scoreboard events returned";
  const stats = runStats(rows);
  const labels = [
    ...new Set(
      rows
        .filter((row) => cleanSlug(row.sport) && cleanSlug(row.league))
        .map((row) => `${cleanSlug(row.sport)}/${cleanSlug(row.league)}`),
    ),
  ].sort();
  let summary = `${stats.records_returned} event(s) [${labels.length ? labels.join(", ") : "unknown"}]`;
  if (stats.fallback_used) {
    const requestedSport = cleanSlug(rows[0].requested_sport) || DEFAULT_SPORT;
    const requestedLeague = cleanSlug(rows[0].requested_league) || DEFAULT_LEAGUE;
    summary += ` (fallback from ${requestedSport}/${requestedLeague})`;
  }
  const parts = [];
  if (stats.scheduled_count) parts.push(`${stats.scheduled_count} scheduled`);
  if (stats.live_count) parts.push(`${stats.live_count} live`);
  if (stats.final_count) parts.push(`${stats.final_count} final`);
  if (stats.unknown_status_count) parts.push(`${stats.unknown_status_count} unknown status`);
  if (parts.length) summary += `, ${parts.join(", ")}`;
  return summary;
}

function parseArgs(argv) {
  const args = {
    sport: DEFAULT_SPORT,
    league: DEFAULT_LEAGUE,
    maxResults: DEFAULT_MAX_RESULTS,
    maxCharge: null,
    timeout: null,
    memory: DEFAULT_MEMORY_MB,
    token: null,
    output: null,
    csvPath: null,
    dryRun: false,
  };
  const valueFlags = new Map([
    ["--sport", "sport"],
    ["--league", "league"],
    ["--max-results", "maxResults"],
    ["--max-charge", "maxCharge"],
    ["--timeout", "timeout"],
    ["--memory", "memory"],
    ["--token", "token"],
    ["--output", "output"],
    ["--csv", "csvPath"],
  ]);
  for (let i = 0; i < argv.length; i += 1) {
    const item = argv[i];
    if (item === "--dry-run") {
      args.dryRun = true;
      continue;
    }
    if (item === "--help" || item === "-h") {
      printHelp();
      process.exit(0);
    }
    if (!valueFlags.has(item)) {
      fail(`unknown option ${item}`);
    }
    const key = valueFlags.get(item);
    i += 1;
    if (i >= argv.length) fail(`${item} requires a value`);
    const raw = argv[i];
    if (["maxResults", "timeout", "memory"].includes(key)) {
      if (!/^-?\d+$/.test(raw)) fail(`${item} requires an integer`);
      args[key] = Number.parseInt(raw, 10);
    } else if (key === "maxCharge") {
      const num = Number(raw);
      if (!Number.isFinite(num)) fail(`${item} requires a number`);
      args[key] = num;
    } else {
      args[key] = raw;
    }
  }
  return args;
}

function printHelp() {
  console.log(
    [
      "Fetch ESPN scoreboards with the ESPN Scoreboards Scraper Apify Actor.",
      "",
      "Options:",
      `  --sport SPORT        football, basketball, baseball or hockey (default ${DEFAULT_SPORT})`,
      `  --league SLUG        ESPN league slug such as mlb, nfl, nba or nhl (default ${DEFAULT_LEAGUE})`,
      "  --max-results N      Maximum scoreboard events saved, 1-1000 (default 3)",
      "  --max-charge USD     Apify maxTotalChargeUsd cap; defaults to the computed worst case",
      "  --timeout SECS       Apify run timeout in seconds",
      "  --memory MB          Apify run memory in MB, 512-1024 (default 512)",
      "  --token TOKEN        Apify token (default: APIFY_TOKEN environment variable)",
      "  --output FILE        Write the full JSON rows to this file",
      "  --csv FILE           Write a flat CSV to this file",
      "  --dry-run            Print the request without calling Apify",
      "",
      `Actor page: ${PRODUCT_URL}`,
    ].join("\n"),
  );
}

function fail(message) {
  console.error(`Input error: ${message}`);
  process.exit(2);
}

async function fetchRows(actorInput, token, maxChargeUsd, timeoutSecs, memoryMb) {
  const url = buildRunUrl(maxChargeUsd, timeoutSecs, memoryMb);
  let response;
  try {
    response = await fetch(url, {
      method: "POST",
      headers: {
        Authorization: `Bearer ${token}`,
        "Content-Type": "application/json",
        "User-Agent": "starter-espn-scoreboards-scraper/1.0",
      },
      body: JSON.stringify(actorInput),
    });
  } catch (error) {
    throw new Error(`Could not reach the Apify API: ${error.message}`);
  }
  const text = await response.text();
  if (!response.ok) {
    throw new Error(`Apify API returned HTTP ${response.status}: ${text.slice(0, 500)}`);
  }
  let payload;
  try {
    payload = JSON.parse(text);
  } catch (error) {
    throw new Error(`Unexpected response from the Apify API: ${text.slice(0, 500)}`);
  }
  if (!Array.isArray(payload)) {
    throw new Error(`Unexpected response from the Apify API: ${text.slice(0, 500)}`);
  }
  return payload;
}

async function main() {
  const args = parseArgs(process.argv.slice(2));
  if (args.memory < MIN_MEMORY_MB || args.memory > MAX_MEMORY_MB) {
    fail(`--memory must be between ${MIN_MEMORY_MB} and ${MAX_MEMORY_MB}`);
  }
  let payload;
  try {
    payload = buildInput(args.sport, args.league, args.maxResults);
  } catch (error) {
    fail(error.message);
  }
  const computedCap = estimateCap(payload, args.memory);
  const cap = args.maxCharge !== null ? args.maxCharge : computedCap;
  if (!(cap > 0)) fail("--max-charge must be greater than 0");
  const url = buildRunUrl(cap, args.timeout, args.memory);
  if (args.dryRun) {
    console.log(
      JSON.stringify(
        {
          url,
          input: payload,
          max_total_charge_usd: cap,
          estimated_max_charge_usd: computedCap,
        },
        null,
        2,
      ),
    );
    return;
  }
  const token = args.token || process.env.APIFY_TOKEN || "";
  if (!token) {
    console.error(
      `Missing APIFY_TOKEN. Get a free token at ${TOKEN_URL} and export APIFY_TOKEN.`,
    );
    process.exit(2);
  }
  let rows;
  try {
    rows = await fetchRows(payload, token, cap, args.timeout, args.memory);
  } catch (error) {
    console.error(error.message);
    process.exit(1);
  }
  const normalized = normalizeRows(rows, payload.sport, payload.league);
  if (args.output) {
    writeFileSync(args.output, `${JSON.stringify(normalized, null, 2)}\n`, "utf8");
  }
  if (args.csvPath) {
    writeCsv(normalized, args.csvPath);
  }
  if (args.output || args.csvPath) {
    console.error(summarize(normalized));
    if (args.output) console.error(`JSON: ${args.output}`);
    if (args.csvPath) console.error(`CSV: ${args.csvPath}`);
  } else {
    console.log(JSON.stringify(normalized, null, 2));
  }
}

await main();
