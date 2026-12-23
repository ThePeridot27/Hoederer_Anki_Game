"""A trial, not part of the game: how far a battle figure can be built from code. A stand-in, nobody's character.

    MPFB_DATA=.../mpfb2/src/mpfb/data python tools/art/trials/figure.py OUT stills|anim [samples]

Body, face shapes and skeleton come from the MakeHuman/MPFB data (CC0, not kept here). Clothes are cut from the body and
moved outwards, hair is strands, the cloak and the coat's tails are simulated cloth. Poses are given as directions for
the bones (POSES), and `play` moves between them. Known faults: the cloak flies too high and crosses in front of him
after the lunge; the head bends too far back when he is hit; plain gloves, belt and sword.
"""
import sys, os, json, gzip, math, random
sys.argv = [sys.argv[0]] + sys.argv[1:]
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT, WHAT = sys.argv[1], sys.argv[2].split(",")
SAMPLES = int(sys.argv[3]) if len(sys.argv) > 3 else 40
sys.argv = ["x", "/tmp/figdummy"]
import table as T
from table import bpy, bmesh, Vector, simple, srgb, tube, lathe, scene, link, STEEL, IRON, BRASS, LEATHER, CORD
from mathutils import Matrix, Quaternion
import numpy as np
D = os.environ["MPFB_DATA"].rstrip("/") + "/"  # src/mpfb/data of github.com/makehumancommunity/mpfb2 (CC0)
V3 = lambda *a: Vector(a)

# ---------------------------------------------------------------- the body
verts, uvs, faces, group = [], [], [], None
for ln in open(D + "3dobjs/base.obj"):
    p = ln.split()
    if not p: continue
    if p[0] == "v": verts.append([float(x) for x in p[1:4]])
    elif p[0] == "vt": uvs.append([float(x) for x in p[1:3]])
    elif p[0] == "g": group = p[1]
    elif p[0] == "f":
        q = [x.split("/") for x in p[1:]]
        faces.append((group, [int(x[0]) - 1 for x in q], [int(x[1]) - 1 if len(x) > 1 and x[1] else 0 for x in q]))
co = np.array(verts)
def target(name, w):
    with gzip.open(D + "targets/" + name + ".target.gz", "rt") as f:
        for ln in f:
            if ln[0] == "#" or not ln.strip(): continue
            i, x, y, z = ln.split()
            co[int(i)] += w * np.array([float(x), float(y), float(z)])
for r, w in (("caucasian", .55), ("asian", .30), ("african", .15)): target("macrodetails/%s-male-young" % r, w)
target("macrodetails/universal-male-young-averagemuscle-averageweight", .45)
target("macrodetails/universal-male-young-maxmuscle-averageweight", .55)
target("macrodetails/proportions/male-young-averagemuscle-averageweight-idealproportions", .6)
for n, w in (("chin/chin-width-incr", .25), ("chin/chin-prominent-incr", .3), ("head/head-fat-decr", .5), ("nose/nose-base-up", .15), ("cheek/l-cheek-bones-incr", .5), ("cheek/r-cheek-bones-incr", .5)): target(n, w)
P = np.stack([co[:, 0], -co[:, 2], co[:, 1]], 1) * 0.1  # metres, z up, facing -y
P[:, 2] -= P[:13380, 2].min()
LIFT = -(np.stack([co[:, 0], -co[:, 2], co[:, 1]], 1)[:13380, 2].min() * 0.1)
groups = json.load(open(D + "mesh_metadata/basemesh_vertex_groups.json"))
def members(name): return [i for a, b in groups[name] for i in range(a, b + 1)]

# ---------------------------------------------------------------- the skeleton
rig = json.load(open(D + "rigs/standard/rig.default.json")); rig = rig.get("bones", rig)
arm = bpy.data.armatures.new("rig"); rigob = bpy.data.objects.new("rig", arm); scene.collection.objects.link(rigob)
bpy.context.view_layer.objects.active = rigob
bpy.ops.object.mode_set(mode="EDIT")
def where(s):
    if s["strategy"] == "CUBE": return Vector(P[members(s["cube_name"])].mean(0))
    if s["strategy"] == "VERTEX": return Vector(P[s["vertex_index"]])
    if s["strategy"] == "MEAN": return Vector(P[s["vertex_indices"]].mean(0))
    return Vector(s["default_position"]) + V3(0, 0, LIFT)
for n, b in rig.items():
    e = arm.edit_bones.new(n); e.head, e.tail, e.roll = where(b["head"]), where(b["tail"]), b.get("roll", 0)
for n, b in rig.items():
    if b.get("parent"): arm.edit_bones[n].parent = arm.edit_bones[b["parent"]]
bpy.ops.object.mode_set(mode="OBJECT")
W = json.load(open(D + "rigs/standard/weights.default.json"))["weights"]
of = {}
for b, l in W.items():
    for i, w in l: of.setdefault(i, []).append((b, w))

