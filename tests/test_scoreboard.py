import csv
import tempfile
import unittest
from pathlib import Path

from nextround_cs2.model import Match


class MatchScoreboardTests(unittest.TestCase):
    def test_scoreboard_counts_valid_kills_assists_and_deaths_by_id(self):
        match = Match(
            "de_mirage",
            [
                {"steamid": "76561190000000001", "name": "Shared", "team_number": 2},
                {"steamid": "76561190000000002", "name": "Shared", "team_number": 3},
                {"steamid": "76561190000000003", "name": "Ace", "team_number": 3},
                {"steamid": "0", "name": "Unknown", "team_number": 2},
                {"steamid": "76561190000000004", "name": "Spectator", "team_number": 1},
            ],
            [],
            [
                {"attacker_steamid": "76561190000000002", "attacker_name": "Shared",
                 "user_steamid": "76561190000000001", "user_name": "Shared",
                 "assister_steamid": "76561190000000003", "assister_name": "Ace",
                 "weapon": "ak47", "headshot": True},
                {"attacker_steamid": "76561190000000002", "attacker_name": "Shared",
                 "user_steamid": "76561190000000001", "user_name": "Shared",
                 "assister_steamid": "76561190000000002", "assister_name": "Shared",
                 "weapon": "m4a1", "headshot": False},
                {"attacker_steamid": "76561190000000001", "attacker_name": "Shared",
                 "user_steamid": "76561190000000001", "user_name": "Shared",
                 "weapon": "knife", "headshot": True},
                {"attacker_steamid": "76561190000000003", "attacker_name": "Ace",
                 "user_steamid": "76561190000000002", "user_name": "Shared",
                 "weapon": "world", "headshot": False},
                {"attacker_steamid": "bad-id", "attacker_name": "Ghost",
                 "user_steamid": "76561190000000003", "user_name": "Ace",
                 "assister_steamid": "76561190000000003", "assister_name": "Ace",
                 "weapon": "ak47", "headshot": True},
                {"attacker_steamid": "76561190000000002", "attacker_name": "Shared",
                 "user_steamid": "76561190000000001", "user_name": "Shared",
                 "assister_steamid": "76561190000000005", "assister_name": "New player",
                 "weapon": "m4a1", "headshot": False},
            ],
            [],
            [],
        )

        self.assertEqual(
            match.scoreboard(),
            [
                {"steamid": "76561190000000002", "name": "Shared", "kills": 3,
                 "assists": 0, "deaths": 1, "kd": 3.0, "hs_percent": 33.3},
                {"steamid": "76561190000000005", "name": "New player", "kills": 0,
                 "assists": 1, "deaths": 0, "kd": None, "hs_percent": None},
                {"steamid": "76561190000000003", "name": "Ace", "kills": 0,
                 "assists": 1, "deaths": 1, "kd": 0.0, "hs_percent": None},
                {"steamid": "76561190000000001", "name": "Shared", "kills": 0,
                 "assists": 0, "deaths": 4, "kd": 0.0, "hs_percent": None},
            ],
        )

    def test_export_scoreboard_uses_formula_safe_csv_and_keeps_string_ids(self):
        match = Match(
            "de_nuke",
            [{"steamid": "76561190000000001", "name": "=cmd", "team_number": 2}],
            [],
            [],
            [],
            [],
        )
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "scoreboard.csv"
            match.export_scoreboard(path)
            with path.open(encoding="utf-8", newline="") as file:
                rows = list(csv.DictReader(file))
        self.assertEqual(list(rows[0]), [
            "steamid", "name", "kills", "assists", "deaths", "kd", "hs_percent",
        ])
        self.assertEqual(rows[0]["steamid"], "76561190000000001")
        self.assertEqual(rows[0]["name"], "'=cmd")

    def test_empty_scoreboard_exports_header(self):
        match = Match("de_ancient", [], [], [], [], [])
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "scoreboard.csv"
            match.export_scoreboard(path)
            self.assertEqual(path.read_text(encoding="utf-8"),
                             "steamid,name,kills,assists,deaths,kd,hs_percent\n")


if __name__ == "__main__":
    unittest.main()
