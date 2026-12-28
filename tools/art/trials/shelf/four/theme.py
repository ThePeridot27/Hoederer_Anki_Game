"""Four themes for the medic's shelf: every light in its own layer, so lamps can be lit one after another and fire can flicker."""
import math, os, sys, time, json
CAMP = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../camp")
sys.path.insert(0, CAMP)
import bpy
import numpy as np
import kit as K
def _plank(p, q, w=.18, t=.03, up=(0, 0, 1), mat=None, **kw):
    """The kit's board, but a wide one keeps a straight edge."""
    from mathutils import Matrix, Vector as V
    p, q = V(p), V(q); o = K.beam(p, q, w, t, mat or K.wood("board", along=2), rough=.003 * min(1, 3.2 * min(w, t) / max(w, t)), round_=.3, **kw); d = (q - p).normalized(); u = V(up); u = (u - d * u.dot(d)).normalized(); x = u.cross(d).normalized(); o.matrix_world = Matrix.Translation(p) @ Matrix((x, u, d)).transposed().to_4x4(); return o
K.plank = _plank
import rooms as R
from mathutils import Vector
RAW = "raw"
WARM, EMBER, COLD, MOON = (1, .56, .24), (1, .40, .13), (.42, .58, .95), (.50, .66, 1.0)


def start():
    S = K.fresh(); K.FLAMES.clear(); K.OPENINGS.clear(); K.LIGHTS = {}; K.MATS.clear()
    return S


def glow(name, col, power):
    if name in K.MATS: return K.MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    t = m.node_tree; t.nodes.clear()
    e = t.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = (*col, 1); e.inputs[1].default_value = power
    o = t.nodes.new("ShaderNodeOutputMaterial"); t.links.new(e.outputs[0], o.inputs[0])
    K.MATS[name] = m
    return m


def _light(kind, g, **kw):
    l = bpy.data.lights.new("l", kind)
    for k, v in kw.items(): setattr(l, k, v)
    o = bpy.data.objects.new("l", l); o.lightgroup = g; K.SCENE.collection.objects.link(o); return o


def lamp(at, power, col=WARM, size=.03, g="warm"):
    o = _light("POINT", g, energy=power, shadow_soft_size=size, color=col); o.location = at; return o


def area(at, to, power, col, w=1.0, h=1.0, g="warm", spread=None):
    o = _light("AREA", g, shape="RECTANGLE", size=w, size_y=h, energy=power, color=col); o.location = at
    if spread: o.data.spread = math.radians(spread)
    o.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler(); return o


def sun(frm, power, col, angle=1.0, g="cold"):
    o = _light("SUN", g, energy=power, angle=math.radians(angle), color=col)
    o.rotation_euler = Vector(frm).to_track_quat("Z", "Y").to_euler(); return o


def hide(o):
    o.visible_camera = o.visible_transmission = o.visible_glossy = False
    return o


def flame(at, h=.036, power=12, light=None, col=WARM, g="warm"):
    x, y, z = at
    p = [(0, -.38), (.16, -.30), (.25, -.10), (.22, .12), (.12, .42), (.035, .72), (0, .86)]
    o = K.lathe([(r * h, z_ * h) for r, z_ in p], glow("flame%d" % power, (1, .60, .22), power), (x, y, z), n=14)
    for q in (o if isinstance(o, (list, tuple)) else [o]):
        if q is not None: q.visible_shadow = False; q.lightgroup = g
    if light: lamp((x, y, z + h * .2), light, col, h * .45, g)


def flames(scale=1.0, col=WARM, groups=None, only=None):
    """groups: {the kit's own group name: our light group}"""
    for f in K.FLAMES:
        g = (groups or {}).get(f["group"], "warm")
        if only and f["group"] not in only: continue
        if f["kind"] == "coals": lamp(f["at"], 26 * scale, EMBER, .11, g)
        else: flame(f["at"], f["size"], 14, (6.5 if f["kind"] == "candle" else 30) * scale, col, g)


def shoot(name, at, look, fov, groups, size=(1600, 850), samples=64, world=(.012, .018, .032), clear=False, world_group="cold"):
    S = K.SCENE; vl = S.view_layers[0]
    w = bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (*world, 1)
    for g in groups: vl.lightgroups.add(name=g)
    w.lightgroup = world_group
    c = bpy.data.cameras.new("c"); c.sensor_fit, c.angle = "HORIZONTAL", math.radians(fov); c.clip_start, c.clip_end = .02, 6000
    o = bpy.data.objects.new("c", c); o.location = at
    o.rotation_euler = (Vector(look) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    S.collection.objects.link(o); S.camera = o
    k = float(os.environ.get("SCALE", "1")); samples = int(os.environ.get("SAMPLES", samples))
    S.render.resolution_x, S.render.resolution_y, S.render.resolution_percentage = int(size[0] * k), int(size[1] * k), 100
    S.render.engine, S.cycles.device = "CYCLES", "CPU"
    vl.use_pass_z = True; vl.cycles.denoising_store_passes = True
    cy = S.cycles; cy.samples, cy.use_adaptive_sampling, cy.use_denoising = samples, False, False
    cy.max_bounces, cy.diffuse_bounces, cy.glossy_bounces, cy.transmission_bounces, cy.transparent_max_bounces = 6, 3, 3, 6, 12
    cy.caustics_reflective = cy.caustics_refractive = False; cy.sample_clamp_indirect = 5
    S.render.film_transparent = clear
    if os.environ.get("CROP"):  # only a part of it, the rest stays black: for a patch
        S.render.use_border, S.render.use_crop_to_border = True, False; x0, y0, x1, y1 = (float(v) for v in os.environ["CROP"].split(",")); S.render.border_min_x, S.render.border_max_x, S.render.border_min_y, S.render.border_max_y = x0, x1, 1 - y1, 1 - y0; name += "_patch"
    im = S.render.image_settings; im.media_type = "MULTI_LAYER_IMAGE"; im.file_format, im.color_depth = "OPEN_EXR_MULTILAYER", "16"
    path = f"{RAW}/{name}.exr"; S.render.filepath = path
    n = sum(len(q.data.polygons) for q in S.objects if q.type == "MESH") // 1000
    t = time.time(); bpy.ops.render.render(write_still=True)
    # where a point lies in the picture, for whatever moves in the page
    cam = o.matrix_world.inverted(); W, H = size; f = W / 2 / math.tan(math.radians(fov) / 2)
    json.dump({"groups": groups, "eye": at, "look": look, "fov": fov, "size": size, "marks": {k_: _page(o, f, W, H, v) for k_, v in K.LIGHTS.get("marks", {}).items()}}, open(f"{RAW}/{name}.json", "w"))
    print(name, "faces", n, "k, lit in", round(time.time() - t), "s", flush=True)


def _page(cam, f, W, H, p):
    q = cam.matrix_world.inverted() @ Vector(p)
    return [round(.5 + f * q.x / -q.z / W, 4), round(.5 - f * q.y / -q.z / H, 4), round(-q.z, 3)]


def mark(name, at):
    K.LIGHTS.setdefault("marks", {})[name] = tuple(at)
