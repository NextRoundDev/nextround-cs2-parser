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
