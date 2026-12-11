"""
Convert the Google Form export (results/raw/google_form_responses.csv) into
results/human_ratings.csv, one row per player x game x version.

The form has a name page, then 8 pages in this order, each with:
score, engagement, functionality, willingness, comment.
    Water Sort A, Water Sort B, Gem Match A, Gem Match B, 2048 A, 2048 B, Sokoban A, Sokoban B
A = original, B = modified. Players listed with --b-first were told to play Version B first in
every game; everyone else played in form order (A first). Rows named "test" are dropped.
The repository is public, so players are written as P1, P2, ... (in form-submission order);
the raw export with real names stays in results/raw/, which is git-ignored.

    python agent/import_human.py --b-first "Name 1" "Name 2" "Name 3"
"""
import argparse
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "results" / "raw" / "google_form_responses.csv"
OUT = ROOT / "results" / "human_ratings.csv"
PAGES = [("water-sort", "original"), ("water-sort", "modified"), ("gem-match", "original"),
         ("gem-match", "modified"), ("2048", "original"), ("2048", "modified"),
         ("sokoban", "original"), ("sokoban", "modified")]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--b-first", nargs="*", default=[])
    a = ap.parse_args()
    b_first = {n.strip().lower() for n in a.b_first}
    with open(RAW, newline="") as f:
        rows = list(csv.reader(f))
    out = []
    n = 0
    for r in rows[1:]:
        real = r[1].strip()
        if not real or real.lower() == "test":
            continue
        n += 1
        name = f"P{n}"
        group = "modified-first" if real.lower() in b_first else "original-first"
        for k, (game, version) in enumerate(PAGES):
            score, eng, fun, cont, comment = r[2 + 5 * k: 7 + 5 * k]
            first = "modified" if group == "modified-first" else "original"
            out.append({"player": name, "game": game, "version": version,
                        "landing_page_label": "A" if version == "original" else "B",
                        "order_group": group,
                        "play_position": 1 if version == first else 2,
                        "engagement": eng, "functionality": fun, "continue": cont,
                        "game_score": score.strip(), "comment": comment.strip()})
    with open(OUT, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    players = sorted({o["player"] for o in out})
    print(f"Wrote {OUT}: {len(players)} players, {len(out)} rows")
    for p in players:
        print(f"  {p}: {next(o['order_group'] for o in out if o['player'] == p)}")
    real_names = {r[1].strip().lower() for r in rows[1:]}
    missing = b_first - real_names
    if missing:
        print("WARNING: --b-first names not found:", ", ".join(sorted(missing)))


if __name__ == "__main__":
    main()
