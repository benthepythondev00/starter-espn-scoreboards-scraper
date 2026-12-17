import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

import espn_scoreboards_cli  # noqa: E402

RAW_ROWS = [{'id': '401917876',
  'uid': 's:1~l:10~e:401917876',
  'name': 'Cleveland Guardians at Cincinnati Reds',
  'short_name': 'CLE @ CIN',
  'date': '2027-02-19T05:00Z',
  'status_id': '1',
  'status_name': 'STATUS_SCHEDULED',
  'status_description': 'Scheduled',
  'status_state': 'pre',
  'season_year': 2027,
  'season_type': 1,
  'season_slug': 'preseason',
  'week_number': None,
  'competition_id': '401917876',
  'venue': 'Goodyear Ballpark',
  'neutral_site': False,
  'attendance': 0,
  'sport': 'baseball',
  'league': 'mlb',
  'source': 'ESPN Scoreboard API',
  'scraped_at': '2026-12-17T06:46:37.133628+00:00',
  'home_team_id': '17',
  'home_team': 'Cincinnati Reds',
  'home_team_abbr': 'CIN',
  'home_score': '0',
  'home_winner': None,
  'home_records': None,
  'away_team_id': '5',
  'away_team': 'Cleveland Guardians',
  'away_team_abbr': 'CLE',
  'away_score': '0',
  'away_winner': None,
  'away_records': None},
 {'id': '401917883',
  'uid': 's:1~l:10~e:401917883',
  'name': 'Toronto Blue Jays at Pittsburgh Pirates',
  'short_name': 'TOR @ PIT',
  'date': '2027-02-19T18:05Z',
  'status_id': '1',
  'status_name': 'STATUS_SCHEDULED',
  'status_description': 'Scheduled',
  'status_state': 'pre',
  'season_year': 2027,
  'season_type': 1,
  'season_slug': 'preseason',
  'week_number': None,
  'competition_id': '401917883',
  'venue': 'LECOM Park',
  'neutral_site': False,
  'attendance': 0,
  'sport': 'baseball',
  'league': 'mlb',
  'source': 'ESPN Scoreboard API',
  'scraped_at': '2026-12-17T06:46:37.133676+00:00',
  'home_team_id': '23',
  'home_team': 'Pittsburgh Pirates',
  'home_team_abbr': 'PIT',
  'home_score': '0',
  'home_winner': None,
  'home_records': None,
  'away_team_id': '14',
  'away_team': 'Toronto Blue Jays',
  'away_team_abbr': 'TOR',
  'away_score': '0',
  'away_winner': None,
  'away_records': None},
 {'id': '401917885',
  'uid': 's:1~l:10~e:401917885',
  'name': 'Philadelphia Phillies at Detroit Tigers',
  'short_name': 'PHI @ DET',
  'date': '2027-02-19T18:05Z',
  'status_id': '1',
  'status_name': 'STATUS_SCHEDULED',
  'status_description': 'Scheduled',
  'status_state': 'pre',
  'season_year': 2027,
  'season_type': 1,
  'season_slug': 'preseason',
  'week_number': None,
  'competition_id': '401917885',
  'venue': 'Publix Field at Joker Marchant Stadium',
  'neutral_site': False,
  'attendance': 0,
  'sport': 'baseball',
  'league': 'mlb',
  'source': 'ESPN Scoreboard API',
  'scraped_at': '2026-12-17T06:46:37.133695+00:00',
  'home_team_id': '6',
  'home_team': 'Detroit Tigers',
  'home_team_abbr': 'DET',
  'home_score': '0',
  'home_winner': None,
  'home_records': None,
  'away_team_id': '22',
  'away_team': 'Philadelphia Phillies',
  'away_team_abbr': 'PHI',
  'away_score': '0',
  'away_winner': None,
  'away_records': None}]

