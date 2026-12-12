"""One chart per game: Version A - Version B mean rating, humans vs AI, for Willingness,
Engagement, Functionality and Total, with +/-1 SD error bars. Humans played both versions, so
their bar is the SD of each player's own A - B difference (paired). AI trials of A and B are
independent, so the AI bar is sqrt(SD_A^2 + SD_B^2). Writes results/diff_<game>.png.
    python agent/plot_diff_per_game.py"""
import csv
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

R = Path(__file__).resolve().parent.parent / "results"
rows = list(csv.DictReader(open(R / "summary.csv")))
import statistics as st
hum = list(csv.DictReader(open(R / "human_ratings.csv")))


def human_sd(game, cat):
    diffs = []
    for p in sorted({h["player"] for h in hum}):
        v = {}
        for h in hum:
            if h["player"] == p and h["game"] == game:
                v[h["version"]] = (sum(int(h[k]) for k in ("engagement", "functionality", "continue"))
                                   if cat == "total" else int(h[cat]))
        diffs.append(v["original"] - v["modified"])
    return st.stdev(diffs)
GAMES = [("water-sort", "Water Sort"), ("gem-match", "Gem Match"), ("2048", "2048"), ("sokoban", "Sokoban")]
CATS = [("continue", "Willingness"), ("engagement", "Engagement"), ("functionality", "Functionality"),
        ("total", "Total (/30)")]
COL = {"Human": "#d97706", "AI": "#2b6cb0"}

for g, gname in GAMES:
    fig, ax = plt.subplots(figsize=(6, 3.8))
    for j, rater in enumerate(("Human", "AI")):
        for i, (c, _) in enumerate(CATS):
            r = next(x for x in rows if x["game"] == g and x["rater"] == rater and x["category"] == c)
            d = float(r["mean_original"]) - float(r["mean_modified"])
            sd = (human_sd(g, c) if rater == "Human"
                  else (float(r["sd_original"]) ** 2 + float(r["sd_modified"]) ** 2) ** 0.5)
            x = i + (j - 0.5) * 0.38
            ax.bar(x, d, 0.36, yerr=sd, capsize=3, error_kw={"lw": 0.8},
                   color=COL[rater], label=rater if i == 0 else None)
            ax.text(x, -7.6, f"{d:+.1f}", ha="center", va="center", fontsize=8, color=COL[rater])
    ax.axhline(0, color="black", lw=0.8)
    ax.axvline(2.5, color="#bbb", lw=0.8, ls="--")  # Total is on a /30 scale
    ax.set_xticks(range(4), [n for _, n in CATS])
    ax.set_ylim(-8, 8)
    ax.set_ylabel("Version A − Version B\n(> 0: original rated higher)")
    ax.set_title(f"{gname}: Version A − Version B (±1 SD)")
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, fontsize=8, loc="upper left")
    fig.tight_layout()
    out = R / f"diff_{g}.png"
    fig.savefig(out, dpi=200)
    print("Wrote", out)
