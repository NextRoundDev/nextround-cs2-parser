# How to convert a FACEIT CS2 demo to JSON and CSV

[Русская инструкция](faceit-demo-to-csv.ru.md) · [Example spreadsheet](../examples/tables/kills.csv) · [Python notebook](../examples/quickstart.ipynb)

Have a Counter-Strike 2 replay like `match.dem.zst`? Export the match once, then answer round-by-round questions with a spreadsheet, Python or pandas. The parser works on local files. Keep your demo and exported player IDs private.

## Start with a file you already have

[Install the Python wheel](../README.md#try-it) and run this in the folder containing your download. Use a new output directory for each match.

```sh
nextround-cs2 match.dem.zst --json match.json --csv tables
```

For an uncompressed `.dem`, replace the input filename. The same command accepts `.dem.gz` or a ZIP containing exactly one supported demo. If your ZIP holds several maps, extract it first and run the command once per map.

## Open the results in a spreadsheet

Click any of these tables to preview a fictional round in GitHub.

| File | Question to start with |
| --- | --- |
| [rounds.csv](../examples/tables/rounds.csv) | Which side won and what ended the round? |
| [bombs.csv](../examples/tables/bombs.csv) | At which tick did the plant or defuse happen? |
| [kills.csv](../examples/tables/kills.csv) | Who got the first kill after the plant? |
| [grenades.csv](../examples/tables/grenades.csv) | When did the smoke bloom? |
| [players.csv](../examples/tables/players.csv) | Which Steam ID goes with each name? |

In Excel, use **Data → From Text/CSV**, choose UTF-8 and a comma delimiter, then set Steam ID columns to **Text** before loading. A spreadsheet can silently round a 17-digit Steam ID. If you need exact original names, read the JSON. CSV protects cells that might be interpreted as formulas.

## Find the first kill after the bomb plant

In the [sample match](../examples/match.json), Echo plants at tick 3,648. Finch kills Echo at 4,576, then defuses at 5,184. That leaves **928 ticks** between the plant and the kill.

From a checkout of this repository, run the included [standard-library script](../examples/post_plant.py). It reads JSON, so the sample runs without installing the parser.

```sh
python examples/post_plant.py
python examples/post_plant.py match.json
```

The sample prints `Round 1 | plant 3648 | +928 ticks | Finch -> Echo (m4a1)`.

The script skips world deaths, missing IDs and suicides. It stops at the round result. Team kills can still appear because the exported death rows do not include team membership at the time of the kill.

## Read CS2 kills in pandas

```python
import pandas as pd

kills = pd.read_csv("tables/kills.csv", dtype=str, keep_default_na=False)
print(kills.groupby(["round", "weapon"]).size().rename("events"))
```

This counts recorded deaths by weapon, including world deaths and suicides. An empty table is a zero-byte file, so check its size before calling `read_csv` on matches with no events of that type.

## Why is a round missing?

The parser needs a round start and a result. A recording that stops halfway through the final round may omit it. If a round restarts, only its last attempt is included. See [input rules and limitations](../README.md) for details.

[CS2 Demo Parser by NextRound Dev](../README.md) uses [LaihoE’s demoparser2](https://github.com/LaihoE/demoparser) to decode CS2 events.
