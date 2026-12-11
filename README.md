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

Sokoban only saves settings (sound, animation), so its storage was left alone. In **both** Sokoban
versions the help dialog's box was limited to the screen width, because on phones the original help
text ran off the right edge (one long unbreakable line). This keeps the comparison about the wording.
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

## AI playtester agent

`agent/playtester.py` is a small screenshot-driven agent built on Playwright and an LLM
with vision (OpenAI by default; Anthropic also supported). In each trial it:

1. opens the game in a **fresh browser profile** (no saved data);
2. starts a **new LLM conversation** (no memory of other trials or ratings);
3. plays for up to 40 turns: each turn it sees a screenshot (with a faint coordinate grid), a list of
   clickable elements, and its own notes from earlier turns in this trial, and replies with 1-4
   clicks / key presses / scrolls; leaving the game page is blocked;
4. rates the game 1–10 on engagement, functionality and willingness to continue, based on its
   notes and the final screenshot.

The agent is never told the game's name, which version it is playing, or what was changed.
The same prompts are used for every game and version. It is told to open the help screen or
instructions first if the game has one, and not to use auto-play / "Watch AI" / show-solution
features.

Everything is logged, one set of files per trial:

- `results/logs/<game>_<version>_trial<k>_<time>.md`: readable chat log (system prompt, every
  prompt sent to the agent, every reply, the rating prompt and the rating with its explanation)
- `results/logs/<game>_<version>_trial<k>_<time>.jsonl`: the same, machine-readable
- `results/screenshots/<same name>/`: what the agent saw at step 1, every 10th step and the end
  (every step with `--save-screenshots`)
- `results/ai_ratings.csv`: one row of scores per trial

### Agent versions

`results/pilot_v1/` holds a first pilot run whose agent often could not operate the games
(missed clicks, left the page, board cut off); see its README. The main results come from the v2
agent: clickable-element list with ids, coordinate grid overlay, navigation guard, 1000x1000
window, up to 4 actions per turn for 40 turns.

## Reproducing the experiment

```bash
# 1. setup (Python 3.9+)
pip install -r agent/requirements.txt
python -m playwright install chromium
cp .env.example .env                   # then put your real OPENAI_API_KEY in .env (git-ignored)

# 2. serve the games (in a second terminal, from the repo root)
python3 -m http.server 8000

# 3a. smoke test first (4 trials, 10 turns each, writes to results/smoke/, a few cents):
for g in water-sort gem-match 2048 sokoban; do
  python agent/playtester.py --game $g --version original --trial 1 --steps 10 --show --out results/smoke
done
#    check results/smoke/logs/*.md: did it start each game and make real moves?

# 3. AI trials: 4 games x 2 versions x 5 trials = 40, in random order (seed 414).
#    Safe to stop and re-run: finished trials are skipped.
python agent/run_all.py --trials 5 --model gpt-4.1
#    single trial, watching the browser:
python agent/playtester.py --game sokoban --version modified --trial 1 --show

# 4. human play order: for each game 3 of the 6 players are randomly assigned original-first
python agent/make_human_order.py --players "Name 1" "Name 2" "Name 3" "Name 4" "Name 5" "Name 6"
#    then fill in the three ratings for each row of results/human_ratings.csv

# 5. compare AI and human ratings
python agent/analyze.py                # prints tables, writes results/summary.csv and results/scores.png
```

Human ratings were collected with one Google Form (https://forms.gle/2LudQegathxkjS8ZA): a name
page, then one page per game version (e.g. "Water Sort: Version A"), A before B for every game.
Three randomly chosen players followed the form order (original first). The other three were told
by text to play each game's Version B link first and then Version A, before rating; their names are
recorded so the analysis knows each player's play order. Every game therefore has 3 original-first
and 3 modified-first players. Limitation: the B-first players rated B a few minutes after playing it.

Human players use the landing page (`index.html`), where the original is labelled **A** and
the modified version **B**. They play each version for about 3 minutes in the assigned order and
rate it right after playing it. For Sokoban everyone opens the help screen (H) before playing,
in both versions, so that the modified help text is actually seen.
