"""Concept stills for the medic's shelf: the camp's own workshop (kit, rooms, yard), with coloured light and one finished picture."""
import math, os, sys, time, json
HERE = os.path.dirname(os.path.abspath(__file__))
CAMP = os.path.join(HERE, "..", "..", "camp")
sys.path.insert(0, CAMP)
import bpy
import numpy as np
import kit as K
import rooms as R
from mathutils import Vector

WARM, EMBER, COLD, MOON = (1, .56, .24), (1, .36, .10), (.42, .58, .95), (.50, .66, 1.0)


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


def lamp(at, power, col=WARM, size=.03):
    l = bpy.data.lights.new("p", "POINT"); l.energy, l.shadow_soft_size, l.color = power, size, col
    o = bpy.data.objects.new("p", l); o.location = at; K.SCENE.collection.objects.link(o); return o


def area(at, to, power, col, w=1.0, h=1.0):
    l = bpy.data.lights.new("a", "AREA"); l.shape, l.size, l.size_y, l.energy, l.color = "RECTANGLE", w, h, power, col
    o = bpy.data.objects.new("a", l); o.location = at
    o.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler(); K.SCENE.collection.objects.link(o); return o


def hide(o):
    """A light that lights but isn't seen, neither directly nor through glass."""
    o.visible_camera = o.visible_transmission = o.visible_glossy = False
    return o


def sun(frm, power, col, angle=1.0):
    l = bpy.data.lights.new("s", "SUN"); l.energy, l.angle, l.color = power, math.radians(angle), col
    o = bpy.data.objects.new("s", l); o.rotation_euler = Vector(frm).to_track_quat("Z", "Y").to_euler(); K.SCENE.collection.objects.link(o); return o


def flame(at, h=.036, power=12, light=None, col=WARM):
    """A small flame that is really there, and its light."""
    x, y, z = at
    p = [(0, -.38), (.16, -.30), (.25, -.10), (.22, .12), (.12, .42), (.035, .72), (0, .86)]
    o = K.lathe([(r * h, z_ * h) for r, z_ in p], glow("flame%d" % power, (1, .62, .25), power), (x, y, z), n=14)
    for q in (o if isinstance(o, (list, tuple)) else [o]):
        if q is not None: q.visible_shadow = False
    if light: lamp((x, y, z + h * .2), light, col, h * .45)


def flames(scale=1.0, col=WARM):
    for f in K.FLAMES:
        k = f["kind"]
        if k == "coals": lamp(f["at"], 26 * scale, EMBER, .11)
        else: flame(f["at"], f["size"], 14, (6.5 if k == "candle" else 30) * scale, col)


def shoot(name, at, look, fov=60, size=(1280, 680), samples=72, world=(.012, .018, .032), exposure=0.0, dof=None, shift=0.0, look_="AgX - Medium High Contrast"):
    S = K.SCENE
    w = bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (*world, 1)
    c = bpy.data.cameras.new("c"); c.sensor_fit, c.angle = "HORIZONTAL", math.radians(fov); c.clip_start, c.clip_end = .02, 6000; c.shift_y = shift
    if dof: c.dof.use_dof, c.dof.focus_distance, c.dof.aperture_fstop = True, dof[0], dof[1]
    o = bpy.data.objects.new("c", c); o.location = at
    o.rotation_euler = (Vector(look) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    S.collection.objects.link(o); S.camera = o
    k = float(os.environ.get("SCALE", "1")); samples = int(os.environ.get("SAMPLES", samples))
    S.render.resolution_x, S.render.resolution_y, S.render.resolution_percentage = int(size[0] * k), int(size[1] * k), 100
    S.render.engine, S.cycles.device = "CYCLES", "CPU"
    cy = S.cycles; cy.samples, cy.use_adaptive_sampling, cy.adaptive_threshold = samples, True, .03
    cy.use_denoising, cy.denoiser = True, "OPENIMAGEDENOISE"
    cy.max_bounces, cy.diffuse_bounces, cy.glossy_bounces, cy.transmission_bounces = 6, 3, 3, 6
    cy.caustics_reflective = cy.caustics_refractive = False; cy.sample_clamp_indirect = 5
    try: S.view_settings.view_transform = "AgX"; S.view_settings.look = look_
    except Exception as e: print("view", e)
    S.view_settings.exposure = exposure
    S.render.image_settings.file_format = "PNG"; S.render.filepath = f"{os.environ.get("OUT", "out")}/{name}.png"
    n = sum(len(q.data.polygons) for q in S.objects if q.type == "MESH") // 1000
    t = time.time(); bpy.ops.render.render(write_still=True); print(name, "faces", n, "k, lit in", round(time.time() - t), "s", flush=True)
