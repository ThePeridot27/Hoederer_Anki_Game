"""The modelling kit every place of the camp is built from (D101). Units are metres; x right, y away from the reader, z up.

Heavy shapes are worked out in numpy and handed to Blender as finished meshes: masonry stone by stone, snow that settles on
whatever stands under it, boots that press into it, cloth that hangs. Nothing is downloaded. Needs bpy (pip install bpy).
"""
import math
import random

import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

R = random.Random(1)


def seed(n):
    R.seed(n)


# ------------------------------------------------------------------ noise (numpy, smooth, repeatable)
def _hash(ix, iy, s):
    h = (ix.astype(np.int64) * 374761393 + iy.astype(np.int64) * 668265263 + int(s) * 1274126177) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFFFF) / float(0xFFFFFF)


def vnoise(x, y, s=0):
    """Value noise, -1..1."""
    x, y = np.broadcast_arrays(np.asarray(x, np.float64), np.asarray(y, np.float64))
    ix, iy = np.floor(x), np.floor(y)
    fx, fy = x - ix, y - iy
    ux, uy = fx * fx * fx * (fx * (fx * 6 - 15) + 10), fy * fy * fy * (fy * (fy * 6 - 15) + 10)
    a, b, c, d = _hash(ix, iy, s), _hash(ix + 1, iy, s), _hash(ix, iy + 1, s), _hash(ix + 1, iy + 1, s)
    return ((a * (1 - ux) + b * ux) * (1 - uy) + (c * (1 - ux) + d * ux) * uy) * 2 - 1


def fbm(x, y, octaves=4, s=0, gain=.5, lac=2.03):
    out, a, n = 0.0, 1.0, 0.0
    for k in range(octaves):
        out = out + a * vnoise(np.asarray(x) * lac ** k + 17.3 * k, np.asarray(y) * lac ** k - 9.1 * k, s + k * 7)
        n += a
        a *= gain
    return out / n


def cells(x, y, s=0, period=None, jitter=.9):
    """Cellular noise: distance to the nearest point, to the second nearest, and a number for each cell."""
    x, y = np.broadcast_arrays(np.asarray(x, np.float64), np.asarray(y, np.float64))
    ix, iy = np.floor(x), np.floor(y)
    d1, d2, who = np.full(x.shape, 9.0), np.full(x.shape, 9.0), np.zeros(x.shape)
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            cx, cy = ix + a, iy + b
            hx = np.mod(cx, period) if period else cx
            px, py = cx + .5 + jitter * (_hash(hx, cy, s) - .5), cy + .5 + jitter * (_hash(hx, cy, s + 91) - .5)
            d = np.hypot(px - x, py - y)
            near = d < d1
            d2 = np.where(near, d1, np.minimum(d2, d))
            who = np.where(near, _hash(hx, cy, s + 57), who)
            d1 = np.where(near, d, d1)
    return d1, d2, who


def blur(a, sigma):
    import cv2
    return cv2.GaussianBlur(a.astype(np.float32), (0, 0), float(sigma), borderType=cv2.BORDER_REPLICATE)


