# Trial: Reflection (D98)

The page the player tries before anything goes into the add-on. Black water holds one light per word; under it are empty places where every lamp is one word. Not in the add-on yet.

**Player: `reflection.js` holds what happens in the dark. Don't read it if you want to meet it yourself.**

- `page/` is the finished page (3.3 MB, no build step). Serve the folder and open `index.html`; it needs `fetch`, so opening the file directly won't do. `reflection.js` is the water, the places, the camera and studying; `sound.js` makes every sound in code; `checker.js` and WanaKana are copies of the add-on's.
- `data.py KANJIVG REPO` sorts the deck into places and writes `page/deck.json`. A word goes to the rarest part of its kanji that at least four kanji of the deck share and that a learner would know by sight; words without kanji go by their first sound. The recall numbers in it are made up.
- `places.py OUT KIND VARIANT` models one stretch of a hall, waiting hall or office (0 unfinished, 1 plain, 2 lived in) and bakes its light one lamp at a time; `--look` renders a quick picture instead. `bakeall.sh` does all nine, `pack.py OUT page` turns them into the page's files. Needs bpy, numpy, opencv and pyoidn.
- `checks.py` drives the page in a real browser (31 checks). Needs playwright.

How the light works: each lamp's effect on its own stretch, the two on either side and a soft remainder were computed beforehand (`*_a.webp`, `*_b.webp`, one lamp per colour channel, as square roots). The page adds them up per word, so any lamp can be dimmed alone at almost no cost, and the floor is a second, half-size drawing with its own lamps.

For the add-on: read recall from Anki (`extract_fsrs_retrievability`, about 2 ms for 1,500 cards); FSRS numbers fall slowly, so `strength()` stretches 74 to 97% over the whole range; keep unchecked Siege words dark. All three kinds together take roughly 150 MB of graphics memory, so load one at a time if the player's laptop struggles.

Which part a kanji belongs to comes from KanjiVG (kanjivg.tagaini.net, Ulrich Apel, CC BY-SA 3.0).