def skinned(name, idx_faces, mat, push=0.0, uv=False, extra=None, thick=0, sub=1, smooth=0):
    """Some of the mesh as a thing of its own, moved out along its normals and tied to the bones."""
    used = sorted({i for _, f, _ in idx_faces for i in f}); new = {o: k for k, o in enumerate(used)}
    pts = P[used].copy()
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in pts], [], [[new[i] for i in f] for _, f, _ in idx_faces]); me.update()
    if uv:
        lay = me.uv_layers.new(name="uv"); k = 0
        for _, f, t in idx_faces:
            for j in t: lay.data[k].uv = uvs[j]; k += 1
    if push or extra:
        nrm = np.array([v.normal[:] for v in me.vertices])
        for k, v in enumerate(me.vertices): v.co += Vector(nrm[k] * (push + (extra(pts[k], nrm[k]) if extra else 0)))
    ob = link(me, name, mat)
    vg = {}
    for k, o in enumerate(used):
        for b, w in of.get(o, []):
            if b not in vg: vg[b] = ob.vertex_groups.new(name=b)
            vg[b].add([k], w, "REPLACE")
    if smooth:
        m = ob.modifiers.new("sm", "SMOOTH"); m.factor, m.iterations = .5, smooth
    m = ob.modifiers.new("rig", "ARMATURE"); m.object = rigob; m.use_deform_preserve_volume = True
    if thick:
        m = ob.modifiers.new("t", "SOLIDIFY"); m.thickness, m.offset = thick, 1
    m = ob.modifiers.new("s", "SUBSURF"); m.levels = 0; m.render_levels = sub
    return ob

# ---------------------------------------------------------------- materials
SHIRT = simple("shirt", srgb("#5b5346"), rough=.95, noise_scale=60, vary=.25, bump=.35)
TROUSER = simple("trouser", srgb("#2f2a26"), rough=.95, noise_scale=70, vary=.3, bump=.35)
COAT = simple("coat", srgb("#3a1a14"), rough=.7, noise_scale=30, vary=.35, bump=.35)
BOOT = simple("boot", srgb("#2a1a11"), rough=.5, noise_scale=25, vary=.35, bump=.3)
CLOAK = simple("cloak", srgb("#3c4138"), rough=1, noise_scale=45, vary=.3, bump=.4)
FUR = simple("fur", srgb("#5b4a38"), rough=1, noise_scale=80, vary=.4, bump=.9)
def skin():
    m = bpy.data.materials.new("skin"); m.use_nodes = True; t = m.node_tree; b = t.nodes["Principled BSDF"]
    b.inputs["Subsurface Weight"].default_value = .22; b.inputs["Subsurface Radius"].default_value = (.012, .005, .003); b.inputs["Roughness"].default_value = .52
    n = t.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 38; n.inputs["Detail"].default_value = 6
    r = t.nodes.new("ShaderNodeValToRGB"); r.color_ramp.elements[0].color = (*srgb("#a8745a"), 1); r.color_ramp.elements[1].color = (*srgb("#d3a184"), 1); r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = .3, .7
    t.links.new(n.outputs[0], r.inputs[0]); last = r.outputs[0]
    for f, c, k in (("mpfb_lips.jpg", "#9a4f45", .75), ("mpfb_eyelids.jpg", "#8d5c4b", .5)):
        im = t.nodes.new("ShaderNodeTexImage"); im.image = bpy.data.images.load(D + "textures/" + f); im.image.colorspace_settings.name = "Non-Color"
        mul = t.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = k
        mx = t.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs[7].default_value = (*srgb(c), 1)
        t.links.new(im.outputs[0], mul.inputs[0]); t.links.new(mul.outputs[0], mx.inputs[0]); t.links.new(last, mx.inputs[6]); last = mx.outputs[2]
    t.links.new(last, b.inputs["Base Color"])
    bp = t.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = .12; bp.inputs["Distance"].default_value = .002
    n2 = t.nodes.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = 420; t.links.new(n2.outputs[0], bp.inputs["Height"]); t.links.new(bp.outputs[0], b.inputs["Normal"])
    return m
SKIN = skin()
def flat(name, col, rough=.3, coat=0): return simple(name, srgb(col), rough=rough, vary=.05, bump=0, coat=coat)

