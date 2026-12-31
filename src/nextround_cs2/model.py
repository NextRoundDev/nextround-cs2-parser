"""Small, dependency-free data model for parsed Counter-Strike demos."""

from __future__ import annotations

import csv
import json
import math
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any


_TABLE_NAMES = ("players", "rounds", "kills", "bombs", "grenades")
_FORMULA_PREFIX = re.compile(r"^\s*[=+@-]")


def _normalize_rows(rows: list[dict[str, Any]], table: str) -> list[dict[str, Any]]:
    if not isinstance(rows, list):
        raise TypeError(f"{table} must be a list of dictionaries")
    if any(not isinstance(row, dict) for row in rows):
        raise TypeError(f"each {table} row must be a dictionary")

    keys = {key for row in rows for key in row}
    if any(not isinstance(key, str) for key in keys):
        raise TypeError(f"{table} column names must be strings")
    columns = sorted(keys)

    normalized = []
    for row in rows:
        result = {}
        for column in columns:
            value = row.get(column)
            if value is not None and not isinstance(value, (str, int, float, bool)):
                raise TypeError(f"{table}.{column} values must be JSON primitives")
            if isinstance(value, float) and not math.isfinite(value):
                raise ValueError(f"{table}.{column} values must be finite")
            result[column] = value
        normalized.append(result)
    return normalized


def _safe_csv_cell(value: Any) -> Any:
    if isinstance(value, str) and _FORMULA_PREFIX.match(value):
        return "'" + value
    return value


@dataclass
class Match:
    """Parsed match data. Each table contains flat, JSON-primitive rows."""

    map_name: str
    players: list[dict[str, Any]]
    rounds: list[dict[str, Any]]
    kills: list[dict[str, Any]]
    bombs: list[dict[str, Any]]
    grenades: list[dict[str, Any]]

    def __post_init__(self) -> None:
        if not isinstance(self.map_name, str):
            raise TypeError("map_name must be a string")
        for name in _TABLE_NAMES:
            setattr(self, name, _normalize_rows(getattr(self, name), name))

    def export_json(self, path: str | Path) -> None:
        """Write the complete match to a UTF-8 JSON file."""
        with Path(path).open("w", encoding="utf-8", newline="") as file:
            payload = {key: getattr(self, key) for key in ("map_name", *_TABLE_NAMES)}
            json.dump(payload, file, ensure_ascii=False, indent=2, allow_nan=False)
            file.write("\n")

    def export_csv(self, directory: str | Path) -> None:
        """Write one UTF-8 CSV file for each table, including empty tables."""
        destination = Path(directory)
        destination.mkdir(parents=True, exist_ok=True)
        for name in _TABLE_NAMES:
            rows = getattr(self, name)
            columns = list(rows[0]) if rows else []
            with (destination / f"{name}.csv").open(
                "w", encoding="utf-8", newline=""
            ) as file:
                writer = csv.DictWriter(file, fieldnames=columns, extrasaction="raise")
                if rows:
                    writer.writeheader()
                    writer.writerows(
                        {key: _safe_csv_cell(value) for key, value in row.items()}
                        for row in rows
                    )

    def scoreboard(self) -> list[dict[str, Any]]:
        """Summarize kills, assists and deaths by stable Steam ID.

        Recorded team kills count as kills because event exports do not carry
        reliable round-time team membership. World deaths and suicides count
        as deaths, but never as kills.
        """
        def valid_id(value: Any) -> str | None:
            if isinstance(value, bool) or value is None:
                return None
            sid = str(value).strip()
            if not sid.isascii() or not sid.isdecimal():
                return None
            normalized = sid.lstrip("0")
            return normalized or None

        rows: dict[str, dict[str, Any]] = {}
        excluded: set[str] = set()

        def player(sid_value: Any, name: Any = None) -> dict[str, Any] | None:
            sid = valid_id(sid_value)
            if sid is None:
                return None
            entry = rows.setdefault(sid, {
                "steamid": sid,
                "name": None,
                "kills": 0,
                "assists": 0,
                "deaths": 0,
                "headshots": 0,
            })
            if entry["name"] is None and isinstance(name, str) and name.strip():
                entry["name"] = name
            return entry

        for roster_row in self.players:
            team = roster_row.get("team_number", roster_row.get("team"))
            sid = valid_id(roster_row.get("steamid"))
            if str(team).strip().casefold() in {
                "0", "1", "spectator", "spectators", "unassigned",
            }:
                if sid is not None:
                    excluded.add(sid)
                continue
            if sid is not None:
                excluded.discard(sid)
            player(sid, roster_row.get("name"))

        for event in self.kills:
            victim_id = valid_id(event.get("user_steamid"))
            attacker_id = valid_id(event.get("attacker_steamid"))
            assister_id = valid_id(event.get("assister_steamid"))
            weapon = event.get("weapon")

            victim = (
                None if victim_id in excluded else player(victim_id, event.get("user_name"))
            )
            attacker = (
                None if attacker_id in excluded else player(attacker_id, event.get("attacker_name"))
            )
            assister = (
                None if assister_id in excluded else player(assister_id, event.get("assister_name"))
            )

            if victim is not None:
                victim["deaths"] += 1
            is_player_kill = (
                attacker is not None and victim is not None and attacker_id != victim_id
                and not (isinstance(weapon, str) and weapon.casefold() == "world")
            )
            if is_player_kill:
                attacker["kills"] += 1
                if event.get("headshot") is True:
                    attacker["headshots"] += 1
            if (is_player_kill and assister is not None
                    and assister_id not in {attacker_id, victim_id}):
                assister["assists"] += 1

        result = []
        for entry in rows.values():
            result.append({
                "steamid": entry["steamid"],
                "name": entry["name"],
                "kills": entry["kills"],
                "assists": entry["assists"],
                "deaths": entry["deaths"],
                "kd": round(entry["kills"] / entry["deaths"], 2)
                if entry["deaths"] else None,
                "hs_percent": round(entry["headshots"] * 100 / entry["kills"], 1)
                if entry["kills"] else None,
            })
        return sorted(result, key=lambda row: (
            -row["kills"], row["deaths"], (row["name"] or "").casefold(), row["steamid"],
        ))

    def export_scoreboard(self, path: str | Path) -> None:
        """Write the player scoreboard to one UTF-8 CSV file."""
        rows = self.scoreboard()
        columns = ("steamid", "name", "kills", "assists", "deaths", "kd", "hs_percent")
        with Path(path).open("w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=columns, extrasaction="raise")
            writer.writeheader()
            writer.writerows(
                {key: _safe_csv_cell(value) for key, value in row.items()}
                for row in rows
            )
