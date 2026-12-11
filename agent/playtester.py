"""
AI playtester agent.

An LLM plays one version of a web mini-game by looking at screenshots and choosing
clicks / key presses, then rates the game 1-10 on three categories.

Every trial is fully independent: a new browser profile (no saved game data) and a
new LLM conversation (no memory of earlier trials or ratings). The agent is never
told the game's name, which version it is playing, or what was changed.

Usage (one trial):
    python agent/playtester.py --game 2048 --version original --trial 1

See README.md ("Reproducing the experiment") for setup.
"""

import argparse
import base64
import csv
import datetime as dt
import json
import os
import re
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
VIEWPORT = {"width": 1000, "height": 800}



def load_dotenv(path=ROOT / ".env"):
    """Read KEY=value lines from the repo's .env file (e.g. OPENAI_API_KEY=sk-...).
    Variables already set in the shell win. The .env file is git-ignored."""
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip().removeprefix("export ").strip()
        os.environ.setdefault(key, value.strip().strip('"').strip("'"))


load_dotenv()

GAMES = ["water-sort", "gem-match", "2048", "sokoban"]
VERSIONS = ["original", "modified"]

# ---------------------------------------------------------------------------
# Prompts. The same prompts are used for every game and both versions.
# ---------------------------------------------------------------------------

PLAY_PROMPT = """You are a playtester trying out a short browser game for the first time.
You see the game as a screenshot of a {w}x{h} pixel browser window. You control it one
action at a time.

How to play well as a tester:
- First work out what the game is and how it is played. If the game has instructions, a
  help screen (often a "?" button or the H key) or a start button, read / use it first.
- Then actually play: try to make progress and pay attention to how it feels.
- Play it yourself. Do NOT use any auto-play, "AI", "watch AI", hint or "show solution"
  feature. Do not leave the game page.
- Scroll the page if you need to see more of it.

Reply with ONLY a JSON object, no other text:
{{"observation": "<what you see and what happened after your last action>",
  "action": <one action>}}

Possible actions:
  {{"type": "click", "x": <int>, "y": <int>}}       click at pixel coordinates of the screenshot
  {{"type": "key", "key": "<key>"}}                 e.g. "ArrowLeft", "ArrowUp", "Enter", "h", "z"
  {{"type": "scroll", "dy": <int>}}                 scroll down (positive) or up (negative) by pixels
  {{"type": "wait"}}                               wait one second
  {{"type": "stop"}}                               only if you truly cannot continue
"""

RATE_PROMPT = """You have finished your playtest session. Below are the notes you wrote while
playing, followed by the final screenshot.

Based ONLY on your actual experience playing (not on what the game might be like in
general), rate the game on three scales from 1 (very poor) to 10 (excellent):

1. engagement: how engaging you found the game.
2. functionality: how well it worked: controls, feedback, clarity, bugs (weigh pros & cons).
3. continue: how willing you are to continue playing.

Reply with ONLY a JSON object:
{"engagement": <1-10>, "functionality": <1-10>, "continue": <1-10>,
 "functionality_pros": "<short>", "functionality_cons": "<short>",
 "explanation": "<2-4 sentences grounded in specific moments of your play>"}

Your notes from play:
"""


# ---------------------------------------------------------------------------
# LLM clients
# ---------------------------------------------------------------------------

class LLM:
    """Tiny wrapper so the agent works with OpenAI or Anthropic models."""

    def __init__(self, provider, model):
        self.provider, self.model = provider, model
        if provider == "openai":
            from openai import OpenAI
            self.client = OpenAI()  # reads OPENAI_API_KEY
        elif provider == "anthropic":
            import anthropic
            self.client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY
        else:
            raise ValueError(provider)

    def ask(self, system, text, png_bytes):
        b64 = base64.b64encode(png_bytes).decode()
        for attempt in range(5):
            try:
                if self.provider == "openai":
                    r = self.client.chat.completions.create(
                        model=self.model,
                        messages=[
                            {"role": "system", "content": system},
                            {"role": "user", "content": [
                                {"type": "text", "text": text},
                                {"type": "image_url",
                                 "image_url": {"url": f"data:image/png;base64,{b64}"}},
                            ]},
                        ],
                    )
                    return r.choices[0].message.content or ""
                r = self.client.messages.create(
                    model=self.model, max_tokens=1024, system=system,
                    messages=[{"role": "user", "content": [
                        {"type": "image", "source": {"type": "base64",
                                                     "media_type": "image/png", "data": b64}},
                        {"type": "text", "text": text},
                    ]}],
                )
                return "".join(b.text for b in r.content if b.type == "text")
            except Exception as e:  # rate limits, network hiccups
                wait = 2 ** attempt * 3
                print(f"  LLM error ({e.__class__.__name__}: {e}); retrying in {wait}s",
                      file=sys.stderr)
                time.sleep(wait)
        raise RuntimeError("LLM call failed 5 times")


def parse_json(text):
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except json.JSONDecodeError:
        return None


# ---------------------------------------------------------------------------
# One trial
# ---------------------------------------------------------------------------

def do_action(page, action):
    t = (action or {}).get("type")
    if t == "click":
        x = max(0, min(VIEWPORT["width"] - 1, int(action["x"])))
        y = max(0, min(VIEWPORT["height"] - 1, int(action["y"])))
        page.mouse.click(x, y)
    elif t == "key":
        page.keyboard.press(str(action["key"]))
    elif t == "scroll":
        page.mouse.wheel(0, int(action.get("dy", 300)))
    elif t == "wait":
        page.wait_for_timeout(1000)
    page.wait_for_timeout(600)  # let animations settle