def smooth(a, b, x):
    t = np.clip((np.asarray(x, np.float64) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------------ colours and materials
SNOW = np.array((.855, .879, .921))


def hexc(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)


class Nodes:
    """A little shorthand for building a material."""

    def __init__(self, name):
        self.m = bpy.data.materials.new(name)
        self.m.use_nodes = True
        self.t = self.m.node_tree
        self.b = self.t.nodes["Principled BSDF"]

    def n(self, kind, **kw):
        x = self.t.nodes.new("ShaderNode" + kind)
        for k, v in kw.items():
            if k.startswith("_"):
                x.inputs[k[1:].replace("_", " ")].default_value = v
            else:
                setattr(x, k, v)
        return x

    def link(self, a, b):
        self.t.links.new(a, b)

    def math(self, op, a, b=0.0, clamp=False):
        x = self.n("Math", operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b)):
            if hasattr(v, "links"):
                self.link(v, x.inputs[i])
            else:
                x.inputs[i].default_value = v
        return x.outputs[0]

    def mix(self, a, b, f, mode="MIX"):
        x = self.n("Mix", data_type="RGBA", blend_type=mode)
        cs = [i for i in x.inputs if i.type == "RGBA"]
        fs = [i for i in x.inputs if i.type == "VALUE"][0]
        for v, i in ((a, cs[0]), (b, cs[1]), (f, fs)):
            if hasattr(v, "links"):
                self.link(v, i)
            elif i.type == "RGBA":
                i.default_value = (*v[:3], 1)
            else:
                i.default_value = v
        return [o for o in x.outputs if o.type == "RGBA"][0]

    def ramp(self, src, stops):
        x = self.n("ValToRGB")
        e = x.color_ramp.elements
        while len(e) < len(stops):
            e.new(.5)
        for i, (p, c) in enumerate(stops):
            e[i].position = p
            e[i].color = (*c, 1) if len(c) == 3 else c
        self.link(src, x.inputs[0])
        return x.outputs[0]

    def coords(self, scale=(1, 1, 1), kind="Object", rot=(0, 0, 0)):
        tc = self.n("TexCoord")
        mp = self.n("Mapping")
        mp.inputs["Scale"].default_value = scale
        mp.inputs["Rotation"].default_value = rot
        self.link(tc.outputs[kind], mp.inputs[0])
        return mp.outputs[0]

    def noise(self, vec, scale, detail=6, rough=.6, dist=0.0):
        x = self.n("TexNoise", _Scale=scale, _Detail=detail, _Roughness=rough, _Distortion=dist)
        self.link(vec, x.inputs["Vector"])
        return x.outputs[0]

    def bump(self, h, strength=.3, dist=.01):
        x = self.n("Bump", _Strength=strength, _Distance=dist)
        self.link(h, x.inputs["Height"])
        self.link(x.outputs[0], self.b.inputs["Normal"])

    def attr(self, name):
        return self.n("Attribute", attribute_name=name).outputs["Color"]


MATS = {}


def once(fn):
    def get(name=None, *a, **k):
        name = name or fn.__name__
        if name not in MATS:
            MATS[name] = fn(name, *a, **k)
        return MATS[name]
    return get


@once
def painted(name, rough=.9, grain=60, bump=.25, dist=.004):
    """Colours that numpy worked out, one for each corner of the mesh, with a fine grain laid over."""
    q = Nodes(name)
    v = q.coords()
    g = q.noise(v, grain, 5, .7)
    q.link(q.mix(q.attr("Col"), q.ramp(g, [(.3, (.55, .55, .55)), (.7, (1.25, 1.25, 1.25))]), .55, "MULTIPLY"), q.b.inputs["Base Color"])
    q.b.inputs["Roughness"].default_value = rough
    q.bump(g, bump, dist)
    return q.m


@once
def snowy(name, cut=False):
    """Snow: bright, soft, a little blue in the depth, dirty where the mesh says so."""
    q = Nodes(name)
    v = q.coords()
    g = q.math("ADD", q.math("MULTIPLY", q.noise(v, 190, 3, .8), .6), q.noise(v, 38, 4, .7))
    q.link(q.attr("Col"), q.b.inputs["Base Color"])
    q.b.inputs["Roughness"].default_value = .75
    q.b.inputs["Specular IOR Level"].default_value = .25
    q.bump(g, .22, .006)
    if cut:  # the outline of a cap: the mesh runs past it
        q.link(q.math("GREATER_THAN", q.n("Attribute", attribute_name="cut").outputs["Fac"], .5), q.b.inputs["Alpha"])
    return q.m


@once
def wood(name, dark="#1d130c", mid="#3d2a1b", light="#6b4c31", along=0, scale=1.0, rough=.8, wear=.5, bump=.5):
    """Old timber: fibres that run along one axis of the piece, cracks, greyed where the weather reaches."""
    q = Nodes(name)
    s = [22 * scale] * 3
    s[along] = 1.1 * scale
    v = q.coords(tuple(s))
    warp = q.noise(q.coords((2.2, 2.2, 2.2)), 1.0, 2, .5)
    fib = q.noise(v, 1.0, 9, .68, 1.2)
    fine = q.noise(q.coords(tuple(x * 4.2 for x in s)), 1.0, 5, .75)
    f = q.math("ADD", q.math("MULTIPLY", fib, .72), q.math("MULTIPLY", fine, .28))
    f = q.math("ADD", f, q.math("MULTIPLY", q.math("SUBTRACT", warp, .5), .35))
    c = q.ramp(f, [(.28, hexc(dark)), (.50, hexc(mid)), (.74, hexc(light))])
    grey = q.ramp(q.noise(q.coords((1.3, 1.3, 1.3)), 1.4, 5, .6), [(.42, (0, 0, 0)), (.75, (1, 1, 1))])
    c = q.mix(c, hexc("#5b564e"), q.math("MULTIPLY", grey, wear * .55))
    oi = q.n("ObjectInfo").outputs["Random"]
    c = q.mix(c, (.02, .015, .01), q.math("MULTIPLY", oi, .38))
    q.link(c, q.b.inputs["Base Color"])
    q.b.inputs["Roughness"].default_value = rough
    q.bump(f, bump, .012)
    return q.m


@once
def plain(name, col, rough=.8, metal=0.0, vary=.3, scale=8.0, bump=.2, dist=.006, sheen=0.0):
    q = Nodes(name)
    v = q.coords()
    g = q.noise(v, scale, 7, .65)
    c = hexc(col) if isinstance(col, str) else col
    lo, hi = tuple(x * (1 - vary) for x in c), tuple(min(1, x * (1 + vary)) for x in c)
    q.link(q.ramp(g, [(.3, lo), (.7, hi)]), q.b.inputs["Base Color"])
    q.b.inputs["Roughness"].default_value, q.b.inputs["Metallic"].default_value = rough, metal
    if sheen:
        q.b.inputs["Sheen Weight"].default_value = sheen
    q.bump(g, bump, dist)
    return q.m


@once
def iron(name, col="#2b2825", rust="#4a2c1a", rough=.62):
    q = Nodes(name)
    v = q.coords()
    g = q.noise(v, 14, 8, .7)
    q.link(q.ramp(g, [(.40, hexc(col)), (.60, hexc(rust))]), q.b.inputs["Base Color"])
    q.link(q.ramp(g, [(.42, (.85, .85, .85)), (.6, (.05, .05, .05))]), q.b.inputs["Metallic"])
    q.b.inputs["Roughness"].default_value = rough
    q.bump(g, .35, .003)
    return q.m


@once
def cloth(name, col="#8d7857", stain="#4e3f2b", through=.32, rough=.95, seams=0, frost=0.0, stripe=None):
    """Canvas and wool. through: how much light comes out on the other side; seams: widths it is sewn from (needs UV)."""
    q = Nodes(name)
    v = q.coords()
    big = q.noise(v, 1.3, 8, .66, .6)
    c = q.ramp(big, [(.32, hexc(stain)), (.58, hexc(col))])
    c = q.mix(c, hexc(stain), q.math("MULTIPLY", q.ramp(q.noise(v, 7, 6, .7), [(.52, (0, 0, 0)), (.66, (1, 1, 1))]), .35))
    grain = q.noise(v, 110, 4, .7)
    h = grain
    uv = q.n("SeparateXYZ")
    q.link(q.coords((1, 1, 1), "UV"), uv.inputs[0])
    if seams:
        f = q.math("ABSOLUTE", q.math("SUBTRACT", q.math("FRACT", q.math("MULTIPLY", uv.outputs[0], seams)), .5))
        line = q.math("GREATER_THAN", f, .482)
        c = q.mix(c, (.10, .075, .05), q.math("MULTIPLY", line, .55))
        h = q.math("ADD", h, q.math("MULTIPLY", q.ramp(f, [(.45, (0, 0, 0)), (.5, (1, 1, 1))]), 1.6))
    if stripe:
        for at in (.10, .16, .84, .90):
            c = q.mix(c, hexc(stripe), q.math("LESS_THAN", q.math("ABSOLUTE", q.math("SUBTRACT", uv.outputs[0], at)), .018))
    c = q.mix(c, q.ramp(grain, [(.3, (.72, .72, .72)), (.7, (1.2, 1.2, 1.2))]), .5, "MULTIPLY")
    if frost:
        z = q.n("SeparateXYZ")
        q.link(q.n("NewGeometry").outputs["Position"], z.inputs[0])
        low = q.math("ADD", q.math("MULTIPLY", z.outputs[2], -.55), .62)
        k = q.ramp(q.math("ADD", low, q.math("MULTIPLY", q.math("SUBTRACT", q.noise(v, 3.2, 8, .72), .5), 1.7)), [(.42, (0, 0, 0)), (.95, (1, 1, 1))])
        c = q.mix(c, tuple(SNOW), q.math("MULTIPLY", k, frost))
    q.link(c, q.b.inputs["Base Color"])
    q.b.inputs["Roughness"].default_value = rough
    q.b.inputs["Specular IOR Level"].default_value = .15
    q.bump(h, .35, .004)
    if through:
        tr = q.n("BsdfTranslucent")
        q.link(q.mix(c, hexc("#d9a860"), .30), tr.inputs["Color"])
        mx = q.n("MixShader")
        mx.inputs[0].default_value = through
        out = next(x for x in q.t.nodes if x.type == "OUTPUT_MATERIAL")
        q.link(q.b.outputs[0], mx.inputs[1])
        q.link(tr.outputs[0], mx.inputs[2])
        q.link(mx.outputs[0], out.inputs[0])
    return q.m


# ------------------------------------------------------------------ meshes
SCENE = None
GROUPS = {}  # name -> objects: what the pictures need to know apart (canvas, glass, embers...)


def fresh():
    global SCENE
    bpy.ops.wm.read_factory_settings(use_empty=True)
    SCENE = bpy.context.scene
    MATS.clear()
    GROUPS.clear()
    return SCENE


def put(ob, group=None):
    SCENE.collection.objects.link(ob)
    if group:
        GROUPS.setdefault(group, []).append(ob)
    return ob


def mesh(name, v, f, mat, col=None, soft=True, uv=None, group=None, at=None, cut=None):
    """v: n x 3, f: m x 3 or m x 4 (numpy), col: n x 3 linear colours."""
    v, f = np.asarray(v, np.float32), np.asarray(f, np.int32)
    me = bpy.data.meshes.new(name)
    k = f.shape[1]
    me.vertices.add(len(v))
    me.vertices.foreach_set("co", v.ravel())
    me.loops.add(f.size)
    me.loops.foreach_set("vertex_index", f.ravel())
    me.polygons.add(len(f))
    me.polygons.foreach_set("loop_start", np.arange(0, f.size, k, dtype=np.int32))
    me.polygons.foreach_set("use_smooth", np.full(len(f), bool(soft)))
    if col is not None:
        a = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
        c = np.ones((len(v), 4), np.float32)
        c[:, :3] = col
        a.data.foreach_set("color", c.ravel())
    if cut is not None:
        me.attributes.new("cut", "FLOAT", "POINT").data.foreach_set("value", np.asarray(cut, np.float32).ravel())
    if uv is not None:
        l = me.uv_layers.new(name="UV")
        l.data.foreach_set("uv", np.asarray(uv, np.float32)[f.ravel()].ravel())
    me.materials.append(mat)
    me.update()
    me.validate()
    o = bpy.data.objects.new(name, me)
    if at is not None:
        o.location = at
    return put(o, group)


def grid_faces(nu, nv, keep=None):
    """Quads of an nv x nu grid of points (row by row); keep: which cells stay."""
    i = np.arange((nv - 1) * (nu - 1)).reshape(nv - 1, nu - 1)
    r, c = np.divmod(i, nu - 1)
    a = r * nu + c
    q = np.stack([a, a + 1, a + nu + 1, a + nu], -1)
    return q[keep] if keep is not None else q.reshape(-1, 4)


def compact(v, f, *more):
    used = np.zeros(len(v), bool)
    used[f.ravel()] = True
    idx = np.cumsum(used) - 1
    return (v[used], idx[f]) + tuple(None if m is None else m[used] for m in more)


# ------------------------------------------------------------------ masonry
def _stones(w, h, step, course, wide, joint, sd, rough):
    """A wall as heights and colours: rows of stones no two alike. Returns (height, tone, joint) on a grid of `step`."""
    rr = random.Random(sd)
    nu, nv = max(2, int(round(w / step)) + 1), max(2, int(round(h / step)) + 1)
    U, Vv = np.meshgrid(np.linspace(0, w, nu), np.linspace(0, h, nv))
    wu = U + .035 * fbm(U * 2.3, Vv * 2.3, 3, sd)  # the rows wander
    wv = Vv + .030 * fbm(U * 1.7 + 9, Vv * 2.6, 3, sd + 1)
    H, tone, seam = np.zeros_like(U), np.zeros_like(U), np.ones_like(U)
    z = -.05
    while z < h + .05:
        ch = rr.uniform(*course)
        x = -rr.uniform(0, wide[1])
        while x < w + .05:
            cw = rr.uniform(*wide) * (1.25 if ch > .8 * course[1] else 1)
            parts = [(x, x + cw, z, z + ch)]
            if rr.random() < .16 and ch > .2:
                m = z + ch * rr.uniform(.38, .62)
                parts = [(x, x + cw, z, m), (x, x + cw, m, z + ch)]
            for a, b, c, d in parts:
                sel = (wu >= a) & (wu < b) & (wv >= c) & (wv < d)
                if sel.any():
                    u, v = wu[sel], wv[sel]
                    cr = rr.uniform(.02, .06)
                    e = np.minimum(np.minimum(u - a, b - u), np.minimum(v - c, d - v))
                    # rounded corners: distance to the edge of a rounded box
                    qx, qy = np.maximum(cr - np.minimum(u - a, b - u), 0), np.maximum(cr - np.minimum(v - c, d - v), 0)
                    e = np.where((qx > 0) & (qy > 0), cr - np.hypot(qx, qy), e)
                    e = e - joint * (.55 + .45 * vnoise(u * 9, v * 9, sd + 5))
                    p = smooth(0, .035 + .02 * rr.random(), e)
                    tilt = (u - (a + b) / 2) * rr.uniform(-.05, .05) + (v - (c + d) / 2) * rr.uniform(-.07, .07)
                    H[sel] = p * (.030 + rr.uniform(-.012, .020) + tilt) + p * rough * fbm(u * 7 + a, v * 7 + c, 5, sd + 2)
                    tone[sel] = rr.uniform(-1, 1) + .35 * fbm(u * 4, v * 4, 3, sd + 3)
                    seam[sel] = 1 - p
            x += cw
        z += ch
    return U, Vv, H, tone, seam


STONE_TONES = ("#55524c", "#7d776c", "#665c4e")
JOINT = "#48433b"


def wall(p, q, h, z0=0.0, step=.02, course=(.17, .30), wide=(.24, .62), joint=.011, sd=1, rough=.016, holes=(), thick=0.0, damp=.8, soot=(), group=None, lean=0.0, tones=STONE_TONES, top=None, dust=.55, relief=1.0, wash=None):
    """A wall face of laid stone from p to q (seen from the side where q lies to the right of p). holes: (u0, u1, v0, v1[, arch]). wash: (colour, how much): limewash, many coats of it, gone here and there."""
    p, q = np.array(p, float), np.array(q, float)
    d = q - p
    w = float(np.hypot(*d))
    d = d / w
    n = np.array((d[1], -d[0]))  # towards the reader when p is on the left
    U, Vv, H, tone, seam = _stones(w, h, step, course, wide, joint, sd, rough)
    edge = np.minimum(np.minimum(U, w - U), h - Vv)
    H = H * smooth(0, .05, edge) * relief
    keep = np.ones((U.shape[0] - 1, U.shape[1] - 1), bool)
    uc, vc = (U[:-1, :-1] + U[1:, 1:]) / 2, (Vv[:-1, :-1] + Vv[1:, 1:]) / 2
    for o in holes:
        u0, u1, v0, v1 = o[:4]
        arch = o[4] if len(o) > 4 else 0
        inside = (uc > u0) & (uc < u1) & (vc > v0) & (vc < v1)
        if arch:
            r = (u1 - u0) / 2
            inside |= (vc >= v1) & (((uc - (u0 + u1) / 2) / r) ** 2 + ((vc - v1) / (r * arch)) ** 2 < 1)
        keep &= ~inside
        H = np.where((U > u0 - .03) & (U < u1 + .03) & (Vv > v0 - .03) & (Vv < v1 + .03), np.minimum(H, .02), H)
    if top is not None:  # an uneven upper edge
        keep &= vc < top(uc)
    t = np.array([hexc(c) for c in tones])
    k = np.clip(tone * .5 + .5, 0, 1)[..., None] * 2
    col = np.where(k < 1, t[0] * (1 - k) + t[1] * k, t[1] * (2 - k) + t[2] * (k - 1))
    big = fbm(U * .6, Vv * .6, 4, sd + 11)[..., None]
    col = col * (1 + .28 * big) * (1 + .20 * fbm(U * 14, Vv * 14, 4, sd + 12)[..., None])
    col = col * (1 - seam[..., None] * .75) + np.array(hexc(JOINT)) * seam[..., None] * .75
    wet = damp * smooth(1.1, 0, Vv + .35 * fbm(U * 1.4, Vv * .3, 4, sd + 13))
    col = col * (1 - .50 * wet[..., None])
    moss = smooth(.18, .5, fbm(U * 1.1 + 4, Vv * 2.4, 5, sd + 14) + .25 * smooth(1.6, 0, Vv) - .12)[..., None] * .55
    col = col * (1 - moss) + np.array(hexc("#3a3d28")) * moss
    for su, sv, sr in soot:
        s = smooth(sr, 0, np.hypot((U - su), (Vv - sv) * .55))[..., None]
        col = col * (1 - .8 * s)
    if wash:
        coat = wash[1] * smooth(-.62, -.34, fbm(U * 1.1, Vv * 1.1, 6, sd + 21) + .10 * fbm(U * 9, Vv * 9, 3, sd + 22)) * smooth(.02, .16, Vv + .05 * fbm(U * 6, Vv * 6, 3, sd + 23))
        shade = 1 + .10 * fbm(U * .7, Vv * .7, 4, sd + 24) + .05 * fbm(U * 7, Vv * 4, 4, sd + 25) - .20 * smooth(.9, .1, Vv) - .10 * smooth(.10, .5, fbm(U * 5, Vv * .6, 4, sd + 26))
        H = H * (1 - .62 * coat) + .0022 * fbm(U * 5, Vv * 5, 4, sd + 27) * coat
        col = col * (1 - coat[..., None]) + np.array(hexc(wash[0])) * shade[..., None] * coat[..., None]
    if dust:  # snow blown onto the ledges the stones make
        ledge = blur(np.maximum(-np.gradient(H, step, axis=0), 0), 1.0)
        lie = smooth(.22, .75, ledge * (1 + .9 * fbm(U * 2.2, Vv * 2.2, 4, sd + 15))) * smooth(-.35, .35, fbm(U * .8, Vv * .8, 4, sd + 16) + dust - .45)
        rime = smooth(.25, .7, fbm(U * 5, Vv * 5, 5, sd + 17) + .5 * smooth(.9, 0, Vv)) * .30 * dust
        lie = np.clip(np.maximum(lie * .9, rime), 0, 1)[..., None]
        col = col * (1 - lie) + SNOW * lie
    pts = np.stack([p[0] + d[0] * U + n[0] * (H + lean * Vv), p[1] + d[1] * U + n[1] * (H + lean * Vv), z0 + Vv], -1).reshape(-1, 3)
    v, f, c = compact(pts, grid_faces(U.shape[1], U.shape[0], keep), np.clip(col, 0, 1).reshape(-1, 3))
    return mesh("wall", v, f, painted("stone"), c, group=group)


def block(x0, x1, y0, y1, z0, z1, sd=1, step=.025, faces="flrtb", **kw):
    """A solid of masonry: front (towards the reader), left, right, back, top."""
    out = []
    h = z1 - z0
    if "f" in faces: out.append(wall((x0, y0), (x1, y0), h, z0, step, sd=sd, **kw))
    if "b" in faces: out.append(wall((x1, y1), (x0, y1), h, z0, step, sd=sd + 1, **kw))
    if "l" in faces: out.append(wall((x0, y1), (x0, y0), h, z0, step, sd=sd + 2, **kw))
    if "r" in faces: out.append(wall((x1, y0), (x1, y1), h, z0, step, sd=sd + 3, **kw))
    if "t" in faces: out.append(slab(x0, x1, y0, y1, z1, sd + 4, step))
    return out


def round_wall(x, y, r, h, z0=0.0, step=.012, sd=1, course=(.15, .27), wide=(.20, .42), inner=None, group=None):
    """A ring of laid stone, such as the mouth of a well: its outside, its worn rim, and the dark inside."""
    w = 2 * math.pi * r
    U, Vv, H, tone, seam = _stones(w, h, step, course, wide, .010, sd, .020)
    fade = np.clip(np.minimum(U, w - U) / .15, 0, 1)
    H = H * fade + H[:, ::-1] * 0 + .02 * (1 - fade)
    t = np.array([hexc(c) for c in STONE_TONES])
    k = np.clip(tone * .5 + .5, 0, 1)[..., None] * 2
    col = np.where(k < 1, t[0] * (1 - k) + t[1] * k, t[1] * (2 - k) + t[2] * (k - 1)) * 1.12
    col = col * (1 + .30 * fbm(U * 6, Vv * 6, 5, sd + 3)[..., None])
    col = col * (1 - seam[..., None] * .7) + np.array(hexc(JOINT)) * seam[..., None] * .7
    lie = smooth(.35, .75, fbm(U * 3, Vv * 3, 5, sd + 7) + .75 * smooth(.35, 0, Vv))[..., None] * .7
    col = col * (1 - lie) + SNOW * lie
    A = U / r
    R_ = r + H * smooth(0, .05, h - Vv)
    P = np.stack([x + R_ * np.cos(A), y + R_ * np.sin(A), z0 + Vv], -1).reshape(-1, 3)
    out = [mesh("ringwall", P, grid_faces(U.shape[1], U.shape[0]), painted("stone"), np.clip(col, 0, 1).reshape(-1, 3), group=group)]
    if inner:
        n, m = 220, 26
        A, S = np.meshgrid(np.linspace(0, 2 * np.pi, n), np.linspace(0, 1, m))
        seg = 11
        cut = np.minimum(np.mod(A / 6.2832 * seg, 1), 1 - np.mod(A / 6.2832 * seg, 1))
        rr = r + .02 + (inner - r - .02) * np.clip(S * 1.6, 0, 1)
        z = z0 + h + .035 * np.sin(np.clip(S * 1.6, 0, 1) * np.pi) ** .5 * smooth(0, .05, cut) + .008 * fbm(A * 4, S * 5, 3, sd) - np.clip(S * 1.6 - 1, 0, 1) * 1.1
        c = np.array(hexc("#77716a")) * (1 + .35 * fbm(A * 5, S * 4, 5, sd + 9))[..., None] * (.35 + .65 * smooth(0, .04, cut))[..., None] * (1 - .8 * np.clip(S * 1.6 - 1, 0, 1) ** .4)[..., None]
        out.append(mesh("rim", np.stack([x + rr * np.cos(A), y + rr * np.sin(A), z], -1).reshape(-1, 3), grid_faces(n, m), painted("stone"), np.clip(c, 0, 1).reshape(-1, 3), group=group))
    return out


def slab(x0, x1, y0, y1, z, sd=1, step=.025, course=(.3, .5), wide=(.35, .8), joint=.014, rough=.010, tones=STONE_TONES, group=None, damp=0.0):
    """Paving seen from above."""
    U, Vv, H, tone, seam = _stones(x1 - x0, y1 - y0, step, course, wide, joint, sd, rough)
    t = np.array([hexc(c) for c in tones])
    k = np.clip(tone * .5 + .5, 0, 1)[..., None] * 2
    col = np.where(k < 1, t[0] * (1 - k) + t[1] * k, t[1] * (2 - k) + t[2] * (k - 1))
    col = col * (1 + .3 * fbm(U * 3, Vv * 3, 5, sd + 3)[..., None]) * (1 - seam[..., None] * .7) * (1 - .45 * damp)
    pts = np.stack([x0 + U, y0 + Vv, z + H * .6 - .02], -1).reshape(-1, 3)
    return mesh("slab", pts, grid_faces(U.shape[1], U.shape[0]), painted("stone"), np.clip(col, 0, 1).reshape(-1, 3), group=group)


# ------------------------------------------------------------------ timber and small solids
def frame_of(d):
    d = Vector(d).normalized()
    a = Vector((0, 0, 1)) if abs(d.z) < .95 else Vector((1, 0, 0))
    x = a.cross(d).normalized()
    return Matrix((x, d.cross(x).normalized(), d)).transposed()  # columns: across, up, along


def beam(p, q, w=.14, h=.14, mat=None, sd=None, rough=.006, bow=0.0, group=None, ends=True, round_=.18):
    """A squared timber from p to q: edges worn, faces not quite flat. The grain runs along it."""
    p, q = Vector(p), Vector(q)
    L = (q - p).length
    sd = R.randrange(10 ** 6) if sd is None else sd
    nl, ns = max(3, int(L / .05)), 6
    prof = []
    c = min(w, h) * round_
    for sx, sy, ax in ((1, -1, 1), (1, 1, 0), (-1, 1, 1), (-1, -1, 0)):  # round the section
        for t in np.linspace(-1, 1, ns, endpoint=False):
            if ax: prof.append((sx * w / 2, (t if sx > 0 else -t) * h / 2))
            else: prof.append(((-t if sy > 0 else t) * w / 2, sy * h / 2))
    P = np.array(prof)
    s = np.maximum(np.abs(P[:, 0]) - (w / 2 - c), 0), np.maximum(np.abs(P[:, 1]) - (h / 2 - c), 0)
    over = np.hypot(*s)
    k = np.where(over > c, c / np.maximum(over, 1e-9), 1)
    P[:, 0] = np.sign(P[:, 0]) * (np.abs(P[:, 0]) - s[0] + s[0] * k)
    P[:, 1] = np.sign(P[:, 1]) * (np.abs(P[:, 1]) - s[1] + s[1] * k)
    m = len(P)
    t = np.linspace(0, 1, nl + 1)
    ang = np.arctan2(P[:, 1], P[:, 0])
    A, T = np.meshgrid(ang, t * L)
    dr = 1 + (rough * (fbm(A * 1.3 + sd % 97, T * 3.1, 4, sd % 999)) + rough * .6 * vnoise(A * 7, T * .6, sd % 777)) / (min(w, h) / 2)
    X, Y = P[:, 0] * dr, P[:, 1] * dr
    Y = Y + (bow * np.sin(np.pi * t))[:, None]
    V = np.stack([X, Y, T], -1).reshape(-1, 3)
    i = np.arange(nl * m)
    r, c_ = np.divmod(i, m)
    F = np.stack([r * m + c_, r * m + (c_ + 1) % m, (r + 1) * m + (c_ + 1) % m, (r + 1) * m + c_], -1)
    F = list(map(tuple, F))
    V = list(map(tuple, V))
    if ends:
        for row in (0, nl):
            V.append((0, 0, row / nl * L))
            o = len(V) - 1
            for k_ in range(m):
                a, b = row * m + k_, row * m + (k_ + 1) % m
                F.append((o, b, a, a) if row == 0 else (o, a, b, b))
    me = bpy.data.meshes.new("beam")
    me.from_pydata(V, [], [f if f[2] != f[3] else f[:3] for f in F])
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    me.materials.append(mat or wood("oak", along=2))
    o = bpy.data.objects.new("beam", me)
    o.matrix_world = Matrix.Translation(p) @ frame_of(q - p).to_4x4()
    return put(o, group)


def plank(p, q, w=.18, t=.03, up=(0, 0, 1), mat=None, **kw):
    """A board from p to q, lying flat across `up`."""
    p, q = Vector(p), Vector(q)
    o = beam(p, q, w, t, mat or wood("board", along=2), rough=.003, round_=.3, **kw)
    d = (q - p).normalized()
    u = Vector(up)
    u = (u - d * u.dot(d)).normalized()
    x = u.cross(d).normalized()
    o.matrix_world = Matrix.Translation(p) @ Matrix((x, u, d)).transposed().to_4x4()
    return o


def lathe(prof, mat, at=(0, 0, 0), n=40, tilt=(0, 0, 0), scale=1.0, wob=0.0, group=None, soft=True, sq=1.0):
    """prof: (radius, height) from the bottom up."""
    pr = np.array(prof, float)
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    A, _ = np.meshgrid(a, pr[:, 0])
    rr = pr[:, 0][:, None] * (1 + wob * vnoise(np.cos(A) * 1.7 + 3, np.sin(A) * 1.7 + pr[:, 1][:, None] * 5, R.randrange(999)))
    V = np.stack([rr * np.cos(A), rr * np.sin(A) * sq, np.repeat(pr[:, 1][:, None], n, 1)], -1).reshape(-1, 3)
    k = len(pr)
    i = np.arange((k - 1) * n)
    r, c = np.divmod(i, n)
    F = np.stack([r * n + c, r * n + (c + 1) % n, (r + 1) * n + (c + 1) % n, (r + 1) * n + c], -1)
    o = mesh("lathe", V, F, mat, soft=soft, group=group)
    o.matrix_world = Matrix.Translation(Vector(at)) @ Euler([math.radians(x) for x in tilt]).to_matrix().to_4x4() @ Matrix.Scale(scale, 4)
    return o


def tube(pts, r, mat, n=8, taper=None, group=None, wob=0.0):
    """A round bar, rope or branch through points."""
    P = np.array([tuple(p) for p in pts], float)
    if len(P) > 2:  # through the points, softly
        t = np.linspace(0, len(P) - 1, (len(P) - 1) * 6 + 1)
        i = np.clip(t.astype(int), 0, len(P) - 2)
        f = (t - i)[:, None]
        a, b = P[i], P[i + 1]
        m0 = (P[np.minimum(i + 1, len(P) - 1)] - P[np.maximum(i - 1, 0)]) / 2
        m1 = (P[np.minimum(i + 2, len(P) - 1)] - P[i]) / 2
        P = (2 * f ** 3 - 3 * f ** 2 + 1) * a + (f ** 3 - 2 * f ** 2 + f) * m0 + (-2 * f ** 3 + 3 * f ** 2) * b + (f ** 3 - f ** 2) * m1
    k = len(P)
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None] + 1e-12
    u = np.cross(T[0], (0, 0, 1) if abs(T[0][2]) < .9 else (1, 0, 0))
    u /= np.linalg.norm(u)
    V = np.empty((k, n, 3))
    ang = np.arange(n) / n * 2 * np.pi
    for j in range(k):
        u = u - T[j] * u.dot(T[j])
        u /= np.linalg.norm(u) + 1e-12
        w = np.cross(T[j], u)
        rad = r * (1 if taper is None else 1 + (taper - 1) * j / (k - 1))
        rad = rad * (1 + wob * vnoise(ang * 1.3, np.full(n, j * .7), 5)) if wob else rad
        V[j] = P[j] + (np.cos(ang) * rad)[:, None] * u + (np.sin(ang) * rad)[:, None] * w
    i = np.arange((k - 1) * n)
    rr, c = np.divmod(i, n)
    F = np.stack([rr * n + c, rr * n + (c + 1) % n, (rr + 1) * n + (c + 1) % n, (rr + 1) * n + c], -1)
    V = V.reshape(-1, 3)
    # caps
    V = np.vstack([V, P[0], P[-1]])
    a = np.arange(n)
    c0 = np.stack([np.full(n, k * n), (a + 1) % n, a, a], -1)
    c1 = np.stack([np.full(n, k * n + 1), (k - 1) * n + a, (k - 1) * n + (a + 1) % n, (k - 1) * n + (a + 1) % n], -1)
    tri = np.vstack([c0[:, :3], c1[:, :3]])
    quads = np.vstack([np.stack([F[:, 0], F[:, 1], F[:, 2]], -1), np.stack([F[:, 0], F[:, 2], F[:, 3]], -1), tri])
    return mesh("tube", V, quads, mat, group=group)