# ---------------------------------------------------------------- dressing him
BODY = [f for f in faces if f[0] == "body"]
zc = lambda f: P[f[1]][:, 2].mean(); xc = lambda f: abs(P[f[1]][:, 0].mean())
def bone_of(i): return max(of.get(i, [("", 0)]), key=lambda x: x[1])[0]
def on(f, *names): return any(any(bone_of(i).startswith(n) for n in names) for i in f[1])
HEADZ = P[members("joint-neck")][:, 2].mean() if "joint-neck" in groups else 1.5
head = [f for f in BODY if on(f, "head", "neck", "jaw", "special", "oris", "levator", "orbicularis", "oculi", "risorius", "temporalis", "tongue") ]
KNEE = P[members("joint-l-knee")][:, 2].mean(); HIP = P[members("joint-l-upper-leg")][:, 2].mean(); NECK = P[members("joint-spine-1")][:, 2].mean() if "joint-spine-1" in groups else HEADZ
hands = [f for f in BODY if on(f, "wrist", "finger", "metacarpal")]
feet = [f for f in BODY if on(f, "foot", "toe") or (zc(f) < KNEE * .84 and on(f, "lowerleg"))]
tights = [f for f in faces if f[0] == "helper-tights"]
arms = lambda f: on(f, "upperarm", "lowerarm", "shoulder01", "wrist")
top = max(P[i][2] for _, f, _ in tights for i in f)
skinned("head", head, SKIN, uv=True, sub=2)
skinned("gloves", hands, LEATHER, push=.0025, sub=1)
skinned("boots", feet, BOOT, push=.017, extra=lambda p, n: .010 * max(0, (p[2] - KNEE * .72) / (KNEE * .12)) + .004 * T.noise.noise(Vector(p) * 16), thick=0, sub=1, smooth=4); _b = bpy.data.objects["boots"]; _m = _b.modifiers.new("t", "SOLIDIFY"); _m.thickness, _m.offset = .016, -1; _m = _b.modifiers.new("one", "REMESH"); _m.mode, _m.voxel_size, _m.use_smooth_shade = "VOXEL", .0085, True; _m = _b.modifiers.new("sm2", "SMOOTH"); _m.factor, _m.iterations = .5, 14
fold = lambda s, a: (lambda p, n: a * (T.noise.noise(Vector(p) * s) + .6 * T.noise.noise(Vector(p) * s * 2.3)))
skinned("shirt", [f for f in tights if zc(f) > HIP - .05], SHIRT, push=.010, extra=fold(13, .010), thick=.003, sub=2)
skinned("trousers", [f for f in tights if KNEE * .66 < zc(f) < HIP + .06], TROUSER, push=.012, extra=fold(11, .013), thick=.003, sub=2)
torso = [f for f in tights if zc(f) > HIP + .085 and not on(f, "upperarm02", "lowerarm", "wrist") and xc(f) < .19]
skinned("jack", torso, COAT, push=.024, thick=.008, sub=2, smooth=2)
skirt = [f for f in faces if f[0] == "helper-skirt" and zc(f) > KNEE + .10]
skinned("skirt", skirt, COAT, push=.020, extra=lambda p, n: .016 * math.sin(math.atan2(p[1], p[0]) * 11) * max(0, min(1, (HIP + .06 - p[2]) / .22)) + .012 * T.noise.noise(Vector(p) * 9), thick=.006, sub=2); SK = bpy.data.objects["skirt"]; print("skirt from", max(P[i][2] for _, f, _ in skirt for i in f), "waist", HIP + .10)
EYES = []
for s in ("l", "r"):
    q = P[members("helper-%s-eye" % s)]; c = q.mean(0); rad = (q[:, 0].max() - q[:, 0].min()) / 2; c[1] = q[:, 1].min() + rad
    prof = lambda a, b, n: [(rad * math.sin(math.radians(x)) , rad * math.cos(math.radians(x))) for x in np.linspace(a, b, n)]
    for a, b, m in ((0, 11, flat("pupil", "#040404", .05, 1)), (11, 29, flat("iris", "#46583f", .1, 1)), (29, 32, flat("limbus", "#1d211c", .1, 1)), (32, 150, flat("white", "#b9aea4", .12, 1))):
        EYES.append(lathe("eye", prof(a, b, 12), m, Vector(c), 48, tilt=(math.pi / 2, 0, 0)))
def pinned(objs, bone):
    """Hard things that ride on one bone, modelled where they sit in the rest pose."""
    bpy.context.view_layer.update()
    inv = (rigob.matrix_world @ rigob.pose.bones[bone].matrix @ Matrix.Translation((0, rigob.data.bones[bone].length, 0))).inverted()
    for o in objs: o.parent, o.parent_type, o.parent_bone, o.matrix_parent_inverse = rigob, "BONE", bone, inv

pinned(EYES, "head")
# belt, buckle, studs, shoulder plates
waist = HIP + .10
ring = [P[i] for _, f, _ in torso for i in f if abs(P[i][2] - waist) < .035]
cx, cy = np.mean([p[0] for p in ring]), np.mean([p[1] for p in ring]); rx, ry = max(abs(p[0] - cx) for p in ring) + .040, max(abs(p[1] - cy) for p in ring) + .040
belt = [tube("belt", [V3(cx + rx * math.cos(a), cy + ry * math.sin(a), waist + z) for a in [2 * math.pi * k / 28 for k in range(28)]], .010, LEATHER, cyclic=True) for z in (-.013, .0, .013)]
belt.append(lathe("buckle", [(0, .012), (.026, .012), (.032, .004), (.032, 0)], BRASS, V3(cx, cy - ry - .006, waist), 6, tilt=(math.pi / 2, 0, 0)))
pinned(belt, "spine05" if "spine05" in rig else "root")
for s, n in ((1, "L"), (-1, "R")):
    j = P[members("joint-%s-shoulder" % n.lower())].mean(0); plates = []
    for k in range(3):
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=24, radius=1)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < .28 + .05 * k or v.co.z > 1.1], context="VERTS")
        me = bpy.data.meshes.new("plate"); bm.to_mesh(me); bm.free(); o = link(me, "plate", STEEL if k != 1 else IRON)
        m = o.modifiers.new("t", "SOLIDIFY"); m.thickness = .05
        o.scale = (.098 + .004 * k, .108 + .004 * k, .092); o.location = V3(j[0] + s * (.010 + .030 * k), j[1] + .004, j[2] - .020 - .036 * k); o.rotation_euler = (0, s * math.radians(28 + 17 * k), 0); plates.append(o)
    pinned(plates, "upperarm01." + n)

