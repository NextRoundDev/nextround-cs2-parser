import csv
import json
import tempfile
import unittest
from pathlib import Path

from nextround_cs2.model import Match


class MatchExportTests(unittest.TestCase):
    def test_json_and_csv_round_trip_unicode_and_string_steamids(self):
        players = [
            {"steamid": "10000000000000001", "name": "Игрок 東京", "team": "T"},
            {"steamid": "10000000000000002", "name": "Second", "team": "CT"},
        ]
        match = Match(
            map_name="de_ancient",
            players=players,
            rounds=[{"number": 1, "winner": "T"}],
            kills=[{"attacker_steamid": "10000000000000001", "headshot": True}],
            bombs=[],
            grenades=[{"kind": "smoke", "tick": 100}],
        )

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            json_path = root / "match.json"
            csv_dir = root / "tables"
            match.export_json(json_path)
            match.export_csv(csv_dir)

            payload = json.loads(json_path.read_text(encoding="utf-8"))
            self.assertEqual(payload["map_name"], "de_ancient")
            self.assertEqual(payload["players"], players)
            self.assertEqual(payload["kills"][0]["attacker_steamid"], "10000000000000001")
            self.assertEqual(
                set(path.name for path in csv_dir.iterdir()),
                {"players.csv", "rounds.csv", "kills.csv", "bombs.csv", "grenades.csv"},
            )
            with (csv_dir / "players.csv").open(encoding="utf-8", newline="") as file:
                rows = list(csv.DictReader(file))
            self.assertEqual(rows[0]["steamid"], "10000000000000001")
            self.assertEqual(rows[0]["name"], "Игрок 東京")
            with (csv_dir / "bombs.csv").open(encoding="utf-8", newline="") as file:
                self.assertEqual(list(csv.reader(file)), [])

    def test_rows_have_same_columns_and_input_is_not_mutated(self):
        players = [{"steamid": "1", "name": "A"}, {"steamid": "2", "team": "CT"}]
        original = [row.copy() for row in players]
        match = Match("de_mirage", players, [], [], [], [])

        self.assertEqual(players, original)
        self.assertEqual(match.players[0], {"name": "A", "steamid": "1", "team": None})
        self.assertEqual(match.players[1], {"name": None, "steamid": "2", "team": "CT"})

    def test_csv_protects_formula_text_in_player_name_and_other_fields(self):
        match = Match(
            "de_nuke",
            [{"steamid": "1", "name": "=HYPERLINK(\"https://example.com\")"}],
            [{"note": "  +cmd"}],
            [],
            [],
            [],
        )

        with tempfile.TemporaryDirectory() as temp:
            match.export_csv(temp)
            with (Path(temp) / "players.csv").open(encoding="utf-8", newline="") as file:
                row = next(csv.DictReader(file))
            self.assertEqual(row["name"], "'=HYPERLINK(\"https://example.com\")")
            with (Path(temp) / "rounds.csv").open(encoding="utf-8", newline="") as file:
                row = next(csv.DictReader(file))
            self.assertEqual(row["note"], "'  +cmd")
            self.assertEqual(match.players[0]["name"], "=HYPERLINK(\"https://example.com\")")

    def test_rejects_nested_values_and_non_finite_numbers(self):
        with self.assertRaises(TypeError):
            Match("de_nuke", [{"name": ["nested"]}], [], [], [], [])
        with self.assertRaises(ValueError):
            Match("de_nuke", [{"rating": float("nan")}], [], [], [], [])


if __name__ == "__main__":
    unittest.main()