def rope(p, q, r=.011, sag=.05, mat=None, group=None, n=10):
    p, q = np.array(p, float), np.array(q, float)
    t = np.linspace(0, 1, n)[:, None]
    P = p + (q - p) * t
    P[:, 2] -= (4 * sag * t * (1 - t))[:, 0]
    return tube(P, r, mat or plain("hemp", "#6d5a3c", .95, vary=.35, scale=90, bump=.8), 7, group=group)


def lump(at, size, mat, rough=.08, sd=None, sub=4, rot=(0, 0, 0), group=None, freq=1.6, flat=0.0):
    """A stone, a clod, a sack: an uneven ball. flat: how much of its foot is cut level."""
    import bmesh
    sd = R.randrange(9999) if sd is None else sd
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
    me = bpy.data.meshes.new("lump")
    bm.to_mesh(me)
    bm.free()
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", co)
    c = co.reshape(-1, 3).astype(float)
    k = 1 + rough * (1.6 * fbm(c[:, 0] * freq + c[:, 2] * 1.3 + sd, c[:, 1] * freq - c[:, 2] * .9, 4, sd) + .8 * fbm(c[:, 0] * freq * 2.7, c[:, 1] * freq * 2.7 + c[:, 2] * 3.1, 3, sd + 3))
    c = c * k[:, None]
    if flat:
        c[:, 2] = np.where(c[:, 2] < -1 + flat, -1 + flat + (c[:, 2] + 1 - flat) * .12, c[:, 2])
    c *= np.array(size if hasattr(size, "__len__") else (size,) * 3)
    me.vertices.foreach_set("co", c.astype(np.float32).ravel())
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    me.materials.append(mat)
    me.update()
    o = bpy.data.objects.new("lump", me)
    o.location, o.rotation_euler = at, tuple(math.radians(x) for x in rot)
    return put(o, group)


