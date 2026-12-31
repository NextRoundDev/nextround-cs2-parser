import argparse
from pathlib import Path

from . import parse_demo


def main() -> None:
    parser = argparse.ArgumentParser(description="Read a local CS2 demo and export match events.")
    parser.add_argument("demo", type=Path)
    parser.add_argument("--json", type=Path, metavar="FILE", help="Write the entire match as JSON")
    parser.add_argument("--csv", type=Path, metavar="DIR", help="Write separate CSV tables")
    args = parser.parse_args()
    if args.json and args.json.resolve() == args.demo.resolve():
        parser.error("Use a different path for JSON output")
    try:
        match = parse_demo(args.demo)
        if args.json:
            match.export_json(args.json)
        if args.csv:
            match.export_csv(args.csv)
    except (OSError, ValueError, RuntimeError) as exc:
        parser.exit(1, f"Could not process demo: {exc}\n")
    print(f"{match.map_name} | {len(match.players)} players | "
          f"{len(match.rounds)} rounds | {len(match.kills)} deaths")


if __name__ == "__main__":
    main()
