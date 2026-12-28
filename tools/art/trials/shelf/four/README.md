# Four themes for the medic's shelf (trial, 28 Dec 2026)

The four the player picked out of the twelve (11, 6, 2, 5), rebuilt: the sky over the camp, the winter garden, the book wagon, the records room. One a day, dealt by the day alone (`Shelf.themeFor`): every four days each comes once, in a random order, never the same two days running. Not in the add-on yet. The player tries it on the live page "The medic's shelf: four themes" (https://claude.ai/artifact/ErAEAsmrrUkNYHgW9AeMXS); `page/` is that page.

- `page/shelf.js` is meant for the add-on: it knows nothing about Anki, only which day it is and how far one has come (0 to 1, and how firmly each topic is held). `page/trial.js` and the strip under the stage are only for trying it out. In the add-on the day has to be Anki's own day, which turns at its rollover hour, not at midnight, and long answers need the scrolling that `trial.js` has.
- Every light is a picture of its own (linear, cube root, `art/index.json` holds the scale) and the page adds them up, so lamps are lit one after another and flicker. The garden and the wagon change their whole picture twice a day (at 34% and 72%).
- The sky's figures are dust along the lines in `figures.py`, strewn about until a topic is held.

```
pip install bpy pyoidn OpenEXR opencv-python pillow cairocffi playwright
mkdir -p raw out
SCALE=.5 SAMPLES=14 python garden.py 3 && python mix.py garden3 2.2     # a look in a minute: out/garden3.jpg
python sky_make.py && python sky_ground.py                             # full size: 4 to 10 minutes a picture on two cores
python garden.py 1; python wagon.py 1; python records.py               # garden and wagon: 1, 2, 3
CROP=.60,.42,.72,.63 python wagon.py 1 && python patch.py .60,.42,.72,.63 wagon1    # light a part of it anew
python bake.py sky garden1 garden2 garden3 wagon1 wagon2 wagon3 records  # into page/art
python shoot.py a,sky,0,0 b,garden,1,1     # NAME,THEME,PROGRESS,OPEN (2: a very long answer) into out/
python trytest.py                          # keys, days, slider, long answers, reduced motion
```

An independent reviewer looked twice; what came out of it is in the pictures (the card no longer covers the road and the lit tents, clearer figures, no pipe-like beam, long answers scroll).