def turn(objs, at=(0, 0, 0), rot=(0, 0, 0), scale=1.0):
    """Things modelled at the origin, set down somewhere as one."""
    m = Matrix.Translation(Vector(at)) @ Euler([math.radians(x) for x in rot]).to_matrix().to_4x4() @ Matrix.Scale(scale, 4)
    for o in objs:
        o.matrix_world = m @ o.matrix_world
    return objs


class made:
    """with made() as it: ...  collects what is modelled inside the block."""

    def __enter__(self):
        self.was = set(SCENE.objects)
        self.objs = []
        return self.objs

    def __exit__(self, *a):
        bpy.context.view_layer.update()
        self.objs.extend(o for o in SCENE.objects if o not in self.was)


# ------------------------------------------------------------------ snow
def tree_of(objs):
    """Everything as one BVH, in world space."""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    vs, fs, n = [], [], 0
    for o in objs:
        if o.type != "MESH":
            continue
        me = o.evaluated_get(dg).to_mesh()
        me.calc_loop_triangles()
        c = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", c)
        t = np.empty(len(me.loop_triangles) * 3, np.int32)
        me.loop_triangles.foreach_get("vertices", t)
        M = np.array(o.matrix_world)
        vs.append(c.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3])
        fs.append(t.reshape(-1, 3) + n)
        n += len(vs[-1])
        o.evaluated_get(dg).to_mesh_clear()
    return np.vstack(vs), np.vstack(fs)


def heights(objs, x0, x1, y0, y1, step, top=30.0, low=-5.0):
    """The highest surface at every point of a grid, seen from the sky: z-buffered triangles, so it takes seconds."""
    v, f = tree_of(objs)
    nx, ny = int(round((x1 - x0) / step)) + 1, int(round((y1 - y0) / step)) + 1
    Z = np.full((ny, nx), low, np.float32)
    _raster(v.astype(np.float64), f.astype(np.int32), Z, x0, y0, step, top)
    return Z


_C = r"""
#include <math.h>
void raster(const double*v,const int*f,long nf,float*Z,long nx,long ny,double x0,double y0,double s,double top){
  for(long k=0;k<nf;k++){const double*a=v+3*f[3*k],*b=v+3*f[3*k+1],*c=v+3*f[3*k+2];
    double ax=(a[0]-x0)/s,ay=(a[1]-y0)/s,bx=(b[0]-x0)/s,by=(b[1]-y0)/s,cx=(c[0]-x0)/s,cy=(c[1]-y0)/s;
    double d=(bx-ax)*(cy-ay)-(cx-ax)*(by-ay); if(fabs(d)<1e-12)continue;
    long i0=(long)ceil(fmin(ax,fmin(bx,cx))-1e-6),i1=(long)floor(fmax(ax,fmax(bx,cx))+1e-6),j0=(long)ceil(fmin(ay,fmin(by,cy))-1e-6),j1=(long)floor(fmax(ay,fmax(by,cy))+1e-6);
    if(i0<0)i0=0;if(j0<0)j0=0;if(i1>=nx)i1=nx-1;if(j1>=ny)j1=ny-1;
    for(long j=j0;j<=j1;j++)for(long i=i0;i<=i1;i++){
      double u=((bx-i)*(cy-j)-(cx-i)*(by-j))/d,w=((cx-i)*(ay-j)-(ax-i)*(cy-j))/d,t=1-u-w;
      if(u<-1e-6||w<-1e-6||t<-1e-6)continue; double z=u*a[2]+w*b[2]+t*c[2]; if(z<top&&z>Z[j*nx+i])Z[j*nx+i]=(float)z;}}}
"""
_LIB = None


def _raster(v, f, Z, x0, y0, step, top):
    global _LIB
    import ctypes, subprocess, tempfile
    if _LIB is None:
        d = tempfile.mkdtemp()
        open(d + "/r.c", "w").write(_C)
        subprocess.run(["gcc", "-O3", "-march=native", "-ffast-math", "-shared", "-fPIC", "-o", d + "/r.so", d + "/r.c", "-lm"], check=True)
        _LIB = ctypes.CDLL(d + "/r.so")
    p = lambda a, t: a.ctypes.data_as(ctypes.POINTER(t))  # noqa: E731
    v, f = np.ascontiguousarray(v), np.ascontiguousarray(f)
    _LIB.raster(p(v, ctypes.c_double), p(f, ctypes.c_int), ctypes.c_long(len(f)), p(Z, ctypes.c_float), ctypes.c_long(Z.shape[1]), ctypes.c_long(Z.shape[0]),
                ctypes.c_double(x0), ctypes.c_double(y0), ctypes.c_double(step), ctypes.c_double(top))




