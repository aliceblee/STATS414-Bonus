"""
Run every AI trial: 4 games x 2 versions x N trials (default 5) = 40 trials.

Trials are run in a random order (so time-of-day or API drift doesn't line up with one
version), and each one is a brand-new browser and a brand-new LLM conversation.
Trials already recorded in results/ai_ratings.csv are skipped, so you can stop and resume.

    python agent/run_all.py --trials 5
"""
import argparse
import csv
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import playtester as pt  # noqa: E402


def done_trials():
    path = pt.RESULTS / "ai_ratings.csv"
    if not path.exists():
        return set()
    with open(path) as f:
        return {(r["game"], r["version"], int(r["trial"])) for r in csv.DictReader(f)
                if r.get("engagement")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--trials", type=int, default=5)
    ap.add_argument("--seed", type=int, default=414)
    ap.add_argument("--games", nargs="*", default=pt.GAMES)
    ap.add_argument("--provider", default="openai")
    ap.add_argument("--model", default=None)
    ap.add_argument("--steps", type=int, default=30)
    ap.add_argument("--base-url", default="http://localhost:8000")
    ap.add_argument("--save-screenshots", action="store_true")
    a = ap.parse_args()

    jobs = [(g, v, t) for g in a.games for v in pt.VERSIONS for t in range(1, a.trials + 1)]
    random.Random(a.seed).shuffle(jobs)
    finished = done_trials()
    todo = [j for j in jobs if j not in finished]
    print(f"{len(jobs)} trials planned, {len(jobs) - len(todo)} already done, {len(todo)} to run.")

    for i, (g, v, t) in enumerate(todo, 1):
        print(f"\n=== {i}/{len(todo)}: {g} / {v} / trial {t} ===")
        argv = ["--game", g, "--version", v, "--trial", str(t), "--provider", a.provider,
                "--steps", str(a.steps), "--base-url", a.base_url]
        if a.model:
            argv += ["--model", a.model]
        if a.save_screenshots:
            argv.append("--save-screenshots")
        try:
            pt.main(argv)
        except Exception as e:  # keep going; the missing trial is retried on the next run
            print(f"  trial failed: {e}", file=sys.stderr)


if __name__ == "__main__":
    main()
