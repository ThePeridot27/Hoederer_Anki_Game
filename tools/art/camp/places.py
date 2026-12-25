"""Everything the game knows about its places, as data. pack.py writes it into web/js/camp_art.js; the story build checks
scenes against it. Nothing here needs Blender, and nothing in the page has to change for a new place.

A new place: model it (a module next to this one), render and pack it, add it to PLACES. For a camp somewhere else, add a
ground to GROUNDS and let the episode after which the camp stands there carry the tag  # camp: <ground>. For a scene's
backdrop, add a line to STAGES and use its name in  # bg: <name> , with  # hour:  and  # sky:  beside it.

PLACES      ground.place ->
  name       what the top of the page says
  lamps      how strong a lamp is beside the usual (tent, post, wall, torch, window)
  daylight   a room: how much brighter day is than what falls through its windows (eyes get used to it)
  brim       a room: how much brighter than the sky outside something in it can be by day (else by whether the sun shines)
  ridge      a mountain modelled too high: where it ends on the page (how far down, how uneven, which one). holes: boxes where
             gaps in snow are closed
  seams      a room: boxes of the page where thin lines of daylight between floor, wall and roof are taken out (gaps between boards may stay)
  stove      the fire is shut in: no smoke and no sparks in the room. mouth: where its opening is, if it is seen only there
  day        under a roof but not a room: how much longer eyes are open there by day
  wall       a room: how far away its last wall is; weather begins behind it.  vigil: somebody sits up here all night
  chimneys, pot, far    smoke, steam, small fires a long way off (rows on a hillside: page x from, to, height on it, how many)
  spots      what can be gone up to: name, where on the page, what it does (and its key, printed beside it); up: its name stands over it
  lit        a small flame that belongs to a piece: it burns while the piece stands there
  out        which lamp a pair on the road has taken along
  sounds     where each sound comes from, in metres from the eye: x right, y away
  shadow     whose shadow can fall on the canvas (a clip made by figure.py)
GROUNDS     ground -> home: where one arrives; row: the places from left to right
STAGES      ground (or "*") -> backdrop -> place, and how near the eye goes; flat: no picture yet, the old painted one stands in;
            own: the camp itself, so every ground with pictures needs a line of its own for it
"""

YARD_SOUNDS = {"fire": [1.75, 7.5], "canvas": [-4.6, 9.0], "voices": [-6.4, 9.6]}

