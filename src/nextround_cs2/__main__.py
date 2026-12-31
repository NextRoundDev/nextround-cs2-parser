import argparse
import shutil
import sys
import tempfile
from pathlib import Path

from . import parse_demo


_SUPPORTED_SUFFIXES = (".dem", ".dem.gz", ".dem.zst", ".zip")


def _is_demo(path: Path) -> bool:
    name = path.name.lower()
    return any(name.endswith(suffix) for suffix in _SUPPORTED_SUFFIXES)


def _run_batch(input_dir: Path, output_dir: Path) -> int:
    source = input_dir.resolve()
    destination = output_dir.resolve()
    if not source.is_dir():
        raise ValueError("batch input must be an existing directory")
    if (source == destination or source in destination.parents
            or destination in source.parents):
        raise ValueError("batch input and output directories must not overlap")

    demos = sorted((path for path in source.iterdir()
                    if path.is_file() and _is_demo(path)), key=lambda path: path.name.casefold())
    if not demos:
        raise ValueError("no supported demo files found directly in the input directory")
    output_dir = destination
    output_dir.mkdir(parents=True, exist_ok=True)

    targets = [output_dir / path.name for path in demos]
    if any(target.exists() or target.is_symlink() for target in targets):
        raise ValueError("one or more per-demo output directories already exist")

    failures = 0
    for demo, target in zip(demos, targets):
        try:
            with tempfile.TemporaryDirectory(prefix=".nextround-", dir=output_dir) as temp:
                staging = Path(temp)
                match = parse_demo(demo)
                match.export_json(staging / "match.json")
                match.export_csv(staging / "tables")
                match.export_scoreboard(staging / "scoreboard.csv")
                target.mkdir()  # Reserve the name without replacing existing results.
                try:
                    for item in staging.iterdir():
                        item.replace(target / item.name)
                except OSError:
                    shutil.rmtree(target, ignore_errors=True)
                    raise
        except (OSError, ValueError, RuntimeError, TypeError) as exc:
            failures += 1
            print(f"Could not process {demo.name}: {type(exc).__name__}", file=sys.stderr)
        else:
            print(f"{demo.name} | {match.map_name} | {len(match.rounds)} rounds | "
                  f"{len(match.kills)} deaths")

    print(f"Batch complete | {len(demos) - failures} succeeded | {failures} failed")
    return 1 if failures else 0


def _print_scoreboard(match) -> None:
    rows = match.scoreboard()
    print("PLAYER | K | A | D | K/D | HS%")
    for row in rows:
        kd = "-" if row["kd"] is None else f'{row["kd"]:.2f}'
        hs = "-" if row["hs_percent"] is None else f'{row["hs_percent"]:.1f}%'
        print(f'{row["name"]} | {row["kills"]} | {row["assists"]} | '
              f'{row["deaths"]} | {kd} | {hs}')


def main() -> int:
    parser = argparse.ArgumentParser(description="Read local CS2 demos and export match events.")
    parser.add_argument("demo", nargs="?", type=Path)
    parser.add_argument("--batch", type=Path, metavar="INPUT_DIR",
                        help="Process supported demos directly inside a directory")
    parser.add_argument("--out", type=Path, metavar="OUTPUT_DIR",
                        help="Write one result directory per demo in batch mode")
    parser.add_argument("--json", type=Path, metavar="FILE", help="Write the entire match as JSON")
    parser.add_argument("--csv", type=Path, metavar="DIR", help="Write separate CSV tables")
    parser.add_argument("--scoreboard", action="store_true",
                        help="Print per-player K/A/D, K/D and headshot percentage")
    args = parser.parse_args()

    if args.batch:
        if args.demo or args.json or args.csv or args.scoreboard:
            parser.error("--batch cannot be combined with a demo, --json, --csv or --scoreboard")
        if not args.out:
            parser.error("--batch requires --out OUTPUT_DIR")
        try:
            return _run_batch(args.batch, args.out)
        except (OSError, ValueError, RuntimeError) as exc:
            parser.exit(1, f"Could not process batch: {exc}\n")
    if not args.demo:
        parser.error("provide a demo file or use --batch INPUT_DIR --out OUTPUT_DIR")
    if args.out:
        parser.error("--out is only valid with --batch")
    if args.json and args.json.resolve() == args.demo.resolve():
        parser.error("Use a different path for JSON output")
    try:
        match = parse_demo(args.demo)
        if args.json:
            match.export_json(args.json)
        if args.csv:
            match.export_csv(args.csv)
        if args.scoreboard:
            _print_scoreboard(match)
    except (OSError, ValueError, RuntimeError) as exc:
        parser.exit(1, f"Could not process demo: {exc}\n")
    print(f"{match.map_name} | {len(match.players)} players | "
          f"{len(match.rounds)} rounds | {len(match.kills)} deaths")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
