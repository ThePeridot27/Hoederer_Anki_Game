# Working on this repo

This is an Anki add-on game ("A Spared Life"). The plan of record is the **project bible**, a Claude Doc titled "Hoederer Anki game: project bible" (https://claude.ai/artifact/7GDieYdEQTAtxtzAYjFFHz). Read its "Where things stand" first: it says what a session needs. Open the Decision log only for the rows a change touches, and the newest Session log entry. Don't export the whole bible (80 KB) unless a task needs it. Log decisions there when they are made.

## Rules that do not bend

- Anki's scheduler decides when cards are due. The game only shows Anki's queue and passes back Again or Good. The only other schedule change is the Siege reset, after a backup.
- Rewards come only from checked answers or from showing up, never from self-grades.
- The player experiences the story as a player. Plot twists live only in the sealed story bible; never quote sealed material in chat, commit messages or this repo's docs. Never send the player screenshots of story scenes.
- Story sources are sealed (`story/sealed/*.sealed`: story bible, voice guide, Ink; `addon/content/camp_lines.sealed`; `addon/story/margins.sealed`; `addon/story/road.sealed`). Work on them with `python tools/seal.py open`, edit in `.story_work/` (git-ignored), then `python tools/seal.py close` and `python tools/build_story.py`. The old review reports open only with `--all`. No readable file (tests and comments included) may say who leaves the story or when. Before writing a scene read `digest.md` (two pages: where everyone stands), the chapter's own entry in `story_bible.md`, and `voice_guide.md`. Update the digest when a chapter ships. The build's output never prints story text; keep it that way.
- Rewriting a scene the player may already have seen: raise its `# rev:` knot tag. The Journal marks it Revised, and replaying it records the new choices.
- Story quality: every act passes the sealed quality bar and an independent review before it ships (sealed bible, sections 14–16; decisions in `review_log`). One reviewer at a time, reading only the files it needs: Sonnet for routine checks, a stronger model where judgement matters most (story craft, the Japanese, large visual features; D97). Never fan out several agents in parallel; it once used the player's whole usage limit.
- Horror may come close to a card (its light, its edges, what stands behind it), but never touches its text, the answer check, the keys or how long an answer takes, and it obeys the Horror effects setting (D96).
- Check every new character name against Arknights operator and NPC names before using it.
- No official Arknights art, audio or text in the repo. The portrait slot loads whatever the player puts in `user_files/portraits`.
- Every collection change goes through Anki's undo system.
- A held key never grades (D73), and an error after a grade never leaves the player stuck on a card.
- Supplies never buy Trust, Respect, Bond, story, speed or a better grade, and nothing bought or opened is ever lost (D76). What the stall's things add (`effects.py`, D86) may only depend on showing up: cards met, minutes, days. Never on a grade; `test_stores.py` checks it. An answer taken back takes its effect back.

## The page

- The window always lays the page out for about 1280 x 720 and scales it (D81). Design and test at that size; there are no small-screen layouts to write.
- Put a screen up with `draw(html, key)`, never with `innerHTML` on `#screen`: the same key only touches what changed, so nothing blinks. Don't attach listeners to elements inside a screen.
- No `backdrop-filter`, `mix-blend-mode`, or `filter` on anything window-sized, and no screen that fades in from nothing: each made the whole window flash.
- **The war table** (`js/table.js`, D105) is where everything can be done from: things at fixed places (1280 x 620), the end of a session on the same table. Its picture is `tools/art/camp/wartable.py`, made in the workshop of the places: a whole table plus a piece for each thing that may be missing, everything by day and by night, one over the other as `Table.daylight()` says. A new thing on it needs a model and a box in `CUTS` there and its words here. Text is always live. It is the hub, not the limit: a large feature can be a place of its own, opened from it (D95). Keep it calm: orders, one slip, letter, map, three small things, the places.
- **Each thing has one spot in the camp** (D105): `test_camp.py` refuses a second one. Anchors that became free are kept in `places.py` under `free`. The strip on the table shows every place of the ground with a sketch that `pack.py` draws by itself from the packed pictures (`sketch`, part of `place`); keys 3 to 9 go to them from anywhere (`Camp.to`).
- The campaign map is `js/map.js` (D84): WebGL over two rendered pictures, with a plain-canvas version where WebGL can't run; change both when you change the fog. `tools/art/geography.py` and the points in `map.js` must agree. A new `map` knot tag needs a mark in `drawMarks` and a place in `PLACES`; what isn't reached is never named or drawn, only landscape lies under the fog.
- Zoom (`stage.js`, D85) glides: events only move a target, a frame loop follows it, and `will-change` is on only while it moves. The way out from a sharp picture is glided on a copy of the page kept in a closed shadow tree (D88); don't change `#app`'s own styles while it is on stage, because any of them can redraw the whole page. Read `Stage.resting()` before measuring. Anything that draws every frame waits until it rests.
- Dagmar's stall is `stores.py` (goods, satchel, road), `effects.py` (what an answer brings) and `js/stores.js`. A new thing needs: an entry in `stores.py`, a model in `tools/art/stall.py`, its effect with undo, a test. The pictures are placed by the point the thing stands on.
- Reflection (D98; the kanji deck alone, D100) is `hoederer/reflection.py` (reads Anki, never writes; where a place lies is kept in the save so it never moves, and `test_reflection.py` pins the player's own water), `js/reflection.js` (one layer under `#screen` with one canvas, used three ways: `open`, `beside` a card, `lights` after a session) and `js/hush.js` (its sounds). **What happens in the dark is written in reflection.js: don't tell the player.** It may only listen to a card: it never delays one, takes no clicks or keys beside one, and never shows a word the card asks for. Everything must go on without WebGL2. Places are modelled and lit in `tools/art/reflection/`.
- The camp's places (D101 to D103) are photographed 3D scenes with every light on its own (`tools/art/camp/`, read its README first), added up live by `js/place.js`; `js/sky.js` is the one clock, season and weather for the whole game (from `sign_of` in `stores.py`) and `LOOK` in it is what each weather looks like by day (D107): a bright side of the sky, how far the cloud opens by itself, lanterns on dark days; it is gone at dusk, and `sky.test.js` pins the night's numbers; scenes ask for a `steady` sky), `js/around.js` puts each sound where it comes from. Nobody is drawn: people are shadows, muffled voices without words, footprints. Everything about a place is data (`tools/art/camp/places.py` and `js/camp_art.js`), never code in the page. The test page (`tools/preview/camp/`) shows the yard alone with sliders.
- **The camp runs by itself** (D104): `js/camp.js` is the hub, `hoederer/camp.py` says how it is today. An episode after which the camp stands elsewhere carries the knot tag `# camp: <ground>`; every later episode and the camp itself follow. Every backdrop carries `# bg:`, `# hour:` and `# sky:` (and `# fire:` if it isn't as usual); hour and sky can change on any line. `tools/story/backdrops.py`, part of the story build, refuses a scene without them or with a backdrop nobody has described. A new place needs pictures and entries in `places.py`, no code; until its pictures exist the painted silhouette in `STAGES` stands in. The linter also refuses tags nobody reads, a `# camp:` that isn't among the headings, a camp backdrop that would show another ground's camp, and a `camp_art.js` older than `places.py`.
- **What the camp may cost** (D106). `place.js` fetches pictures as files and unpacks them off the page's thread, hands them to the graphics card a few milliseconds a frame (`breath`, `bring`), and the old place goes on drawing until the new one is ready; light that barely changes is added up once and kept (`settle`, `slowNow`). `pace()` decides how often it draws: sixty times a second only while the eye moves or places cross, thirty at rest, fewer the longer nobody touches anything. The eye's shift goes by a soft map of what is near (`soften`), never by the exact distance, or edges tear. Nothing on any screen may animate for ever at full rate: use `steps()` in CSS or the table's own ticker (`Table.alive`).
- How loud it is: `js/volume.js`. What is around the player (`amb_volume`: camp, fighting, fire, Reflection's rooms) is apart from the game's sounds (`sfx_volume`); `,` and `.` change it from anywhere but a text field. A new sound that goes on by itself belongs to the first and must follow `Volume.around()`.
- The camp's view is `G.view`: `place` or `table`. `renderCamp()` puts up whichever it is; a session ends at home (`atHome()`). Nothing of the camp may draw or sound outside `Place.show` … `Place.stop`, whatever is still loading: `camp_checks.py` presses Enter early and counts. What studying changes comes in through `Camp.open` and may only depend on showing up. Some of what happens there is meant to unsettle: it is written in place.js and around.js, obeys Horror effects, and **the player isn't told**.
- Esc on any new full-window screen must stop at the page (`stopPropagation`), or Anki's own web view closes the window.
- Sounds are built by `tools/sounds/make_bank.py`. A sound starts after a moment of silence and rings out; what has a melody is never re-pitched.

## Before you hand anything over

```
python tools/build_story.py             # dialogue linter + Ink compile; must report 0 errors, 0 warnings
python -m pytest tests -q
node tests/checker.test.js && node tests/tiers.test.js && node tests/sky.test.js && node tests/story_paths.test.js   # the last walks every episode down random paths
bash tests/smoke/run_smoke.sh      # real Anki, headless; must print only PASS lines
python tools/preview/build_preview.py && python tests/ui/ui_checks.py   # the page at small-laptop size; then screenshot the screens you touched
python tests/ui/reflection_checks.py   # Reflection, with a stepped clock (no graphics card needed)
python tests/ui/place_checks.py        # the camp's places, the same way, on their test page
python tests/ui/camp_checks.py         # the camp inside the game: walking, keys, names, scenes, no graphics card
python tools/build.py
```

## Anki API notes (26.09)

- Import `anki.collection` before `anki.cards` outside Anki, or you get a circular import.
- `AnkiWebView` swallows the page's `domDone` message; boot the page with `web.eval(...)` right after `stdHtml` (eval is queued until the DOM is ready).
- Anki's web view sends `pycmd("close")` on Esc; the page owns Esc, so the bridge ignores it.
- `stdHtml` accepts absolute `/_addons/<folder>/web/...` paths; media files resolve relative to the page base (the media server).
- Arbitrary-card grading uses `col._backend.get_scheduling_states(card_id)`; queue grading uses the states from `get_queued_cards`.
- Headless Anki shows a language picker on a fresh base folder; `tests/smoke/run_smoke.sh` pre-seeds prefs to avoid it.
- Anki refuses an answer ("not at top of queue") while it holds a queue built for something else, such as counting another deck. Select the card's deck before showing it.
- Ink: `|` is special in plain text, so woven words use `«漢字/かな/gloss»`; furigana uses `漢字《かな》`; translations use `⟨…⟩`. Always write choices as `* [text]` so the text isn't echoed. A title card is a content line tagged `# title_card`.