PLACES = {
    "toll.yard": {
        "name": "The yard",
        "chimneys": [[-8.35, 10.4, 7.05]],
        "pot": [1.75, 7.5, 1.16],
        "far": [[.60, .665, .30, 7], [.585, .67, .47, 9], [.79, .97, .42, 11], [.775, .985, .66, 13]],
        "holes": [[.77, .445, .845, .505]],
        "lit": {"wait": {"at": [-.61, 11.95, 1.098], "group": "post", "kind": "candle", "size": .054}},
        "spots": [
            {"id": "fire", "name": "The fire", "at": [.632, .70], "do": "study"},
            {"id": "stall", "name": "Dagmar's stall", "at": [.245, .60], "do": "stores", "key": "C"},
            {"id": "water", "name": "The well", "at": [.872, .615], "do": "mind", "key": "R", "sub": "Reflection", "up": 1},
            {"id": "log", "name": "What was said", "at": [.515, .765], "do": "journal", "sub": "the journal"},
            {"id": "gate", "name": "Past the gate", "at": [.424, .50], "do": "map", "key": "M", "sub": "the map"},
        ],
        "sounds": dict(YARD_SOUNDS, hall=[-8.0, 11.5], torches=[-1.5, 15.0], well=[6.3, 9.2], flag=[-1.4, 16.0], wall=[8.0, 14.6], trees=[9.0, 40.0], far=[40, 120]),
        "shadow": "counting",
    },
    "toll.hall": {
        "name": "The hall",
        "lamps": {"tent": .5, "post": .9}, "daylight": 320, "wall": 14.2,
        "seams": [[.10, .60, .80, .70], [.64, .22, .74, .34], [.83, .07, .94, .20], [.19, .21, .30, .32]],
        "spots": [
            {"id": "table", "name": "The war table", "at": [.665, .70], "do": "table", "key": "Space"},
            {"id": "hearth", "name": "The hearth", "at": [.835, .60], "do": "study"},
            {"id": "bench", "name": "The long tables", "at": [.265, .655], "do": "journal", "sub": "the journal", "up": 1},
        ],
        "sounds": {"fire": [3.8, 7.5], "voices": [-2.4, 9.0], "hall": [-2.4, 6.0], "wall": [-6, 6], "trees": [0, 40], "canvas": [0, 14], "well": [0, 14], "flag": [0, 30], "far": [40, 120]},
    },
    "toll.sick": {
        "name": "The infirmary",
        "lamps": {"wall": .7, "tent": .40, "post": .8}, "daylight": 300, "wall": 5.2, "vigil": 1, "seams": [[0, .0, 1, .215], [.50, .86, 1, 1]],
        "lit": {"kit_lamp": {"at": [.58, 3.895, .981], "group": "tent", "kind": "candle", "size": .034}},
        "far": [[.405, .46, .42, 3], [.40, .465, .62, 1]],
        "spots": [
            {"id": "shelf", "name": "The medic's shelf", "at": [.64, .455], "do": "studies", "key": "2"},
            {"id": "desk", "name": "Plan today", "at": [.625, .70], "do": "plan", "key": "P"},
            {"id": "book", "name": "Your word-book", "at": [.372, .79], "do": "ledgers", "key": "L", "sub": "the ledgers"},
        ],
        "sounds": {"fire": [2.0, 2.0], "voices": [6, 2], "hall": [8, 4], "wall": [-.4, 6], "trees": [-.4, 40], "canvas": [6, 6], "well": [8, 8], "flag": [0, 40], "far": [0, 120]},
    },
    "toll.wall": {
        "name": "The wall",
        "lamps": {"post": .8, "wall": .7},
        "far": [[.06, .30, .22, 16], [.05, .33, .34, 19], [.08, .36, .46, 18], [.40, .60, .30, 13], [.42, .62, .44, 14]],
        "spots": [
            {"id": "valley", "name": "The valley", "at": [.36, .47], "do": "map", "key": "M", "sub": "the map"},
            {"id": "post", "name": "The corner post", "at": [.79, .60], "do": "studies", "key": "2", "sub": "read by the brazier"},
        ],
        "sounds": {"fire": [3.0, 5.5], "voices": [6, -6], "hall": [8, -8], "torches": [4, 4], "wall": [-4, 4], "trees": [-10, 40], "canvas": [4.4, 6.6], "well": [6, -8], "flag": [-6, -3], "far": [-20, 90]},
    },
    # only behind scenes: nobody lives there
    "toll.ledger": {"name": "The ledger room", "lamps": {"tent": .5, "post": .6, "wall": .5}, "daylight": 230, "wall": 5.0, "vigil": 1, "spots": [], "sounds": {"fire": [8, 8], "wall": [-3, 2], "trees": [-20, 30]}},
    "toll.passage": {"name": "The passage", "lamps": {"tent": .6, "post": .8, "wall": .9}, "daylight": 400, "wall": 9.6, "spots": [], "sounds": {"fire": [-8, 6], "wall": [2, 5], "trees": [20, 30]}},
    "march.halt": {
        "name": "The halt",
        "pot": [1.75, 7.5, 1.16],
        "spots": [
            {"id": "fire", "name": "The fire", "at": [.632, .70], "do": "study"},
            {"id": "stall", "name": "Dagmar's stall", "at": [.245, .60], "do": "stores", "key": "C"},
            {"id": "log", "name": "What was said", "at": [.515, .765], "do": "journal", "sub": "the journal"},
            {"id": "way", "name": "The way on", "at": [.505, .50], "do": "map", "key": "M", "sub": "the map"},
        ],
        "sounds": dict(YARD_SOUNDS, hall=[-7, 12], well=[4, 8], wall=[8, 20], trees=[4, 26], far=[-30, 140]),
        "shadow": "counting",
        "out": "post",
    },
    "march.sledge": {
        "name": "Under the canvas",
        "lit": {"kit_lamp": {"at": [-1.61, 5.285, 1.471], "group": "wall", "kind": "candle", "size": .040}},
        "lamps": {"wall": .55, "post": .9}, "day": 2.2,
        "spots": [
            {"id": "table", "name": "The war table", "at": [.655, .655], "do": "table", "key": "Space"},
            {"id": "shelf", "name": "The medic's chest", "at": [.335, .57], "do": "studies", "key": "2"},
            {"id": "desk", "name": "Plan today", "at": [.145, .70], "do": "plan", "key": "P"},
            {"id": "book", "name": "Your word-book", "at": [.545, .60], "do": "ledgers", "key": "L", "sub": "the ledgers", "up": 1},
        ],
        "sounds": {"fire": [6.9, 2.75], "canvas": [0, 4.6], "voices": [7.5, 6], "hall": [9, 8], "well": [12, 7], "wall": [-6, 12], "trees": [-3, 24], "far": [-40, 120], "watch": [[8, 14], [2, 17]], "chop": [10, 7], "drip": [2, 4]},
    },
    "march.trail": {
        "name": "The edge of the trees",
        "spots": [
            {"id": "water", "name": "The stream", "at": [.735, .80], "do": "mind", "key": "R", "sub": "Reflection"},
            {"id": "way", "name": "The way on", "at": [.535, .60], "do": "map", "key": "M", "sub": "the map"},
            {"id": "back", "name": "The valley behind", "at": [.265, .50], "do": "journal", "sub": "the journal"},
        ],
        "sounds": {"fire": [-7.2, 2.55], "voices": [-8, 1], "hall": [-10, -2], "canvas": [-9, 3], "well": [2.5, 6], "wall": [-8, 14], "trees": [6, 14], "far": [-60, 160], "watch": [[-6, 6], [1, 9]], "chop": [-12, 2]},
    },
    # on the way: only behind scenes
    "way.town": {"name": "The gate", "ridge": [.235, .16, 21], "chimneys": [[-7.6, 12.35, 6.0], [-7.9, 21.4, 6.7], [-8.7, 32.6, 7.2], [8.0, 27.4, 7.1], [16, 64, 7.5], [-18, 58, 7]], "spots": [],
                 "sounds": {"fire": [0, 40], "wall": [-8, 9], "trees": [20, 60], "canvas": [0, 30]}},
    "way.row": {"name": "The street", "ridge": [.215, .15, 8], "chimneys": [[-8.1, 7.2, 5.45], [-8.1, 8.4, 5.45], [-8.1, 17.8, 4.9], [-8.1, 26.0, 4.35], [8.1, 9.9, 5.4], [8.1, 18.1, 4.9], [8.1, 27.5, 4.2]], "pot": [1.75, 7.5, 1.16], "spots": [],
                "sounds": {"fire": [1.75, 7.5], "wall": [-6, 10], "trees": [20, 80], "canvas": [0, 30]}},
    "way.office": {"name": "The office", "lamps": {"fire": .55, "tent": .8}, "daylight": 95, "brim": 1.0, "seams": [[.115, .22, .145, .46], [.77, .26, .805, .60], [.18, .0, .76, .15]], "stove": 1, "mouth": [-1.58, 3.40, .305], "wall": 4.95, "vigil": 1, "spots": [], "sounds": {"fire": [-1.6, 3.6], "wall": [1.6, 5], "trees": [10, 60]}},
    "way.kitchen": {"name": "The kitchen", "lamps": {"fire": .52, "tent": 1.5, "wall": .3}, "daylight": 130, "stove": 1, "wall": 4.75, "seams": [[.135, .16, .165, .92], [.82, .16, .855, .55]], "vigil": 1, "spots": [], "sounds": {"fire": [1.7, 4.0], "wall": [-3, 3], "trees": [-10, 60]}},
}

