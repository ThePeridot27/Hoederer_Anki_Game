# Trial: a fight in ink

A dark figure with two eyes and one scarf. His three blows are the three strokes of 大, in the order they are written. Not in the add-on.

- `index.html` plays it live, in a loop (open it in a browser). `fight.js` holds everything: poses (`POSE`, `KEYS`), the simulated scarf and coat, the foe, the brush strokes (`STROKES`), the camera (`CAM`).
- `film.py out_folder scale fps [seconds,seconds]` steps the clock and saves frames and `log.json`, the moments when each blow lands.
- `sound.py log.json out.wav seconds` makes the drums, brush and wind from sines and noise, timed by that log.

Drawing at 1280 x 720 takes about 32 ms a frame (62 at worst) without a graphics card. It has to be measured and trimmed on a small laptop before it can go into the game.
