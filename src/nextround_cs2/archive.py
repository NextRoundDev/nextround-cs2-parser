"""Safely open a raw CS2 demo from common archive formats."""

from __future__ import annotations

import gzip
import tempfile
import zipfile
import zlib
from contextlib import contextmanager
from pathlib import Path
from typing import BinaryIO, Iterator

import zstandard

_DEMO_MAGIC = b"PBDEMS2\x00"
_CHUNK_SIZE = 1024 * 1024
_DEFAULT_MAX_BYTES = 2 * 1024**3


def _copy_limited(source: BinaryIO, destination: BinaryIO, max_bytes: int) -> None:
    """Copy a stream while rejecting inputs that expand past the byte limit."""
    total = 0
    while chunk := source.read(min(_CHUNK_SIZE, max_bytes - total + 1)):
        total += len(chunk)
        if total > max_bytes:
            raise ValueError("Demo data exceeds max_bytes")
        destination.write(chunk)


def _extract_raw(source: BinaryIO, destination: BinaryIO, suffix: str, max_bytes: int) -> None:
    if suffix == ".dem":
        _copy_limited(source, destination, max_bytes)
    elif suffix == ".dem.gz":
        try:
            with gzip.GzipFile(fileobj=source, mode="rb") as decoded:
                _copy_limited(decoded, destination, max_bytes)
        except (gzip.BadGzipFile, EOFError, zlib.error) as exc:
            raise ValueError("Invalid or corrupt compressed demo") from exc
    elif suffix == ".dem.zst":
        try:
            with zstandard.ZstdDecompressor().stream_reader(source) as decoded:
                _copy_limited(decoded, destination, max_bytes)
        except zstandard.ZstdError as exc:
            raise ValueError("Invalid or corrupt compressed demo") from exc
    else:
        raise ValueError("Expected a .dem, .dem.gz, .dem.zst, or .zip file")


@contextmanager
def open_demo(
    path: str | Path, *, max_bytes: int = _DEFAULT_MAX_BYTES
) -> Iterator[Path]:
    """Yield a temporary raw CS2 ``.dem`` file from supported input formats.

    ZIP files must contain exactly one ``.dem``, ``.dem.gz``, or ``.dem.zst``
    file. Both archive members and the resulting demo are subject to
    ``max_bytes``. The temporary file is removed when the context exits.
    """
    if isinstance(max_bytes, bool) or not isinstance(max_bytes, int) or max_bytes <= 0:
        raise ValueError("max_bytes must be a positive integer")

    source_path = Path(path)
    if not source_path.is_file():
        raise ValueError("Demo path must be a regular file")
    if source_path.stat().st_size > max_bytes:
        raise ValueError("Demo input exceeds max_bytes")

    with tempfile.TemporaryDirectory(prefix="nextround-cs2-") as temp_dir:
        temporary_path = Path(temp_dir) / "demo.dem"
        source_name = source_path.name.lower()
        suffix = next(
            (ext for ext in (".dem.gz", ".dem.zst", ".dem") if source_name.endswith(ext)),
            "",
        )

        if zipfile.is_zipfile(source_path):
            try:
                with zipfile.ZipFile(source_path) as archive:
                    candidates = [
                        info
                        for info in archive.infolist()
                        if not info.is_dir()
                        and info.filename.lower().endswith(
                            (".dem", ".dem.gz", ".dem.zst")
                        )
                    ]
                    if len(candidates) != 1:
                        raise ValueError("ZIP must contain exactly one demo file")
                    member = candidates[0]
                    if member.file_size > max_bytes:
                        raise ValueError("ZIP demo member exceeds max_bytes")
                    member_suffix = next(
                        ext for ext in (".dem.gz", ".dem.zst", ".dem")
                        if member.filename.lower().endswith(ext)
                    )
                    with archive.open(member) as source, temporary_path.open("wb") as output:
                        _extract_raw(source, output, member_suffix, max_bytes)
            except (zipfile.BadZipFile, RuntimeError, zlib.error, EOFError) as exc:
                raise ValueError("Invalid or unreadable ZIP demo") from exc
        else:
            with source_path.open("rb") as source, temporary_path.open("wb") as output:
                _extract_raw(source, output, suffix, max_bytes)

        with temporary_path.open("rb") as demo:
            if demo.read(len(_DEMO_MAGIC)) != _DEMO_MAGIC:
                raise ValueError("File does not contain a raw CS2 demo")

        yield temporary_path
