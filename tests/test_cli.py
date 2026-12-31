import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from nextround_cs2.__main__ import main


class FakeMatch:
    map_name = "de_example"
    players = [{"name": "One"}, {"name": "Two"}]
    rounds = [{"round": 1}]
    kills = [{"tick": 10}, {"tick": 20}]

    def scoreboard(self):
        return [{"name": "One", "steamid": "1", "kills": 1, "assists": 2,
                 "deaths": 0, "kd": None, "hs_percent": 50.0}]

    def export_json(self, path):
        Path(path).write_text("match", encoding="utf-8")

    def export_csv(self, directory):
        folder = Path(directory)
        folder.mkdir()
        (folder / "kills.csv").write_text("tick\n10\n", encoding="utf-8")

    def export_scoreboard(self, path):
        Path(path).write_text("player\nOne\n", encoding="utf-8")


class CliTests(unittest.TestCase):
    def invoke(self, argv):
        stdout, stderr = io.StringIO(), io.StringIO()
        with patch("sys.argv", ["nextround-cs2", *map(str, argv)]), \
             contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            code = main()
        return code, stdout.getvalue(), stderr.getvalue()

    def test_single_demo_scoreboard_keeps_existing_summary(self):
        with patch("nextround_cs2.__main__.parse_demo", return_value=FakeMatch()) as parse:
            code, output, error = self.invoke(["match.dem", "--scoreboard"])
        self.assertEqual(code, 0)
        parse.assert_called_once_with(Path("match.dem"))
        self.assertEqual(error, "")
        self.assertIn("PLAYER | K | A | D | K/D | HS%", output)
        self.assertIn("One | 1 | 2 | 0 | - | 50.0%", output)
        self.assertIn("de_example | 2 players | 1 rounds | 2 deaths", output)

    def test_batch_writes_each_supported_demo_without_clobbering(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            incoming, output = root / "incoming", root / "results"
            incoming.mkdir()
            for name in ("b.dem.zst", "a.dem", "c.zip", "skip.txt"):
                (incoming / name).write_bytes(b"demo")
            (incoming / "nested").mkdir()
            (incoming / "nested" / "nested.dem").write_bytes(b"demo")

            calls = []
            def parse(path):
                calls.append(Path(path).name)
                return FakeMatch()

            with patch("nextround_cs2.__main__.parse_demo", side_effect=parse):
                code, summary, errors = self.invoke(["--batch", incoming, "--out", output])
            self.assertEqual(code, 0)
            self.assertEqual(calls, ["a.dem", "b.dem.zst", "c.zip"])
            self.assertEqual(errors, "")
            self.assertIn("3 succeeded | 0 failed", summary)
            for name in calls:
                result = output / name
                self.assertEqual((result / "match.json").read_text(), "match")
                self.assertTrue((result / "tables" / "kills.csv").is_file())
                self.assertTrue((result / "scoreboard.csv").is_file())

    def test_batch_failure_is_cleaned_and_other_files_continue(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            incoming, output = root / "incoming", root / "results"
            incoming.mkdir()
            (incoming / "a.dem").write_bytes(b"demo")
            (incoming / "b.dem").write_bytes(b"demo")

            def parse(path):
                if Path(path).name == "a.dem":
                    raise ValueError("details and paths stay private")
                return FakeMatch()

            with patch("nextround_cs2.__main__.parse_demo", side_effect=parse):
                code, summary, errors = self.invoke(["--batch", incoming, "--out", output])
            self.assertEqual(code, 1)
            self.assertIn("1 succeeded | 1 failed", summary)
            self.assertEqual(errors.strip(), "Could not process a.dem: ValueError")
            self.assertFalse((output / "a.dem").exists())
            self.assertTrue((output / "b.dem" / "match.json").is_file())
            self.assertEqual(list(output.glob(".nextround-*")), [])

    def test_export_failure_leaves_no_partial_demo_directory(self):
        class BrokenMatch(FakeMatch):
            def export_scoreboard(self, path):
                raise OSError("private filesystem detail")

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            incoming, output = root / "incoming", root / "results"
            incoming.mkdir()
            (incoming / "a.dem").write_bytes(b"demo")
            with patch("nextround_cs2.__main__.parse_demo", return_value=BrokenMatch()):
                code, summary, errors = self.invoke(["--batch", incoming, "--out", output])
            self.assertEqual(code, 1)
            self.assertIn("0 succeeded | 1 failed", summary)
            self.assertEqual(errors.strip(), "Could not process a.dem: OSError")
            self.assertFalse((output / "a.dem").exists())
            self.assertEqual(list(output.glob(".nextround-*")), [])

    def test_batch_refuses_existing_target_before_parsing_any_file(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            incoming, output = root / "incoming", root / "results"
            incoming.mkdir()
            (incoming / "a.dem").write_bytes(b"demo")
            (output / "a.dem").mkdir(parents=True)
            with patch("nextround_cs2.__main__.parse_demo") as parse:
                with self.assertRaises(SystemExit) as raised:
                    self.invoke(["--batch", incoming, "--out", output])
            self.assertEqual(raised.exception.code, 1)
            parse.assert_not_called()
            self.assertTrue((output / "a.dem").is_dir())

    def test_batch_requires_output_directory(self):
        with tempfile.TemporaryDirectory() as incoming:
            with self.assertRaises(SystemExit) as raised:
                self.invoke(["--batch", incoming])
        self.assertEqual(raised.exception.code, 2)

    def test_batch_rejects_overlapping_paths(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            incoming = root / "incoming"
            incoming.mkdir()
            (incoming / "a.dem").write_bytes(b"demo")
            with patch("nextround_cs2.__main__.parse_demo") as parse:
                errors = io.StringIO()
                with patch("sys.argv", ["nextround-cs2", "--batch", str(incoming),
                                        "--out", str(incoming / "out")]), \
                     contextlib.redirect_stderr(errors), self.assertRaises(SystemExit) as raised:
                    main()
            self.assertEqual(raised.exception.code, 1)
            self.assertIn("must not overlap", errors.getvalue())
            parse.assert_not_called()


if __name__ == "__main__":
    unittest.main()
