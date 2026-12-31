import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd

from nextround_cs2 import parse_demo


class ParserTests(unittest.TestCase):
    def parse(self, **events):
        with tempfile.TemporaryDirectory() as directory, patch("nextround_cs2.parser.DemoParser") as cls:
            demo = Path(directory) / "sample.dem"
            demo.write_bytes(b"PBDEMS2\x00synthetic")
            parser = cls.return_value
            parser.parse_header.return_value = {"map_name": "de_example", "server_name": "hidden"}
            parser.parse_player_info.return_value = pd.DataFrame([{"name": "One", "steamid": 123}])
            parser.parse_events.return_value = [(name, pd.DataFrame(rows)) for name, rows in events.items()]
            match = parse_demo(demo)
            parser.parse_events.assert_called_once()
            return match

    def test_reset_warmup_closing_kill_and_post_round(self):
        match = self.parse(
            begin_new_match=[{"tick": 102}],
            round_start=[{"tick": 1, "total_rounds_played": 0},
                         {"tick": 100, "total_rounds_played": 0},
                         {"tick": 200, "total_rounds_played": 1}],
            round_end=[{"tick": 60, "total_rounds_played": 1, "winner": "T"},
                       {"tick": 180, "total_rounds_played": 1, "winner": "CT"}],
            player_death=[{"tick": tick, "is_warmup_period": tick == 110,
                           "attacker_steamid": "321", "assister_name": float("nan")}
                          for tick in (50, 110, 180, 182, 230)],
            bomb_planted=[{"tick": 135, "site": 1}],
            smokegrenade_detonate=[{"tick": 120, "x": 42}],
            flashbang_detonate=[{"tick": 115}],
        )
        self.assertEqual(match.map_name, "de_example")
        self.assertEqual(match.players[0]["steamid"], "123")
        self.assertEqual([r["winner"] for r in match.rounds], ["CT"])
        self.assertEqual([k["tick"] for k in match.kills], [180, 182])
        self.assertIsNone(match.kills[0]["assister_name"])
        self.assertEqual(match.bombs[0]["round"], 1)
        self.assertEqual([g["tick"] for g in match.grenades], [115, 120])

    def test_restart_discards_abandoned_attempt(self):
        match = self.parse(
            round_start=[{"tick": 0, "total_rounds_played": 0},
                         {"tick": 20, "total_rounds_played": 0}],
            round_end=[{"tick": 20, "winner": None, "total_rounds_played": 0},
                       {"tick": 50, "winner": "T", "total_rounds_played": 1}],
            player_death=[{"tick": 10}, {"tick": 30}],
        )
        self.assertEqual([k["tick"] for k in match.kills], [30])

    def test_incomplete_demo(self):
        with self.assertRaisesRegex(ValueError, "No completed"):
            self.parse(round_start=[{"tick": 10, "total_rounds_played": 0}])
