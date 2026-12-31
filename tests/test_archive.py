from __future__ import annotations

import gzip
import tempfile
import unittest
import zipfile
from pathlib import Path

import zstandard

from nextround_cs2.archive import open_demo

_MAGIC = b"PBDEMS2\x00"
_DEMO = _MAGIC + b"synthetic demo body" + b"\x00" * 100_000


class OpenDemoTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def write(self, name: str, contents: bytes) -> Path:
        path = self.root / name
        path.write_bytes(contents)
        return path

    def zip_file(self, name: str, entries: dict[str, bytes]) -> Path:
        path = self.root / name
        with zipfile.ZipFile(path, "w") as archive:
            for member, content in entries.items():
                archive.writestr(member, content)
        return path

    def test_reads_raw_demo(self) -> None:
        source = self.write("match.dem", _DEMO)
        with open_demo(source) as raw:
            self.assertEqual(raw.read_bytes(), _DEMO)
            self.assertNotEqual(raw, source)

    def test_reads_gzip_demo(self) -> None:
        source = self.write("match.dem.gz", gzip.compress(_DEMO))
        with open_demo(source) as raw:
            self.assertEqual(raw.read_bytes(), _DEMO)

    def test_reads_zstandard_demo(self) -> None:
        encoded = zstandard.ZstdCompressor().compress(_DEMO)
        source = self.write("match.dem.zst", encoded)
        with open_demo(source) as raw:
            self.assertEqual(raw.read_bytes(), _DEMO)

    def test_zstd_with_large_window(self) -> None:
        body = _DEMO * 40
        source = self.write("large.dem.zst", zstandard.ZstdCompressor(write_content_size=False).compress(body))
        with open_demo(source) as raw:
            self.assertEqual(raw.read_bytes(), body)

    def test_reads_zip_with_compressed_demo_member(self) -> None:
        nested = gzip.compress(_DEMO)
        source = self.zip_file("match.zip", {"untrusted/path/match.dem.gz": nested})
        with open_demo(source) as raw:
            self.assertEqual(raw.read_bytes(), _DEMO)
            self.assertEqual(raw.name, "demo.dem")

    def test_rejects_zip_with_multiple_demo_members(self) -> None:
        source = self.zip_file("ambiguous.zip", {"a.dem": _DEMO, "b.dem": _DEMO})
        with self.assertRaisesRegex(ValueError, "exactly one"):
            with open_demo(source):
                self.fail("ambiguous ZIP should not open")

    def test_rejects_expanded_demo_over_limit(self) -> None:
        source = self.write("large.dem.gz", gzip.compress(_DEMO))
        limit = len(_DEMO) // 2
        self.assertLess(source.stat().st_size, limit)
        with self.assertRaisesRegex(ValueError, "max_bytes"):
            with open_demo(source, max_bytes=limit):
                self.fail("oversize decompressed demo should not open")

    def test_rejects_zip_nested_demo_expansion_over_limit(self) -> None:
        source = self.zip_file("large.zip", {"match.dem.gz": gzip.compress(_DEMO)})
        limit = len(_DEMO) // 2
        self.assertLess(source.stat().st_size, limit)
        with self.assertRaisesRegex(ValueError, "max_bytes"):
            with open_demo(source, max_bytes=limit):
                self.fail("oversize ZIP demo should not open")

    def test_rejects_non_demo_magic(self) -> None:
        source = self.write("wrong.dem", b"not a CS2 demo")
        with self.assertRaisesRegex(ValueError, "raw CS2 demo"):
            with open_demo(source):
                self.fail("invalid header should not open")

    def test_rejects_unsupported_file_type(self) -> None:
        source = self.write("match.bin", _DEMO)
        with self.assertRaisesRegex(ValueError, "Expected a"):
            with open_demo(source):
                self.fail("unsupported extension should not open")

    def test_removes_temporary_demo_after_context(self) -> None:
        source = self.write("match.dem", _DEMO)
        with open_demo(source) as raw:
            temporary_path = raw
            self.assertTrue(raw.exists())
        self.assertFalse(temporary_path.exists())

    def test_preserves_exceptions_from_context_body(self) -> None:
        source = self.write("match.dem", _DEMO)
        with self.assertRaisesRegex(zstandard.ZstdError, "from caller"):
            with open_demo(source):
                raise zstandard.ZstdError("from caller")


if __name__ == "__main__":
    unittest.main()
