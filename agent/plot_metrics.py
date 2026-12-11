"""Per-metric bar charts (engagement, functionality, willingness; A vs B, mean +/- SD) for
humans and for the AI, from results/summary.csv. Writes results/human_metrics.png and
results/ai_metrics.png.    python agent/plot_metrics.py"""
import csv
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

R = Path(__file__).resolve().parent.parent / "results"
rows = list(csv.DictReader(open(R / "summary.csv")))
GAMES = [("water-sort", "Water Sort"), ("gem-match", "Gem Match"), ("2048", "2048"), ("sokoban", "Sokoban")]
CATS = [("engagement", "Engagement"), ("functionality", "Functionality"), ("continue", "Willingness")]
COL = {"original": "#9aa5b1", "modified": "#2b6cb0"}

for rater, title, fname in (("Human", "Humans (n = 7 per version)", "human_metrics.png"),
                            ("AI", "AI agent (n = 5 trials per version)", "ai_metrics.png")):
    fig, axes = plt.subplots(1, 4, figsize=(12, 3.6), sharey=True)
    for ax, (g, gname) in zip(axes, GAMES):
        for i, (c, _) in enumerate(CATS):
            r = next(x for x in rows if x["game"] == g and x["rater"] == rater and x["category"] == c)
            for j, v in enumerate(("original", "modified")):
                m, s = float(r["mean_" + v]), float(r["sd_" + v])
                x = i + (j - 0.5) * 0.38
                ax.bar(x, m, 0.36, yerr=s, capsize=2.5, color=COL[v], error_kw={"lw": 0.8})
                ax.text(x, min(m + s, 10) + 0.25, f"{m:.1f}", ha="center", fontsize=7)
        ax.set_xticks(range(3), [n for _, n in CATS], fontsize=8)
        ax.set_title(gname)
        ax.set_ylim(0, 11.5)
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].set_ylabel("Mean rating (1-10)")
    fig.suptitle(title, x=0.01, ha="left", fontsize=11, fontweight="bold")
    fig.legend(handles=[Patch(color=COL["original"], label="A (original)"),
                        Patch(color=COL["modified"], label="B (modified)")],
               loc="upper right", ncol=2, frameon=False)
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    fig.savefig(R / fname, dpi=200)
    print("Wrote", R / fname)
