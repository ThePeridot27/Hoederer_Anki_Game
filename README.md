# A Spared Life — Hoederer's camp

An Anki add-on game for learning Japanese vocabulary, set in a Sarkaz mercenary camp through a starving winter, with Hoederer as your commander. You type each word's reading, the game checks it, and Anki's own scheduler (FSRS) decides when words come back. Studying is your watch: it keeps your mind lived-in and makes you fit for the war.

Personal fan project. Not affiliated with Hypergryph or Arknights. No official art is included.

## Install

1. Download `hoederer_camp.ankiaddon` (or build it: `python tools/build.py`).
2. In Anki: Tools → Add-ons → Install from file… → pick the file → restart Anki.
3. Open the camp with the **Camp** link in the top bar, Tools → Hoederer's camp, or **Ctrl+Shift+H**.

Requires Anki 26.09 or newer. Tested against Anki 26.09.3 with a Core 2000 deck.

## What the game contains

- **The Siege** (backlog triage): every overdue card gets one typed check. Known words are graded Good. Lost words are reset to new with their original position restored and tagged `siege::lost`. A full Anki backup is made before the first triage. Daily share 20–250 (default 150). The Siege stays with the deck it began over.
- **Contracts** (normal reviewing after the Siege): Anki's queue, typed readings, Again or Good only.
- New words open as a dossier first; kana-only words are tested with the clozed example sentence.
- Typo prompt for one-character slips, "my reading is also valid" (logged), undo (Ctrl+Z), edit/bury/suspend/flag from inside the game, word and sentence audio.
- **The camp** is a place you're in. You arrive by the fire, and walk with the left and right arrows: the hall, the infirmary, the wall. It has your own hour and season, one weather a day (the one Dagmar reads for the road), the moon and stars where they stand tonight, and people you hear and see the shadow of but never meet head on. The fire is as big as the work you did today; what you buy from Dagmar stands about; stay away for days and it's snowed in, until one session clears it. Everything opens from where it lies, every old key still works, and **Enter** starts to study from anywhere. Leave the mouse alone and the page clears. The camp stands where the story is, and story scenes play in the same places, at their own hour and weather. It's drawn with WebGL 2; without it you get the same places as still pictures with moving flames. Each thing is opened in one spot only. Settings → Where you arrive chooses between the fire and the war table, and Settings → How the camp is drawn has a sparing version for the battery.
- The war table (**Space**) is where everything can be done from: a door on two barrels, the one that stands in the hall, seen from above and lit by the real hour. Today's orders (the deck you studied last), the other deck on a slip, the next episode as a letter, the map, the ledgers (**L**), Dagmar's stall (**C**) and the bowl of black water (**R**). Along the bottom lies the camp in ink: a click on a place, or its number (**3** to **6**), takes you straight there, from the table or from any other place. Every key is printed on the thing it opens, and nothing scrolls.
- The page is laid out once and scales with the window, so it looks the same in every session. Pinching on the touchpad (or Ctrl and the wheel) glides closer to whatever is under the pointer; two fingers move it; Ctrl+0 goes back. Settings → Interface size changes the size of the other screens for good.
- Sounds: right and wrong have six themes (a door, a flooded hall, clocks, a found tape, a radio station, sirens), and every session of the Siege or the watch draws one by lot (Settings → Sound can fix one; `js/answers.js`). Around them are empty halls, and what is behind the cards goes loosely by where you stand, how long you have been at it and how far the story is, never by one answer (`js/dread.js`, `js/halls.js`; players shouldn't read them); harp, chimes and strings for the medic's shelf, where right answers play one tune a note at a time, with a chord on every fifth; paper, wax and wood for the table; and quiet ambience. The halls are made by a script from nothing, the rest is mixed from the recordings credited in `addon/web/sounds/CREDITS.txt`. A few (clicks, the brass bell, the ambience) are made in code. What is around you (the camp, the halls, the place at the shelf) has a volume of its own, apart from the game's sounds: the speaker in the top bar, or **,** and **.** from anywhere, so music can go on beside it. Settings has a sound test; files in `user_files/sounds` replace any sound.
- Supplies: every card pays once a day, the first time you answer it, whatever the grade. Kanji cards come in crates of 10 (4 supplies if new, 2 if reviews); finishing the day's watch or Siege share pays 10 more.
- Hoederer at camp: a large pool of lines that changes with the time of day, the Siege or the march, how far the story has gone, and whether you've been away.
- Clarity: follows how regularly you study. Horror effects can be set to Full, Reduced or Off.
- Studies (the medic's shelf): any non-Japanese deck, regular or filtered, such as psychology. In **Plan today** you choose by stars and topics what comes up (P, also in the middle of a sitting): the choice is about new cards, whatever you have studied comes back on its day, and no card leaves its deck, so Anki's filtered decks aren't needed any more (one that is still in use shows the way home). Cards show the question large, with topic labels and star ratings set apart (press L on a card to fix which field is which). By default you think of the answer and reveal it; typing short answers or writing everything out are optional styles. **Plan today** (P at camp) sets Anki's own today-only limits for the deck, a daily goal, and the answer style. Supplies come by the crate: every 10 cards pays 10 if new or 5 if reviews, the daily goal pays 10 more, and stopping halfway loses nothing. A filtered deck can be rebuilt from Plan today. Long cards scroll with the arrows, Page Up/Down and Space, and a held key never grades.
- **Where you study** on the medic's shelf: one of four places each day, by lot, each once in four days and never the same twice running: the sky over the camp, a winter garden, a book wagon on the road, an old records room. The place changes as the day's cards get done, measured against the goal you set for today or against everything there is today, so it's where you left it when you come back. The sky holds real constellations, upright as you'd see them from Slovenia, dealt anew each time; they fill with the cards you answer, their own topic first, and point at one to see its name and how much of its topic you've learned. Now and then a star falls. The wagon only rolls when the scenery changes. Cards with three stars carry a red mark that belongs to the place. When the day's cards are done you see the place by itself before the summary. Settings has a fixed place or none at all (the plain page), what finished constellations do, and how unsettling it may get (Horror effects); its quiet sounds follow the volume of what's around you. It needs WebGL 2; without it the shelf is the plain page.
- **Reflection** (R at camp, at the well, or the bowl of black water on the table): Luke looking into his own head, and a picture of what you know. Black water with one light for every word of your kanji deck, drawn from Anki's own numbers: steady if the word is safe, flickering as it fades, out if it is lost. Words lie together by the kanji part they share. Sink into a group and walk through it: hallways, waiting halls and offices where every lamp and door is one word, bare and boarded up where you haven't met it yet. It holds the kanji deck and nothing else. A slider shows what would still burn if you stopped studying for some days. While you study kanji, the word's own door and lamp stand beside the card, and after a session the lights you answered come on one by one. Both can be switched off in Settings, and how unsettling the places may get follows the Horror effects setting. It only reads your collection. It needs WebGL 2; without it the game is as it was.
- Dagmar's stall (C at camp): every day a few goods out of many, one marked down, one paid reshuffle, and one thing she keeps back for you if you ask. **Tools** last and change how a sitting works: a board with the cards you lost, pins for your own notes, an index that shows which word you mixed up, question slips, an almanac, and things that pay for turning up. **Provisions** go in a satchel with four places (Tab) and are used once: tea and a five-minute rest, a candle that burns for 25 minutes of cards, a place on the sledge, a shield for a streak, a sealed order with a task in it, a letter to yourself. **The road**: send a pair out for a night, packed for the road and the weather; they always come back, with something. Comforts and Ilse's margin notes are still there. Nothing bought touches Anki's schedule, a grade, Trust, Respect, Bond or the story, and no effect asks how well you did, only that you came.
- The story: the prologue, Part One and the first two chapters of Part Two play as visual-novel scenes. After the Siege, Hoederer speaks to you in the tongue: each of his lines has a simple Japanese version that appears once you know its words (cards in review with an interval of 3+ days), and an English version with your known words woven in until then. The **campaign map** (M at camp, or the compass) is a sheet of parchment on the war table whose mountains, woods and rivers stand up from it. Fog lies over every road not walked yet; when an episode is finished it rolls back, the company's marker walks on, and a wax seal marks the place. Point at a seal for its name, Replay, or to break the next one. The wheel or a pinch goes closer, dragging or two fingers move the map, **0** shows the whole road, the arrows step along it. The light follows the hour of the day. An episode opens after a day's work (30 minutes of answers on any deck, kanji or the medic's shelf, or a finished watch or Siege share); opening one costs 30 supplies, one a day. The story doesn't wait for the backlog: after the Siege's last episode, the rest of the backlog is the unfinished count. The three brass tokens on the table's edge are Hoederer's Trust, Respect and Bond. Japanese lines have furigana and a translation on **T**; known words appear in Japanese inside English lines; **L** opens the log; the Journal replays any scene you've seen.
- Customize (the person icon in the top bar): portraits for Hoederer (neutral plus optional stern, soft, smiling and troubled expressions) and for each person you meet, chosen from any file on your computer and framed by dragging and scrolling; your name in both tongues; text size, text speed and furigana.

## Your save

The game saves after every answer and story choice to `user_files/save.json` inside the add-on folder (Anki keeps it through updates), with ten daily backups in `user_files/save_backups` and a mirror copy in your Anki profile folder (`hoederer_camp/save.json`), which restores the save if the add-on is ever removed and reinstalled. Settings → Your save exports a copy or imports one; importing backs up the current save first (`before-import-…`, the last five are kept). If the file can't be written for a moment, play goes on and the next answer writes it.

## Portraits

Open **Customize** (person icon, top bar), pick a character and a slot, press **Choose image…**, then drag the picture to frame it and scroll to zoom. The game copies the image into its own `user_files/portraits` folder; your original stays where it is. No official art is bundled with the add-on.

## Story files

The story is sealed: every file ending in `.sealed` (in `story/sealed`, `addon/story` and `addon/content`) is compressed and encoded so that opening one by accident spoils nothing. The game reads them for you. If you want to experience the story as a player, don't decode them.

## Development

```
pip install anki==26.9.3 aqt==26.9.3 pytest
python -m pytest tests -q              # engine against a real Anki collection
node tests/checker.test.js             # reading checker
node tests/answers.test.js             # how right and wrong sound: the draw, the order, what stands in
node tests/tiers.test.js               # which tier of a Japanese line is shown
node tests/story_paths.test.js         # walks every episode down random paths; prints no story text
bash tests/smoke/run_smoke.sh          # headless end-to-end run inside real Anki
python tools/preview/build_preview.py  # browser preview with a mock bridge
python tests/ui/ui_checks.py           # the page in a real browser, on the preview (needs playwright)
python tests/ui/reflection_checks.py   # Reflection, the same way
python tests/ui/camp_checks.py         # walking about in the camp
python tools/build_story.py            # lint + compile the sealed Ink story (needs node)
python tools/build.py                  # dist/hoederer_camp.ankiaddon

python tools/art/camp/wartable.py shoot OUT && python tools/art/camp/wartable.py pack OUT   # the war table by day and by night (pip install bpy pyoidn; half an hour)
python tools/art/table.py OUT --only slip,bill    # the older papers that the stall, the map and the ledgers still use, and tools/art/pack.py OUT
python tools/art/stall.py STALL_OUT               # Dagmar's stall and everything on it (about 30 s a thing)
python tools/art/pack.py --stall STALL_OUT         # addon/web/img/stall, addon/web/js/stall_art.js
python tools/art/campaign.py MAP_OUT land          # the campaign map: heights worn by running water, pen strokes (gcc)
python tools/art/campaign.py MAP_OUT day,night,height,marker,...   # its header lists the scales used; day and night take long
python tools/art/pack.py --map MAP_OUT             # addon/web/img/map, addon/web/js/map_art.js
bash tools/art/reflection/bakeall.sh OUT           # Reflection's places (3 minutes a stretch); then: python tools/art/reflection/pack.py OUT
python tools/kanji_parts.py KANJIVG                # addon/content/kanji_parts.tsv
python tools/sounds/make_bank.py ...              # the sounds; its header lists the libraries it needs
python tools/sounds/make_halls.py OUT             # the sounds of the Siege and the watch (20 seconds, needs only numpy, scipy, ffmpeg)
python tools/preview/halls/build.py OUT           # the test page for what is behind the cards
```

The plan of record is the project bible (a Claude Doc). Decisions, milestones and quality rules live there.

## Third-party

- WanaKana (MIT) — `addon/web/vendor/`
- inkjs (MIT), runtime in `addon/web/vendor/ink.js`, compiler in `tools/vendor/ink-full.js`; Ink is by inkle
- KanjiVG by Ulrich Apel (CC BY-SA 3.0, kanjivg.tagaini.net): which parts a kanji is made of; `addon/content/kanji_parts.tsv` is made from it and has the same licence
- Barlow Condensed, Cormorant Garamond, EB Garamond, IM Fell English and IM Fell English SC (SIL OFL 1.1) — `addon/web/fonts/`
- Stars and constellations from d3-celestial by Olaf Frohn (BSD-3-Clause) and, through it, the Hipparcos catalogue (ESA): see `addon/web/img/shelf/CREDITS.txt`
- Sound recordings (CC0 and CC BY-SA 4.0) — each credited in `addon/web/sounds/CREDITS.txt`