def settle(objs, x0, x1, y0, y1, step, depth=.10, round_=.09, ground=None, steep=1.35, thin=.35, sd=3, floor=.35, bare=None, group="snowcap", wind=(0.35, 0.6), pass_by=0.0, calm=1.6):
    """Lets snow fall on things: a cap that is as deep as the ledge is wide, rounded at its edges, thinner on slopes.

    ground: heights of the ground on the same grid; what lies lower than `floor` above it is left to the ground itself."""
    import cv2
    Z = heights(objs, x0, x1, y0, y1, step)
    ny, nx = Z.shape
    X, Y = np.meshgrid(np.linspace(x0, x1, nx), np.linspace(y0, y1, ny))
    G = ground(X, Y) if callable(ground) else (np.full_like(Z, -9) if ground is None else ground)
    kc = max(1, int(round(.034 / step)))
    Z = np.where(Z > G + .02, cv2.morphologyEx(Z, cv2.MORPH_CLOSE, np.ones((2 * kc + 1, 2 * kc + 1), np.uint8)), Z)
    if pass_by:  # rails and posts, thinner than this, hold no snow and don't keep it off what lies below them
        ko = max(1, int(round(pass_by / step / 2)))
        flat = cv2.morphologyEx(np.maximum(Z, G).astype(np.float32), cv2.MORPH_OPEN, np.ones((2 * ko + 1, 2 * ko + 1), np.uint8))
        Z = np.where(Z - flat > .30, flat, Z)
    on = Z > G + .02
    # an edge is where the next point lies much lower
    k = max(1, int(round(.03 / step)))
    low = cv2.erode(np.where(on, Z, G).astype(np.float32), np.ones((2 * k + 1, 2 * k + 1), np.uint8))
    lip = (Z - low > .045 + 1.1 * k * step) & on
    # slopes have a drop too, but the same on the other side: tell a slope from an edge by its even fall
    hi = cv2.dilate(np.where(on, Z, G).astype(np.float32), np.ones((2 * k + 1, 2 * k + 1), np.uint8))
    even = np.abs((hi - Z) - (Z - low)) < .35 * (hi - low)
    lip &= ~even
    solid = (on & ~lip).astype(np.uint8)
    # a joint between two boards is not an edge: small gaps inside a ledge are snowed over
    n, isle, st, _ = cv2.connectedComponentsWithStats((solid == 0).astype(np.uint8), connectivity=4)
    small = np.flatnonzero(st[:, cv2.CC_STAT_AREA] * step * step < .02)
    small = small[small > 0]
    if len(small):
        fill = np.isin(isle, small)
        over = cv2.dilate(np.where(solid > 0, Z, -9).astype(np.float32), np.ones((2 * k + 5, 2 * k + 5), np.uint8))
        fill &= over > -8
        Z = np.where(fill, np.maximum(Z, over - .004), Z)
        solid[fill] = 1
        on = on | fill
    gx, gy = np.gradient(np.where(on, Z, G), step)[::-1]
    # beyond the edge the surface is carried on level, so that the outline can be cut anywhere between two points
    out, lab = cv2.distanceTransformWithLabels(1 - solid, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    first = np.zeros(lab.max() + 1, np.int64)
    first[lab[solid > 0]] = np.flatnonzero(solid)
    Zx = np.where(solid > 0, Z, Z.ravel()[first[lab]])
    dist = blur(cv2.distanceTransform(solid, cv2.DIST_L2, 5), 1.3) * step
    g = np.hypot(blur(gx, calm), blur(gy, calm))
    hold = 1 - (1 - thin) * smooth(.35, steep, g)
    hold = np.where(g > steep * 1.6, 0, hold)
    r = np.clip(dist / round_, 0, 1)
    T = depth * np.sqrt(np.clip(1 - (1 - r) ** 2, 0, 1)) * hold
    wide = np.clip(blur(dist, max(1, .05 / step)) / round_, 0, 1)
    T *= .35 + .65 * wide
    T *= 1 + .30 * fbm(X * 3.1, Y * 3.1, 3, sd) + .10 * fbm(X * 11, Y * 11, 3, sd + 5)
    T *= 1 + .35 * np.clip((gx * wind[0] + gy * wind[1]), -1, 1)
    if bare is not None:
        T *= bare(X, Y, Z)
    T = blur(np.maximum(T, 0), max(1.3, calm * .7))
    inside = blur(solid.astype(np.float32), max(1.5, calm * .8)) * smooth(.0, .35, T / max(depth, 1e-6) / .16)
    inside = np.clip(blur(inside, max(1.0, calm * .8)) + .10 * fbm(X * 9, Y * 9, 3, sd + 8), 0, 1)
    top = Zx + T
    ok = (out < 4) & (inside > .15)
    cell = ok[:-1, :-1] | ok[1:, 1:] | ok[:-1, 1:] | ok[1:, :-1]
    a, b, c, d = top[:-1, :-1], top[1:, 1:], top[:-1, 1:], top[1:, :-1]
    cell &= (np.maximum.reduce([a, b, c, d]) - np.minimum.reduce([a, b, c, d])) < max(step * 5, depth * 1.1)
    if not cell.any():
        return None
    pts = np.stack([X, Y, top + .002], -1).reshape(-1, 3)
    col = np.broadcast_to(SNOW, pts.shape) * (1 - .04 * (fbm(X * 2, Y * 2, 3, 9).reshape(-1, 1) + 1))
    v, f, cc, ins = compact(pts, grid_faces(nx, ny, cell), col, inside.reshape(-1, 1))
    return mesh("snowcap", v, f, snowy("snowcut", True), cc, group=group, cut=ins)


# ------------------------------------------------------------------ the ground: snow that has been walked on
class Ground:
    """A height field of snow. Paths trodden flat, single boots pressed in, ruts, hollows, a thawed ring round a fire."""

    def __init__(self, x0, x1, y0, y1, step=.012, sd=1, swell=.05):
        self.box, self.step, self.sd = (x0, x1, y0, y1), step, sd
        self.nx, self.ny = int(round((x1 - x0) / step)) + 1, int(round((y1 - y0) / step)) + 1
        self.X, self.Y = np.meshgrid(np.linspace(x0, x1, self.nx, dtype=np.float32), np.linspace(y0, y1, self.ny, dtype=np.float32))
        X, Y = self.X, self.Y
        self.Z = (swell * fbm(X * .45, Y * .45, 3, sd) + .016 * fbm(X * 1.9, Y * 1.9, 3, sd + 1)).astype(np.float32)
        self.dirt = np.zeros_like(self.Z)  # trodden, ash, mud
        self.worn = np.zeros_like(self.Z)  # how much has been walked on
        self.melt = np.zeros_like(self.Z)
        self.rng = random.Random(sd)

    def drift(self, along, h=.35, reach=1.1):
        """Snow banked against a wall: along = list of (x0, y0, x1, y1)."""
        for a, b, c, d in along:
            L = math.hypot(c - a, d - b)
            t = np.clip(((self.X - a) * (c - a) + (self.Y - b) * (d - b)) / L ** 2, 0, 1)
            dist = np.hypot(self.X - a - t * (c - a), self.Y - b - t * (d - b))
            k = np.exp(-(dist / (reach * (.75 + .35 * fbm(self.X * .7, self.Y * .7, 2, self.sd + 4)))) ** 1.4)
            self.Z = np.maximum(self.Z, 0) * 0 + self.Z + (h * k * (.8 + .5 * fbm(self.X * .9 + 3, self.Y * .9, 3, self.sd + 5))).astype(np.float32)

    def path(self, pts, wide=.5, deep=.09, dirt=.5):
        """Where many have gone: pressed flat, ragged at the sides."""
        P = np.array(pts, float)
        best = np.full_like(self.Z, 9.0)
        for a, b in zip(P[:-1], P[1:]):
            d = b - a
            t = np.clip(((self.X - a[0]) * d[0] + (self.Y - a[1]) * d[1]) / (d @ d), 0, 1)
            best = np.minimum(best, np.hypot(self.X - a[0] - t * d[0], self.Y - a[1] - t * d[1]))
        w = wide * (1 + .45 * fbm(self.X * 1.6, self.Y * 1.6, 3, self.sd + 21))
        k = smooth(w * 1.25, w * .45, best).astype(np.float32)
        self.worn = np.maximum(self.worn, k)
        self.dirt = np.maximum(self.dirt, k * dirt)
        flat = blur(self.Z, .25 / self.step) - deep
        self.Z = self.Z * (1 - k) + (flat + .012 * fbm(self.X * 7, self.Y * 7, 3, self.sd + 22)).astype(np.float32) * k
        lip = smooth(w * 1.6, w * 1.2, best) * smooth(w * .8, w * 1.2, best)
        self.Z += (.030 * lip * (1 + .8 * fbm(self.X * 5, self.Y * 5, 3, self.sd + 23))).astype(np.float32)

    def boot(self, x, y, ang, left, deep=.06, size=1.0, bare=False):
        """One foot: sole and heel, the snow pushed up round it."""
        s, r = self.step, .34 * size
        i0, i1 = max(0, int((x - r - self.box[0]) / s)), min(self.nx, int((x + r - self.box[0]) / s) + 2)
        j0, j1 = max(0, int((y - r - self.box[2]) / s)), min(self.ny, int((y + r - self.box[2]) / s) + 2)
        if i1 - i0 < 3 or j1 - j0 < 3:
            return
        X, Y = self.X[j0:j1, i0:i1] - x, self.Y[j0:j1, i0:i1] - y
        c, n = math.cos(ang), math.sin(ang)
        u, v = (X * c + Y * n) / size, (-X * n + Y * c) / size * (1 if left else -1)
        v = v - .010 * np.sin(np.clip((u + .14) / .28, 0, 1) * np.pi)
        fore = (1 - np.hypot((u - .055) / .098, (v + .002) / .051)) * .051
        heel_ = (1 - np.hypot((u + .098) / .054, v / .037)) * .037
        waist = np.minimum(.031 - np.abs(v), np.minimum(.06 - u, u + .10))
        h_ = np.stack([fore, heel_, waist])
        inside = .008 * np.log(np.exp(np.clip(h_ / .008, -40, 40)).sum(0) + 1e-20)
        inside = inside + .004 * vnoise(X * 60 + x * 7, Y * 60, 9)
        k = smooth(-.016, .012, inside)
        heel = smooth(-.03, -.055, u) * .008
        tread = .003 * np.sin(u * 170) * smooth(.01, .03, inside)
        rim = np.exp(-((inside + .026) / .020) ** 2)
        Z = self.Z[j0:j1, i0:i1]
        base = float(np.median(Z))
        d = deep * self.rng.uniform(.8, 1.2)
        self.Z[j0:j1, i0:i1] = (Z * (1 - k) + (np.minimum(Z, base) - d - heel + tread + .15 * (Z - base)) * k + rim * .009 * (.4 + self.rng.random()) * (1 + .8 * vnoise(X * 30, Y * 30, 4))).astype(np.float32)
        self.dirt[j0:j1, i0:i1] = np.maximum(self.dirt[j0:j1, i0:i1], k * .10)

    def walk(self, pts, stride=.62, deep=.06, size=1.0, spread=.09, jitter=.03):
        """A line of steps along points."""
        P = [np.array(p, float) for p in pts]
        left, carry = self.rng.random() < .5, self.rng.uniform(0, stride)
        for a, b in zip(P[:-1], P[1:]):
            d = b - a
            L = float(np.hypot(*d))
            d /= L
            ang = math.atan2(d[1], d[0])
            s = carry
            while s < L:
                side = spread * (1 if left else -1)
                x, y = a + d * s + np.array((-d[1], d[0])) * side + np.array((self.rng.gauss(0, jitter), self.rng.gauss(0, jitter)))
                self.boot(x, y, ang + (.12 if left else -.12) + self.rng.gauss(0, .06), left, deep, size)
                left = not left
                s += stride * self.rng.uniform(.9, 1.1)
            carry = s - L

    def milling(self, x, y, r, n, deep=.05, soft=.72):
        """People standing about: boots every way, over one another."""
        for _ in range(n):
            a, d = self.rng.uniform(0, 6.283), r * math.sqrt(self.rng.random())
            px, py, t = x + d * math.cos(a), y + d * math.sin(a), self.rng.uniform(0, 6.283)
            for left in (True, False):
                o = .11 * (1 if left else -1)
                self.boot(px - math.sin(t) * o, py + math.cos(t) * o, t + (.15 if left else -.15), left, deep)
        k = smooth(r * 1.35, r * .7, np.hypot(self.X - x, self.Y - y)) * soft  # packed down again and again, the edges go
        self.Z = (self.Z * (1 - k) + (blur(self.Z, .035 / self.step) + .006 * fbm(self.X * 9, self.Y * 9, 4, self.sd + 61)) * k).astype(np.float32)

    def rut(self, pts, gap=.52, wide=.045, deep=.05):
        """Two runners of a sledge."""
        P = np.array(pts, float)
        for side in (-gap / 2, gap / 2):
            best = np.full_like(self.Z, 9.0)
            for a, b in zip(P[:-1], P[1:]):
                d = (b - a) / np.hypot(*(b - a))
                o = np.array((-d[1], d[0])) * side
                L = np.hypot(*(b - a))
                t = np.clip((self.X - a[0] - o[0]) * d[0] + (self.Y - a[1] - o[1]) * d[1], 0, L)
                best = np.minimum(best, np.hypot(self.X - a[0] - o[0] - t * d[0], self.Y - a[1] - o[1] - t * d[1]))
            k = smooth(wide * 1.15, wide * .75, best)
            self.Z += (-deep * k + .014 * np.exp(-((best - wide * 1.5) / .02) ** 2)).astype(np.float32)

    def thaw(self, x, y, r0, r1, floor=-.16):
        """Down to the ground round a fire: wet stone and ash inside, a rotten edge."""
        d = np.hypot(self.X - x, self.Y - y) * (1 + .22 * fbm(self.X * 1.9, self.Y * 1.9, 4, self.sd + 31))
        k = smooth(r1, r0, d).astype(np.float32)
        self.melt = np.maximum(self.melt, k)
        self.Z = self.Z * (1 - k) + (floor + .01 * fbm(self.X * 9, self.Y * 9, 3, self.sd + 32)).astype(np.float32) * k
        self.dirt = np.maximum(self.dirt, smooth(r1 * 1.7, r0, d).astype(np.float32) * .75)

    def hollow(self, x, y, rx, ry, deep=.10):
        k = np.exp(-(((self.X - x) / rx) ** 2 + ((self.Y - y) / ry) ** 2))
        self.Z -= (deep * k).astype(np.float32)

    def at(self, x, y):
        i = int(np.clip(round((x - self.box[0]) / self.step), 0, self.nx - 1))
        j = int(np.clip(round((y - self.box[2]) / self.step), 0, self.ny - 1))
        return float(self.Z[j, i])

    def field(self, X, Y):
        """Heights on another grid."""
        import cv2
        return cv2.remap(self.Z, ((X - self.box[0]) / self.step).astype(np.float32), ((Y - self.box[2]) / self.step).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)

    def build(self, lod=None, group="ground"):
        """lod: a function of y giving how many cells to skip; far snow needs less."""
        X, Y, Z = self.X, self.Y, self.Z + (.0022 * vnoise(self.X * 41, self.Y * 41, 77)).astype(np.float32)
        spots = np.clip(self.dirt * (.75 + .9 * fbm(X * 2.6, Y * 2.6, 4, self.sd + 41)), 0, 1)
        fine = np.clip(.5 + .8 * fbm(X * 16, Y * 16, 4, self.sd + 42), 0, 1)
        k = np.clip(spots * (.25 + .9 * fine), 0, .85)[..., None]
        col = SNOW * (1 - k) + np.array(hexc("#6f6353")) * k
        wet = np.clip(self.melt * 1.25 - .15, 0, 1)[..., None]
        mud = np.array(hexc("#2f2820")) * (1 + .6 * fbm(X * 5, Y * 5, 5, self.sd + 43))[..., None]
        col = np.clip(col * (1 - wet) + mud * wet, 0, 1)
        out, y = [], 0
        bands = lod or [(0, 1)]
        for n, (start, skip) in enumerate(bands):
            j0 = int(start / self.step)
            j1 = int(bands[n + 1][0] / self.step) if n + 1 < len(bands) else self.ny - 1
            j1 = j0 + ((j1 - j0) // skip) * skip
            sl = np.s_[j0:j1 + 1:skip, ::skip]
            x = X[sl]
            pts = np.stack([x, Y[sl], Z[sl] - (.004 if n else 0)], -1).reshape(-1, 3)
            out.append(mesh("ground", pts, grid_faces(x.shape[1], x.shape[0]), snowy("snow"), col[sl].reshape(-1, 3), group=group))
        return out


# ------------------------------------------------------------------ cloth that hangs
def hang(P, pins, steps=900, stretch=1.02, wind=(0, 0, 0), stiff=.35, floor=None, gust=0.0, sd=3, push=None):
    """Lets a sheet settle. P: nv x nu x 3 points; pins: nv x nu mask of what is held. Springs relaxed again and again."""
    P = np.array(P, np.float64)
    Q = P.copy()
    free = (~pins)[..., None].astype(float)
    links = []
    for dv, du, k in ((0, 1, 1), (1, 0, 1), (1, 1, .5), (1, -1, .5), (0, 2, stiff), (2, 0, stiff)):
        a = np.s_[max(0, -dv):P.shape[0] - max(0, dv), max(0, -du):P.shape[1] - max(0, du)]
        b = np.s_[max(0, dv):P.shape[0] - max(0, -dv), max(0, du):P.shape[1] - max(0, -du)]
        links.append((a, b, np.linalg.norm(P[b] - P[a], axis=-1, keepdims=True) * stretch, k))
    g = np.array((wind[0], wind[1], wind[2] - 9.8)) * .00022
    nv, nu = P.shape[:2]
    gu = vnoise(*np.meshgrid(np.linspace(0, 5, nu), np.linspace(0, 4, nv)), sd)[..., None] * gust
    for it in range(steps):
        N = P + (P - Q) * .965 + (g + (np.array((wind[0], wind[1], 0)) * .00022 * gu)) * free
        Q = P
        P = N
        for _ in range(3):
            for a, b, L, k in links:
                d = P[b] - P[a]
                n = np.linalg.norm(d, axis=-1, keepdims=True) + 1e-9
                wa, wb = free[a], free[b]
                m = d * (1 - L / n) * k / np.maximum(wa + wb, 1) * .92
                D = np.zeros_like(P)
                D[a] += m * wa
                D[b] -= m * wb
                P = P + D
        if push is not None:
            P = push(P)
        if floor is not None:
            P[..., 2] = np.maximum(P[..., 2], floor)
        P = np.where(pins[..., None], Q * 0 + P, P)
    return P


def sheet(P, mat, group="canvas", thick=.004, sub=1):
    nv, nu = P.shape[:2]
    U, Vv = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv))
    o = mesh("sheet", P.reshape(-1, 3), grid_faces(nu, nv), mat, uv=np.stack([U, Vv], -1).reshape(-1, 2), group=group)
    if sub:
        m = o.modifiers.new("s", "SUBSURF")
        m.levels = m.render_levels = sub
    return o