INCOMPLETE_ROW = {
    "id": "",
    "uid": None,
    "name": None,
    "short_name": None,
    "date": "not-a-date",
    "status_id": None,
    "status_name": None,
    "status_description": None,
    "status_state": "weird",
    "season_year": None,
    "season_type": None,
    "season_slug": None,
    "week_number": None,
    "competition_id": None,
    "venue": "",
    "neutral_site": None,
    "attendance": "bad",
    "sport": "",
    "league": "",
    "source": "ESPN Scoreboard API",
    "scraped_at": "not-a-date",
    "home_team_id": None,
    "home_team": None,
    "home_team_abbr": None,
    "home_score": "abc",
    "home_winner": None,
    "home_records": None,
    "away_team_id": None,
    "away_team": None,
    "away_team_abbr": None,
    "away_score": None,
    "away_winner": None,
    "away_records": None,
}


class EspnStarterTests(unittest.TestCase):
    def test_build_input_defaults_clamping_and_validation(self) -> None:
        self.assertEqual(
            espn_scoreboards_cli.build_input(),
            {"sport": "baseball", "league": "mlb", "maxResults": 3},
        )
        self.assertEqual(
            espn_scoreboards_cli.build_input("Basketball", " NBA ", 5000),
            {"sport": "basketball", "league": "nba", "maxResults": 1000},
        )
        self.assertEqual(
            espn_scoreboards_cli.build_input("football", "nfl", 0),
            {"sport": "football", "league": "nfl", "maxResults": 1},
        )
        self.assertEqual(
            espn_scoreboards_cli.build_input(None, None, "not-a-number"),
            {"sport": "baseball", "league": "mlb", "maxResults": 3},
        )
        self.assertEqual(
            espn_scoreboards_cli.build_input("hockey", "nhl", "-4"),
            {"sport": "hockey", "league": "nhl", "maxResults": 1},
        )
        for sport in ("soccer", "", "tennis"):
            with self.assertRaises(ValueError):
                espn_scoreboards_cli.build_input(sport, "mlb", 3)
        for league in ("", "   "):
            with self.assertRaises(ValueError):
                espn_scoreboards_cli.build_input("baseball", league, 3)

    def test_estimate_cap_and_run_url(self) -> None:
        default = espn_scoreboards_cli.build_input()
        self.assertAlmostEqual(espn_scoreboards_cli.estimate_cap(default), 0.00755, places=6)
        twenty = espn_scoreboards_cli.build_input("basketball", "nba", 20)
        self.assertAlmostEqual(espn_scoreboards_cli.estimate_cap(twenty), 0.05005, places=6)
        maximum = espn_scoreboards_cli.build_input("football", "nfl", 1000)
        self.assertAlmostEqual(espn_scoreboards_cli.estimate_cap(maximum), 2.50005, places=6)
        self.assertAlmostEqual(
            espn_scoreboards_cli.estimate_cap(default, memory_mb=2048),
            0.0076,
            places=6,
        )
        url = espn_scoreboards_cli.build_run_url(max_charge_usd=0.00755, memory_mb=512)
        self.assertIn(
            "/acts/benthepythondev~espn-scoreboards-scraper/run-sync-get-dataset-items?",
            url,
        )
        self.assertIn("maxTotalChargeUsd=0.00755", url)
        self.assertIn("memory=512", url)
        self.assertIn("timeout=120", espn_scoreboards_cli.build_run_url(0.00755, 120, 512))

    def test_fallback_status_score_and_date_helpers(self) -> None:
        row = dict(RAW_ROWS[0], sport="basketball", league="nba")
        self.assertTrue(espn_scoreboards_cli.is_fallback(row, "baseball", "mlb"))
        self.assertFalse(espn_scoreboards_cli.is_fallback(RAW_ROWS[0], "baseball", "mlb"))
        self.assertFalse(espn_scoreboards_cli.is_fallback({"sport": "", "league": ""}, "baseball", "mlb"))
        self.assertEqual(espn_scoreboards_cli.status_bucket("pre"), "scheduled")
        self.assertEqual(espn_scoreboards_cli.status_bucket("in"), "live")
        self.assertEqual(espn_scoreboards_cli.status_bucket("post"), "final")
        self.assertEqual(espn_scoreboards_cli.status_bucket("POST"), "final")
        self.assertEqual(espn_scoreboards_cli.status_bucket(None), "unknown")
        self.assertEqual(espn_scoreboards_cli.status_bucket("weird"), "unknown")
        self.assertEqual(espn_scoreboards_cli._int_score("102"), 102)
        self.assertEqual(espn_scoreboards_cli._int_score("-3"), -3)
        self.assertEqual(espn_scoreboards_cli._int_score(7), 7)
        self.assertIsNone(espn_scoreboards_cli._int_score("3.5"))
        self.assertIsNone(espn_scoreboards_cli._int_score("abc"))
        self.assertIsNone(espn_scoreboards_cli._int_score(None))
        self.assertIsNone(espn_scoreboards_cli._int_score(True))
        self.assertEqual(espn_scoreboards_cli.event_day_utc("2027-02-19T05:00Z"), "2027-02-19")
        self.assertIsNone(espn_scoreboards_cli.event_day_utc("2027-02-30T05:00Z"))
        self.assertIsNone(espn_scoreboards_cli.event_day_utc("not-a-date"))
        self.assertIsNone(espn_scoreboards_cli.event_day_utc(None))
        self.assertEqual(
            espn_scoreboards_cli.source_api_url("Baseball", "MLB"),
            "https://site.api.espn.com/apis/site/v2/sports/baseball/mlb/scoreboard",
        )
        self.assertIsNone(espn_scoreboards_cli.source_api_url("", "mlb"))
        self.assertIsNone(espn_scoreboards_cli.source_api_url("baseball", None))

    def test_normalize_rows_adds_derived_fields_and_run_stats(self) -> None:
        rows = espn_scoreboards_cli.normalize_rows(RAW_ROWS)
        self.assertEqual(len(rows), 3)
        first = rows[0]
        self.assertEqual(first["id"], "401917876")
        self.assertEqual(first["name"], "Cleveland Guardians at Cincinnati Reds")
        self.assertEqual(first["home_team"], "Cincinnati Reds")
        self.assertEqual(first["away_team"], "Cleveland Guardians")
        self.assertEqual(first["home_score"], "0")
        self.assertEqual(first["requested_sport"], "baseball")
        self.assertEqual(first["requested_league"], "mlb")
        self.assertFalse(first["is_fallback"])
        self.assertEqual(first["status_bucket"], "scheduled")
        self.assertEqual(first["home_score_number"], 0)
        self.assertEqual(first["away_score_number"], 0)
        self.assertEqual(first["score_margin"], 0)
        self.assertEqual(first["event_day_utc"], "2027-02-19")
        self.assertEqual(
            first["source_api_url"],
            "https://site.api.espn.com/apis/site/v2/sports/baseball/mlb/scoreboard",
        )
        self.assertEqual(first["records_returned"], 3)
        self.assertEqual(first["unique_events"], 3)
        self.assertFalse(first["fallback_used"])
        self.assertEqual(first["scheduled_count"], 3)
        self.assertEqual(first["live_count"], 0)
        self.assertEqual(first["final_count"], 0)
        self.assertEqual(first["unknown_status_count"], 0)
        self.assertEqual(first["venue_count"], 3)
        self.assertEqual(first["total_attendance"], 0)
        self.assertEqual(first["source"], "ESPN Scoreboard API")
        self.assertEqual(first["scraped_at"], RAW_ROWS[0]["scraped_at"])

    def test_fallback_live_row_and_run_totals(self) -> None:
        fallback = dict(
            RAW_ROWS[0],
            id="401999999",
            sport="basketball",
            league="nba",
            status_state="in",
            home_score="102",
            away_score="98",
            attendance=18000,
        )
        final = dict(
            RAW_ROWS[1],
            id="401999998",
            sport="baseball",
            league="mlb",
            status_state="post",
            home_score="5",
            away_score="3",
            attendance="42000",
        )
        rows = espn_scoreboards_cli.normalize_rows([fallback, final], "baseball", "mlb")
        self.assertTrue(rows[0]["is_fallback"])
        self.assertEqual(rows[0]["status_bucket"], "live")
        self.assertEqual(rows[0]["home_score_number"], 102)
        self.assertEqual(rows[0]["away_score_number"], 98)
        self.assertEqual(rows[0]["score_margin"], 4)
        self.assertEqual(
            rows[0]["source_api_url"],
            "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard",
        )
        self.assertEqual(rows[0]["records_returned"], 2)
        self.assertEqual(rows[0]["unique_events"], 2)
        self.assertTrue(rows[0]["fallback_used"])
        self.assertEqual(rows[0]["live_count"], 1)
        self.assertEqual(rows[0]["final_count"], 1)
        self.assertEqual(rows[0]["total_attendance"], 60000)
        self.assertEqual(
            espn_scoreboards_cli.summarize(rows),
            "2 event(s) [baseball/mlb, basketball/nba] (fallback from baseball/mlb), 1 live, 1 final",
        )

    def test_derived_fields_handle_missing_and_invalid_values(self) -> None:
        row = espn_scoreboards_cli.normalize_row(INCOMPLETE_ROW)
        self.assertFalse(row["is_fallback"])
        self.assertEqual(row["status_bucket"], "unknown")
        self.assertIsNone(row["home_score_number"])
        self.assertIsNone(row["away_score_number"])
        self.assertIsNone(row["score_margin"])
        self.assertIsNone(row["event_day_utc"])
        self.assertIsNone(row["source_api_url"])
        self.assertEqual(row["records_returned"], 1)
        self.assertEqual(row["unique_events"], 0)
        self.assertFalse(row["fallback_used"])
        self.assertEqual(row["scheduled_count"], 0)
        self.assertEqual(row["live_count"], 0)
        self.assertEqual(row["final_count"], 0)
        self.assertEqual(row["unknown_status_count"], 1)
        self.assertEqual(row["venue_count"], 0)
        self.assertEqual(row["total_attendance"], 0)

        missing = espn_scoreboards_cli.normalize_row(
            {"id": "abc-123", "sport": "hockey", "league": "nhl", "status_state": "post"},
            "baseball",
            "mlb",
        )
        self.assertTrue(missing["is_fallback"])
        self.assertEqual(missing["unique_events"], 1)
        self.assertEqual(missing["status_bucket"], "final")
        self.assertEqual(
            missing["source_api_url"],
            "https://site.api.espn.com/apis/site/v2/sports/hockey/nhl/scoreboard",
        )
        self.assertEqual(missing["records_returned"], 1)

    def test_summarize_counts_statuses(self) -> None:
        rows = espn_scoreboards_cli.normalize_rows(RAW_ROWS)
        self.assertEqual(
            espn_scoreboards_cli.summarize(rows),
            "3 event(s) [baseball/mlb], 3 scheduled",
        )
        mixed = espn_scoreboards_cli.normalize_rows(
            [
                dict(RAW_ROWS[0], status_state="in"),
                dict(RAW_ROWS[1], status_state="post"),
                dict(RAW_ROWS[2], status_state="post"),
            ]
        )
        self.assertEqual(
            espn_scoreboards_cli.summarize(mixed),
            "3 event(s) [baseball/mlb], 1 live, 2 final",
        )
        self.assertEqual(espn_scoreboards_cli.summarize([]), "0 scoreboard events returned")

    def test_csv_output_keeps_all_columns(self) -> None:
        rows = espn_scoreboards_cli.normalize_rows([RAW_ROWS[0], INCOMPLETE_ROW])
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "games.csv"
            espn_scoreboards_cli.write_csv(rows, str(path))
            with path.open(encoding="utf-8") as handle:
                out = list(csv.DictReader(handle))
        self.assertEqual(len(out), 2)
        self.assertEqual(list(out[0].keys()), espn_scoreboards_cli.CSV_COLUMNS)
        self.assertEqual(len(espn_scoreboards_cli.CSV_COLUMNS), 51)
        self.assertEqual(out[0]["id"], "401917876")
        self.assertEqual(out[0]["name"], "Cleveland Guardians at Cincinnati Reds")
        self.assertEqual(out[0]["is_fallback"], "false")
        self.assertEqual(out[0]["status_bucket"], "scheduled")
        self.assertEqual(out[0]["home_score_number"], "0")
        self.assertEqual(out[0]["records_returned"], "2")
        self.assertEqual(out[1]["id"], "")
        self.assertEqual(out[1]["status_bucket"], "unknown")
        self.assertEqual(out[1]["home_score_number"], "")
        self.assertEqual(out[1]["source_api_url"], "")
        self.assertEqual(out[1]["records_returned"], "2")

    def test_python_cli_dry_run(self) -> None:
        result = subprocess.run(
            [sys.executable, "python/espn_scoreboards_cli.py", "--dry-run"],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=True,
        )
        payload = json.loads(result.stdout)
        self.assertEqual(payload["input"], {"sport": "baseball", "league": "mlb", "maxResults": 3})
        self.assertAlmostEqual(payload["max_total_charge_usd"], 0.00755, places=6)
        self.assertAlmostEqual(payload["estimated_max_charge_usd"], 0.00755, places=6)
        self.assertIn("memory=512", payload["url"])
        self.assertIn("maxTotalChargeUsd=0.00755", payload["url"])

        custom = subprocess.run(
            [
                sys.executable,
                "python/espn_scoreboards_cli.py",
                "--sport",
                "Basketball",
                "--league",
                " NBA ",
                "--max-results",
                "20",
                "--max-charge",
                "0.05",
                "--timeout",
                "120",
                "--dry-run",
            ],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=True,
        )
        out = json.loads(custom.stdout)
        self.assertEqual(out["input"], {"sport": "basketball", "league": "nba", "maxResults": 20})
        self.assertAlmostEqual(out["max_total_charge_usd"], 0.05, places=6)
        self.assertAlmostEqual(out["estimated_max_charge_usd"], 0.05005, places=6)
        self.assertIn("maxTotalChargeUsd=0.05000", out["url"])
        self.assertIn("timeout=120", out["url"])

    def test_cli_invalid_input_exits_nonzero(self) -> None:
        for args in (
            [sys.executable, "python/espn_scoreboards_cli.py", "--memory", "64", "--dry-run"],
            [sys.executable, "python/espn_scoreboards_cli.py", "--sport", "soccer", "--dry-run"],
            [sys.executable, "python/espn_scoreboards_cli.py", "--league", "", "--dry-run"],
            [sys.executable, "python/espn_scoreboards_cli.py", "--max-charge", "0", "--dry-run"],
        ):
            result = subprocess.run(args, cwd=ROOT, text=True, capture_output=True)
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertIn("Input error", result.stderr)
        for args in (
            ["node", "node/espn_scoreboards_cli.mjs", "--memory", "64", "--dry-run"],
            ["node", "node/espn_scoreboards_cli.mjs", "--sport", "soccer", "--dry-run"],
            ["node", "node/espn_scoreboards_cli.mjs", "--league", "", "--dry-run"],
            ["node", "node/espn_scoreboards_cli.mjs", "--max-charge", "0", "--dry-run"],
            ["node", "node/espn_scoreboards_cli.mjs", "--max-results", "abc", "--dry-run"],
            ["node", "node/espn_scoreboards_cli.mjs", "--unknown", "--dry-run"],
        ):
            result = subprocess.run(args, cwd=ROOT, text=True, capture_output=True)
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertIn("Input error", result.stderr)

    def test_node_cli_dry_run(self) -> None:
        result = subprocess.run(
            ["node", "node/espn_scoreboards_cli.mjs", "--dry-run"],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=True,
        )
        payload = json.loads(result.stdout)
        self.assertEqual(payload["input"], {"sport": "baseball", "league": "mlb", "maxResults": 3})
        self.assertAlmostEqual(payload["max_total_charge_usd"], 0.00755, places=6)
        self.assertIn("memory=512", payload["url"])

    def test_python_and_node_dry_run_agree(self) -> None:
        args = [
            "--sport",
            "basketball",
            "--league",
            "nba",
            "--max-results",
            "20",
            "--max-charge",
            "0.05",
            "--timeout",
            "120",
            "--dry-run",
        ]
        py = subprocess.run(
            [sys.executable, "python/espn_scoreboards_cli.py", *args],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=True,
        )
        node = subprocess.run(
            ["node", "node/espn_scoreboards_cli.mjs", *args],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=True,
        )
        self.assertEqual(json.loads(py.stdout), json.loads(node.stdout))

    def test_sample_output_and_snapshot_contract(self) -> None:
        sample = json.loads((ROOT / "examples/sample-output.json").read_text(encoding="utf-8"))
        self.assertEqual(sample, espn_scoreboards_cli.normalize_rows(RAW_ROWS))
        sample_input = json.loads((ROOT / "examples/sample-input.json").read_text(encoding="utf-8"))
        self.assertEqual(
            sample_input,
            {"sport": "baseball", "league": "mlb", "maxResults": 3},
        )
        snapshot = json.loads((ROOT / "schema/actor-snapshot.json").read_text(encoding="utf-8"))
        self.assertEqual(snapshot["actor"]["id"], "kr1F73tyUX0XYTeWC")
        self.assertEqual(snapshot["actor"]["fullName"], "benthepythondev/espn-scoreboards-scraper")
        self.assertEqual(snapshot["actor"]["title"], "ESPN Scoreboards Scraper")
        self.assertAlmostEqual(snapshot["pricing"]["apify-default-dataset-item"]["FREE"], 0.0025, places=6)
        self.assertAlmostEqual(snapshot["pricing"]["apify-default-dataset-item"]["GOLD"], 0.002, places=6)
        self.assertAlmostEqual(snapshot["pricing"]["apify-default-dataset-item"]["DIAMOND"], 0.00175, places=6)
        self.assertAlmostEqual(snapshot["pricing"]["apify-actor-start"]["FREE"], 0.00005, places=6)
        self.assertEqual(snapshot["sampleRun"]["runId"], "t4gFWc45TSYOWIf6C")
        self.assertEqual(snapshot["sampleRun"]["datasetId"], "xVtwtk6wtaxZpg3rg")
        self.assertEqual(snapshot["sampleRun"]["rows"], 3)
        self.assertEqual(snapshot["sampleRun"]["buildNumber"], "1.0.3")
        self.assertEqual(snapshot["defaultRunOptions"]["memoryMbytes"], 512)
        self.assertEqual(snapshot["verifiedAt"], "2026-12-17")

    def test_schema_copies_are_valid(self) -> None:
        input_schema = json.loads((ROOT / "schema/input-schema.json").read_text(encoding="utf-8"))
        self.assertEqual(input_schema["properties"]["sport"]["default"], "baseball")
        self.assertEqual(input_schema["properties"]["sport"]["prefill"], "baseball")
        self.assertEqual(
            input_schema["properties"]["sport"]["enum"],
            ["football", "basketball", "baseball", "hockey"],
        )
        self.assertEqual(input_schema["properties"]["league"]["default"], "mlb")
        self.assertEqual(input_schema["properties"]["league"]["prefill"], "mlb")
        self.assertEqual(input_schema["properties"]["maxResults"]["default"], 3)
        self.assertEqual(input_schema["properties"]["maxResults"]["prefill"], 3)
        self.assertEqual(input_schema["properties"]["maxResults"]["minimum"], 1)
        self.assertEqual(input_schema["properties"]["maxResults"]["maximum"], 1000)
        self.assertEqual(input_schema["required"], [])
        dataset_schema = json.loads((ROOT / "schema/dataset-schema.json").read_text(encoding="utf-8"))
        fields = dataset_schema["views"]["overview"]["transformation"]["fields"]
        for field in ("id", "name", "date", "uid", "source", "scraped_at"):
            self.assertIn(field, fields)
        output_schema = json.loads((ROOT / "schema/output-schema.json").read_text(encoding="utf-8"))
        self.assertIn("results", output_schema["properties"])

    def test_readme_and_skill_contract(self) -> None:
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for needle in (
            "https://apify.com/benthepythondev/espn-scoreboards-scraper",
            "python/espn_scoreboards_cli.py",
            "node/espn_scoreboards_cli.mjs",
            "maxTotalChargeUsd",
            "maxResults",
            "sport",
            "league",
            "site.api.espn.com",
            "is_fallback",
            "status_bucket",
            "score_margin",
            "0.00755",
            "3 scheduled",
            "Cleveland Guardians at Cincinnati Reds",
        ):
            self.assertIn(needle, readme)
        skill = (ROOT / "skills/espn-scoreboards-scraper-starter/SKILL.md").read_text(
            encoding="utf-8"
        )
        self.assertTrue(skill.startswith("---\nname: espn-scoreboards-scraper-starter\n"))
        llms = (ROOT / "llms.txt").read_text(encoding="utf-8")
        self.assertIn("ESPN Scoreboards Scraper", llms)
        self.assertIn("sport", llms)
        self.assertIn("site.api.espn.com", llms)
        self.assertIn("is_fallback", llms)


if __name__ == "__main__":
    unittest.main()