# hair, brows and stubble: strands
def strands(name, roots, length, bend, radius, col, n=9, seed=1):
    rr = random.Random(seed); cu = bpy.data.hair_curves.new(name); cu.add_curves([n] * len(roots)); pos, rad = [], []
    for p, nr in roots:
        L = length(p) * rr.uniform(.75, 1.15); q, d = Vector(p) - Vector(nr) * .001, Vector(nr)
        jit = V3(rr.uniform(-.35, .35), rr.uniform(-.35, .35), rr.uniform(-.2, .2))
        for k in range(n):
            pos += q[:]; rad.append(radius * (1 - .75 * k / (n - 1)))
            d = (d + (bend(p) + jit * .35) * (1.6 / n) * (1 + k * .55)).normalized(); q = q + d * (L / (n - 1))
    cu.position_data.foreach_set("vector", pos)
    ra = cu.attributes.get("radius") or cu.attributes.new("radius", "FLOAT", "POINT"); ra.data.foreach_set("value", rad)
    ob = bpy.data.objects.new(name, cu); scene.collection.objects.link(ob)
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; t.nodes.remove(t.nodes["Principled BSDF"])
    h = t.nodes.new("ShaderNodeBsdfHairPrincipled"); h.inputs["Color"].default_value = (*srgb(col), 1); h.inputs["Roughness"].default_value = .32; h.inputs["Random Roughness"].default_value = .4
    t.links.new(h.outputs[0], t.nodes["Material Output"].inputs[0]); cu.materials.append(m); pinned([ob], "head"); return ob
hv = sorted({i for _, f, _ in head for i in f}); hp = P[hv]; crown = hp[:, 2].max(); eyez = P[members("helper-l-eye")][:, 2].mean(); eyey = P[members("helper-l-eye")][:, 1].min(); backy = hp[hp[:, 2] > eyez][:, 1].max()
rr = random.Random(3); roots, brows, beard = [], [], []
tri = []
for _, f, _ in head:
    a = [Vector(P[i]) for i in f]
    for t in ([a[0], a[1], a[2]], [a[0], a[2], a[3]] if len(a) > 3 else None):
        if t: nr = (t[1] - t[0]).cross(t[2] - t[0]); tri.append((t, nr.length / 2, nr.normalized() if nr.length else V3(0, 0, 1)))
def scalp(p, n):
    front = (p.y - eyey) / (backy - eyey)  # 0 at the eyes, 1 at the back of the head
    line = crown - .040 - .012 * abs(p.x) / .06 if front < .20 else eyez + .028 if front < .42 else eyez - .055
    return p.z > line and (n.z > -.35 or front > .5) and not (abs(p.x) > .068 and p.z < eyez + .035 and .30 < front < .62)
def pick(test, per):
    out = []
    for t, area, nr in tri:
        for _ in range(int(area * per + rr.random())):
            u, v = rr.random(), rr.random()
            if u + v > 1: u, v = 1 - u, 1 - v
            p = t[0] + (t[1] - t[0]) * u + (t[2] - t[0]) * v
            if test(p, nr): out.append((p, nr))
    return out
roots = pick(scalp, 230000)
part = lambda p: V3(.55 if p.x > -.022 else -.7, .10 + .9 * min(1, max(0, (p.y - eyey) / .16)), -1.15 - 1.3 * (crown - p.z) / .1)
strands("hair", roots, lambda p: .040 + .042 * max(0, 1 - (crown - p.z) / .07), part, .00050, "#1d130d", n=10)
brow = pick(lambda p, n: n.y < -.3 and .012 < abs(p.x) < .052 and abs(p.z - (eyez + .0215 - .10 * max(0, abs(p.x) - .036) + .06 * min(0, abs(p.x) - .03))) < .0034 * min(1, (abs(p.x) - .010) / .010) * min(1, max(0, (.054 - abs(p.x)) / .018)), 520000)
strands("brows", brow, lambda p: .009, lambda p: V3(1.7 * (1 if p.x > 0 else -1), .35, .15), .00030, "#241811", n=5, seed=4)
chin = pick(lambda p, n: p.z < eyez - .062 and p.z > eyez - .125 and p.y < eyey + .085 and not (abs(p.x) < .024 and eyez - .083 < p.z < eyez - .068), 260000)
strands("stubble", chin, lambda p: .0035, lambda p: V3(0, -.1, -1), .00014, "#1d130d", n=3, seed=5)
print("strands", len(roots), len(brow), len(chin), flush=True)

