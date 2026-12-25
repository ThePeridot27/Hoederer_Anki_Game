# The camp's places (D101)

Every place is a scene modelled in 3D, photographed once with every light on its own, and lit again live by the page:
`addon/web/js/place.js` (the picture), `sky.js` (one clock, one weather, sun, moon and stars) `around.js` (what is heard
and where), `camp.js` (walking, names, what opens what) and `still.js` (the same without a graphics card). Nothing here is needed to play; it is how the pictures were made and how to make another one.

| File | What it does |
| --- | --- |
| `kit.py` | The workshop: wood, stone, cloth, iron, snow that falls on things, trodden ground, trees, small things |
| `rooms.py`, `houses.py` | The same for rooms (walls with windows, beams, doors, books, candles) and for streets (cottages, a works' chimney) |
| `yard.py`, `hall.py`, `sick.py`, `parapet.py`, `ledger.py`, `passage.py` | The first ground |
| `halt.py`, `sledge.py`, `trail.py` | The second. `town.py`, `row.py`, `office.py`, `kitchen.py`: only behind scenes |
| `places.py` | **The steering**: names, spots, sounds, lamps, which places a ground has, which backdrop is where. Data only |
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
python pack.py pieces WORK toll.yard yard_kit_boots       # one more thing that can stand there, into a packed place
python pack.py data                                       # after a change in places.py alone
python ../../preview/camp/build.py OUT            # the test page: open OUT/index.html through a small web server
```

## A new place

1. A module with `CAM`, `SIZE`, `FACING` (the bearing one looks along), `build(deep, variant)`, and if it applies `FIRE`,
   `ORDER` (only the lights it has), `INDOORS`, `SUNS` (for windows), `CROPS` (what can change).
2. `shoot.py NAME WORK --look --size .34 --samples 14`: a minute. Judge it, change it, again. Then the full picture.
3. An entry in `places.py`: `PLACES`, and `GROUNDS` if one can walk there or `STAGES` if it stands behind scenes.
4. `pack.py place WORK GROUND.NAME NAME`. That's all: the page, the linter and the tests read the rest from the data.

What was learnt:

- One Blender at a time: a full picture needs 4.3 GB, more at its very end; give the machine some swap.
- A room is lit from outside through its windows (`K.OPENINGS`), and is far too dark by day: `daylight` in `places.py` is how
  much eyes get used to it. `--look` with `--size .5 --samples 48` is enough to judge by.
- Snow is what makes it winter. `settle()` lets it fall on whatever stands there; small gaps inside a ledge are snowed over,
  edges are cut in the material and not in the mesh, or they look like a saw.
- Light is kept as brightness only and coloured by the page: three times fewer pictures, and one set serves every hour.
- Distance is kept exactly (lossless). Lossy distance breaks every outline into squares.
- What stands in front of the fire has a mask of its own (`front.webp`): eight bits of distance are too coarse for flames.
- A shadow keeps a person's shape only if lamp, person and the reader's eye are in one line.
- Bark, logs, blankets: look at them at full size in daylight before a long render, never only at night.
- Under a roof that isn't a room, `day` in `places.py` opens the eyes a little by day; in a room, `lamps` decides which light
  tells the story (a lamp over a table has to win against the stove beside it). Both without rendering again.
- A piece in `CROPS` shows only what lies inside its box. Look at it with `--crop` a little larger than the box first, measure,
  then render: a box that ends too soon cuts the thing off without a word.
- Rooms leak: `rooms.shell` seals floor and roof, and `pack.py` mends the pinholes that are left (`mend`).
- Where the day's work stands on the page is chosen by itself: in the corner that hides fewer of the place's `spots`.
