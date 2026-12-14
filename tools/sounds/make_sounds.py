"""Builds the add-on's battle sounds from recorded CC0 / CC-BY-SA sources.

Each output is a short layered take (e.g. swish + steel on steel + a body blow), with its own pitch,
timing and choice of sources, a touch of room, and matched loudness. Writes OGG files named
<kind>_NN.ogg into the add-on's web/sounds folder.
"""
import glob
import json
import os
import random
import subprocess
import sys

import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve

SR = 44100
SRC = os.environ.get("SOUND_SOURCES", "sources")  # the recordings listed in addon/web/sounds/CREDITS.txt
OUT = sys.argv[1]
rng = random.Random(27)
nrng = np.random.default_rng(27)


def load(name):
    path = os.path.join(SRC, name)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    x = np.frombuffer(raw, dtype=np.float32).astype(np.float64)
    # trim silence at the start
    idx = np.argmax(np.abs(x) > 0.01) if np.any(np.abs(x) > 0.01) else 0
    x = x[max(0, idx - 40):]
    return x / (np.max(np.abs(x)) + 1e-9)


def pick(prefix):
    return sorted(os.path.basename(p) for p in glob.glob(os.path.join(SRC, prefix + "*")))


CACHE = {}


def src(name):
    if name not in CACHE:
        CACHE[name] = load(name)
    return CACHE[name]


def pitch(x, factor):
    """Resample: factor > 1 raises pitch and shortens."""
    n = int(len(x) / factor)
    return np.interp(np.arange(n) * factor, np.arange(len(x)), x)


def lp(x, hz):
    return sosfilt(butter(2, hz / (SR / 2), "low", output="sos"), x)


def hp(x, hz):
    return sosfilt(butter(2, hz / (SR / 2), "high", output="sos"), x)


def whoosh(dur=0.2, lo=500, hi=2600, gain=1.0):
    n = int(dur * SR)
    noise = nrng.standard_normal(n)
    t = np.linspace(0, 1, n)
    env = np.sin(np.pi * t) ** 2
    # a band that sweeps up and back, built from a few fixed bands crossfaded
    centres = np.linspace(lo, hi, 5)
    out = np.zeros(n)
    pos = np.sin(np.pi * t)  # 0..1..0
    for i, c in enumerate(centres):
        band = sosfilt(butter(2, [c * 0.7 / (SR / 2), min(c * 1.4, 18000) / (SR / 2)], "band", output="sos"), noise)
        w = np.clip(1 - np.abs(pos * (len(centres) - 1) - i), 0, 1)
        out += band * w
    out *= env
    return gain * out / (np.max(np.abs(out)) + 1e-9)


IR = None


def room(x, wet=0.15):
    global IR
    if IR is None:
        n = int(0.9 * SR)
        t = np.arange(n) / SR
        IR = lp(nrng.standard_normal(n) * np.exp(-t / 0.22), 5000)
        IR /= np.sqrt(np.sum(IR ** 2))
    tail = fftconvolve(x, IR)[: len(x) + int(0.6 * SR)]
    dry = np.concatenate([x, np.zeros(len(tail) - len(x))])
    return dry * (1 - wet * 0.5) + tail * wet


def mix(layers, total=None):
    """layers: list of (signal, start seconds, gain)."""
    end = max(int(s * SR) + len(x) for x, s, g in layers)
    out = np.zeros(end if total is None else max(end, int(total * SR)))
    for x, s, g in layers:
        i = int(s * SR)
        out[i:i + len(x)] += x * g
    return out


def finish(x, target_rms_db=-17.0, wet=0.15, fade=0.08):
    x = hp(x, 70)
    x = room(x, wet)
    # loudness by the loudest 250 ms window, then a peak ceiling
    w = int(0.25 * SR)
    sq = np.convolve(x ** 2, np.ones(w) / w, mode="valid") if len(x) > w else np.array([np.mean(x ** 2)])
    rms = np.sqrt(np.max(sq)) + 1e-9
    x = x * (10 ** (target_rms_db / 20) / rms)
    peak = np.max(np.abs(x))
    if peak > 0.89:
        x = np.tanh(x / peak * 1.2) / np.tanh(1.2) * 0.89  # gentle limiting instead of clipping
    # trim the silent tail, short fade out
    alive = np.where(np.abs(x) > 0.002)[0]
    x = x[: (alive[-1] + int(0.05 * SR)) if len(alive) else len(x)]
    f = min(int(fade * SR), len(x))
    x[-f:] *= np.linspace(1, 0, f)
    return x


def write(kind, i, x):
    path = os.path.join(OUT, "%s_%02d.ogg" % (kind, i + 1))
    p = subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f64le", "-ar", str(SR), "-ac", "1", "-i", "-",
                        "-c:a", "libvorbis", "-q:a", "3", path], input=x.astype(np.float64).tobytes(), capture_output=True)
    if p.returncode:
        raise SystemExit(p.stderr.decode())
    return path