# a sword, modelled along +y from the hand
def sword():
    L, w = .86, .024; vs, fs = [], []
    for i in range(25):
        t = i / 24; k = 1 - .30 * t - (max(0, t - .88) / .12) ** 1.6 * .70
        vs += [(-w * k, .085 + L * t, 0), (0, .085 + L * t, .0045 * k), (w * k, .085 + L * t, 0), (0, .085 + L * t, -.0045 * k)]
    for i in range(24):
        a = i * 4; fs += [(a + j, a + (j + 1) % 4, a + 4 + (j + 1) % 4, a + 4 + j) for j in range(4)]
    me = bpy.data.meshes.new("blade"); me.from_pydata(vs, [], fs + [(0, 1, 2, 3)]); me.update()
    out = [link(me, "blade", STEEL, smooth=False), tube("guard", [V3(-.115, .098, 0), V3(-.05, .084, 0), V3(0, .080, 0), V3(.05, .084, 0), V3(.115, .098, 0)], .0085, IRON, taper=[1.2, .9, 1.1, .9, 1.2]),
           tube("grip", [V3(0, .078, 0), V3(0, 0, 0), V3(0, -.100, 0)], .0135, LEATHER, taper=[.9, 1.05, .9]), lathe("pommel", [(0, 0), (.020, .006), (.026, .020), (.020, .034), (0, .040)], IRON, V3(0, -.098, 0), 24, tilt=(math.pi / 2, 0, 0))]
    root = bpy.data.objects.new("sword", None); scene.collection.objects.link(root)
    for o in out: o.parent = root
    return root
SWORD = sword()

# ---------------------------------------------------------------- posing: bones are told where to point
pb = rigob.pose.bones
def upd(): bpy.context.view_layer.update()
def aim(name, d, twist=0):
    """Turn a bone the shortest way so that it points along d (world), then twist it about itself."""
    upd(); b = pb[name]; m = b.matrix.copy(); y = (m.to_3x3() @ V3(0, 1, 0)).normalized(); q = y.rotation_difference(Vector(d).normalized())
    r = (Quaternion(Vector(d).normalized(), math.radians(twist)) @ q).to_matrix() @ m.to_3x3(); n = r.to_4x4(); n.translation = m.translation; b.matrix = n
def turn_by(name, axis, deg):
    upd(); b = pb[name]; m = b.matrix.copy(); r = Quaternion(Vector(axis), math.radians(deg)).to_matrix() @ m.to_3x3(); n = r.to_4x4(); n.translation = m.translation; b.matrix = n
def pose(p):
    for b in pb: b.matrix_basis = Matrix.Identity(4)
    upd(); root = pb["root"]; m = root.matrix.copy(); r = Quaternion(V3(0, 0, 1), math.radians(p["face"])).to_matrix() @ m.to_3x3(); n = r.to_4x4(); n.translation = m.translation + Vector(p.get("move", (0, 0, 0))); root.matrix = n
    for k, b in enumerate(("spine05", "spine04", "spine03", "spine02", "spine01")):
        turn_by(b, (0, 0, 1), p["twist"] / 5); turn_by(b, (0, 1, 0), p["lean"] / 5); turn_by(b, (1, 0, 0), p.get("side", 0) / 5)
    for s in "LR":
        a = p["arm" + s]; aim("clavicle." + s, Vector(a[3])) if len(a) > 3 else None
        for b in ("upperarm01.", "upperarm02."): aim(b + s, a[0])
        for b in ("lowerarm01.", "lowerarm02."): aim(b + s, a[1], a[2] / 2)
        aim("wrist." + s, a[4] if len(a) > 4 else a[1], 0)
        l = p["leg" + s]
        for b in ("upperleg01.", "upperleg02."): aim(b + s, l[0])
        for b in ("lowerleg01.", "lowerleg02."): aim(b + s, l[1])
        aim("foot." + s, l[2])
        for f in range(1, 6):
            for q in range(1, 4):
                n = "finger%d-%d.%s" % (f, q, s)
                if n in pb: pb[n].rotation_mode = "XYZ"; pb[n].rotation_euler = (math.radians((p["fist"] if f > 1 else p["fist"] * .45) * (1 if q < 3 else .8)), 0, 0)
    for b in ("neck01", "neck02", "neck03"): turn_by(b, (0, 0, 1), p["look"] / 5)
    turn_by("head", (0, 0, 1), p["look"] * .4); turn_by("head", (0, 1, 0), p.get("nod", 0))
    upd(); h = (pb["wrist.R"].matrix.translation + 0 * V3(0, 0, 0)); k = pb["finger3-1.R"].matrix.translation; k2 = pb["finger3-2.R"].matrix.translation
    grip = (k + k2) / 2 + Vector(p.get("grip", (0, 0, 0))); d = Vector(p["blade"]).normalized(); side = d.cross(Vector(p.get("edge", (0, 1, 0)))).normalized()
    SWORD.matrix_world = Matrix.Translation(grip) @ Matrix((side, d, side.cross(d))).transposed().to_4x4()
