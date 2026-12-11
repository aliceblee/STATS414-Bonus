"""
Randomly assign play order for the six human players.

For each game, 3 of the 6 players are picked at random to play the original first;
the other 3 play the modified version first. Writes results/human_ratings.csv with one
row per (player, game, version), ready to fill in. The seed is fixed so the assignment
can be reproduced.

    python agent/make_human_order.py --players "Name One" "Name Two" ... (6 names)
"""
import argparse
import csv
import random
from pathlib import Path

GAMES = ["water-sort", "gem-match", "2048", "sokoban"]
OUT = Path(__file__).resolve().parent.parent / "results" / "human_ratings.csv"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--players", nargs=6, default=[f"Player {i}" for i in range(1, 7)])
    ap.add_argument("--seed", type=int, default=414)
    a = ap.parse_args()
    rng = random.Random(a.seed)
    if OUT.exists():
        raise SystemExit(f"{OUT} already exists; delete it first if you really want to redo the assignment.")
    OUT.parent.mkdir(exist_ok=True)
    rows = []
    for g in GAMES:
        orig_first = set(rng.sample(a.players, 3))
        for p in a.players:
            first = "original" if p in orig_first else "modified"
            second = "modified" if first == "original" else "original"
            for pos, v in ((1, first), (2, second)):
                rows.append({"player": p, "game": g, "order_group": f"{first}-first",
                             "play_position": pos, "version": v,
                             "landing_page_label": "A" if v == "original" else "B",
                             "engagement": "", "functionality": "", "continue": "", "comment": ""})
    with open(OUT, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"Wrote {OUT}\n")
    for g in GAMES:
        firsts = sorted({r["player"] for r in rows if r["game"] == g and r["order_group"] == "original-first"})
        print(f"{g:11s} play A (original) first: {', '.join(firsts)}")


if __name__ == "__main__":
    main()