GROUNDS = {
    "toll": {"home": "toll.yard", "row": ["toll.hall", "toll.yard", "toll.sick", "toll.wall"]},
    "march": {"home": "march.halt", "row": ["march.sledge", "march.halt", "march.trail"]},
}
FALLBACK = "march"  # a ground nobody has drawn yet looks like any night in the woods

STAGES = {
    "toll": {
        "infirmary": {"place": "toll.sick", "flat": "infirmary"},
        "mess": {"place": "toll.hall", "lean": [.36, .60], "near": 1.28, "flat": "mess"},
        "wartable": {"place": "toll.hall", "lean": [.66, .60], "near": 1.32, "flat": "wartable"},
        "wall": {"place": "toll.wall", "flat": "wall"},
        "yard": {"place": "toll.yard", "flat": "gate"},
        "gate": {"place": "toll.yard", "lean": [.44, .50], "near": 1.5, "flat": "gate"},
        "ledger": {"place": "toll.ledger", "flat": "ledger"},
        "storeroom": {"place": "toll.passage", "lean": [.42, .56], "near": 1.25, "flat": "door"},
        "door": {"place": "toll.passage", "lean": [.52, .46], "near": 1.45, "flat": "door"},
    },
    "*": {
        "camp": {"place": "march.halt", "flat": "snow", "own": 1},
        "snow": {"place": "march.trail", "lean": [.38, .47], "near": 1.22, "flat": "snow"},
        "wartable": {"place": "march.sledge", "flat": "wartable", "own": 1},
        "kitchen": {"place": "way.kitchen", "flat": "wartable"},
        "office": {"place": "way.office", "flat": "ledger"},
        "town": {"place": "way.town", "flat": "town"},
        "row": {"place": "way.row", "flat": "row"},
    },
}

HOURS = ("night", "midnight", "small", "dawn", "morning", "day", "noon", "afternoon", "dusk", "evening")  # sky.js knows what they mean; 17:40 works too
SKIES = ("frost", "clear", "cloud", "snow", "mist", "thaw", "white")


def stage(ground, name):
    """The stage a scene's backdrop stands for, on this ground; None if nobody has thought of it."""
    return STAGES.get(ground, {}).get(name) or STAGES["*"].get(name)
