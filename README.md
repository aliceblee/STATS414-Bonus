# STATS 414 Bonus Project: AI Agents as Playtesters

Four web mini-games, each in an **original** and a **modified** version, used to compare
AI-agent A/B ratings with human ratings.

Play them at the GitHub Pages site for this repository (see `index.html`), or locally:

```bash
python3 -m http.server 8000
# then open http://localhost:8000/
```

## Games and modifications

Each modified version changes **one** design element. Everything else is identical to the
original (compare with `diff -r games/<game>/original games/<game>/modified`).

| Game | Source | Design element changed | What changed |
|---|---|---|---|
| Water Sort | [mashukui/web-games](https://github.com/mashukui/web-games) @ `b718ed3` | Visual feedback | The selected tube is much more obvious: it lifts higher (26px instead of 10px), gets a thick white outline and glow, and a pulsing ▼ arrow appears above it. |
| Gem Match | [gamelabz/html5-game-match-3](https://github.com/gamelabz/html5-game-match-3) @ `54013e7` | Difficulty / move budget | Players get **30 moves instead of 20**. |
| 2048 | [Hanazar-Games/2048-Original](https://github.com/Hanazar-Games/2048-Original/tree/d5623620faa81a7f11dc92fa1dca235a64e96063) | Instructions | The one-sentence "How to play" text is replaced by a clearer explanation (goal, 4 rules) with a worked example row (2 2 4 _ → 4 4 _ _). |
| Sokoban (Retroban) | [607011/Retroban](https://github.com/607011/Retroban) @ `4769498` | Help instructions | The help dialog is rewritten: a picture legend of the tiles (you, box, goal, box on goal, wall), the push-only / one-box rules, a tip about corners, and grouped key list. |

### Test-setup changes (not design changes)

Because both versions are served from the same website, browsers would share saved data
between them (for example, 2048 would resume the original version's game in the modified
version). The modified versions therefore save under different storage keys:

- Water Sort: `water_sort_progress_v1_modified`
- Gem Match: `match3-best-modified`
- 2048: all keys prefixed with `modified_`

Sokoban only saves settings (sound, animation), so it was left alone.
Sokoban's large `puzzles/xsb` folder (raw puzzles, not used by the game) was not copied.

## Repository layout

```
index.html                 landing page for human playtesters (versions shown as A = original, B = modified)
games/<game>/original/     unmodified game
games/<game>/modified/     game with one design change
games/<game>/LICENSE       upstream license (all MIT)
```

## Licenses

All four games are MIT-licensed by their original authors; see each `games/<game>/LICENSE`.
