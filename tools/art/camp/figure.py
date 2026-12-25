"""People as the lamp sees them: only good for the shadow they throw (D94: nobody is drawn).

    python figure.py PLACE OUT CLIP [--frames 48] [--one N]

A body of overlapping solids, posed by a few joints. The place gives the canvas and the lamp; what comes out is how much of
the lamp's light each frame leaves on the canvas.
"""
import argparse
import importlib
import json
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import kit as K  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402


def bone(a, b, ra, rb, n=14):
    """A limb: a tapered capsule."""
    a, b = Vector(a), Vector(b)
    d = b - a
    L = max(d.length, 1e-4)
    prof = [(ra * math.sin(t), -ra * math.cos(t)) for t in np.linspace(0, math.pi / 2, 5)] + [(rb * math.cos(t), L + rb * math.sin(t)) for t in np.linspace(0, math.pi / 2, 5)]
    o = K.lathe([(max(r, 1e-4), z) for r, z in prof], SHADE, n=n)
    o.matrix_world = Matrix.Translation(a) @ K.frame_of(d).to_4x4()
    return o


def egg(c, size, rot=(0, 0, 0), rough=0.0, sd=1):
    return K.lump(c, size, SHADE, rough, sd=sd, sub=3, rot=rot)


def reach(sh, hand, upper, lower, out):
    """Where the elbow goes when a hand is somewhere."""
    sh, hand = Vector(sh), Vector(hand)
    d = hand - sh
    L = min(d.length, (upper + lower) * .995)
    d.normalize()
    hand = sh + d * L
    a = (upper ** 2 - lower ** 2 + L * L) / (2 * L)
    h = math.sqrt(max(upper ** 2 - a * a, 0))
    side = (Vector(out) - d * Vector(out).dot(d)).normalized()
    return sh + d * a + side * h, hand


def person(p):
    """Faces +x, stands on z = 0. p: lean, nod, turn, hand (right), left, breath, sit."""
    lean, nod = math.radians(p["lean"]), math.radians(p["nod"])
    b = p["breath"]
    hip = Vector((0, 0, .90))
    spine = Vector((math.sin(lean), 0, math.cos(lean)))
    waist, chest = hip + spine * .20, hip + spine * (.40 + .006 * b)
    neck = hip + spine * .56 + Vector((.015, 0, 0))
    # coat: a long skirt, a belt, shoulders under a fur collar
    prof = [(.255, 0), (.262, .03), (.235, .30), (.195, .55), (.155, .72), (.135, .80)]
    o = K.lathe([(r * 1.0, z) for r, z in prof], SHADE, (0, 0, .12), n=30, wob=.10)
    o.scale = (.86, 1.0, 1.0)
    bone(hip, waist, .145, .125)
    bone(waist, chest, .125, .150)
    bone(chest, hip + spine * .47, .150, .125)
    for s in (-1, 1):
        sh = chest + spine * .085 + Vector((0, s * .170, 0))
        bone(chest + spine * .10, sh, .085, .068)
        bone((.03 + .06 * s, s * .09, .05), (.0, s * .085, .55), .055, .075)
        egg((.09 + .06 * s, s * .09, .045), (.13, .05, .045))
    for i in range(11):  # collar
        a = i / 11 * 2 * math.pi
        egg(hip + spine * .515 + Vector((.105 * math.cos(a), .125 * math.sin(a), .012 * math.sin(a * 3))), (.058, .058, .050), rough=.35, sd=i)
    # head in profile: skull, brow, nose, jaw, hair tied low
    up = Vector((math.sin(lean * .4 + nod), 0, math.cos(lean * .4 + nod)))
    fw = Vector((up.z, 0, -up.x))
    c = neck + Vector((.010, 0, .045)) + up * .115 + fw * .022
    P = lambda x, z, y=0.0: c + fw * x + up * z + Vector((0, y, 0))  # noqa: E731
    bone(neck - spine * .04, P(-.028, -.05), .058, .050)
    head = egg(c + up * .012, (.096, .074, .104))
    head.rotation_euler = (0, lean * .4 + nod, 0)
    egg(P(.040, -.045), (.055, .052, .062))
    bone(P(.045, -.080), P(.066, -.084), .027, .021)  # chin
    bone(P(.080, .014), P(.103, -.022), .009, .011)  # nose
    bone(P(.082, -.050), P(.094, -.052), .013, .010)  # lips
    egg(P(.074, .030), (.024, .050, .018))
    for i, (x, z, r) in enumerate(((-.030, .075, .062), (-.072, .040, .058), (-.092, -.010, .050), (-.095, -.060, .040), (-.105, -.115, .034), (-.118, -.170, .028), (-.122, -.215, .018), (.020, .092, .050), (.058, .075, .032))):
        egg(P(x, z), (r, r * .95, r), rough=.22, sd=20 + i)
    for s in (-1, 1):  # horns: back from the temple, then up
        K.tube([P(-.005, .062, s * .055), P(-.050, .118, s * .088), P(-.118, .150, s * .100), P(-.172, .190, s * .094), P(-.196, .262, s * .082)], .021, SHADE, 10, taper=.16)
        egg(P(-.030, .000, s * .078), (.026, .010, .032), rot=(0, 20, 0))
    # arms
    for s, key in ((-1, "hand"), (1, "left")):
        sh = chest + spine * .075 + Vector((.005, s * .178, 0))
        el, h = reach(sh, p[key], .285, .255, (-.35, s * .35, -1))
        bone(sh, el, .062, .050)
        bone(el, h, .052, .034)
        wr = (h - el).normalized()
        egg(h + wr * .035, (.050, .030, .026), rot=(0, -math.degrees(math.atan2(wr.z, max(wr.x, 1e-3))), 0))
        if key == "hand":
            tip = h + wr * .075 + Vector((0, 0, -.006))
            bone(h + wr * .04, tip + wr * p.get("point", 0) * .045, .011, .008)
            if p.get("quill", 1) > .5:
                q = tip + Vector((.0, 0, -.03))
                K.tube([q, q + Vector((-.035, -.01, .09)), q + Vector((-.095, -.02, .20))], .0045, SHADE, 6)
                egg(q + Vector((-.080, -.018, .165)), (.012, .004, .055), rot=(0, -28, 0))


