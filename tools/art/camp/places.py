"""What lives in each place: read by pack.py (and by nothing that needs Blender). Metres, seen from the door of the picture:
x to the right, y away, z up.

chimneys   where smoke leaves a roof
pot        what steams over the fire
far        small fires a long way off: rows on a hillside (page x from, to; share of the hill's height; how many)
spots      what can be gone up to: where it is on the page, how near, what it opens
sounds     where each sound comes from (metres): js/around.js
"""

PLACES = {
    "toll.yard": {
        "chimneys": [[-8.35, 10.4, 7.05]],
        "pot": [1.75, 7.5, 1.16],
        "far": [[.60, .665, .30, 7], [.585, .67, .47, 9], [.79, .97, .42, 11], [.775, .985, .66, 13]],
        "spots": {},
        "sounds": {"fire": [1.75, 7.5, .3], "canvas": [-4.6, 9.0, 1.6], "voices": [-6.4, 9.6, 1.2], "hall": [-8.0, 11.5, 1.6], "torches": [-1.5, 15.0, 2.6], "well": [6.3, 9.2, 1.0], "flag": [-1.4, 16.0, 8.5], "wall": [8.0, 14.6, 4.0], "trees": [9.0, 40.0, 8.0]},
    },
}