# ------------------------------------------------------------------ trees
def spruce(sd, h=11.0, snow=.6, dense=1.6, dead=.12):
    """A spruce, needle by needle: whorls of drooping branches, twigs on both sides of each, snow lying on the upper ones."""
    r = random.Random(sd)
    TV, TF, NV, SV = [], [], [], []

    def stick(p, q, a, b, n):
        d = q - p
        if d.length < 1e-5:
            return
        x = d.orthogonal().normalized()
        y = d.normalized().cross(x)
        i = len(TV)
        for c, rad in ((p, a), (q, b)):
            for k in range(n):
                t = k / n * 6.2832
                TV.append(tuple(c + x * rad * math.cos(t) + y * rad * math.sin(t)))
        for k in range(n):
            TF.append((i + k, i + (k + 1) % n, i + n + (k + 1) % n, i + n + k))

    tr = .017 * h
    bx, by = r.uniform(-.2, .2), r.uniform(-.2, .2)
    axis = lambda z: Vector((bx * (z / h) ** 2, by * (z / h) ** 2, z))  # noqa: E731
    for s in range(20):
        a, b = s / 20 * h, (s + 1) / 20 * h
        stick(axis(a), axis(b), tr * (1 - a / h) ** .9 + .012, tr * (1 - b / h) ** .9 + .012, 10)
    z = h * .07
    while z < h * .99:
        k = 1 - z / h
        L = (.30 * h * k ** .82 + .10) * r.uniform(.78, 1.12)
        nb = r.randint(5, 8) if k < .9 else r.randint(3, 5)
        a0 = r.uniform(0, 6.283)
        for b in range(nb):
            a = a0 + b / nb * 6.283 + r.uniform(-.3, .3)
            ln = L * r.uniform(.6, 1.1)
            bare = r.random() < dead * smooth(.75, 1, k)
            droop = .52 * k + .08 + r.uniform(-.10, .14)
            seg, P = 8, []
            wig = r.uniform(-.25, .25)
            for s in range(seg + 1):
                t = s / seg
                aa = a + wig * t * t
                P.append(axis(z) + Vector((math.cos(aa) * ln * t, math.sin(aa) * ln * t, ln * (.14 * t - droop * t * t + .20 * t ** 4))))
            for s in range(seg):
                stick(P[s], P[s + 1], .020 * k * (1 - s / seg) + .004, .020 * k * (1 - (s + 1) / seg) + .003, 4)
            side = Vector((-math.sin(a), math.cos(a), 0))
            n = int((ln * 22 + 4) * dense)
            for i in range(n):
                t = (i + r.random()) / n
                if t < .10 and k > .3:
                    continue
                s = min(seg - 1, int(t * seg))
                p = P[s].lerp(P[s + 1], t * seg - s)
                fw = (P[s + 1] - P[s]).normalized()
                for sg in (-1, 1):
                    tl = (.30 * ln * (1 - t) ** .75 + .08) * r.uniform(.45, 1.1)
                    d = (fw * r.uniform(.6, .95) + side * sg * .8 + Vector((0, 0, -.22 - r.random() * .40))).normalized()
                    if bare:
                        stick(p, p + d * tl * .6, .004, .002, 3)
                        continue
                    NV.append((*p, *d, tl, r.random()))
                    if snow and r.random() < snow * .55 * (1 - .35 * t):
                        SV.append((*(p + d * tl * r.uniform(.2, .7)), *d, tl * r.uniform(.35, .75), r.uniform(.5, 1.0)))
            if snow:
                for s in range(1, seg):
                    if r.random() < snow:
                        SV.append((*P[s].lerp(P[s + 1], r.random()), *(P[s + 1] - P[s]).normalized(), ln / seg * r.uniform(.6, 1.2), r.uniform(.8, 1.5)))
        z += h * .024 * r.uniform(.7, 1.3) * (k * .70 + .42)
    # needles in numpy: flat blades on every side of a twig
    rg = np.random.default_rng(sd)
    T = np.array(NV)
    cnt = np.maximum(4, (T[:, 6] * 62).astype(int))
    idx = np.repeat(np.arange(len(T)), cnt)
    N = len(idx)
    f = rg.random(N)
    p, d, tl = T[idx, :3], T[idx, 3:6], T[idx, 6:7]
    u = np.cross(d, np.array((0, 0, 1.0)))
    u /= np.linalg.norm(u, axis=1)[:, None] + 1e-9
    w = np.cross(d, u)
    ang = rg.normal(0, .9, N) + np.where(rg.random(N) < .5, 0, np.pi)
    out = u * np.cos(ang)[:, None] + w * np.sin(ang)[:, None] * .8
    c = p + d * tl * f[:, None]
    e = c + (out * .85 + d * .65) * (rg.uniform(.024, .040, N) * (1.15 - .5 * f))[:, None]
    ww = d * .0042
    verts = np.stack([c - ww, c + ww, e], 1).reshape(-1, 3)
    tri = np.arange(N * 3).reshape(-1, 3)
    tone = np.repeat(np.repeat(T[:, 7], cnt), 3)[:, None]
    g0, g1 = np.array(hexc("#1a2619")), np.array(hexc("#34422a"))
    col = (g0 * (1 - tone) + g1 * tone) * np.repeat(rg.uniform(.6, 1.25, N), 3)[:, None]
    bark = np.array(hexc("#3b3029"))
    out_ = [("bark", np.array(TV), np.array(TF), np.tile(bark, (len(TV), 1)) * rg.uniform(.6, 1.2, (len(TV), 1))), ("needles", verts, tri, col)]
    if snow and SV:
        S = np.array(SV)
        # little cushions of snow: a low-poly half ellipsoid stretched along the twig
        th, ph = np.meshgrid(np.linspace(0, np.pi, 5), np.linspace(0, 2 * np.pi, 6, endpoint=False))
        base = np.stack([np.cos(th).T, (np.sin(th) * np.cos(ph)).T, (np.sin(th) * np.sin(ph)).T], -1).reshape(-1, 3)
        q = []
        for a in range(4):
            for b in range(6):
                q.append((a * 6 + b, a * 6 + (b + 1) % 6, (a + 1) * 6 + (b + 1) % 6, (a + 1) * 6 + b))
        q = np.array(q)
        d = S[:, 3:6]
        u = np.cross(np.array((0, 0, 1.0)), d)
        u /= np.linalg.norm(u, axis=1)[:, None] + 1e-9
        w = np.cross(d, u)
        a, b, c_ = S[:, 6] * .5, .030 * S[:, 7] + .10 * S[:, 6] * .35, .016 * S[:, 7] + .012
        jit = 1 + .35 * (rg.random((len(S), len(base))) - .5)
        V = S[:, None, :3] + (d[:, None] * base[None, :, 0:1] * a[:, None, None] + u[:, None] * base[None, :, 1:2] * b[:, None, None] + w[:, None] * (base[None, :, 2:3] * .8 + .35) * c_[:, None, None]) * jit[..., None]
        F = (q[None] + (np.arange(len(S)) * len(base))[:, None, None]).reshape(-1, 4)
        out_.append(("treesnow", V.reshape(-1, 3), F, np.tile(SNOW, (len(S) * len(base), 1))))
    return out_


FOREST = {}


def plant(kind, at, rot=0.0, size=1.0, group="trees"):
    """Sets a tree down. kind: (seed, height, snow). The same tree is modelled once and shared."""
    if kind not in FOREST:
        sd, h, sn = kind
        FOREST[kind] = []
        for nm, v, f, c in spruce(sd, h, sn):
            m = {"bark": painted("bark", grain=30, bump=.8, dist=.02), "needles": painted("needle", rough=.55, grain=9, bump=0), "treesnow": snowy("snow")}[nm]
            o = mesh(nm, v, f, m, c, soft=nm != "needles")
            FOREST[kind].append(o.data)
            SCENE.collection.objects.unlink(o)
            bpy.data.objects.remove(o)
    out = []
    for me in FOREST[kind]:
        o = bpy.data.objects.new("tree", me)
        o.location, o.rotation_euler, o.scale = at, (0, 0, rot), (size,) * 3
        out.append(put(o, group))
    return out


