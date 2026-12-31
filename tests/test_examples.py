"""Keep the downloadable round and the walkthrough consistent with the public API."""

import json
import runpy
import tempfile
import unittest
from pathlib import Path

from nextround_cs2 import Match


EXAMPLES = Path(__file__).resolve().parents[1] / "examples"
duels = runpy.run_path(str(EXAMPLES / "post_plant.py"))["post_plant_duels"]


class ExampleTests(unittest.TestCase):
    def setUp(self):
        self.match = json.loads((EXAMPLES / "match.json").read_text(encoding="utf-8"))

    def test_csv_previews_follow_the_exporter(self):
        with tempfile.TemporaryDirectory() as directory:
            Match(**self.match).export_csv(directory)
            files = sorted(Path(directory).glob("*.csv"))
            self.assertEqual(len(files), 5)
            for path in files:
                self.assertEqual(
                    path.read_text(encoding="utf-8"),
                    (EXAMPLES / "tables" / path.name).read_text(encoding="utf-8"),
                )

    def test_first_player_kill_after_plant(self):
        [(number, plant, event)] = duels(self.match)
        self.assertEqual((number, event["tick"] - plant, event["attacker_name"]), (1, 928, "Finch"))

    def test_ignores_pre_plant_suicide_world_and_late_deaths(self):
        row = self.match["kills"][-1]
        self.match["kills"] = [
            dict(row, tick=3648),
            dict(row, tick=3649, attacker_steamid=row["user_steamid"]),
            dict(row, tick=3650, attacker_steamid="0"),
            dict(row, tick=5185),
        ]
        self.assertEqual(list(duels(self.match)), [(1, 3648, None)])