def ease(t):
    t = min(1, max(0, t))
    return t * t * (3 - 2 * t)


def track(keys, t, period):
    """keys: (time, value); holds and eases between them, round and round."""
    n = len(keys)
    for i in range(n):
        t0, v0 = keys[i]
        t1, v1 = keys[(i + 1) % n]
        if i == n - 1: t1 += period
        tt = t if t >= t0 else t + period
        if t0 <= tt < t1:
            m = min(t1 - t0, 1.3)  # the change comes at the end of the time
            k = ease((tt - (t1 - m)) / m)
            a, b = np.array(v0, float), np.array(v1, float)
            return a + (b - a) * k
    return np.array(keys[-1][1], float)


def counting(t):
    """Writes a line, looks up at the shelves, counts along them with a finger, writes it down. Fourteen seconds."""
    P = 14.0
    w = .5 + .5 * math.sin(t * 9.0)
    line = (t % 4.6) / 4.6
    base = Vector((.40, -.08, 1.135))
    write = base + Vector((.03 * w * .35 + .010 * math.sin(t * 17), -.05 + .13 * line, .010 * abs(math.sin(t * 8.5))))
    count = [(.47, -.06, 1.60), (.50, -.02, 1.56), (.47, -.06, 1.60), (.51, .03, 1.55), (.47, -.02, 1.59), (.52, .07, 1.54), (.48, .02, 1.58)]
    k = float(track([(0, (0,)), (4.4, (0,)), (5.6, (1,)), (9.9, (1,)), (11.2, (0,))], t, P)[0])
    i = max(0, min(len(count) - 1.001, (t - 5.7) / .66))
    f = i - int(i)
    c = Vector(count[int(i)]).lerp(Vector(count[int(i) + 1]), ease(min(1, f * 1.8)))
    hand = write.lerp(c, k)
    return {"lean": float(track([(0, (17,)), (4.2, (17,)), (5.5, (3,)), (9.9, (3,)), (11.3, (17,))], t, P)[0]) + .5 * math.sin(t * .9), "nod": float(track([(0, (27,)), (4.0, (27,)), (5.2, (-12,)), (7.6, (-8,)), (9.9, (-10,)), (11.1, (27,))], t, P)[0]) + 1.0 * math.sin(t * 1.3 + 1) + (2.5 * math.sin((t - 5.7) / .66 * 3.1416) ** 2 if k > .9 else 0),
            "hand": tuple(hand), "left": (.36, .15, 1.115), "breath": math.sin(t * 1.5), "point": k, "quill": 1 - round(k)}