def cap(x0, x1, y0, y1, z, h=.16, sd=1, over=.018, lean=.0, step=.012, group="snowcap", corners=5):
    """Snow that has been lying on a flat stone: flat on top, steep at the sides, a soft shoulder and a lip that hangs a little over the edge.
    The wind has carved one side. lean: higher towards x1 (+) or x0 (-). corners=2: on something round."""
    wx, wy = (x1 - x0) / 2, (y1 - y0) / 2
    a, b, w = (x0 + x1) / 2, (y0 + y1) / 2, min(wx, wy)
    n = max(96, int(4 * (wx + wy) / step))
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    c, s = np.cos(t), np.sin(t)
    p = 2 / max(2, corners * 2.2 if corners > 2 else 2)
    ox, oy = np.sign(c) * np.abs(c) ** p * wx, np.sign(s) * np.abs(s) ** p * wy
    k = np.concatenate([[0], np.cumsum(np.hypot(np.diff(ox), np.diff(oy)))])  # evenly along the edge, not by angle
    q = np.linspace(0, k[-1] + math.hypot(ox[0] - ox[-1], oy[0] - oy[-1]), n, endpoint=False)
    ox, oy = np.interp(q, k, ox), np.interp(q, k, oy)
    d = np.stack([np.roll(oy, -2) - np.roll(oy, 2), np.roll(ox, 2) - np.roll(ox, -2)], -1)
    N = d / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-6)
    X, Y = a + ox, b + oy
    S = np.stack([np.clip(X, a - max(wx - w, 0) * 1.0, a + max(wx - w, 0)), np.clip(Y, b - max(wy - w, 0), b + max(wy - w, 0))], -1) - np.stack([X, Y], -1)
    far = np.maximum(np.linalg.norm(S, axis=1), 1e-6)
    S = S / far[:, None]  # inwards, so that the rings never cross
    gone = smooth(.10, .42, fbm(X * 2.3 + sd * 1.7, Y * 2.3, 3, sd + 9)) * (min(.085, w * .3) if corners > 2 else 0)  # where a piece has broken off
    hang = over * (.6 + 1.6 * fbm(X * 1.9, Y * 1.9 + sd, 3, sd + 3)) + fbm(X * 6 + sd, Y * 6, 4, sd) * .006 - gone
    wind = np.clip(.5 - .5 * N[:, 0] * (np.sign(lean) or 1), 0, 1)  # the side it blows on lies flatter

    def top(x, y):
        u = (x - a) / wx
        return h * (1 + (.42 if corners > 2 else .22) * fbm(x * 1.6 + sd, y * 1.6, 3, sd + 1) + .07 * fbm(x * 7, y * 7, 3, sd + 2) + 1.3 * lean * u - .12 * u * u)
    H = np.maximum(top(X, Y), .035)
    rz = np.minimum(H * .55, .055) * (1 + .7 * wind)
    rx = np.minimum(rz * (.9 + 2.2 * wind), w * .55)
    crust = [.008 * fbm(X * 5 + sd, Y * 5 + 3 * k_, 4, sd + 20 + k_) for k_ in range(5)]  # it fell in layers
    rows = [(-.030 - gone, np.full(n, -.022)), (-.002 - gone, np.full(n, -.004)), (np.minimum(hang, -gone + .004), H * .06), (hang * .7 - gone * .3 + crust[0], H * .16), (hang + crust[1], H * .30)]
    rows += [(hang - .003 + crust[2], np.maximum(H * .33, (H - rz) * .72)), (hang - .008 + crust[3], np.maximum(H * .36, H - rz))]
    rows += [(hang - .008 + crust[3] * math.cos(f) - rx * (1 - math.cos(f)), H - rz * (1 - math.sin(f))) for f in np.linspace(.18, math.pi / 2, 9)]
    rows = [(np.broadcast_to(o, (n,)), e) for o, e in rows]
    P = [np.stack([X + np.where(o > 0, N[:, 0] * o, -S[:, 0] * o), Y + np.where(o > 0, N[:, 1] * o, -S[:, 1] * o), z + e], -1) for o, e in rows]
    last = P[-1]
    sx, sy = np.clip(last[:, 0], a - max(wx - w, 0), a + max(wx - w, 0)), np.clip(last[:, 1], b - max(wy - w, 0), b + max(wy - w, 0))
    m = max(8, int(w / step))
    for f in np.linspace(0, 1, m + 1)[1:]:
        x, y = last[:, 0] * (1 - f) + sx * f, last[:, 1] * (1 - f) + sy * f
        e = np.maximum(top(x, y), .035)
        P.append(np.stack([x, y, z + e + (last[:, 2] - z - H) * (1 - f) ** 2 + .035 * h * (1 - (1 - f) ** 2)], -1))
    G = np.stack(P)  # rings from the edge inwards
    r = len(P)
    i, j = np.meshgrid(np.arange(r - 1), np.arange(n), indexing="ij")
    i, j, l = i.ravel(), j.ravel(), (j.ravel() + 1) % n
    F = np.stack([i * n + j, i * n + l, (i + 1) * n + l, (i + 1) * n + j], -1)
    return mesh("snowcap", G.reshape(-1, 3), F, snowy("snow"), np.tile(SNOW, (r * n, 1)), group=group)


def bird(done=True):
    """Whittled on long watches."""
    w = plain("whittled", "#94714a", .7, vary=.35, scale=26, bump=.7, dist=.004)
    lump((0, 0, .062), (.076, .044, .046), w, .05 if done else .10, sub=4, rot=(0, -18, 0), freq=2.2)
    lump((.066, 0, .112), (.032, .029, .030), w, .05 if done else .12, sub=4)
    if done: lathe([(.013, 0), (.009, .016), (0, .036)], w, (.092, 0, .112), n=7, tilt=(0, 92, 0), soft=False)
    plank((-.045, 0, .052), (-.165, 0, .030), .050, .010 if done else .024, mat=w)
    if done:
        for s_ in (-1, 1): lump((-.012, s_ * .036, .070), (.056, .012, .026), w, .06, sub=3, rot=(0, -10, s_ * 5))
    lump((0, 0, .012), (.060, .044, .020), w, .05, sub=3)


def crop_of(cam, size, x0, x1, y0, y1, z0, z1, pad=.012):
    """Which part of the page a box in the scene fills: so that a piece in CROPS never cuts off what it is there to show."""
    f = size[0] / 2 / math.tan(math.radians(cam["fov"] / 2))
    a = math.radians(cam["yaw"])
    us, vs = [], []
    for x in (x0, x1):
        for y in (y0, y1):
            for z in (z0, z1):
                X, Y = x - cam["at"][0], y - cam["at"][1]
                X, Y = X * math.cos(a) - Y * math.sin(a), X * math.sin(a) + Y * math.cos(a)
                us.append(.5 + f * X / Y / size[0])
                vs.append(1 - cam["horizon"] - f * (z - cam["at"][2]) / Y / size[1])
    r = (min(us) - pad, min(vs) - pad * size[0] / size[1] * .6, max(us) + pad, max(vs) + pad * size[0] / size[1] * .6)
    return tuple(round(min(1.0, max(0.0, v)), 4) for v in r)


# ------------------------------------------------------------------ things that lie about a camp
def log(p, q, r=.14, sd=None, bark="#4a3a2d", group=None, cut=True, sawn="#a98a5c", root=None):
    """A length of trunk: furrowed bark, sawn ends with their rings. root: it still stands; so far above p the ground begins, and there it spreads."""
    sd = R.randrange(9999) if sd is None else sd
    p, q = Vector(p), Vector(q)
    L = (q - p).length
    n, k = 120, max(8, int(L / .012))
    A, T = np.meshgrid(np.arange(n) / n * 2 * np.pi, np.linspace(0, L, k))
    n1 = max(6, int(2 * np.pi * r / .045))
    a1, a2, who = cells(A / 6.2832 * n1 + .5 * vnoise(np.cos(A) * 2, T * 4, sd), T / .075, sd, n1)
    b1, b2, wh2 = cells(A / 6.2832 * n1 * 2, T / .034, sd + 3, n1 * 2)
    fur = smooth(.02, .26, a2 - a1) * (.72 + .28 * smooth(.02, .22, b2 - b1))
    tone = .55 + .6 * who + .3 * (wh2 - .5)
    knot = np.zeros_like(A)
    for _ in range(int(L * 3) + 1):
        ka, kt = R.uniform(.4, 5.9), R.uniform(0, L)
        knot += np.exp(-(((A - ka) * r / .035) ** 2 + ((T - kt) / .04) ** 2))
    rr = r * (1 + .05 * fbm(np.cos(A) * .9 + sd, np.sin(A) * .9 + T * .8, 3, sd + 1)) * (1 + .055 * (fur - .6) + .05 * (who - .5) * fur + .012 * fbm(A * 4, T * 22, 3, sd + 2) + .10 * knot)
    if root is not None:  # roots: a few strong ones, with hollows between
        h = np.maximum(T - root, 0) / r
        toes = .5 + .5 * np.cos(A * 5 + 1.3 * np.sin(A * 2 + sd) + sd)
        rr = rr * (1 + np.exp(-h / .75) * (.30 + .62 * toes ** 1.6) + .16 * np.exp(-h / 2.6))
    V = np.stack([rr * np.cos(A), rr * np.sin(A), T], -1).reshape(-1, 3)
    i = np.arange((k - 1) * n)
    a, c = np.divmod(i, n)
    F = np.stack([a * n + c, a * n + (c + 1) % n, (a + 1) * n + (c + 1) % n, (a + 1) * n + c], -1)
    b = np.array(hexc(bark))
    col = b * (.28 + .95 * fur.reshape(-1, 1) * tone.reshape(-1, 1)) * (1 + .35 * fbm(A * 2, T * 3, 4, sd + 4).reshape(-1, 1))
    moss = smooth(.15, .5, fbm(A * 1.5, T * 2.5, 4, sd + 6)).reshape(-1, 1) * .4
    col = col * (1 - moss) + np.array(hexc('#5d6350')) * moss
    if root is not None:  # snow the wind has thrown against it
        wind = .5 + .5 * np.cos(A - 3.9)
        lie = smooth(.35, .75, wind * .75 + .45 * fbm(A * 1.6, T * 1.4, 4, sd + 9) + .75 * np.exp(-np.maximum(T - root, 0) / .22) - .10 * np.clip(T - root, 0, 9) ** .5) * (.45 + .55 * fur) * np.exp(-np.maximum(T - root - .4, 0) / 1.6)
        col = col * (1 - lie.reshape(-1, 1)) + SNOW * lie.reshape(-1, 1)
    o = mesh("log", V, F, painted("bark2", grain=70, bump=.7, dist=.01), np.clip(col, 0, 1), group=group)
    M = Matrix.Translation(p) @ frame_of(q - p).to_4x4()
    o.matrix_world = M
    out = [o]
    if cut:
        for end in (0, L):
            g, h = np.meshgrid(np.arange(n) / n * 2 * np.pi, np.linspace(0, 1, 14))
            rim = rr[0 if end == 0 else -1]
            rad = h * rim[None]
            Vv = np.stack([rad * np.cos(g), rad * np.sin(g), np.full_like(g, end) + .003 * vnoise(g * 3, h * 20, sd)], -1).reshape(-1, 3)
            j = np.arange(13 * n)
            a, c = np.divmod(j, n)
            Ff = np.stack([a * n + c, a * n + (c + 1) % n, (a + 1) * n + (c + 1) % n, (a + 1) * n + c], -1)
            rings = .5 + .5 * np.sin(rad / r * 55 + 3 * fbm(g, h * 3, 2, sd + 8))
            col = np.array(hexc(sawn)) * (.55 + .4 * rings.reshape(-1, 1)) * (1 - .55 * (h.reshape(-1, 1) > .93))
            e = mesh("cut", Vv, Ff if end else Ff[:, ::-1], painted("sawn", grain=120, bump=.3), np.clip(col, 0, 1), group=group)
            e.matrix_world = M
            out.append(e)
    return out


def heaped(x, y, r, floor, h=.17, wide=.42, sd=1, wind=2.4):
    """Snow heaped round the foot of what stands in it. floor: the height of the ground there, for any x and y."""
    n, m = 90, 26
    A, S = np.meshgrid(np.linspace(0, 2 * np.pi, n), np.linspace(0, 1, m))
    out = r * .55 + (wide * (1.1 + .35 * np.cos(A - wind) + .18 * fbm(np.cos(A) * 1.4 + sd, np.sin(A) * 1.4, 3, sd))) * S
    X, Y = x + out * np.cos(A), y + out * np.sin(A)
    up = h * (.72 + .45 * np.cos(A - wind) + .25 * fbm(np.cos(A) * 2 + sd, np.sin(A) * 2 + S * 2, 3, sd + 1)) * (1 - smooth(0, 1, S)) - .03 * S ** 3
    return mesh("heaped", np.stack([X, Y, floor(X, Y) + up], -1).reshape(-1, 3), grid_faces(n, m), snowy("snow"), np.tile(SNOW, (n * m, 1)))


