"""Build and install the pinned upstream demoparser2 wheel into this Python."""

from __future__ import annotations

import re
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path


REPOSITORY = "https://github.com/LaihoE/demoparser.git"
REVISION = "818034590d2b101c70b47b525c14b1d212718cbf"
BASE_VERSION = "0.42.2"
LOCAL_VERSION = "0.42.2+upstream.8180345"


def run(*command: str, cwd: Path | None = None) -> None:
    subprocess.run(command, cwd=cwd, check=True)


def pin_local_version(path: Path, *, lockfile: bool) -> None:
    text = path.read_text(encoding="utf-8")
    if lockfile:
        # At this revision the manifest says 0.42.2 but Cargo.lock still says 0.42.0.
        pattern = (
            r'(\[\[package\]\]\nname = "demoparser2"\nversion = )'
            + re.escape('"0.42.0"')
        )
    else:
        pattern = (
            r'(\[package\]\nname = "demoparser2"\nversion = )'
            + re.escape(f'"{BASE_VERSION}"')
        )
    updated, count = re.subn(pattern, rf'\g<1>"{LOCAL_VERSION}"', text, count=1)
    if count != 1:
        raise RuntimeError(f"could not identify the pinned demoparser2 version in {path}")
    path.write_text(updated, encoding="utf-8")


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="nextround-upstream-decoder-") as temporary:
        work = Path(temporary)
        source = work / "demoparser"
        wheels = work / "wheelhouse"
        wheels.mkdir()

        run("git", "init", str(source))
        run("git", "-C", str(source), "remote", "add", "origin", REPOSITORY)
        run("git", "-C", str(source), "fetch", "--depth", "1", "origin", REVISION)
        run("git", "-C", str(source), "checkout", "--detach", "FETCH_HEAD")
        actual_revision = subprocess.check_output(
            ["git", "-C", str(source), "rev-parse", "HEAD"], text=True
        ).strip()
        if actual_revision != REVISION:
            raise RuntimeError(f"upstream checkout mismatch: {actual_revision}")

        python_project = source / "src" / "python"
        pin_local_version(python_project / "Cargo.toml", lockfile=False)
        pin_local_version(python_project / "Cargo.lock", lockfile=True)

        # Let Cargo prune stale dependency edges, including the removed bit reader.
        # A lockfile refresh must never silently upgrade a registry dependency.
        lockfile = python_project / "Cargo.lock"

        def packages() -> set[tuple[str, str, str]]:
            entries = tomllib.loads(lockfile.read_text(encoding="utf-8"))["package"]
            return {(p["name"], p["version"], p["checksum"]) for p in entries if "checksum" in p}

        pinned = packages()
        subprocess.run(
            ["cargo", "metadata", "--format-version", "1"],
            cwd=python_project,
            stdout=subprocess.DEVNULL,
            check=True,
        )
        if not packages() <= pinned:
            raise RuntimeError("Cargo resolved a dependency outside the pinned upstream lockfile")

        # The pinned checkout already contains generated protocol bindings.
        # Avoid the upstream build scripts' clone of mutable GameTracking-CS2.
        for relative in ("src/csgoproto/build.rs", "src/parser/build.rs"):
            (source / relative).write_text("fn main() {}\n", encoding="utf-8")

        run(
            sys.executable,
            "-m",
            "maturin",
            "build",
            "--release",
            "--locked",
            "--manifest-path",
            str(python_project / "Cargo.toml"),
            "--interpreter",
            sys.executable,
            "--out",
            str(wheels),
            cwd=source,
        )
        wheel_files = sorted(wheels.glob("demoparser2-*.whl"))
        if len(wheel_files) != 1 or LOCAL_VERSION not in wheel_files[0].name:
            raise RuntimeError(f"expected one {LOCAL_VERSION} wheel, found {wheel_files}")
        run(sys.executable, "-m", "pip", "install", "--no-deps", "--force-reinstall", str(wheel_files[0]))
        print(f"Installed {LOCAL_VERSION} from LaihoE/demoparser at {REVISION}.")


if __name__ == "__main__":
    main()