CLIPS = {"counting": (counting, 14.0)}


def main():
    global SHADE
    ap = argparse.ArgumentParser()
    ap.add_argument("place"); ap.add_argument("out"); ap.add_argument("clip")
    ap.add_argument("--frames", type=int, default=70); ap.add_argument("--one", type=int, default=-1)
    ap.add_argument("--scale", type=float, default=.25); ap.add_argument("--samples", type=int, default=48)
    ap.add_argument("--crop", default="0,.42,.38,.88")
    A = ap.parse_args()
    os.makedirs(A.out, exist_ok=True)
    fn, length = CLIPS[A.clip]
    P = importlib.import_module(A.place)
    S = K.fresh()
    K.FLAMES.clear()
    K.LIGHTS = {}
    P.build_shadow()
    SHADE = K.plain("shade", "#141210", vary=0, bump=0)
    lamp = K.INSIDE["lamp"]
    l = bpy.data.lights.new("tent", "POINT")
    l.energy, l.shadow_soft_size = 64, .045
    o = bpy.data.objects.new("tent", l)
    o.location = lamp
    S.collection.objects.link(o)
    # what the figure stands at: a chest with the open book on it
    f = Vector((*K.INSIDE["facing"], 0)).normalized()
    M = Matrix((f, Vector((0, 0, 1)).cross(f), Vector((0, 0, 1)))).transposed().to_4x4()  # +x where the figure looks
    M = Matrix.Translation(Vector(K.INSIDE["who"])) @ M
    with K.made() as desk:
        for s in (-1, 1): K.beam((.42, s * .16, 0), (.42, s * .16, 1.02), .05, .05, SHADE)
        K.plank((.24, 0, 1.03), (.78, 0, 1.13), .44, .03, up=(-.18, 0, 1), mat=SHADE)
        for s in (-1, 1): K.plank((.30, s * .10, 1.065), (.64, s * .10, 1.130), .19, .028, up=(-.18, 0, 1), mat=SHADE)
    for q in desk: q.matrix_world = M @ q.matrix_world
    w = bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[1].default_value = 0
    S.render.engine, S.cycles.device, S.cycles.samples, S.cycles.use_denoising, S.cycles.use_adaptive_sampling = "CYCLES", "CPU", A.samples, True, False
    S.cycles.max_bounces, S.cycles.diffuse_bounces = 5, 3
    import shoot
    shoot.camera(P, A.scale)
    S.render.use_border = S.render.use_crop_to_border = True
    x0, y0, x1, y1 = [float(v) for v in A.crop.split(",")]
    S.render.border_min_x, S.render.border_max_x, S.render.border_min_y, S.render.border_max_y = x0, x1, 1 - y1, 1 - y0
    S.render.image_settings.file_format, S.render.image_settings.color_mode, S.render.image_settings.color_depth = "OPEN_EXR", "RGB", "16"
    S.render.film_transparent = True

    def shot(name):
        S.render.filepath = os.path.join(A.out, name + ".exr")
        bpy.ops.render.render(write_still=True)
    t0 = time.time()
    if A.one < 0: shot(f"{A.clip}_none")
    for i in ([A.one] if A.one >= 0 else range(A.frames)):
        with K.made() as body: person(fn(i / A.frames * length))
        for q in body: q.matrix_world = M @ q.matrix_world
        shot(f"{A.clip}_{i:03d}")
        for q in body:
            me = q.data
            bpy.data.objects.remove(q)
            bpy.data.meshes.remove(me)
    json.dump({"clip": A.clip, "frames": A.frames, "length": length, "crop": [x0, y0, x1, y1]}, open(os.path.join(A.out, A.clip + ".json"), "w"))
    print("shadows", round(time.time() - t0, 1), "s")


if __name__ == "__main__":
    main()