def split_log(p, q, r=.09, sd=None, group=None):
    """A quarter of firewood: two raw faces, one of bark."""
    sd = R.randrange(9999) if sd is None else sd
    p, q = Vector(p), Vector(q)
    L = (q - p).length
    a = np.radians(np.array([-48, -30, -10, 10, 30, 48]))
    prof = [(0, 0)] + [(r * math.cos(t), r * math.sin(t)) for t in a]
    n, k = len(prof), 9
    V, C = [], []
    for j in range(k):
        t = j / (k - 1)
        for i, (x, y) in enumerate(prof):
            w = .05 * r * vnoise(i * 1.7 + sd, t * 4, sd)
            V.append((x + w - r * .55, y + .05 * r * vnoise(i * 2.3, t * 5 + 9, sd), t * L))
            C.append(hexc("#4a3a2d") if i > 1 and i < n - 1 else hexc("#a98058"))
    F = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(k - 1) for i in range(n)]
    me = bpy.data.meshes.new("split")
    me.from_pydata(V, [], F + [tuple(range(n))[::-1], tuple((k - 1) * n + i for i in range(n))])
    at = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    tone = .65 + .6 * R.random()
    at.data.foreach_set("color", np.array([(*[c * tone for c in x], 1) for x in C], np.float32).ravel())
    me.materials.append(painted("split", grain=90, bump=.6, dist=.006))
    o = bpy.data.objects.new("split", me)
    o.matrix_world = Matrix.Translation(p) @ frame_of(q - p).to_4x4() @ Matrix.Rotation(R.uniform(0, 6.28), 4, "Z")
    return put(o, group)


def barrel(at, h=.86, r=.30, tilt=(0, 0, 0), lid=True, scale=1.0):
    n = 19
    with made() as it:
        w = wood("stave", "#22170e", "#46311f", "#6d5034", along=2, rough=.75)
        zs = np.linspace(0, h, 15)
        for i in range(n):
            a0, a1 = (i + .02) / n * 2 * math.pi, (i + .98) / n * 2 * math.pi
            V, F = [], []
            j_ = R.uniform(-.004, .004)
            for z in zs:
                rr = r * (.86 + .14 * math.sin(math.pi * (z / h * .86 + .07))) + j_
                for a, d in ((a0, 0), ((a0 * 2 + a1) / 3, .004), ((a0 + 2 * a1) / 3, .004), (a1, 0), (a1, -.03), (a0, -.03)):
                    V.append(((rr + d) * math.cos(a), (rr + d) * math.sin(a), z + (R.uniform(-.003, .003) if z in (0, h) else 0)))
            for j in range(len(zs) - 1):
                for k in range(6):
                    F.append((j * 6 + k, j * 6 + (k + 1) % 6, (j + 1) * 6 + (k + 1) % 6, (j + 1) * 6 + k))
            F += [tuple(range(6))[::-1], tuple((len(zs) - 1) * 6 + k for k in range(6))]
            me = bpy.data.meshes.new("stave")
            me.from_pydata(V, [], F)
            me.materials.append(w)
            put(bpy.data.objects.new("stave", me))
        for z in (.10, .24, .62, .76):
            z *= h / .86
            rr = r * (.86 + .14 * math.sin(math.pi * (z / h * .86 + .07))) + .006
            lathe([(rr, z - .018), (rr + .004, z - .018), (rr + .004, z + .018), (rr, z + .018)], iron(), n=48)
        if lid:
            for k in range(4):
                y = (-1.5 + k) * r * .42
                hw = math.sqrt(max(.001, (r * .84) ** 2 - y * y))
                plank((-hw, y, h - .045), (hw, y, h - .045), r * .41, .02, mat=w)
    return turn(it, at, tilt, scale)


def crate(at, s=(.62, .44, .40), rot=0.0, lid=True, slat=.095, tilt=(0, 0)):
    X, Y, Z = s
    m = wood("cratewood", "#2b1d11", "#5a4128", "#8a6a43", along=2, rough=.85)
    with made() as it:
        nz = max(2, int(Z / slat))
        for k in range(nz):
            z = (k + .5) * Z / nz
            for sy in (-1, 1): plank((-X / 2, sy * Y / 2, z), (X / 2, sy * Y / 2, z), Z / nz - .008, .016, up=(0, sy, 0), mat=m)
            for sx in (-1, 1): plank((sx * X / 2, -Y / 2, z), (sx * X / 2, Y / 2, z), Z / nz - .008, .016, up=(sx, 0, 0), mat=m)
        for sx in (-1, 1):
            for sy in (-1, 1): beam((sx * (X / 2 - .02), sy * (Y / 2 + .012), 0), (sx * (X / 2 - .02), sy * (Y / 2 + .012), Z), .055, .022, m, rough=.002)
        ny = max(2, int(Y / slat))
        if lid:
            for k in range(ny): plank((-X / 2 - .01, -Y / 2 + (k + .5) * Y / ny, Z + .008), (X / 2 + .01, -Y / 2 + (k + .5) * Y / ny, Z + .008), Y / ny - .007, .018, mat=m)
        for k in range(ny): plank((-X / 2, -Y / 2 + (k + .5) * Y / ny, .012), (X / 2, -Y / 2 + (k + .5) * Y / ny, .012), Y / ny - .006, .016, mat=m)
    return turn(it, at, (tilt[0], tilt[1], math.degrees(rot)))


def sack(at, s=(.26, .20, .30), rot=0.0, tie=True, col="#8b7a5c", lean=(0, 0)):
    m = cloth("sacking" + col, col, "#5c4b33", through=0)
    with made() as it:
        lump((0, 0, s[2] * .92), (s[0], s[1], s[2]), m, rough=.13, sub=5, freq=1.4, flat=.35)
        if tie:
            lathe([(s[0] * .50, s[2] * 1.62), (s[0] * .26, s[2] * 1.80), (s[0] * .16, s[2] * 1.90), (s[0] * .30, s[2] * 2.08), (s[0] * .42, s[2] * 2.18), (s[0] * .30, s[2] * 2.16), (.01, s[2] * 1.98)], m, wob=.35, n=28)
            lathe([(s[0] * .17, s[2] * 1.86), (s[0] * .21, s[2] * 1.89), (s[0] * .17, s[2] * 1.92)], plain("hemp", "#6d5a3c", .95, vary=.35, scale=90, bump=.8), n=20)
    return turn(it, at, (lean[0], lean[1], math.degrees(rot)))


def lantern(at, scale=1.0, lit="lantern", tilt=(0, 0, 0), hook=0.0):
    """Four panes in an iron frame, a stub of candle inside. Its flame is the page's own."""
    with made() as it:
        I = iron()
        s, h = .062, .19
        lathe([(0, 0), (.085, 0), (.088, .012), (.075, .02), (0, .02)], I, n=4, soft=False)
        for sx in (-1, 1):
            for sy in (-1, 1): beam((sx * s, sy * s, .015), (sx * s, sy * s, h), .010, .010, I, rough=0)
        for z in (.02, h):
            for a, b in (((-s, -s), (s, -s)), ((s, -s), (s, s)), ((s, s), (-s, s)), ((-s, s), (-s, -s))): beam((*a, z), (*b, z), .011, .011, I, rough=0)
        lathe([(.098, h), (.094, h + .012), (.045, h + .062), (.030, h + .066), (.030, h + .088), (.018, h + .098), (0, h + .10)], I, n=4, soft=False)
        tube([(-.05, 0, h + .085), (-.045, 0, h + .15), (0, 0, h + .175), (.045, 0, h + .15), (.05, 0, h + .085)], .0045, I, 6)
        lathe([(0, .02), (.021, .02), (.022, .065), (.018, .075), (0, .072)], plain("tallow", "#cbbb93", .5, vary=.1), n=20)
        if hook: tube([(0, 0, h + .175), (0, 0, h + .175 + hook)], .0035, I, 6)
    for o in it:
        if o.name.startswith("lathe") and abs(o.rotation_euler.z) < 1e-6 and len(o.data.vertices) <= 40:
            o.rotation_euler.z = math.pi / 4
    bpy.context.view_layer.update()
    turn(it, at, tilt, scale)
    c = Vector(at) + Euler([math.radians(x) for x in tilt]).to_matrix() @ Vector((0, 0, .095 * scale))
    FLAMES.append({"group": lit, "at": tuple(c), "size": .036 * scale, "kind": "candle"})
    return it


FLAMES = []  # where the page has to draw a flame: group, place, size
OPENINGS = []  # windows and doors of a room: where daylight gets in


def sledge(at, rot=0.0, L=1.9, W=.62, load=None):
    m = wood("ash", "#2e2216", "#5c4830", "#8d7450", along=2, rough=.75)
    with made() as it:
        for s in (-1, 1):
            y = s * W / 2
            tube([(-L / 2, y, .035), (-L * .2, y, .02), (L * .28, y, .02), (L * .43, y, .075), (L * .52, y * .93, .21), (L * .51, y * .85, .33), (L * .46, y * .8, .37)], .024, m, 10)
            for x in np.linspace(-L * .40, L * .30, 4):
                beam((x, y, .03), (x, y * .94, .235), .038, .032, m)
            beam((-L * .47, y * .94, .25), (L * .44, y * .86, .30), .042, .036, m)
        for x in np.linspace(-L * .40, L * .30, 4): beam((x, -W * .5, .225), (x, W * .5, .225), .045, .035, m)
        for k in range(6):
            y = (k - 2.5) * W / 6.2
            plank((-L * .46, y, .275), (L * .36, y, .292), .085, .018, mat=m)
        rope((L * .50, -W * .40, .33), (L * .50, W * .40, .33), .010, .22)
    out = list(it)
    if load:
        with made() as more:
            load()
        out += more
    return turn(out, at, (0, 0, math.degrees(rot)))


def cup(at, r=.040, h=.075, fill="#2a1a0e", mat=None, rot=0.0):
    m = mat or iron("tin", "#5b5a56", "#6b5138", .45)
    with made() as it:
        lathe([(0, 0), (r * .92, 0), (r, .004), (r, h), (r + .003, h + .002), (r - .004, h), (r - .005, .006), (0, .005)], m, n=36)
        lathe([(0, h * .80), (r - .005, h * .80)], plain("brew" + fill, fill, .08, vary=.1, bump=0), n=30)
        tube([(r, 0, h * .85), (r + .026, 0, h * .80), (r + .028, 0, h * .42), (r, 0, h * .25)], .0036, m, 6)
    return turn(it, at, (0, 0, math.degrees(rot)))


def bowl(at, r=.085, fill="#6b4626"):
    m = wood("bowl", "#2f1e11", "#5b3d22", "#7d5a36", along=0, rough=.55, wear=.1)
    with made() as it:
        lathe([(0, 0), (r * .45, 0), (r * .5, .008), (r * .86, .034), (r, .062), (r - .006, .064), (r * .80, .036), (r * .4, .012), (0, .010)], m, n=44)
        if fill: lathe([(0, .044), (r * .85, .044)], plain("stew", fill, .25, vary=.5, scale=60, bump=.6), n=30)
    return turn(it, at)


def blanket(P, mat=None, thick=.018, group=None):
    o = sheet(P, mat or cloth("wool", "#5c4a3e", "#3c2f28", through=0), group=group, sub=1)
    s = o.modifiers.new("t", "SOLIDIFY")
    s.thickness = thick
    return o


def icicles(p, q, n, length=(.06, .32), sd=1):
    """Along an eave from p to q."""
    rr = random.Random(sd)
    if "ice" not in MATS:
        k = Nodes("ice")
        k.b.inputs["Base Color"].default_value = (.80, .88, .95, 1)
        k.b.inputs["Roughness"].default_value = .12
        k.b.inputs["Transmission Weight"].default_value = .55
        k.b.inputs["IOR"].default_value = 1.31
        MATS["ice"] = k.m
    out = []
    p, q = Vector(p), Vector(q)
    for _ in range(n):
        t = rr.random()
        c = p.lerp(q, t)
        L = rr.uniform(*length) * (.55 + .9 * abs(math.sin(t * 9 + sd)))
        r = .008 + L * .045
        prof = [(max(.0008, r * (1 - k / 8) ** .85 * (1 + .12 * rr.uniform(-1, 1))), -k / 8 * L) for k in range(9)][::-1]
        out.append(lathe(prof, MATS["ice"], c, n=10, tilt=(rr.uniform(-2, 2), rr.uniform(-2, 2), 0), group="ice"))
    return out
