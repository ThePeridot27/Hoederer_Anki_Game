"""Lights a place and takes its picture, every light apart from the others.

    python shoot.py PLACE OUT [--deep] [--look] [--size 0.5] [--samples 160] [--crop x0,y0,x1,y1]

What comes out is one file with a layer for each light, the colours, the distance and the masks; pack.py turns it into what
the page loads. --look also mixes a few quick pictures to judge by.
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
from mathutils import Vector  # noqa: E402

ORDER = ["sky", "glowE", "glowW", "sunE", "sunN", "sunW", "moon", "fire1", "fire2", "fire3", "tent", "post", "wall", "torch", "window"]


def towards(bearing, alt, facing):
    r, a = math.radians(bearing - facing), math.radians(alt)
    return Vector((math.sin(r) * math.cos(a), math.cos(r) * math.cos(a), math.sin(a)))


def sun(name, d, angle, power):
    l = bpy.data.lights.new(name, "SUN")
    l.energy, l.angle, l.color = power, math.radians(angle), (1, 1, 1)
    o = bpy.data.objects.new(name, l)
    o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    o.lightgroup = name
    K.SCENE.collection.objects.link(o)


def point(name, at, power, size):
    l = bpy.data.lights.new(name, "POINT")
    l.energy, l.shadow_soft_size, l.color = power, size, (1, 1, 1)
    o = bpy.data.objects.new(name, l)
    o.location, o.lightgroup = at, name
    K.SCENE.collection.objects.link(o)


def light(P):
    S = K.SCENE
    w = bpy.data.worlds.new("w")
    S.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value, bg.inputs[1].default_value = (1, 1, 1, 1), 1.0
    vl = S.view_layers[0]
    order = getattr(P, "ORDER", ORDER)
    for g in order:
        vl.lightgroups.add(name=g)
    w.lightgroup = "sky"
    f = P.FACING
    for name, (bearing, alt), angle, power in (("glowE", (122, 16), 110, 2.2), ("glowW", (238, 16), 110, 2.2), ("sunE", (128, 15), 1.2, 3.2), ("sunN", (182, 24), 1.2, 3.2), ("sunW", (240, 14), 1.2, 3.2), ("moon", (148, 40), 1.6, 3.2)):
        if name in order:
            sun(name, towards(*getattr(P, "SUNS", {}).get(name, (bearing, alt)), f), angle, power)
    for o in K.OPENINGS:  # a room: daylight is looked for where it can come in
        l = bpy.data.lights.new("portal", "AREA")
        l.shape, l.size, l.size_y = "RECTANGLE", o["w"], o["h"]
        l.cycles.is_portal = True
        q = bpy.data.objects.new("portal", l)
        q.location, q.rotation_euler = o["at"], Vector(o["into"]).to_track_quat("-Z", "Z").to_euler()
        K.SCENE.collection.objects.link(q)
    for i, at in enumerate(K.LIGHTS.get("fire", ())):
        point("fire%d" % (i + 1), at, 200 if i < 2 else 170, .13 if i < 2 else .17)
    n = {}
    for fl in K.FLAMES:
        n[fl["group"]] = n.get(fl["group"], 0) + 1
    for fl in K.FLAMES:
        point(fl["group"], fl["at"], {"candle": 40, "torch": 120, "coals": 60}[fl["kind"]] * (1.6 if fl["group"] == "tent" else 1), {"candle": .022, "torch": .07, "coals": .11}[fl["kind"]])
    for o in K.GROUPS.get("window", []):  # light that falls out of a window
        me = o.data
        c = o.matrix_world @ (sum((Vector(v.co) for v in me.vertices), Vector()) / len(me.vertices))
        nrm = (o.matrix_world.to_3x3() @ me.polygons[0].normal).normalized()
        l = bpy.data.lights.new("window", "AREA")
        l.shape, l.size, l.size_y, l.energy = "RECTANGLE", .5, .85, 60
        a = bpy.data.objects.new("window", l)
        if nrm.dot(Vector(P.CAM["at"]) - c) < 0: nrm = -nrm
        a.location = c + nrm * .06
        a.rotation_euler = nrm.to_track_quat("-Z", "Z").to_euler()
        a.lightgroup = "window"
        K.SCENE.collection.objects.link(a)


def camera(P, scale):
    S = K.SCENE
    W, H = P.SIZE
    c = bpy.data.cameras.new("cam")
    c.sensor_fit, c.angle = "HORIZONTAL", math.radians(P.CAM["fov"])
    c.shift_y = (.5 - P.CAM["horizon"]) * H / W
    c.clip_start, c.clip_end = .05, 6000
    o = bpy.data.objects.new("cam", c)
    o.location = P.CAM["at"]
    o.rotation_euler = (math.radians(90), 0, math.radians(-P.CAM["yaw"]))
    S.collection.objects.link(o)
    S.camera = o
    S.render.resolution_x, S.render.resolution_y = int(round(W * scale)), int(round(H * scale))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("place")
    ap.add_argument("out")
    ap.add_argument("--deep", action="store_true")
    ap.add_argument("--look", action="store_true")
    ap.add_argument("--size", type=float, default=1.0)
    ap.add_argument("--samples", type=int, default=160)
    ap.add_argument("--crop", default="", help="only this part of the picture: x0,y0,x1,y1, from the top left")
    ap.add_argument("--variant", default="", help="something else standing there (logs1, day2 ...): makes a patch for pack.py")
    A = ap.parse_args()
    os.makedirs(A.out, exist_ok=True)
    t = time.time()
    S = K.fresh()
    K.FLAMES.clear()
    K.OPENINGS.clear()
    K.LIGHTS = {}
    P = importlib.import_module(A.place)
    P.build(A.deep, A.variant) if A.variant else P.build(A.deep)
    if A.variant and not A.crop:
        A.crop = ",".join(str(v) for v in P.CROPS[A.variant.rstrip("0123456789")])
    print("modelled", round(time.time() - t, 1), "s;", len(S.objects), "objects", sum(len(o.data.polygons) for o in S.objects if o.type == "MESH") // 1000, "thousand faces", flush=True)
    S.render.engine, S.cycles.device = "CYCLES", "CPU"
    light(P)
    camera(P, A.size)
    for i, (g, obs) in enumerate(sorted(K.GROUPS.items())):
        for o in obs:
            o.pass_index = i + 1
    vl = S.view_layers[0]
    vl.use_pass_z = vl.use_pass_object_index = True
    vl.cycles.denoising_store_passes = True
    c = S.cycles
    c.samples, c.use_adaptive_sampling, c.use_denoising = A.samples, False, False
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces = 6, 4, 2, 4
    c.caustics_reflective = c.caustics_refractive = False
    c.sample_clamp_indirect = 6
    S.render.film_transparent = True
    S.render.use_persistent_data = False
    if A.crop:
        S.render.use_border = S.render.use_crop_to_border = True
        S.render.border_min_x, y0, S.render.border_max_x, y1 = [float(v) for v in A.crop.split(",")]
        S.render.border_min_y, S.render.border_max_y = 1 - y1, 1 - y0
    im = S.render.image_settings
    im.media_type = "MULTI_LAYER_IMAGE"
    im.file_format, im.color_depth = "OPEN_EXR_MULTILAYER", "16"
    name = A.place + ("_deep" if A.deep else "") + ("_" + A.variant if A.variant else "") + ("_look" if A.look else "")
    S.render.filepath = os.path.join(A.out, name + ".exr")
    W, H = P.SIZE
    f = W / 2 / math.tan(math.radians(P.CAM["fov"]) / 2)
    yaw = math.radians(P.CAM["yaw"])

    def page(at):  # where a point of the scene lies in the picture (0..1, from the top left), and how far off
        x, y, z = (a - b for a, b in zip(at, P.CAM["at"]))
        x, y = x * math.cos(yaw) - y * math.sin(yaw), x * math.sin(yaw) + y * math.cos(yaw)
        return [round(.5 + f * x / y / W, 5), round((1 - P.CAM["horizon"]) - f * z / y / H, 5), round(y, 3)]
    meta = {"size": P.SIZE, "fov": P.CAM["fov"], "horizon": P.CAM["horizon"], "yaw": P.CAM["yaw"], "facing": P.FACING, "eye": P.CAM["at"], "groups": {g: i + 1 for i, g in enumerate(sorted(K.GROUPS))},
            "flames": [dict(fl, page=page(fl["at"])) for fl in K.FLAMES], "order": getattr(P, "ORDER", ORDER), "indoors": bool(getattr(P, "INDOORS", False)), "inside": getattr(K, "INSIDE", None)}
    if getattr(P, "FIRE", None):
        meta["fire"] = {"at": P.FIRE, "page": page((P.FIRE + (0,))[:3]), "size": getattr(P, "FLAME", 1.0)}
    if A.crop:  # as it was cut: whole points of the picture
        rx, ry = S.render.resolution_x, S.render.resolution_y
        x0, y0, x1, y1 = [float(v) for v in A.crop.split(",")]
        a, b, c_, d = int(x0 * rx), int((1 - y1) * ry), int(x1 * rx), int((1 - y0) * ry)
        meta["crop"] = [a / rx, 1 - d / ry, c_ / rx, 1 - b / ry]
        meta["patch"] = A.variant
    json.dump(meta, open(os.path.join(A.out, name + ".json"), "w"), indent=1)
    t = time.time()
    bpy.ops.render.render(write_still=True)
    print("lit", round(time.time() - t, 1), "s", flush=True)


if __name__ == "__main__":
    main()
