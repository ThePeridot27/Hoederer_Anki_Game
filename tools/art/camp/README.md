# The camp's places (D101)

Every place is a scene modelled in 3D, photographed once with every light on its own, and lit again live by the page:
`addon/web/js/place.js` (the picture), `sky.js` (one clock, one weather, sun, moon and stars) and `around.js` (what is heard
and where). Nothing here is needed to play; it is how the pictures were made and how to make another one.

| File | What it does |
| --- | --- |
| `kit.py` | The workshop: wood, stone, cloth, iron, snow that falls on things, trodden ground, trees, small things |
| `yard.py` | One place. A place is a module with `FIRE`, `CAM`, `SIZE`, `FACING`, `build(deep, variant)` and `CROPS` |
| `places.py` | What moves in each place (smoke, steam, fires far off), where it can be gone up to, where sounds come from |
| `shoot.py` | Lights a place and takes its picture: one layer for each light |
| `figure.py` | Somebody between a lamp and the canvas: only the shadow is kept |
| `flame.py` | Fire, simulated as a fluid, as a strip of 64 pictures |
| `pack.py` | Turns all that into small grey pictures and `js/camp_art.js` |

```
pip install bpy pyoidn opencv-python OpenEXR scipy
python shoot.py yard WORK                         # the place as it is every day (about 40 minutes on two cores)
python shoot.py yard WORK --deep                  # days after the last visit
python shoot.py yard WORK --variant logs1         # a piece of it with something else there; one run for each in CROPS
python figure.py yard WORK/shadow counting --frames 84 --scale .36 --crop .06,.42,.30,.82
python pack.py place WORK toll.yard yard yard_deep --patch yard_logs1 yard_logs2 yard_logs3 yard_day1 ...
python pack.py shadow WORK/shadow toll.yard counting
python ../../preview/camp/build.py OUT            # the test page: open OUT/index.html through a small web server
```

What was learnt:

- One Blender at a time: a full picture needs 4.3 GB. `--look` with `--size .5 --samples 48` is enough to judge by.
- Snow is what makes it winter. `settle()` lets it fall on whatever stands there; small gaps inside a ledge are snowed over,
  edges are cut in the material and not in the mesh, or they look like a saw.
- Light is kept as brightness only and coloured by the page: three times fewer pictures, and one set serves every hour.
- Distance is kept exactly (lossless). Lossy distance breaks every outline into squares.
- What stands in front of the fire has a mask of its own (`front.webp`): eight bits of distance are too coarse for flames.
- A shadow keeps a person's shape only if lamp, person and the reader's eye are in one line.
- Bark, logs, blankets: look at them at full size in daylight before a long render, never only at night.