METAL_L, METAL_M, METAL_H = pick("impact_metal_light"), pick("impact_metal_medium"), pick("impact_metal_heavy")
PLATE_L, PLATE_M, PLATE_H = pick("impact_plate_light"), pick("impact_plate_medium"), pick("impact_plate_heavy")
PUNCH_M, PUNCH_H = pick("impact_punch_medium"), pick("impact_punch_heavy")
SOFT_H, SOFT_M = pick("impact_soft_heavy"), pick("impact_soft_medium")
SLICE = ["knife_slice.ogg", "knife_slice_2.ogg"]
DRAW = pick("draw_knife")
CLOTH = pick("cloth_")
COINS = pick("handle_coins")
GRUNTS = pick("02._") + pick("07._") + pick("21._") + pick("bard_grunt")


def grunt(i, g=1.0):
    x = src(GRUNTS[i % len(GRUNTS)])
    x = lp(hp(x, 120), 6500)
    return pitch(x, rng.uniform(0.94, 1.04)), g


made = {}


def kind(name, n, fn, **fin):
    made[name] = []
    for i in range(n):
        x = finish(fn(i), **fin)
        made[name].append(write(name, i, x))


def hit(i):
    p = rng.uniform(0.96, 1.08)
    layers = [(whoosh(rng.uniform(0.16, 0.22), lo=rng.uniform(400, 700), hi=rng.uniform(2200, 3400)), 0.0, 0.45)]
    if i % 2 == 0:
        layers.append((pitch(src(METAL_L[i // 2 % 5]), p), rng.uniform(0.09, 0.12), 0.85))
        if i % 4 == 0:
            layers.append((pitch(src(SLICE[i // 4 % 2]), p), 0.07, 0.35))
    else:
        layers.append((pitch(src(SLICE[i // 2 % 2]), p), rng.uniform(0.05, 0.08), 0.8))
        layers.append((pitch(src(METAL_M[i // 2 % 5]), p * 1.05), rng.uniform(0.1, 0.13), 0.45))
    if i in (1, 4, 6):
        layers.append((lp(src(PUNCH_M[i % 5]), 4000), 0.13, 0.4))
    return mix(layers)


def heavy(i):
    p = rng.uniform(0.92, 1.02)
    return mix([
        (whoosh(0.26, lo=300, hi=2000), 0.0, 0.5),
        (pitch(src(METAL_H[i % 5]), p), 0.14, 0.9),
        (lp(pitch(src(PUNCH_H[i % 5]), p), 3500), 0.16, 0.55),
        (pitch(src(PLATE_L[(i + 2) % 5]), 1.0), 0.3, 0.25),
    ])


def rally(i):
    layers = [(pitch(src(DRAW[i % 3]), rng.uniform(0.95, 1.03)), 0.0, 0.8)]
    # the line takes it up: a few clashes further off
    t = 0.35
    for k in range(5):
        far = lp(pitch(src((METAL_L + METAL_M)[(i * 3 + k) % 10]), rng.uniform(0.9, 1.1)), 2600)
        layers.append((far, t, rng.uniform(0.18, 0.3)))
        t += rng.uniform(0.12, 0.3)
    return mix(layers)


def miss(i):
    # a blow taken: flesh, armour, and (most of the time) the grunt
    layers = [(lp(pitch(src((PUNCH_H if i % 2 else PUNCH_M)[i % 5]), rng.uniform(0.92, 1.04)), 3800), 0.0, 0.9),
              (pitch(src(PLATE_L[i % 5]), rng.uniform(0.95, 1.05)), 0.015, 0.45)]
    if i % 8 not in (3, 6):
        g, gg = grunt(i)
        layers.append((g, rng.uniform(0.04, 0.09), 0.75 * gg))
    return mix(layers)


def fall(i):
    g, gg = grunt(i + 3)
    return mix([
        (lp(src(PUNCH_H[(i + 1) % 5]), 3500), 0.0, 0.8),
        (pitch(src(PLATE_M[i % 5]), 0.95), 0.01, 0.5),
        (g, 0.06, 0.8 * gg),
        (src(CLOTH[i % len(CLOTH)]), 0.32, 0.35),
        (lp(pitch(src(SOFT_H[i % 5]), 0.85), 2500), rng.uniform(0.42, 0.5), 1.0),
        (pitch(src(PLATE_L[(i + 3) % 5]), 0.9), 0.5, 0.3),
    ])


def complete(i):
    return mix([(src(COINS[i % 2]), 0.0, 0.9), (src(CLOTH[(i + 1) % len(CLOTH)]), 0.05, 0.25)])


os.makedirs(OUT, exist_ok=True)
for f in glob.glob(os.path.join(OUT, "*.ogg")):
    os.remove(f)
kind("hit", 10, hit, target_rms_db=-17, wet=0.14)
kind("heavy", 5, heavy, target_rms_db=-15.5, wet=0.2)
kind("rally", 3, rally, target_rms_db=-17, wet=0.28)
kind("miss", 8, miss, target_rms_db=-16.5, wet=0.14)
kind("fall", 5, fall, target_rms_db=-16, wet=0.2)
# "complete" (bundles and crates) stays the code-made sound in sfx.js: the player prefers it
total = sum(os.path.getsize(p) for v in made.values() for p in v)
print(json.dumps({k: len(v) for k, v in made.items()}), "%d KB" % (total // 1024))
