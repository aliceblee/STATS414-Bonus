"""A - B (original minus modified) mean rating difference by game, humans vs AI, for each
category and the total. Writes results/diff_A_minus_B.png.    python agent/plot_diff.py"""
import csv
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

R = Path(__file__).resolve().parent.parent / "results"
rows = list(csv.DictReader(open(R / "summary.csv")))
GAMES = [("water-sort", "Water\nSort"), ("gem-match", "Gem\nMatch"), ("2048", "2048"), ("sokoban", "Sokoban")]
CATS = [("total", "Total (/30)"), ("engagement", "Engagement"), ("functionality", "Functionality"),
        ("continue", "Willingness")]
COL = {"Human": "#d97706", "AI": "#2b6cb0"}

fig, axes = plt.subplots(1, 4, figsize=(13, 3.8), gridspec_kw={"width_ratios": [1.3, 1, 1, 1]})
for ax, (c, cname) in zip(axes, CATS):
    for j, rater in enumerate(("Human", "AI")):
        for i, (g, _) in enumerate(GAMES):
            r = next(x for x in rows if x["game"] == g and x["rater"] == rater and x["category"] == c)
            d = float(r["mean_original"]) - float(r["mean_modified"])
            x = i + (j - 0.5) * 0.38
            ax.bar(x, d, 0.36, color=COL[rater], label=rater if i == 0 else None)
            ax.text(x, d + (0.06 if d >= 0 else -0.06) * (3 if c == "total" else 1), f"{d:+.1f}",
                    ha="center", va="bottom" if d >= 0 else "top", fontsize=7)
    ax.axhline(0, color="black", lw=0.8)
    ax.set_xticks(range(4), [n for _, n in GAMES], fontsize=8)
    ax.set_title(cname)
    lim = 2.6 if c == "total" else 1.1
    ax.set_ylim(-lim, lim)
    ax.spines[["top", "right"]].set_visible(False)
axes[0].set_ylabel("Version A − Version B\n(> 0: original rated higher)")
axes[0].legend(frameon=False, fontsize=8, loc="upper left")
fig.tight_layout()
fig.savefig(R / "diff_A_minus_B.png", dpi=200)
print("Wrote", R / "diff_A_minus_B.png")
