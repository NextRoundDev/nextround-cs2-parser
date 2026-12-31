"""Normalize the event stream of the last match recorded in a CS2 demo."""

from bisect import bisect_right
from pathlib import Path

import pandas as pd
from demoparser2 import DemoParser

from .archive import open_demo
from .model import Match

_BOMBS = ("bomb_planted", "bomb_defused", "bomb_exploded")
_GRENADES = ("hegrenade_detonate", "flashbang_detonate", "smokegrenade_detonate",
             "decoy_started", "inferno_startburn")
_EVENTS = ("begin_new_match", "round_start", "round_end", "player_death", *_BOMBS, *_GRENADES)
_DEATH_FIELDS = ("attacker_name", "attacker_steamid", "user_name", "user_steamid",
                 "assister_name", "assister_steamid", "weapon", "headshot", "assistedflash")


def _fields(row: dict, keys: tuple[str, ...]) -> dict:
    result = {}
    for key in keys:
        value = row.get(key)
        if pd.isna(value):
            value = None
        elif key.endswith("steamid"):
            value = str(value)
        result[key] = value
    return result


def _rounds(events: dict) -> tuple[list[int], dict[int, dict]]:
    # A knife round can be marked live. The actual match reset may arrive
    # a few ticks AFTER its first round_start, so keep that preceding start.
    reset = max((row["tick"] for row in events.get("begin_new_match", [])), default=0)
    starts = sorted((row["tick"], int(row["total_rounds_played"]) + 1)
                    for row in events.get("round_start", [])
                    if pd.notna(row.get("total_rounds_played")))
    first = max((tick for tick, number in starts if number == 1 and tick <= reset), default=reset)
    # Only the last attempt at each round survives a server restart.
    by_number = {number: tick for tick, number in starts if tick >= first}
    ticks = sorted(by_number.values())
    completed = {}
    for end in events.get("round_end", []):
        if end.get("winner") not in ("T", "CT") or end["tick"] < reset:
            continue
        number = end.get("total_rounds_played")
        start = by_number.get(number)
        if start is not None and start < end["tick"]:
            completed[start] = dict(round=int(number), start_tick=start, end_tick=end["tick"],
                                    **_fields(end, ("winner", "reason")))
    return ticks, completed


def _read(parser: DemoParser) -> Match:
    header = parser.parse_header()
    players = [_fields(row, ("steamid", "name", "team_number"))
               for row in parser.parse_player_info().to_dict("records")]
    frames = parser.parse_events(list(_EVENTS), other=["is_warmup_period", "total_rounds_played"])
    events = {name: [row for row in frame.to_dict("records")
                     if pd.notna(row.get("tick")) and
                     (pd.isna(row.get("is_warmup_period")) or not row["is_warmup_period"])]
              for name, frame in frames}
    ticks, completed = _rounds(events)
    if not completed:
        raise ValueError("No completed CS2 rounds found")

    def collect(names: tuple[str, ...], keys: tuple[str, ...]) -> list[dict]:
        rows = []
        for name in names:
            for row in events.get(name, []):
                tick = row["tick"]
                # Deaths on the deciding tick and after the result still
                # belong to this round until the next freeze time starts.
                index = bisect_right(ticks, tick) - 1
                if index >= 0 and ticks[index] in completed:
                    rows.append(dict(round=completed[ticks[index]]["round"], tick=tick,
                                     event=name, **_fields(row, keys)))
        return sorted(rows, key=lambda item: item["tick"])

    return Match(
        map_name=header["map_name"],
        players=players,
        rounds=[completed[t] for t in ticks if t in completed],
        kills=collect(("player_death",), _DEATH_FIELDS),
        bombs=collect(_BOMBS, ("user_name", "user_steamid", "site")),
        grenades=collect(_GRENADES, ("user_name", "user_steamid", "x", "y", "z")),
    )


def parse_demo(path: str | Path, *, max_bytes: int = 2 * 1024**3) -> Match:
    """Read a local raw or compressed demo and return its completed rounds."""
    with open_demo(path, max_bytes=max_bytes) as raw:
        try:
            return _read(DemoParser(str(raw)))
        except Exception as exc:
            raise ValueError(f"Unable to decode CS2 demo: {exc}") from exc