# he faces +x (to the reader's right), a little towards the reader
POSES = {
 "guard": dict(face=68, twist=14, lean=7, look=8, nod=2, fist=62, armR=[(.30, -.55, -.72), (.80, .05, .42), 60], armL=[(.42, .42, -.62), (.78, -.28, .10), -40], legR=[(-.30, -.16, -1), (-.42, -.05, -1), (.55, -.60, -.42)], legL=[(.52, .18, -1), (.10, .06, -1), (.94, -.10, -.36)], blade=(.52, -.12, .84), edge=(.8, 0, -.5), move=(0, 0, -.055)),
}

# ---------------------------------------------------------------- light, camera
def look(centre, wide, high, px, yaw=0, tilt=8):
    scene.render.engine = "CYCLES"; c = scene.cycles; c.samples, c.use_denoising, c.denoiser = SAMPLES, True, "OPENIMAGEDENOISE"; c.use_adaptive_sampling, c.adaptive_threshold, c.max_bounces = True, .03, 6
    scene.view_settings.view_transform, scene.view_settings.look, scene.view_settings.exposure = "AgX", "AgX - Medium High Contrast", .45
    scene.render.image_settings.file_format, scene.render.image_settings.color_mode, scene.render.film_transparent = "PNG", "RGBA", True
    cam = bpy.data.cameras.new("cam"); cam.type = "ORTHO"; cam.ortho_scale = max(wide, high); o = bpy.data.objects.new("cam", cam); scene.collection.objects.link(o); scene.camera = o
    t = math.radians(tilt); y = math.radians(yaw); d = V3(math.sin(y) * math.cos(t), math.cos(y) * math.cos(t), -math.sin(t)); o.location = Vector(centre) - d * 20; o.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    scene.render.resolution_x, scene.render.resolution_y = round(wide * px), round(high * px)
def lights():
    w = bpy.data.worlds.new("w"); scene.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.30, .36, .48, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .16
    for at, size, power, col in ((V3(-2.4, -3.2, 3.6), 1.0, 420, (1, .72, .44)), (V3(1.8, -4.6, 1.4), 2.0, 130, (1, .80, .60)), (V3(3.0, 2.6, 3.0), 1.6, 330, (.50, .64, 1)), (V3(-3.0, 2.2, 2.2), 1.4, 160, (1, .55, .28))):
        l = bpy.data.lights.new("l", "AREA"); l.energy, l.size, l.color, l.shape = power, size, col, "DISK"; o = bpy.data.objects.new("l", l); scene.collection.objects.link(o); o.location = at; o.rotation_euler = (V3(0, 0, 1.0) - at).to_track_quat("-Z", "Y").to_euler()
    f = bpy.data.meshes.new("floor"); f.from_pydata([(-6, -6, 0), (6, -6, 0), (6, 6, 0), (-6, 6, 0)], [], [(0, 1, 2, 3)]); fo = link(f, "floor", simple("floor", (.05, .03, .02), rough=.8, vary=0, bump=0)); fo.is_shadow_catcher = True
lights()
# ---------------------------------------------------------------- the cloak: simulated cloth, hung from the shoulders
def cloak():
    nx, nz = 46, 54; sh = P[members("joint-l-shoulder")].mean(0); z0 = sh[2] + .055; back = max(P[i][1] for _, f, _ in torso for i in f if P[i][2] > z0 - .25) + .045
    vs, fs = [], []
    for j in range(nz):
        v = j / (nz - 1)
        for i in range(nx):
            u = 2 * i / (nx - 1) - 1; w = .175 + .20 * v ** .8
            vs.append((u * w, back + .035 - .055 * abs(u) ** 2.5 * (1 - v) + .026 * math.sin(u * 13) * min(1, v * 2 + .15) + .20 * min(1, v * 2.2), z0 - 1.10 * v))
    for j in range(nz - 1):
        for i in range(nx - 1): a = j * nx + i; fs.append((a, a + 1, a + nx + 1, a + nx))
    me = bpy.data.meshes.new("cloak"); me.from_pydata(vs, [], fs); me.update(); ob = link(me, "cloak", CLOAK)
    pin = ob.vertex_groups.new(name="pin"); g = ob.vertex_groups.new(name="spine01"); cl, cr = ob.vertex_groups.new(name="clavicle.L"), ob.vertex_groups.new(name="clavicle.R")
    for k in range(nx * nz):
        i, j = k % nx, k // nx; u = 2 * i / (nx - 1) - 1; side = min(1, abs(u)) * .7
        g.add([k], 1 - side, "REPLACE"); (cl if u > 0 else cr).add([k], side, "REPLACE")
        if j < 2: pin.add([k], 1, "REPLACE")
    m = ob.modifiers.new("rig", "ARMATURE"); m.object = rigob
    c = ob.modifiers.new("cloth", "CLOTH"); cs = c.settings; cs.vertex_group_mass, cs.quality, cs.mass, cs.air_damping = "pin", 12, .35, 1.0
    cs.tension_stiffness = cs.compression_stiffness = 18; cs.shear_stiffness, cs.bending_stiffness = 6, .35
    c.collision_settings.use_self_collision, c.collision_settings.distance_min, c.collision_settings.collision_quality = False, .014, 6
    c.point_cache.frame_start, c.point_cache.frame_end = 1, 400
    m = ob.modifiers.new("s", "SUBSURF"); m.levels, m.render_levels = 0, 1
    m = ob.modifiers.new("t", "SOLIDIFY"); m.thickness = .007
    for n in ("jack", "trousers", "boots", "skirt"):
        o = bpy.data.objects[n]; q = o.modifiers.new("hit", "COLLISION"); o.collision.thickness_outer = .014; o.collision.damping = .6
        o.modifiers.move(len(o.modifiers) - 1, [m.type for m in o.modifiers].index("ARMATURE") + 1)  # before it gets an inside
    col = [ball_fur(a, z0, back) for a in range(0, 1)]
    return ob
