![NextRound CS2 Demo Parser](docs/cover.png)

[![Tests](https://github.com/Dor1zz/nextround-cs2-parser/actions/workflows/tests.yml/badge.svg)](https://github.com/Dor1zz/nextround-cs2-parser/actions/workflows/tests.yml)
[**Русский**](README.ru.md) · [Example round](examples/quickstart.ipynb) · [Sample JSON](examples/match.json) · [Releases](https://github.com/Dor1zz/nextround-cs2-parser/releases)

# NextRound CS2 Demo Parser

Turn a Counter-Strike 2 replay into **one JSON file or five CSV tables**.
Read a compressed FACEIT demo directly from Python or the command line.
Everything runs locally, without an account, API key or upload.

**Built on [demoparser2](https://github.com/LaihoE/demoparser) by [LaihoE](https://github.com/LaihoE) and contributors.**
Their Rust decoder reads the demo and extracts game events. NextRound handles the archives,
aligns events with completed rounds and exports the results.

[Try the newer upstream decoder](docs/upstream.md) for an optional source build pinned to a specific revision. The standard install below uses a published wheel and needs no Rust compiler.

[Convert a FACEIT demo to CSV](docs/faceit-demo-to-csv.md) · [Preview kills.csv](examples/tables/kills.csv) · [Find the first post-plant kill](examples/post_plant.py)

## Try it

Use Python 3.10 or later on a platform with a [demoparser2 wheel](https://pypi.org/project/demoparser2/#files).
Install the [v0.1.1 wheel](https://github.com/Dor1zz/nextround-cs2-parser/releases/tag/v0.1.1) directly with pip.

```sh
python -m pip install https://github.com/Dor1zz/nextround-cs2-parser/releases/download/v0.1.1/nextround_cs2_parser-0.1.1-py3-none-any.whl
nextround-cs2 match.dem.zst --json match.json --csv tables
```

Omit both output flags for a one-line summary. You can also run
`python -m nextround_cs2`. Use fresh output paths to avoid replacing previous exports.

## What happened after the plant?

In this fictional 2v2, Finch throws a smoke, wins the last duel and defuses.
[Follow the round in Python](examples/quickstart.ipynb) or [inspect the JSON](examples/match.json).
Both examples are readable on GitHub without installing anything.

| Tick | Event | Player |
| ---: | --- | --- |
| 3,648 | Bomb planted | Echo |
| 4,160 | Smoke detonates | Finch |
| 4,576 | M4A1 kill | Finch → Echo |
| 5,184 | Bomb defused | Finch |

## Parse your own demo in Python

```python
from nextround_cs2 import parse_demo

match = parse_demo("match.dem.zst")
print(match.map_name, len(match.players), len(match.rounds))

# Which rounds ended with a defuse?
for event in match.bombs:
    if event["event"] == "bomb_defused":
        print(event["round"], event["tick"], event["user_name"])

match.export_json("match.json")
match.export_csv("tables")
```

## Output

JSON includes `map_name` and the five tables below. CSV writes one file per table,
including a zero-byte file when there are no rows. Round numbers start at one.
Ticks are positions in the original recording.

| Table | Contents |
| --- | --- |
| `players` | Names, Steam IDs as strings, and team numbers from the player info block |
| `rounds` | Round number, start and result ticks, winning side (T or CT), reason |
| `kills` | Death events including world deaths and suicides. The victim is `user_name`. Attacker, assister, weapon, headshot and flash assist are included when available |
| `bombs` | Plants, defuses and explosions with site and player fields |
| `grenades` | HE, flash, smoke, decoy and fire events with coordinates where available |

Text that could be interpreted as a spreadsheet formula is prefixed with an apostrophe
in CSV. Import ID columns as text to preserve precision. JSON retains original names.
**Exports can contain player names and Steam IDs.** Check them before sharing.

## Handling demos

- Supported inputs are `.dem`, `.dem.gz`, `.dem.zst`, and ZIP archives with exactly one such member.
  The reader checks the CS2 signature and streams to a temporary file. Input, ZIP member
  and expanded demo each have a 2 GiB default limit. Override it with
  `parse_demo(path, max_bytes=...)`. Allow enough temporary disk space.
- Use trusted recordings. Header and size checks do not establish that a replay is complete
  or safe to decode. Unsupported or incomplete recordings can fail to parse.
- Designed for competitive CS2. The parser uses recorded match resets to skip pre-match
  play, excludes flagged warmup events and keeps the last start of a restarted round.
  It requires a round start and a T or CT result. Events after the result still count
  until the next start. Recordings with missing markers, custom game rules or multiple
  matches can yield incomplete results.

## Development

```sh
python -m pip install -e .
python -m unittest discover -s tests -v
```

Tests use synthetic data. For a bug report, include the command, package versions,
expected outcome and a minimal anonymized example. Please keep private replays out of issues.

## Credits and license

- [LaihoE/demoparser](https://github.com/LaihoE/demoparser) provides the Rust decoder and [Python bindings](https://pypi.org/project/demoparser2/). For custom tick queries or additional game events, start with the upstream API.
- [python-zstandard](https://github.com/indygreg/python-zstandard) decompresses Zstandard streams.
- [pandas](https://github.com/pandas-dev/pandas) provides the tabular data structures used for event processing.

The [MIT license](LICENSE) covers the NextRound package. Dependencies retain their own licenses.
