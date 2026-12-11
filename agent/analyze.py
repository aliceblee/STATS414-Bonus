"""
Summarize AI and human ratings and compare them.

Reads results/ai_ratings.csv and results/human_ratings.csv and prints, for every game:
mean (SD) of each category and the 30-point total for the original and modified version,
the modified-minus-original difference, and whether AI and humans agree on its direction.
Also writes results/summary.csv.

    python agent/analyze.py
"""
import csv
import statistics as st
from pathlib import Path

RESULTS = Path(__file__).resolve().parent.parent / "results"
GAMES = ["water-sort", "gem-match", "2048", "sokoban"]
CATS = ["engagement", "functionality", "continue", "total"]


def load(name):
    path = RESULTS / name
    if not path.exists():
        return []
    rows = []
    with open(path) as f:
        for r in csv.DictReader(f):
            try:
                vals = [int(float(r[c])) for c in ("engagement", "functionality", "continue")]
            except (ValueError, TypeError, KeyError):
                continue  # not filled in yet
            r = dict(r)
            r["engagement"], r["functionality"], r["continue"] = vals
            r["total"] = sum(vals)
            rows.append(r)
    return rows


def ms(xs):
    if not xs:
        return None, None
    return st.mean(xs), (st.stdev(xs) if len(xs) > 1 else 0.0)


def fmt(m, s):
    return f"{'-':>12s}" if m is None else f"{m:5.2f} ({s:4.2f})"


def main():
    sources = {"AI": load("ai_ratings.csv"), "Human": load("human_ratings.csv")}
    out = []
    for g in GAMES:
        print(f"\n### {g}")
        print(f"{'rater':6s} {'category':13s} {'original':>13s} {'modified':>13s} {'diff':>6s}")
        diffs = {}
        for src, rows in sources.items():
            for c in CATS:
                o = ms([r[c] for r in rows if r["game"] == g and r["version"] == "original"])
                m = ms([r[c] for r in rows if r["game"] == g and r["version"] == "modified"])
                d = None if o[0] is None or m[0] is None else m[0] - o[0]
                diffs[(src, c)] = d
                n_o = sum(1 for r in rows if r["game"] == g and r["version"] == "original")
                n_m = sum(1 for r in rows if r["game"] == g and r["version"] == "modified")
                print(f"{src:6s} {c:13s} {fmt(*o)} {fmt(*m)} {'' if d is None else f'{d:+6.2f}'}")
                out.append({"game": g, "rater": src, "category": c,
                            "n_original": n_o, "mean_original": o[0], "sd_original": o[1],
                            "n_modified": n_m, "mean_modified": m[0], "sd_modified": m[1],
                            "diff_modified_minus_original": d})
        for c in CATS:
            a, h = diffs[("AI", c)], diffs[("Human", c)]
            if a is not None and h is not None:
                sign = lambda x: (x > 0) - (x < 0)
                agree = "AGREE" if sign(a) == sign(h) else "DISAGREE"
                print(f"  direction of change, {c:13s}: AI {a:+.2f}, humans {h:+.2f} -> {agree}")

        # Order effect for humans: does playing a version first change its rating?
        hum = [r for r in sources["Human"] if r["game"] == g]
        if hum:
            first = [r["total"] for r in hum if str(r.get("play_position")) == "1"]
            second = [r["total"] for r in hum if str(r.get("play_position")) == "2"]
            if first and second:
                print(f"  humans, total when played first {st.mean(first):.2f} vs second {st.mean(second):.2f}")

    if out:
        with open(RESULTS / "summary.csv", "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(out[0]))
            w.writeheader()
            w.writerows(out)
        print(f"\nWrote {RESULTS / 'summary.csv'}")


if __name__ == "__main__":
    main()


def plot():
    """Bar chart of mean total score (out of 30), original vs modified, AI vs humans,
    with SD error bars. Saved to results/scores.png for the report."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    sources = {"AI": load("ai_ratings.csv"), "Human": load("human_ratings.csv")}
    fig, axes = plt.subplots(1, 4, figsize=(12, 3.6), sharey=True)
    colors = {"original": "#9aa5b1", "modified": "#2b6cb0"}
    for ax, g in zip(axes, GAMES):
        for i, src in enumerate(sources):
            for j, v in enumerate(["original", "modified"]):
                vals = [r["total"] for r in sources[src] if r["game"] == g and r["version"] == v]
                m, s = ms(vals)
                if m is None:
                    continue
                x = i + (j - 0.5) * 0.38
                ax.bar(x, m, 0.36, yerr=s, capsize=3, color=colors[v])
                ax.text(x, m + (s or 0) + 0.4, f"{m:.1f}", ha="center", fontsize=8)
        ax.set_xticks([0, 1], list(sources))
        ax.set_title(g)
        ax.set_ylim(0, 32)
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].set_ylabel("Mean total score (out of 30)")
    from matplotlib.patches import Patch
    fig.legend(handles=[Patch(color=c, label=v) for v, c in colors.items()],
               loc="upper center", ncol=2, frameon=False)
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    out = RESULTS / "scores.png"
    fig.savefig(out, dpi=200)
    print(f"Wrote {out}")


if __name__ == "__main__":
    try:
        plot()
    except ImportError:
        print("(install matplotlib to also draw results/scores.png)")