def ball_fur(_, z0, back):  # a fur collar where the cloak begins
    pts = [V3(.150 * math.cos(a), (back - .105) + .098 * math.sin(a), z0 + .030 - .035 * abs(math.cos(a)) - .03 * max(0, -math.sin(a))) for a in [math.radians(-38 + 256 * k / 22) for k in range(23)]]
    o = tube("collar", pts, .044, FUR, taper=[.55 + .45 * math.sin(math.pi * k / 22) ** .5 for k in range(23)]); pinned([o], "spine01")
    vs = []; 
    rr2 = random.Random(8)
    for _ in range(9000):
        k = rr2.uniform(0, 21.99); i = int(k); c = pts[i].lerp(pts[i + 1], k - i); t = (pts[i + 1] - pts[i]).normalized(); a = rr2.uniform(0, 6.283); n1 = t.cross(V3(0, 0, 1)).normalized(); n2 = t.cross(n1); d = n1 * math.cos(a) + n2 * math.sin(a); vs.append((c + d * .040 * (.55 + .45 * math.sin(math.pi * k / 22) ** .5), d))
    h = strands("furs", vs, lambda p: .030, lambda p: V3(0, 0, -.9), .00055, "#6b563f", n=5, seed=9); pinned([h], "spine01")
    return o
def skirt_cloth():  # the coat's tails hang and swing too
    o = SK; pin = o.vertex_groups.new(name="pin")
    for v in o.data.vertices:
        w = min(1, max(0, (v.co.z - (HIP - .02)) / .07))
        if w > 0: pin.add([v.index], w, "REPLACE")
    m = o.modifiers.new("cloth", "CLOTH"); cs = m.settings; cs.vertex_group_mass, cs.quality, cs.mass, cs.air_damping = "pin", 10, .5, 1.5; cs.tension_stiffness = cs.compression_stiffness = 25; cs.shear_stiffness, cs.bending_stiffness = 12, 3
    m.collision_settings.use_self_collision, m.collision_settings.distance_min, m.collision_settings.collision_quality = False, .010, 5; m.point_cache.frame_end = 400
    o.modifiers.move(len(o.modifiers) - 1, [q.type for q in o.modifiers].index("ARMATURE") + 1)
skirt_cloth()
CLOAKOB = cloak()

G = dict(face=66, twist=10, lean=6, look=8, nod=2, fist=64, armR=[(.22, -.50, -.80), (.86, .12, .30), 60], armL=[(.10, .62, -.70), (.72, -.42, .42), -40], legR=[(-.34, -.16, -1), (-.46, -.05, -1), (.55, -.60, -.42)], legL=[(.56, .18, -1), (.08, .06, -1), (.94, -.10, -.36)], blade=(.46, -.14, .86), edge=(.8, 0, -.5), move=(0, 0, 0))
POSES = {"guard": G,
 "windup": dict(G, face=52, twist=-30, lean=-7, look=34, armR=[(-.52, -.58, .42), (-.05, .25, .95), 40], armL=[(.62, .50, -.42), (.80, -.10, .30), -40], legR=[(-.30, -.20, -1), (-.62, -.05, -1), (.45, -.70, -.42)], legL=[(.44, .18, -1), (.18, .06, -1), (.94, -.10, -.36)], blade=(-.70, -.20, .62), move=(-.07, 0, 0)),
 "strike": dict(G, face=84, twist=34, lean=20, look=-14, nod=-6, armR=[(.90, -.16, -.12), (.98, .10, -.10), 60], armL=[(-.40, .70, -.55), (-.30, .30, -.80), -40], legR=[(-.78, -.12, -1), (-.86, -.05, -1), (.62, -.50, -.60)], legL=[(1.0, .14, -.78), (-.10, .04, -1), (.96, -.06, -.30)], blade=(.97, .06, .10), edge=(0, .2, -1), move=(.20, 0, 0)),
 "follow": dict(G, face=90, twist=44, lean=24, look=-20, nod=-8, armR=[(.62, .10, -.78), (.62, .52, -.55), 60], armL=[(-.50, .60, -.60), (-.40, .20, -.80), -40], legR=[(-.80, -.12, -1), (-.86, -.05, -1), (.62, -.50, -.60)], legL=[(1.0, .14, -.76), (-.12, .04, -1), (.96, -.06, -.30)], blade=(.50, .50, -.72), edge=(.3, .2, -1), move=(.23, 0, 0)),
 "hurt": dict(G, face=50, twist=-26, lean=-22, look=-22, nod=-20, armR=[(.05, -.78, -.55), (.66, -.40, -.35), 60], armL=[(.62, .46, -.05), (.10, -.30, .95), -40], legR=[(-.62, -.22, -1), (-.42, -.08, -1), (.40, -.75, -.42)], legL=[(.50, .16, -1), (.36, .06, -1), (.90, -.10, -.10)], blade=(.74, -.52, -.28), move=(-.16, 0, 0))}
