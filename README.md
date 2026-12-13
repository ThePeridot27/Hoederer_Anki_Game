# A Spared Life — Hoederer's camp

An Anki add-on game for learning Japanese vocabulary, set in a Sarkaz mercenary camp through a starving winter, with Hoederer as your commander. You type each word's reading, the game checks it, and Anki's own scheduler (FSRS) decides when words come back. Studying is your watch: it keeps your mind lived-in and makes you fit for the war.

Personal fan project. Not affiliated with Hypergryph or Arknights. No official art is included.

## Install

1. Download `hoederer_camp.ankiaddon` (or build it: `python tools/build.py`).
2. In Anki: Tools → Add-ons → Install from file… → pick the file → restart Anki.
3. Open the camp with the **Camp** link in the top bar, Tools → Hoederer's camp, or **Ctrl+Shift+H**.

Requires Anki 26.09 or newer. Tested against Anki 26.09.3 with a Core 2000 deck.

## What the game contains

- **The Siege** (backlog triage): every overdue card gets one typed check. Known words are graded Good. Lost words are reset to new with their original position restored and tagged `siege::lost`. A full Anki backup is made before the first triage. Daily share 100–250 (default 150).
- **Contracts** (normal reviewing after the Siege): Anki's queue, typed readings, Again or Good only.
- New words open as a dossier first; kana-only words are tested with the clozed example sentence.
- Typo prompt for one-character slips, "my reading is also valid" (logged), undo (Ctrl+Z), edit/bury/suspend/flag from inside the game, word and sentence audio.
- The ledger (your stats), supplies, momentum, settings, synthesized sound effects, ember atmosphere.
- Battle sounds, all synthesized: blade hits, heavier hits on a streak, a rally every 10 in a row, blows and grunts on a miss, a fall for a word lost in the Siege, war drums when you finish; each comes in several takes with small random changes. Distant battle ambience under the Siege and the watch, a fire at the medic's shelf. Settings has a sound test; files in `user_files/sounds` replace any sound.
- Supplies: every card pays once a day, the first time you answer it, whatever the grade. Kanji cards come in bundles of 10 (4 supplies if new, 2 if reviews); finishing the day's watch or Siege share pays 10 more.
- Hoederer at camp: a large pool of lines that changes with the time of day, the Siege or the march, how far the story has gone, and whether you've been away.
- Clarity: follows how regularly you study. Horror effects can be set to Full, Reduced or Off.
- Studies (the medic's shelf): any non-Japanese deck, regular or filtered, such as psychology. Cards show the question large, with topic labels and star ratings set apart (press L on a card to fix which field is which). By default you think of the answer and reveal it; typing short answers or writing everything out are optional styles. **Plan today** (P at camp) sets Anki's own today-only limits for the deck, a daily goal, and the answer style. Supplies come by the crate: every 10 cards pays 10 if new or 5 if reviews, the daily goal pays 10 more, and stopping halfway loses nothing.
- The story: the prologue, Part One and the first chapter of Part Two play as visual-novel scenes. After the Siege, Hoederer speaks to you in the tongue: each of his lines has a simple Japanese version that appears once you know its words (cards in review with an interval of 3+ days), and an English version with your known words woven in until then. The **campaign map** (M at camp, or the map icon) shows the road north: each episode is a node, and roads not yet reached stay under fog. An episode opens after a day's work (30 minutes of answers on any deck, kanji or the medic's shelf, or a finished watch or Siege share); opening one costs 30 supplies, one a day. The story doesn't wait for the backlog: after the Siege's last episode, the rest of the backlog is the unfinished count. The map also shows Hoederer's Trust, Respect and Bond. Japanese lines have furigana and a translation on **T**; known words appear in Japanese inside English lines; **L** opens the log; the Journal replays any scene you've seen.
- Customize (the person icon in the top bar): portraits for Hoederer (neutral plus optional stern, soft, smiling and troubled expressions) and for each person you meet, chosen from any file on your computer and framed by dragging and scrolling; your name in both tongues; text size, text speed and furigana.

## Your save

The game saves after every answer and story choice to `user_files/save.json` inside the add-on folder (Anki keeps it through updates), with ten daily backups in `user_files/save_backups` and a mirror copy in your Anki profile folder (`hoederer_camp/save.json`), which restores the save if the add-on is ever removed and reinstalled. Settings → Your save exports a copy or imports one; importing backs up the current save first.

## Portraits

Open **Customize** (person icon, top bar), pick a character and a slot, press **Choose image…**, then drag the picture to frame it and scroll to zoom. The game copies the image into its own `user_files/portraits` folder; your original stays where it is. No official art is bundled with the add-on.

## Story files

The story is sealed: `story/sealed/*.sealed` and `addon/story/story.sealed` are compressed and encoded so that opening one by accident spoils nothing. The game reads them for you. If you want to experience the story as a player, don't decode them.

## Development

```
pip install anki==26.9.3 aqt==26.9.3 pytest
python -m pytest tests -q              # engine against a real Anki collection
node tests/checker.test.js             # reading checker
bash tests/smoke/run_smoke.sh          # headless end-to-end run inside real Anki
python tools/preview/build_preview.py  # browser preview with a mock bridge
python tools/build_story.py            # lint + compile the sealed Ink story (needs node)
python tools/build.py                  # dist/hoederer_camp.ankiaddon
```

The plan of record is the project bible (a Claude Doc). Decisions, milestones and quality rules live there.

## Third-party

- WanaKana (MIT) — `addon/web/vendor/`
- inkjs (MIT), runtime in `addon/web/vendor/ink.js`, compiler in `tools/vendor/ink-full.js`; Ink is by inkle
- Barlow Condensed, Cormorant Garamond (SIL OFL 1.1) — `addon/web/fonts/`
