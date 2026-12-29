"""The real constellations for the sky theme: stars, brightness, colour and lines out of d3-celestial's data, laid flat round each one's own middle.

    npm pack d3-celestial@0.7.35 && tar xzf d3-celestial-0.7.35.tgz      (BSD-3-Clause, Olaf Frohn; the stars are Hipparcos)
    python stars.py package/data page/art/stars.json

Out of 88: those that can be seen whole from Slovenia (46 degrees north: at their highest every star of the figure stands at least 3 degrees over the
horizon; the Scorpion and the Archer are let in too, without the stars that stay under it) and that a person can make out (a star of magnitude 3 or brighter, or a shape everybody knows), neither tiny nor half the sky long.
One entry: name, size in degrees, stars [x, y, magnitude, B-V], lines [star, star], the fainter ones that stand among them. North is up, east is left.
"""
import json
import math
import sys

D, OUT = sys.argv[1:3]
read = lambda n: json.load(open(f"{D}/{n}.json"))  # noqa: E731
STARS = [(f["geometry"]["coordinates"][0] % 360, f["geometry"]["coordinates"][1], f["properties"]["mag"], float(f["properties"]["bv"] or .6)) for f in read("stars.6")["features"]]
NAME = {f["id"]: f["properties"]["name"] for f in read("constellations")["features"]}
LAT = 46.3
LOW = ("Scorpius", "Sagittarius")
SMALL = ("Delphinus", "Sagitta", "Crater", "Lacerta", "Cancer", "Pisces", "Lynx", "Monoceros", "Equuleus", "Scutum", "Vulpecula", "Leo Minor", "Camelopardalis", "Coma Berenices", "Triangulum", "Serpens Caput")
LONG = ("Pyxis", "Hydra", "Eridanus", "Carina")


def vec(ra, de):
    ra, de = math.radians(ra), math.radians(de)
    return math.cos(de) * math.cos(ra), math.cos(de) * math.sin(ra), math.sin(de)


dot = lambda a, b: sum(x * y for x, y in zip(a, b))  # noqa: E731
V = [vec(s[0], s[1]) for s in STARS]
out = []
for f in read("constellations.lines")["features"]:
    ids, lines = [], []
    for part in f["geometry"]["coordinates"]:
        prev = None
        for ra, de in part:
            q = vec(ra % 360, de)
            i = max(range(len(V)), key=lambda i: dot(V[i], q))  # the lines end at stars, near enough
            if i not in ids:
                ids.append(i)
            k = ids.index(i)
            if prev is not None and prev != k:
                lines.append([prev, k])
            prev = k
    name = NAME.get(f["id"], f["id"])
    if name.startswith("Serpens"):
        name = "Serpens Caput" if STARS[ids[0]][0] < 255 else "Serpens Cauda"  # one constellation in two pieces
    if name in LOW:
        keep = [k for k, i in enumerate(ids) if STARS[i][1] > LAT - 90]
        lines = [[keep.index(a), keep.index(b)] for a, b in lines if a in keep and b in keep]
        ids = [ids[k] for k in keep]
    elif min(STARS[i][1] for i in ids) < LAT - 90 + 3:
        continue
    c = [sum(V[i][q] for i in ids) for q in range(3)]
    n = math.sqrt(dot(c, c))
    c = [x / n for x in c]
    ra0, de0 = math.atan2(c[1], c[0]), math.asin(c[2])
    east, north = (-math.sin(ra0), math.cos(ra0), 0), (-math.sin(de0) * math.cos(ra0), -math.sin(de0) * math.sin(ra0), math.cos(de0))

    def flat(v):
        z = dot(v, c)
        return -2 / (1 + z) * dot(v, east), -2 / (1 + z) * dot(v, north), z

    P = [flat(V[i]) for i in ids]
    R = max(math.hypot(p[0], p[1]) for p in P)
    star = lambda p, i: [round(p[0] / R, 4), round(p[1] / R, 4), STARS[i][2], round(STARS[i][3], 2)]  # noqa: E731
    more = [(flat(v), i) for i, v in enumerate(V) if i not in ids]
    more = sorted((star(p, i) for p, i in more if p[2] > .5 and math.hypot(p[0], p[1]) < R * 1.12 and STARS[i][2] < 5.6), key=lambda s: s[2])[:14]
    best = min(STARS[i][2] for i in ids)
    if name in LONG or len(ids) < 3 or math.degrees(R) > 29 or (best > 3.05 and name not in SMALL):
        continue
    out.append([name, round(math.degrees(R), 1), [star(p, i) for p, i in zip(P, ids)], lines, more])
out.sort(key=lambda o: o[0])
json.dump(out, open(OUT, "w"), separators=(",", ":"), ensure_ascii=False)
print(len(out), "constellations")
