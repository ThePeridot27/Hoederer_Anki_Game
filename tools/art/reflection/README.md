# Reflection's places (D98)

- `places.py OUT KIND VARIANT` models one stretch of a hall, a waiting hall (`station`), an office or a library (0 unfinished, 1 plain, 2 lived in) and bakes its light one lamp at a time. `--look` renders a quick picture instead. Needs `bpy`, about three minutes on two cores.
- `bakeall.sh OUT` does all twelve. `pack.py OUT [OUT ...]` turns them into `addon/web/img/reflection` and `js/reflection_art.js`. Needs numpy, opencv and pyoidn. Stretches that weren't baked again stay as they are.

How the light works: each lamp's effect on its own stretch, on the two either side, and a soft remainder were computed beforehand (`*_a.webp`, `*_b.webp`: one lamp for each colour channel, as square roots). The page adds them up for every word, so any lamp can be dimmed alone at almost no cost. The floor is a second, half-size drawing with its own lamps.

All four kinds together take roughly 200 MB of graphics memory. A kind is loaded when it is first needed.

A new kind needs: a function in `places.py`, its size and lamp there, an entry in `LOOK` in `reflection.js`, its name in `kindName`, and a place that uses it (`KINDS` in `reflection.py`).
