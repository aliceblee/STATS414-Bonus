---
title: "AI Agents as Playtesters: Bonus Project Report"
subtitle: "STATS 414 · Alice Lee · December 11, 2026"
---

Code, agent logs and raw scores: <https://github.com/aliceblee/STATS414-Bonus> (branch `main`).
Raw scores: `results/ai_ratings.csv` (AI, 40 trials) and `results/human_ratings.csv` (humans, 7 players × 8 versions).
Summary statistics: `results/summary.csv`. Reproduction steps: `README.md`.

## 1. Game modifications

Each game has an original version (A) and a modified version (B). B changes one design element; everything else is identical (`diff -r games/<game>/original games/<game>/modified`).

| Game | Design element | Change in version B |
|---|---|---|
| Water Sort | Visual feedback | The selected tube is much more obvious: it lifts 26 px instead of 10 px, gets a thick white outline and glow, and a pulsing ▼ arrow appears above it. |
| Gem Match | Difficulty / move budget | 30 moves instead of 20. |
| 2048 | Instructions | The one-sentence "How to play" text is replaced by a goal, four numbered rules and a worked example row (2 2 4 \_ → 4 4 \_ \_). |
| Sokoban (Retroban) | Help instructions | The help screen is rewritten with a picture legend of the tiles (you, box, goal, box on goal, wall), the push-only and one-box-at-a-time rules, and a tip about corners. |

Two test-setup changes, applied so they do not affect the comparison: the modified versions save progress under separate browser-storage keys (so the two versions do not share saved games), and in both Sokoban versions the help box was limited to the screen width so the text does not run off phone screens.

## 2. Experimental procedure

**AI agent.** I built a screenshot-driven agent (`agent/playtester.py`) using Playwright and OpenAI's `gpt-4.1` vision model. Each turn, the agent sees a screenshot of a 1000×1000 browser window with a faint coordinate grid, a list of clickable elements, and its own notes from earlier turns, and replies in JSON with 1–4 actions (click an element, click a point, press a key, scroll). It plays for up to 40 turns, then rates the game 1–10 on engagement, functionality (with pros and cons) and willingness to continue, with a short explanation grounded in its play. The prompts are identical for every game and version; the agent is never told the game's name, which version it is playing, or what was changed. It is told to read any instructions or help screen first and not to use auto-play, "Watch AI" or show-solution features. Each trial starts a new browser profile and a new LLM conversation, so no memory or ratings carry over. I ran 5 trials per version (40 in total) in random order; every prompt, reply and action is logged in `results/logs/`. The games were modified with a different AI assistant (Claude) than the testing agent (GPT-4.1).

A first pilot run (`results/pilot_v1/`) was discarded because the agent often could not operate the games (missed clicks, left the page, the Gem Match board was cut off); the agent was then improved and all 40 trials were rerun.

**Human A/B test.** Seven people (not including me) completed a Google Form: a name page, then one page per version, Water Sort A, Water Sort B, Gem Match A, …, Sokoban B. Each page linked to that version on GitHub Pages and asked for the in-game score, the three 1–10 ratings and an optional comment. Players were not told which version was the original. **Deviation from the protocol:** all seven players played every game in the same order, version A (original) first and then version B (modified), instead of the required random 3/3 split of play order. Section 5 discusses what this means.

## 3. Results

Mean (standard deviation) ratings on 1–10 scales; total is out of 30.

**Humans (n = 7 per version)**

| Game | Version | Engagement | Functionality | Willingness | Total (/30) |
|---|---|---|---|---|---|
| Water Sort | A (original) | 8.57 (1.13) | 9.14 (1.46) | 8.71 (1.38) | 26.43 (3.26) |
| Water Sort | B (modified) | 9.29 (0.76) | 9.86 (0.38) | 9.29 (0.76) | 28.43 (1.40) |
| Gem Match | A (original) | 6.71 (1.11) | 6.43 (1.90) | 4.57 (2.07) | 17.71 (3.59) |
| Gem Match | B (modified) | 6.00 (1.83) | 6.57 (1.99) | 4.43 (2.64) | 17.00 (5.74) |
| 2048 | A (original) | 6.86 (1.95) | 7.71 (2.36) | 5.57 (1.72) | 20.14 (4.60) |
| 2048 | B (modified) | 5.86 (2.27) | 7.57 (2.51) | 5.14 (2.48) | 18.57 (6.48) |
| Sokoban | A (original) | 7.57 (2.57) | 8.71 (1.38) | 6.29 (3.20) | 22.57 (7.00) |
| Sokoban | B (modified) | 7.86 (2.12) | 8.43 (1.90) | 6.00 (3.56) | 22.29 (7.06) |

**AI agent (n = 5 trials per version)**

| Game | Version | Engagement | Functionality | Willingness | Total (/30) |
|---|---|---|---|---|---|
| Water Sort | A (original) | 3.80 (1.30) | 4.40 (2.79) | 2.60 (1.52) | 10.80 (5.59) |
| Water Sort | B (modified) | 3.80 (0.84) | 4.60 (2.70) | 2.40 (0.89) | 10.80 (4.27) |
| Gem Match | A (original) | 3.80 (0.84) | 7.00 (0.71) | 2.80 (0.84) | 13.60 (2.07) |
| Gem Match | B (modified) | 3.60 (1.52) | 6.60 (2.07) | 2.60 (1.52) | 12.80 (4.76) |
| 2048 | A (original) | 7.20 (0.84) | 9.60 (0.89) | 7.00 (1.22) | 23.80 (2.28) |
| 2048 | B (modified) | 6.80 (0.45) | 9.40 (0.55) | 6.40 (0.89) | 22.60 (1.52) |
| Sokoban | A (original) | 6.00 (0.71) | 7.80 (1.10) | 5.00 (0.71) | 18.80 (2.28) |
| Sokoban | B (modified) | 5.40 (0.89) | 7.40 (1.82) | 4.60 (0.89) | 17.40 (2.88) |

![Mean total score (out of 30) by game, version and rater; error bars are ±1 SD.](../results/scores.png)

**Functionality pros and cons.** ALICE: 2–4 sentences summarizing the main pros and cons that humans and the AI mentioned (see the comment column of `results/human_ratings.csv` and the `explanation` column of `results/ai_ratings.csv`).

## 4. Human–AI comparison

ALICE: write this section.

## 5. Limitations

ALICE: write this section.

*Use of AI tools: Claude (Anthropic) helped modify the games and write the agent and analysis code; GPT-4.1 was the playtesting agent.*
