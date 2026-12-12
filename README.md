# A Spared Life — Hoederer's camp

An Anki add-on game for learning Japanese vocabulary, set in a Sarkaz mercenary camp through a starving winter, with Hoederer as your commander. You type each word's reading, the game checks it, and Anki's own scheduler (FSRS) decides when words come back. Studying is your watch: it keeps your mind lived-in and makes you fit for the war.

Personal fan project. Not affiliated with Hypergryph or Arknights. No official art is included.

## Install

1. Download `hoederer_camp.ankiaddon` (or build it: `python tools/build.py`).
2. In Anki: Tools → Add-ons → Install from file… → pick the file → restart Anki.
3. Open the camp with the **Camp** link in the top bar, Tools → Hoederer's camp, or **Ctrl+Shift+H**.

Requires Anki 26.09 or newer. Tested against Anki 26.09.3 with a Core 2000 deck.

## What M1 contains

- **The Siege** (backlog triage): every overdue card gets one typed check. Known words are graded Good. Lost words are reset to new with their original position restored and tagged `siege::lost`. A full Anki backup is made before the first triage. Daily share 100–250 (default 150).
- **Contracts** (normal reviewing after the Siege): Anki's queue, typed readings, Again or Good only.
- New words open as a dossier first; kana-only words are tested with the clozed example sentence.
- Typo prompt for one-character slips, "my reading is also valid" (logged), undo (Ctrl+Z), edit/bury/suspend/flag from inside the game, word and sentence audio.
- The ledger (your stats), supplies, momentum, settings, synthesized sound effects, ember atmosphere.
- Clarity: follows how regularly you study. Horror effects can be set to Full, Reduced or Off.
- Studies (the medic's shelf): any non-Japanese deck, such as psychology. Short answers and cloze gaps are typed and checked; long answers are written or thought through first, then compared side by side with shared key terms highlighted, and self-graded. Studies pay supplies once, when the session is finished (cards + 10).

## Portrait

Put an image named `hoederer.png` (or `.jpg` / `.webp`) in the add-on's `user_files/portraits` folder (Settings → Open portraits folder), then reopen the camp.

## Development

```
pip install anki==26.9.3 aqt==26.9.3 pytest
python -m pytest tests -q              # engine against a real Anki collection
node tests/checker.test.js             # reading checker
bash tests/smoke/run_smoke.sh          # headless end-to-end run inside real Anki
python tools/preview/build_preview.py  # browser preview with a mock bridge
python tools/build.py                  # dist/hoederer_camp.ankiaddon
```

The plan of record is the project bible (a Claude Doc). Decisions, milestones and quality rules live there.

## Third-party

- WanaKana (MIT) — `addon/web/vendor/`
- Barlow Condensed, Cormorant Garamond (SIL OFL 1.1) — `addon/web/fonts/`