def run_trial(args):
    url = f"{args.base_url.rstrip('/')}/games/{args.game}/{args.version}/"
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    tag = f"{args.game}_{args.version}_trial{args.trial}"
    logdir = RESULTS / "logs"
    logdir.mkdir(parents=True, exist_ok=True)
    log_path = logdir / f"{tag}_{stamp}.jsonl"
    shot_dir = RESULTS / "screenshots" / f"{tag}_{stamp}"
    shot_dir.mkdir(parents=True, exist_ok=True)
    transcript = logdir / f"{tag}_{stamp}.md"  # human-readable chat log of the trial

    llm = LLM(args.provider, args.model)
    system = PLAY_PROMPT.format(w=VIEWPORT["width"], h=VIEWPORT["height"])
    notes = []  # the agent's own observations: its only memory within this trial

    def log(record):
        with open(log_path, "a") as f:
            f.write(json.dumps(record) + "\n")

    def md(text):
        with open(transcript, "a") as f:
            f.write(text + "\n")

    def keep_shot(png, name):
        # Small JPEG copies so the repo stays light; every step if --save-screenshots.
        path = shot_dir / f"{name}.jpg"
        tmp = page.screenshot(type="jpeg", quality=55)
        path.write_bytes(tmp)
        return path.relative_to(RESULTS).as_posix()

    log({"event": "start", "game": args.game, "version": args.version, "trial": args.trial,
         "provider": args.provider, "model": args.model, "steps": args.steps, "url": url,
         "play_prompt": system, "time": stamp})
    md(f"# AI playtest: {args.game} / {args.version} / trial {args.trial}\n\n"
       f"Model: {args.provider} {args.model}. Started {stamp}. Fresh browser profile and new "
       f"LLM conversation; the agent was not told the game name or version.\n\n"
       f"## System prompt\n\n~~~~\n{system}\n~~~~\n")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=not args.show)
        context = browser.new_context(viewport=VIEWPORT)  # fresh profile = no saved data
        page = context.new_page()
        page.goto(url)
        page.wait_for_timeout(1500)

        for step in range(1, args.steps + 1):
            png = page.screenshot()
            shot = None
            if args.save_screenshots or step == 1 or step % 10 == 0:
                shot = keep_shot(png, f"step{step:02d}")
            recent = "\n".join(f"step {i}: {n}" for i, n in notes[-12:]) or "(none yet)"
            prompt = (f"Step {step} of {args.steps}.\nYour recent notes and actions:\n{recent}\n\n"
                      "Here is the current screenshot. Choose your next action.")
            reply = llm.ask(system, prompt, png)
            data = parse_json(reply) or {}
            action = data.get("action") or {"type": "wait"}
            obs = str(data.get("observation", reply))[:400]
            notes.append((step, f"{obs} -> action {json.dumps(action)}"))
            log({"event": "step", "step": step, "prompt": prompt, "reply": reply,
                 "action": action, "screenshot": shot})
            md(f"### Step {step}\n\n**Prompt to agent:**\n\n~~~~\n{prompt}\n~~~~\n"
               + (f"\n![screenshot](../{shot})\n" if shot else "")
               + f"\n**Agent reply:**\n\n~~~~\n{reply}\n~~~~\n")
            print(f"  [{tag}] step {step}: {json.dumps(action)}")
            if action.get("type") == "stop":
                break
            try:
                do_action(page, action)
            except Exception as e:
                notes.append((step, f"(action failed: {e})"))

        final_png = page.screenshot()
        final_shot = keep_shot(final_png, "final")
        browser.close()

    notes_text = "\n".join(f"step {i}: {n}" for i, n in notes)
    rate_prompt = RATE_PROMPT + notes_text
    reply = llm.ask("You are a playtester writing up your ratings.", rate_prompt, final_png)
    ratings = parse_json(reply) or {}
    log({"event": "rating", "prompt": rate_prompt, "reply": reply, "ratings": ratings,
         "screenshot": final_shot})
    md(f"## Rating\n\n![final screenshot](../{final_shot})\n\n**Prompt to agent:**\n\n~~~~\n"
       f"{rate_prompt}\n~~~~\n\n**Agent reply:**\n\n~~~~\n{reply}\n~~~~\n")

    row = {
        "game": args.game, "version": args.version, "trial": args.trial,
        "engagement": ratings.get("engagement"), "functionality": ratings.get("functionality"),
        "continue": ratings.get("continue"),
        "total": sum(int(ratings.get(k) or 0) for k in ("engagement", "functionality", "continue")),
        "model": args.model, "steps_played": len(notes), "log_file": log_path.name,
        "explanation": ratings.get("explanation", ""),
    }
    out = RESULTS / "ai_ratings.csv"
    new = not out.exists()
    with open(out, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(row))
        if new:
            w.writeheader()
        w.writerow(row)
    print(f"  [{tag}] ratings: E={row['engagement']} F={row['functionality']} "
          f"C={row['continue']} (total {row['total']})")
    return row


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--game", choices=GAMES, required=True)
    ap.add_argument("--version", choices=VERSIONS, required=True)
    ap.add_argument("--trial", type=int, required=True)
    ap.add_argument("--provider", choices=["openai", "anthropic"], default="openai")
    ap.add_argument("--model", default=os.environ.get("PLAYTESTER_MODEL", "gpt-4.1"))
    ap.add_argument("--steps", type=int, default=30, help="actions per trial")
    ap.add_argument("--base-url", default="http://localhost:8000")
    ap.add_argument("--save-screenshots", action="store_true",
                    help="keep a screenshot of every step (default: step 1, every 10th, final)")
    ap.add_argument("--show", action="store_true", help="show the browser window")
    run_trial(ap.parse_args(argv))


if __name__ == "__main__":
    main()