def mix(a, b, t):
    if isinstance(a, dict): return {k: mix(a[k], b[k], t) for k in a}
    if isinstance(a, (list, tuple)): return type(a)(mix(x, y, t) for x, y in zip(a, b))
    return a + (b - a) * t
def ground():  # stand on the floor whatever the pose
    upd(); dg = bpy.context.evaluated_depsgraph_get(); e = bpy.data.objects["boots"].evaluated_get(dg); m = e.to_mesh(); z = min((e.matrix_world @ v.co).z for v in m.vertices); e.to_mesh_clear(); return z
SWORD.rotation_mode = "QUATERNION"
def key(p, f):
    p = dict(p); pose(p); p["move"] = tuple(Vector(p["move"]) - V3(0, 0, ground())); pose(p); upd()
    for b in pb:
        if b.rotation_mode == "XYZ": b.keyframe_insert("rotation_euler", frame=f)
        else: b.keyframe_insert("rotation_quaternion", frame=f)
        if b.name == "root": b.keyframe_insert("location", frame=f)
    SWORD.keyframe_insert("location", frame=f); SWORD.keyframe_insert("rotation_quaternion", frame=f)
smooth = lambda t: t * t * (3 - 2 * t); snap = lambda t: 1 - (1 - t) ** 3
def play(steps):
    """steps: (frames, from, to, easing). From the pose the mesh was made in, into the first pose, then through the rest."""
    REST = dict(G, face=0, twist=0, lean=0, look=0, nod=0, fist=0, move=(0, 0, 0))
    for b in pb: b.matrix_basis = Matrix.Identity(4)
    d = {n: (pb[n].tail - pb[n].head).normalized()[:] for n in pb.keys()}
    for s2 in "LR":
        REST["arm" + s2] = [d["upperarm01." + s2], d["lowerarm01." + s2], 0]; REST["leg" + s2] = [d["upperleg01." + s2], d["lowerleg01." + s2], d["foot." + s2]]
    f = 1
    for k in range(0, 25, 3): key(mix(REST, steps[0][1], smooth(k / 24)), f + k)
    f = 25; key(steps[0][1], f + 22); f += 22; marks = [f]
    for n, a, b, e in steps:
        for k in range(1, n + 1): key(mix(a, b, e(k / n)), f + k)
        f += n; marks.append(f)
    return f, marks
MODE = WHAT[0]
if MODE == "stills":
    seq = [(10, POSES["guard"], POSES["windup"], smooth), (6, POSES["windup"], POSES["strike"], snap), (14, POSES["strike"], POSES["strike"], smooth), (10, POSES["strike"], POSES["guard"], smooth), (6, POSES["guard"], POSES["hurt"], snap), (12, POSES["hurt"], POSES["hurt"], smooth)]
    end, marks = play(seq); shots = {marks[0]: "guard", marks[1]: "windup", marks[2] + 1: "strike", marks[5] + 2: "hurt"}
    for f in range(1, end + 1):
        scene.frame_set(f)
        if f in shots:
            look((.20, 0, 1.0), 2.5, 2.3, float(os.environ.get("PX", "330"))); scene.render.filepath = os.path.join(OUT, shots[f] + ".png"); bpy.ops.render.render(write_still=True); print("rendered", shots[f], flush=True)
            if shots[f] == "guard":
                c = pb["head"].matrix.translation + V3(.03, 0, .075); look(c, .40, .44, 1500, yaw=-42, tilt=2); scene.render.filepath = os.path.join(OUT, "face.png"); bpy.ops.render.render(write_still=True); print("rendered face", flush=True)
else:
    a = POSES
    seq = [(9, a["guard"], a["windup"], smooth), (3, a["windup"], a["strike"], snap), (3, a["strike"], a["follow"], smooth), (5, a["follow"], a["follow"], smooth), (10, a["follow"], a["guard"], smooth), (6, a["guard"], a["guard"], smooth), (3, a["guard"], a["hurt"], snap), (6, a["hurt"], mix(a["hurt"], a["guard"], .15), smooth), (11, mix(a["hurt"], a["guard"], .15), a["guard"], smooth), (6, a["guard"], a["guard"], smooth)]
    end, marks = play(seq); print("frames", marks[0], end, flush=True)
    look((.20, 0, 1.0), 2.6, 2.3, 200)
    for f in range(1, end + 1):
        scene.frame_set(f)
        if f >= marks[0] and f <= end: scene.render.filepath = os.path.join(OUT, "a%03d.png" % f); bpy.ops.render.render(write_still=True); print("rendered", f, flush=True)
