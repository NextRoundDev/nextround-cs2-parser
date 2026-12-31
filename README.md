# NextRound CS2 Demo Parser

[![Tests](https://github.com/Dor1zz/nextround-cs2-parser/actions/workflows/tests.yml/badge.svg)](https://github.com/Dor1zz/nextround-cs2-parser/actions/workflows/tests.yml)

Read a Counter-Strike 2 match from a local replay. Get completed rounds, player deaths,
bomb events and grenade detonations in Python, JSON or CSV. A single command handles
raw demos and compressed downloads. Parsing runs locally and needs no account or API key.

## Install

Use Python 3.10 or later on a platform with a [demoparser2 wheel](https://pypi.org/project/demoparser2/#files).

```sh
python -m pip install "git+https://github.com/Dor1zz/nextround-cs2-parser.git@v0.1.0"
```

## Read a match

```sh
nextround-cs2 match.dem.zst --json match.json --csv tables
```

Omit both output flags for a one-line summary. The same command works via
`python -m nextround_cs2`. Choose fresh output paths to avoid replacing previous exports.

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

[demoparser2](https://github.com/LaihoE/demoparser) by LaihoE and contributors decodes
the game stream. This package adds archive handling, round alignment, event selection
and export. [MIT](LICENSE) covers this package. Dependencies retain their own licenses.
