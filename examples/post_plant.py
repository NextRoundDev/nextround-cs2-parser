"""Find the first player kill after each bomb plant in a NextRound JSON export."""

import argparse
import json
from pathlib import Path


def post_plant_duels(match):
    """Return one row per plant. Exclude suicide and world deaths."""
    plants = {e["round"]: e for e in match["bombs"] if e["event"] == "bomb_planted"}
    ends = {r["round"]: r["end_tick"] for r in match["rounds"]}
    first = {}
    for k in sorted(match["kills"], key=lambda row: row["tick"]):
        rn = k["round"]
        if rn not in plants or rn in first or rn not in ends:
            continue
        if not plants[rn]["tick"] < k["tick"] <= ends[rn]:
            continue
        attacker, victim = k.get("attacker_steamid"), k.get("user_steamid")
        if attacker in (None, "", "0") or victim in (None, "", "0") or attacker == victim:
            continue
        first[rn] = k
    for rn in sorted(plants):
        yield rn, plants[rn]["tick"], first.get(rn)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", nargs="?", type=Path, default=Path(__file__).with_name("match.json"))
    args = parser.parse_args()
    match = json.loads(args.file.read_text(encoding="utf-8"))
    for rn, tick, kill in post_plant_duels(match):
        label = f"Round {rn} | plant {tick}"
        if kill is None:
            print(f"{label} | no qualifying kill")
        else:
            print(f"{label} | +{kill['tick'] - tick} ticks | "
                  f"{kill.get('attacker_name') or '?'} -> {kill.get('user_name') or '?'} "
                  f"({kill.get('weapon') or '?'})")


if __name__ == "__main__":
    main()
