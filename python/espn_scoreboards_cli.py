#!/usr/bin/env python3
"""Zero-dependency CLI starter for the ESPN Scoreboards Scraper Apify Actor.

Usage:
    export APIFY_TOKEN="apify_api_..."
    python3 python/espn_scoreboards_cli.py
    python3 python/espn_scoreboards_cli.py --sport basketball --league nba --max-results 5
    python3 python/espn_scoreboards_cli.py --sport football --league nfl --csv games.csv
    python3 python/espn_scoreboards_cli.py --dry-run
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import os
import re
import sys
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

ACTOR_ID = "benthepythondev~espn-scoreboards-scraper"
API_BASE = "https://api.apify.com/v2"
PRODUCT_URL = "https://apify.com/benthepythondev/espn-scoreboards-scraper"
TOKEN_URL = "https://console.apify.com/settings/integrations"
SCOREBOARD_API_BASE = "https://site.api.espn.com/apis/site/v2/sports"
DEFAULT_SPORT = "baseball"
DEFAULT_LEAGUE = "mlb"
DEFAULT_MAX_RESULTS = 3
MAX_RESULTS_LIMIT = 1000
SPORTS = ("football", "basketball", "baseball", "hockey")
START_EVENT_USD = 0.00005
RESULT_EVENT_USD = 0.0025
DEFAULT_MEMORY_MB = 512
MIN_MEMORY_MB = 512
MAX_MEMORY_MB = 1024

ACTOR_FIELDS = [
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
]

DERIVED_FIELDS = [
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
]

CSV_COLUMNS = ACTOR_FIELDS + DERIVED_FIELDS

STATUS_BUCKETS = {"pre": "scheduled", "in": "live", "post": "final"}
EVENT_ID_RE = re.compile(r"^[0-9A-Za-z_-]+$")
DATE_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})")
INT_RE = re.compile(r"^[+-]?\d+$")


def normalize_sport(value: Any = None) -> str:
    if value is None:
        return DEFAULT_SPORT
    text = str(value).strip().lower()
    if text not in SPORTS:
        raise ValueError(f"sport must be one of {', '.join(SPORTS)}")
    return text


def normalize_league(value: Any = None) -> str:
    if value is None:
        return DEFAULT_LEAGUE
    text = str(value).strip().lower()
    if not text:
        raise ValueError("league must be a non-empty slug such as mlb, nfl, nba or nhl")
    return text


def build_input(
    sport: Any = DEFAULT_SPORT,
    league: Any = DEFAULT_LEAGUE,
    max_results: Any = DEFAULT_MAX_RESULTS,
) -> Dict[str, Any]:
    """Build the Actor input object, keeping only values the input schema accepts."""
    sport_text = normalize_sport(sport)
    league_text = normalize_league(league)
    try:
        max_int = int(max_results)
    except (TypeError, ValueError):
        max_int = DEFAULT_MAX_RESULTS
    return {
        "sport": sport_text,
        "league": league_text,
        "maxResults": max(1, min(MAX_RESULTS_LIMIT, max_int)),
    }


def estimate_cap(actor_input: Dict[str, Any], memory_mb: int = DEFAULT_MEMORY_MB) -> float:
    """Worst-case Free-plan charge: start events plus one result per allowed row."""
    try:
        rows = max(1, min(MAX_RESULTS_LIMIT, int(actor_input.get("maxResults") or DEFAULT_MAX_RESULTS)))
    except (TypeError, ValueError):
        rows = DEFAULT_MAX_RESULTS
    start_events = max(1, math.ceil(int(memory_mb) / 1024))
    return round(start_events * START_EVENT_USD + rows * RESULT_EVENT_USD, 6)


def build_run_url(
    max_charge_usd: Optional[float] = None,
    timeout_secs: Optional[int] = None,
    memory_mb: Optional[int] = None,
    api_base: str = API_BASE,
) -> str:
    params: Dict[str, Any] = {}
    if max_charge_usd is not None:
        params["maxTotalChargeUsd"] = f"{float(max_charge_usd):.5f}"
    if timeout_secs is not None:
        params["timeout"] = int(timeout_secs)
    if memory_mb is not None:
        params["memory"] = int(memory_mb)
    query = f"?{urlencode(params)}" if params else ""
    return f"{api_base}/acts/{ACTOR_ID}/run-sync-get-dataset-items{query}"


def _number(value: Any) -> Optional[float]:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        number = float(value)
        return number if math.isfinite(number) else None
    text = str(value).strip()
    if not text:
        return None
    try:
        number = float(text)
    except ValueError:
        return None
    return number if math.isfinite(number) else None


def _json_number(value: Optional[float]) -> Any:
    if value is None:
        return None
    if isinstance(value, float) and value.is_integer():
        return int(value)
    return value


def _clean_slug(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip().lower()


def is_fallback(row: Dict[str, Any], requested_sport: str, requested_league: str) -> bool:
    row_sport = _clean_slug(row.get("sport"))
    row_league = _clean_slug(row.get("league"))
    if not row_sport or not row_league:
        return False
    return row_sport != requested_sport or row_league != requested_league


def status_bucket(value: Any) -> str:
    return STATUS_BUCKETS.get(_clean_slug(value), "unknown")


def _int_score(value: Any) -> Optional[int]:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value) if math.isfinite(value) and value.is_integer() else None
    text = str(value).strip()
    if not text or not INT_RE.fullmatch(text):
        return None
    try:
        return int(text)
    except ValueError:
        return None


def event_day_utc(value: Any) -> Optional[str]:
    if value is None:
        return None
    match = DATE_RE.match(str(value).strip())
    if not match:
        return None
    try:
        parsed = datetime(int(match.group(1)), int(match.group(2)), int(match.group(3)), tzinfo=timezone.utc)
    except ValueError:
        return None
    return parsed.strftime("%Y-%m-%d")


def source_api_url(sport: Any, league: Any) -> Optional[str]:
    sport_slug = _clean_slug(sport)
    league_slug = _clean_slug(league)
    if not sport_slug or not league_slug:
        return None
    safe_sport = quote(sport_slug, safe="-_.~")
    safe_league = quote(league_slug, safe="-_.~")
    return f"{SCOREBOARD_API_BASE}/{safe_sport}/{safe_league}/scoreboard"


def _row_fields(
    row: Dict[str, Any], requested_sport: str, requested_league: str
) -> Dict[str, Any]:
    home_score = _int_score(row.get("home_score"))
    away_score = _int_score(row.get("away_score"))
    margin = home_score - away_score if home_score is not None and away_score is not None else None
    return {
        "requested_sport": requested_sport,
        "requested_league": requested_league,
        "is_fallback": is_fallback(row, requested_sport, requested_league),
        "status_bucket": status_bucket(row.get("status_state")),
        "home_score_number": home_score,
        "away_score_number": away_score,
        "score_margin": margin,
        "event_day_utc": event_day_utc(row.get("date")),
        "source_api_url": source_api_url(row.get("sport"), row.get("league")),
    }


def _event_id(row: Dict[str, Any]) -> Optional[str]:
    value = row.get("id")
    if value is None:
        return None
    text = str(value).strip()
    if not text or not EVENT_ID_RE.fullmatch(text):
        return None
    return text


def run_stats(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    ids = {_event_id(row) for row in rows if _event_id(row)}
    buckets = [status_bucket(row.get("status_state")) for row in rows]
    attendances = [
        value
        for value in (_number(row.get("attendance")) for row in rows)
        if value is not None and value >= 0
    ]
    venues = [row.get("venue") for row in rows if isinstance(row.get("venue"), str) and row.get("venue").strip()]
    return {
        "records_returned": len(rows),
        "unique_events": len(ids),
        "fallback_used": any(bool(row.get("is_fallback")) for row in rows),
        "scheduled_count": buckets.count("scheduled"),
        "live_count": buckets.count("live"),
        "final_count": buckets.count("final"),
        "unknown_status_count": buckets.count("unknown"),
        "venue_count": len(venues),
        "total_attendance": int(sum(attendances)) if attendances else 0,
    }


def normalize_rows(
    rows: List[Dict[str, Any]],
    requested_sport: str = DEFAULT_SPORT,
    requested_league: str = DEFAULT_LEAGUE,
) -> List[Dict[str, Any]]:
    """Keep every Actor field and add derived game fields plus run totals."""
    sport = normalize_sport(requested_sport)
    league = normalize_league(requested_league)
    normalized: List[Dict[str, Any]] = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        normalized.append({**row, **_row_fields(row, sport, league)})
    stats = run_stats(normalized)
    return [{**row, **stats} for row in normalized]


def normalize_row(
    row: Dict[str, Any],
    requested_sport: str = DEFAULT_SPORT,
    requested_league: str = DEFAULT_LEAGUE,
) -> Optional[Dict[str, Any]]:
    rows = normalize_rows([row], requested_sport, requested_league)
    return rows[0] if rows else None


def _csv_cell(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (list, tuple)):
        return "; ".join(_csv_cell(item) for item in value if item is not None)
    if isinstance(value, dict):
        return json.dumps(value, ensure_ascii=False, sort_keys=True)
    return str(value)


def write_csv(rows: List[Dict[str, Any]], path: str) -> None:
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(CSV_COLUMNS)
        for row in rows:
            writer.writerow([_csv_cell(row.get(column)) for column in CSV_COLUMNS])


def fetch(
    actor_input: Dict[str, Any],
    token: str,
    max_charge_usd: Optional[float] = None,
    timeout_secs: Optional[int] = None,
    memory_mb: Optional[int] = None,
) -> List[Dict[str, Any]]:
    url = build_run_url(
        max_charge_usd=max_charge_usd,
        timeout_secs=timeout_secs,
        memory_mb=memory_mb,
    )
    body = json.dumps(actor_input).encode("utf-8")
    request = Request(
        url,
        data=body,
        method="POST",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "starter-espn-scoreboards-scraper/1.0",
        },
    )
    try:
        with urlopen(request, timeout=900) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:500]
        raise RuntimeError(f"Apify API returned HTTP {exc.code}: {detail}") from exc
    except URLError as exc:
        raise RuntimeError(f"Could not reach the Apify API: {exc.reason}") from exc
    if not isinstance(payload, list):
        raise RuntimeError(f"Unexpected response from the Apify API: {str(payload)[:500]}")
    return payload


def summarize(rows: List[Dict[str, Any]]) -> str:
    if not rows:
        return "0 scoreboard events returned"
    stats = run_stats(rows)
    labels = sorted(
        {
            f"{_clean_slug(row.get('sport'))}/{_clean_slug(row.get('league'))}"
            for row in rows
            if _clean_slug(row.get("sport")) and _clean_slug(row.get("league"))
        }
    )
    summary = f"{stats['records_returned']} event(s) [{', '.join(labels) if labels else 'unknown'}]"
    if stats["fallback_used"]:
        requested_sport = _clean_slug(rows[0].get("requested_sport")) or DEFAULT_SPORT
        requested_league = _clean_slug(rows[0].get("requested_league")) or DEFAULT_LEAGUE
        summary += f" (fallback from {requested_sport}/{requested_league})"
    parts: List[str] = []
    if stats["scheduled_count"]:
        parts.append(f"{stats['scheduled_count']} scheduled")
    if stats["live_count"]:
        parts.append(f"{stats['live_count']} live")
    if stats["final_count"]:
        parts.append(f"{stats['final_count']} final")
    if stats["unknown_status_count"]:
        parts.append(f"{stats['unknown_status_count']} unknown status")
    if parts:
        summary += ", " + ", ".join(parts)
    return summary


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Fetch ESPN scoreboards with the ESPN Scoreboards Scraper Apify Actor.",
        epilog=f"Actor page: {PRODUCT_URL}",
    )
    parser.add_argument(
        "--sport",
        default=DEFAULT_SPORT,
        help=f"ESPN sport family: football, basketball, baseball or hockey (default {DEFAULT_SPORT})",
    )
    parser.add_argument(
        "--league",
        default=DEFAULT_LEAGUE,
        help=f"ESPN league slug such as mlb, nfl, nba or nhl (default {DEFAULT_LEAGUE})",
    )
    parser.add_argument(
        "--max-results",
        type=int,
        default=DEFAULT_MAX_RESULTS,
        help="Maximum scoreboard events saved, 1-1000 (default 3)",
    )
    parser.add_argument(
        "--max-charge",
        type=float,
        default=None,
        help="Apify maxTotalChargeUsd cap; defaults to the computed worst case",
    )
    parser.add_argument("--timeout", type=int, default=None, help="Apify run timeout in seconds")
    parser.add_argument(
        "--memory",
        type=int,
        default=DEFAULT_MEMORY_MB,
        help="Apify run memory in MB, 512-1024 (default 512)",
    )
    parser.add_argument(
        "--token",
        default=None,
        help="Apify token (default: APIFY_TOKEN environment variable)",
    )
    parser.add_argument("--output", default=None, help="Write the full JSON rows to this file")
    parser.add_argument("--csv", dest="csv_path", default=None, help="Write a flat CSV to this file")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the request without calling Apify",
    )
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    if args.memory < MIN_MEMORY_MB or args.memory > MAX_MEMORY_MB:
        print(
            f"Input error: --memory must be between {MIN_MEMORY_MB} and {MAX_MEMORY_MB}",
            file=sys.stderr,
        )
        return 2
    try:
        payload = build_input(sport=args.sport, league=args.league, max_results=args.max_results)
    except ValueError as exc:
        print(f"Input error: {exc}", file=sys.stderr)
        return 2
    computed_cap = estimate_cap(payload, args.memory)
    cap = args.max_charge if args.max_charge is not None else computed_cap
    if cap <= 0:
        print("Input error: --max-charge must be greater than 0", file=sys.stderr)
        return 2
    url = build_run_url(max_charge_usd=cap, timeout_secs=args.timeout, memory_mb=args.memory)
    if args.dry_run:
        print(
            json.dumps(
                {
                    "url": url,
                    "input": payload,
                    "max_total_charge_usd": cap,
                    "estimated_max_charge_usd": computed_cap,
                },
                indent=2,
            )
        )
        return 0
    token = args.token or os.environ.get("APIFY_TOKEN", "")
    if not token:
        print(
            f"Missing APIFY_TOKEN. Get a free token at {TOKEN_URL} and export APIFY_TOKEN.",
            file=sys.stderr,
        )
        return 2
    try:
        rows = fetch(
            payload,
            token,
            max_charge_usd=cap,
            timeout_secs=args.timeout,
            memory_mb=args.memory,
        )
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    normalized = normalize_rows(rows, payload["sport"], payload["league"])
    if args.output:
        with open(args.output, "w", encoding="utf-8") as handle:
            json.dump(normalized, handle, indent=2, ensure_ascii=False)
            handle.write("\n")
    if args.csv_path:
        write_csv(normalized, args.csv_path)
    if args.output or args.csv_path:
        print(summarize(normalized), file=sys.stderr)
        if args.output:
            print(f"JSON: {args.output}", file=sys.stderr)
        if args.csv_path:
            print(f"CSV: {args.csv_path}", file=sys.stderr)
    else:
        print(json.dumps(normalized, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
