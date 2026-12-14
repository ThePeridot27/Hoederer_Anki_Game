"""Builds the add-on's sounds: the Siege's battlefield and the medic's shelf's healing arts.

Recorded sources (see addon/web/sounds/CREDITS.txt) are layered with sounds built here (swings, chimes, crackle,
room). Every kind gets several takes that differ in sources, pitch, timing and colour. Writes <kind>_NN.ogg.
Usage: python tools/sounds/make_sounds.py addon/web/sounds SOURCES_DIR [SOURCES_DIR ...]
(the source recordings are listed in addon/web/sounds/CREDITS.txt; they are not kept in the repo)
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
OUT = sys.argv[1]
SRCS = sys.argv[2:] or [os.environ.get("SOUND_SOURCES", "sources")]
rng = random.Random(27)
nrng = np.random.default_rng(27)


# ---------------------------------------------------------------- basics
def find(name):
    for d in SRCS:
        p = os.path.join(d, name)
        if os.path.exists(p):
            return p
    raise FileNotFoundError(name)


CACHE = {}


def src(name, a=None, b=None):
    """A recording, mono, normalised; optionally the part from a to b seconds."""
    if name not in CACHE:
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", find(name), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                             capture_output=True, check=True).stdout
        x = np.frombuffer(raw, dtype=np.float32).astype(np.float64)
        if a is None:
            on = np.where(np.abs(x) > 0.02 * np.max(np.abs(x)))[0]
            x = x[max(0, (on[0] if len(on) else 0) - 40):]
        CACHE[name] = x / (np.max(np.abs(x)) + 1e-9)
    x = CACHE[name]
    if a is not None:
        x = x[int(a * SR): int(b * SR) if b else None].copy()
        x /= np.max(np.abs(x)) + 1e-9
        f = min(int(0.004 * SR), len(x) // 4)
        x[:f] *= np.linspace(0, 1, f)
    return x


def pick(prefix):
    out = []
    for d in SRCS:
        out += [os.path.basename(p) for p in glob.glob(os.path.join(d, prefix + "*"))]
    return sorted(set(out))


def pitch(x, factor):
    n = int(len(x) / factor)
    return np.interp(np.arange(n) * factor, np.arange(len(x)), x)


def bq(x, kind, hz):
    hz = np.clip(hz, 20, SR / 2 - 100)
    return sosfilt(butter(2, np.array(hz) / (SR / 2), kind, output="sos"), x)


def lp(x, hz): return bq(x, "low", hz)
def hp(x, hz): return bq(x, "high", hz)


def damp(x, after=0.06, tau=0.11):
    """Cut a ringing tail short: full level for `after` seconds, then a fast exponential fade."""
    t = np.arange(len(x)) / SR
    return x * np.where(t < after, 1.0, np.exp(-(t - after) / tau))


def env_adsr(n, a=0.005, d=0.3):
    t = np.arange(n) / SR
    return np.minimum(1, t / a) * np.exp(-np.maximum(0, t - a) / d)


def whoosh(dur=0.2, lo=500, hi=2600, gain=1.0):
    n = int(dur * SR)
    noise = nrng.standard_normal(n)
    t = np.linspace(0, 1, n)
    pos = np.sin(np.pi * t)
    out = np.zeros(n)
    centres = np.linspace(lo, hi, 5)
    for i, c in enumerate(centres):
        band = bq(noise, "band", [c * 0.7, min(c * 1.4, 18000)])
        out += band * np.clip(1 - np.abs(pos * (len(centres) - 1) - i), 0, 1)
    out *= np.sin(np.pi * t) ** 2
    return gain * out / (np.max(np.abs(out)) + 1e-9)


def mix(layers, stereo=False):
    """layers: (signal, start s, gain[, pan -1..1 or an array of pans])."""
    end = max(int(l[1] * SR) + len(l[0]) for l in layers)
    out = np.zeros((end, 2)) if stereo else np.zeros(end)
    for l in layers:
        x, s, g = l[0], l[1], l[2]
        i = int(s * SR)
        if stereo:
            pan = l[3] if len(l) > 3 else 0.0
            pan = np.broadcast_to(pan, len(x)) if np.ndim(pan) else np.full(len(x), pan)
            ang = (pan + 1) * np.pi / 4
            out[i:i + len(x), 0] += x * g * np.cos(ang)
            out[i:i + len(x), 1] += x * g * np.sin(ang)
        else:
            out[i:i + len(x)] += x * g
    return out


IR = {}


def room(x, wet=0.15, size=0.22):
    if size not in IR:
        n = int(size * 4 * SR)
        t = np.arange(n) / SR
        ir = lp(nrng.standard_normal(n) * np.exp(-t / size), 5000)
        IR[size] = ir / np.sqrt(np.sum(ir ** 2))
    ir = IR[size]
    if x.ndim == 2:
        return np.stack([room(x[:, c], wet, size) for c in range(2)], axis=1)
    tail = fftconvolve(x, ir)[: len(x) + int(size * 3 * SR)]
    dry = np.concatenate([x, np.zeros(len(tail) - len(x))])
    return dry * (1 - wet * 0.5) + tail * wet


def finish(x, rms_db=-17.0, wet=0.15, size=0.22, fade=0.08, hpf=70):
    if x.ndim == 2:
        x = np.stack([hp(x[:, c], hpf) for c in range(2)], axis=1)
    else:
        x = hp(x, hpf)
    x = room(x, wet, size)
    mono = x.mean(axis=1) if x.ndim == 2 else x
    w = int(0.25 * SR)
    sq = np.convolve(mono ** 2, np.ones(w) / w, mode="valid") if len(mono) > w else np.array([np.mean(mono ** 2)])
    x = x * (10 ** (rms_db / 20) / (np.sqrt(np.max(sq)) + 1e-9))
    peak = np.max(np.abs(x))
    if peak > 0.89:
        x = np.tanh(x / peak * 1.2) / np.tanh(1.2) * 0.89
    alive = np.where(np.abs(mono if mono is not x else x) > 0)[0]
    a = np.where((np.abs(x).max(axis=1) if x.ndim == 2 else np.abs(x)) > 0.002)[0]
    x = x[: (a[-1] + int(0.05 * SR)) if len(a) else len(x)]
    f = min(int(fade * SR), len(x))
    ramp = np.linspace(1, 0, f)
    x[-f:] *= ramp[:, None] if x.ndim == 2 else ramp
    return x


def write(kind, i, x):
    path = os.path.join(OUT, "%s_%02d.ogg" % (kind, i + 1))
    ch = 2 if x.ndim == 2 else 1
    p = subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f64le", "-ar", str(SR), "-ac", str(ch), "-i", "-",
                        "-c:a", "libvorbis", "-q:a", "3", path], input=np.ascontiguousarray(x).tobytes(), capture_output=True)
    if p.returncode:
        raise SystemExit(p.stderr.decode())
    return path


made = {}


def kind(name, n, fn, **fin):
    global rng, nrng
    seed = sum(ord(c) * (k + 1) for k, c in enumerate(name))
    rng, nrng = random.Random(seed), np.random.default_rng(seed)
    made[name] = []
    for i in range(n):
        made[name].append(write(name, i, finish(fn(i), **fin)))


# ---------------------------------------------------------------- the Siege: steel, blows, horses
PUNCH_M, PUNCH_H = pick("impact_punch_medium"), pick("impact_punch_heavy")
PLATE_L, PLATE_M = pick("impact_plate_light"), pick("impact_plate_medium")
SOFT_H = pick("impact_soft_heavy")
CLOTH = pick("cloth_")
GRUNTS = pick("02._") + pick("07._") + pick("21._") + pick("bard_grunt")
SLICE = ["knife_slice.ogg", "knife_slice_2.ogg"]
DRAW = pick("draw_knife")


def steel(i):
    """One sword meeting another (real recordings, ring cut short)."""
    choice = [lambda: src("clash_swing.wav", 0.42, 1.3), lambda: src("clash_bird.wav", 0.0, 0.13),
              lambda: src("clash_bird.wav", 0.12, 0.55), lambda: src("clash_swing.wav", 0.44, 1.0)][i % 4]
    return damp(choice(), after=rng.uniform(0.05, 0.09), tau=rng.uniform(0.07, 0.13))


def hit(i):
    p = rng.uniform(0.9, 1.1)
    x = pitch(steel(i), p)
    x = lp(x, rng.choice([5200, 7000, 9000])) if i % 3 else hp(x, 350)
    layers = [(whoosh(rng.uniform(0.15, 0.22), lo=rng.uniform(400, 700), hi=rng.uniform(2200, 3400)), 0.0, 0.5),
              (x, rng.uniform(0.1, 0.13), 0.85)]
    if i % 3 == 1:
        layers.append((lp(src(PUNCH_M[i % len(PUNCH_M)]), 3500), 0.13, 0.45))   # it lands
    if i % 4 == 3:
        layers.append((pitch(src(SLICE[i % 2]), p), 0.06, 0.35))                   # and cuts
    return mix(layers)


def heavy(i):
    p = rng.uniform(0.86, 0.98)
    return mix([(whoosh(0.26, lo=300, hi=2000), 0.0, 0.55),
                (pitch(damp(src("clash_swing.wav", 0.42, 1.4), 0.1, 0.16), p), 0.15, 0.95),
                (lp(pitch(src(PUNCH_H[i % len(PUNCH_H)]), p), 3000), 0.17, 0.7),
                (lp(src(SOFT_H[i % len(SOFT_H)]), 1800), 0.2, 0.5)])


def rally(i):
    layers = [(pitch(src("sword_drawn.wav", 2.6, 3.5), rng.uniform(0.95, 1.05)), 0.0, 0.7)]
    t = 0.45
    for k in range(5):
        layers.append((lp(pitch(steel(i + k), rng.uniform(0.85, 1.1)), 2600), t, rng.uniform(0.18, 0.3)))
        t += rng.uniform(0.12, 0.3)
    return mix(layers)


def grunt(i):
    x = lp(hp(src(GRUNTS[i % len(GRUNTS)]), 120), 6500)
    return pitch(x, rng.uniform(0.94, 1.04))


def miss(i):
    layers = [(lp(pitch(src((PUNCH_H if i % 2 else PUNCH_M)[i % 5]), rng.uniform(0.92, 1.04)), 3800), 0.0, 0.9),
              (lp(pitch(src(PLATE_L[i % 5]), rng.uniform(0.95, 1.05)), 4000), 0.015, 0.35)]
    if i % 8 not in (3, 6):
        layers.append((grunt(i), rng.uniform(0.04, 0.09), 0.75))
    return mix(layers)


def fall(i):
    return mix([(lp(src(PUNCH_H[(i + 1) % 5]), 3500), 0.0, 0.8),
                (lp(pitch(src(PLATE_M[i % 5]), 0.95), 4000), 0.01, 0.4),
                (grunt(i + 3), 0.06, 0.8),
                (src(CLOTH[i % len(CLOTH)]), 0.32, 0.35),
                (lp(pitch(src(SOFT_H[i % 5]), 0.85), 2500), rng.uniform(0.42, 0.5), 1.0),
                (lp(pitch(src(PLATE_L[(i + 3) % 5]), 0.9), 3000), 0.5, 0.25)])


GALLOP = None


def horse(dur, p):
    global GALLOP
    if GALLOP is None:
        GALLOP = hp(src("gallop.ogg"), 60)
    start = rng.uniform(0.0, len(GALLOP) / SR - dur - 0.1)
    x = GALLOP[int(start * SR): int((start + dur) * SR)].copy()
    return pitch(x / (np.max(np.abs(x)) + 1e-9), p)


def drum(t_len=0.9, f0=62):
    n = int(t_len * SR)
    t = np.arange(n) / SR
    f = f0 * (1 + 0.6 * np.exp(-t / 0.04))
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.28)
    skin = lp(nrng.standard_normal(n), 900) * np.exp(-t / 0.03) * 0.4
    return body + skin


HORNS = ["horn_battle_1.ogg", "horn_d_2.ogg", "horn_viking_1.ogg", "horn_viking_3.ogg"]
CROWD_HA = pick("crowd_ha_")
WHINNY = ["whinny-1.ogg", "whinny-2.ogg"]


def fade_out(x, sec):
    f = min(int(sec * SR), len(x))
    x = x.copy()
    x[-f:] *= np.linspace(1, 0, f)
    return x


def charge(i, big=False):
    """The captain's horn, the men roar, the riders sweep past, a horse screams, and the line hits at 2.0 s
    (where the old bundle sound lands)."""
    dur = 3.8 if big else 3.0
    hit_t = 2.6 if big else 2.0
    lr = 1 if i % 2 == 0 else -1
    layers = []
    # the captain's signal
    horn = fade_out(src(HORNS[i % len(HORNS)], 0.0, 1.6 if big else 1.05), 0.35)
    layers.append((pitch(horn, rng.uniform(0.96, 1.04)), 0.0, 0.75, -lr * 0.35))
    # the riders: hooves from one side to the other, louder towards the hit
    n_h = (12 if big else 5 + i % 3) + rng.randint(0, 2)
    far = [5000, 7000, 9000][i % 3]
    for h in range(n_h):
        x = lp(horse(dur, rng.uniform(0.82, 1.15)), far * rng.uniform(0.8, 1.1))
        t = np.arange(len(x)) / SR
        peak_t = hit_t + rng.uniform(-0.3, 0.2)
        lvl = np.where(t < peak_t, 0.1 + 0.9 * (t / peak_t) ** 1.8, np.exp(-(t - peak_t) / 0.45))
        pan = np.clip(-lr * 0.85 + lr * 1.7 * (t / dur) + rng.uniform(-0.2, 0.2), -1, 1)
        layers.append((x * lvl, 0.15 + rng.uniform(0, 0.25), rng.uniform(0.3, 0.5), pan))
    rumble = lp(sum(l[0][: int(dur * 0.75 * SR)] for l in layers[1:5]), 180)
    layers.append((rumble, 0.15, 1.3, 0.0))
    # the men answer: a roar that swells into the hit (most takes), or a shouted "HA!" call and answer
    if big or i % 3 != 2:
        a = rng.uniform(0.7, 0.8) if i % 2 else rng.uniform(1.8, 3.5)
        roar = src("charge_roar.ogg", a, a + (2.6 if big else 1.9))
        t = np.arange(len(roar)) / SR
        roar = roar * np.minimum(1, (t / 0.6) ** 1.5)
        roar = fade_out(lp(roar, rng.uniform(3500, 6000)), 0.5)
        layers.append((roar, 0.55 if not big else 0.9, 0.75, lr * 0.15))
    else:
        for k, tt in enumerate([0.75, 1.15, 1.55]):
            layers.append((src(CROWD_HA[(i + k) % len(CROWD_HA)]), tt, 0.7 + 0.1 * k, rng.uniform(-0.3, 0.3)))
    # a horse screams as the line goes in
    wh = fade_out(src(WHINNY[i % 2], 0.0, 1.3), 0.3)
    layers.append((pitch(wh, rng.uniform(0.95, 1.08)), hit_t - rng.uniform(0.75, 0.95), 0.5, lr * rng.uniform(0.4, 0.8)))
    if big:
        layers.append((pitch(fade_out(src(WHINNY[1 - i % 2], 0.0, 1.3), 0.3), 0.97), hit_t - 1.6, 0.4, -lr * 0.6))
        for k, tt in enumerate([0.3, 0.85, 1.4, 1.75, 2.1]):
            layers.append((drum(f0=58 + (k % 2) * 6), tt, 0.7, 0.0))
    # steel drawn, then the hit
    layers.append((pitch(src("sword_drawn.wav", 2.6, 3.2), rng.uniform(0.95, 1.05)), hit_t - 0.7, 0.4, lr * 0.3))
    layers.append((damp(src("clash_swing.wav", 0.42, 1.4), 0.12, 0.2), hit_t, 0.75, 0.0))
    layers.append((lp(src(PUNCH_H[i % 5]), 2500), hit_t + 0.02, 0.6, 0.0))
    return mix(layers, stereo=True)


# ---------------------------------------------------------------- the medic's shelf: healing arts (key of D)
SCALE = [293.66, 329.63, 369.99, 440.0, 493.88, 587.33, 659.26, 739.99, 880.0, 987.77]  # D major pentatonic, two octaves


def chime(f, dur=1.6, bright=1.0, decay=0.9):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = np.zeros(n)
    for k, (mult, amp, dk) in enumerate([(1, 1.0, decay), (2.0, 0.45 * bright, decay * 0.6), (3.0, 0.18 * bright, decay * 0.4),
                                         (4.07, 0.1 * bright, decay * 0.25), (6.2, 0.05 * bright, decay * 0.15)]):
        det = 1 + rng.uniform(-0.002, 0.002)
        x += amp * np.sin(2 * np.pi * f * mult * det * t + rng.uniform(0, 6.28)) * np.exp(-t / dk)
    return x * np.minimum(1, t / 0.008)


def pad(f, dur=1.4, attack=0.25):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = sum(np.sin(2 * np.pi * f * d * t) for d in (0.997, 1.0, 1.004)) / 3
    x += 0.3 * np.sin(2 * np.pi * f * 2 * t)
    e = np.minimum(1, t / attack) * np.exp(-np.maximum(0, t - attack) / (dur * 0.45))
    return lp(x * e, 2500)


def shimmer(dur=0.6, lo=4000, hi=9000):
    n = int(dur * SR)
    t = np.linspace(0, 1, n)
    x = bq(nrng.standard_normal(n), "band", [lo, hi]) * np.sin(np.pi * t) ** 2
    return x / (np.max(np.abs(x)) + 1e-9)


def sparkles(k, span=0.5):
    out = []
    for _ in range(k):
        f = rng.choice(SCALE[5:]) * rng.choice([2, 4])
        n = int(0.12 * SR)
        t = np.arange(n) / SR
        out.append((np.sin(2 * np.pi * f * t) * np.exp(-t / 0.035), rng.uniform(0.05, span), rng.uniform(0.06, 0.12)))
    return out


def heal(i):
    """One note of the scale per take (low to high), so a run of right answers walks a melody."""
    f = SCALE[i]
    layers = [(chime(f, decay=rng.uniform(0.7, 1.0)), 0.0, 0.8),
              (pad(f / 2, 1.2, 0.12), 0.0, 0.35),
              (shimmer(rng.uniform(0.4, 0.7)), 0.02, 0.12)]
    layers += sparkles(rng.randint(2, 4))
    return mix(layers)


def heal2(i):
    """Every fifth in a row: the spell takes properly. A chord, more light, the old healer's chime on top."""
    root = rng.choice([0, 1, 3])
    notes = [SCALE[root], SCALE[root + 2], SCALE[root + 5]]
    layers = [(chime(f, 2.0, bright=1.2), k * 0.05, 0.6) for k, f in enumerate(notes)]
    layers += [(pad(notes[0] / 2, 1.8, 0.2), 0.0, 0.4), (shimmer(0.9, 3500, 10000), 0.0, 0.18)]
    layers.append((hp(pitch(src("heal_rpg.wav"), 1.053), 1500), 0.08, 0.25))
    layers += sparkles(5, 0.8)
    return mix(layers)


def crackle(dur, density):
    n = int(dur * SR)
    x = np.zeros(n)
    t = 0
    while t < dur:
        t += rng.expovariate(density * (1 - 0.7 * t / dur))
        if t >= dur:
            break
        i = int(t * SR)
        k = min(n - i, int(0.004 * SR))
        x[i:i + k] += nrng.standard_normal(k) * rng.uniform(0.3, 1.0) * np.exp(-np.arange(k) / (0.0008 * SR))
    return bq(x, "band", [900, 5000])


def fizzle(i):
    """The spell slips: a note that sags and goes out, crackle, a puff, sometimes a sharp breath."""
    f = SCALE[(i * 3) % 7 + 2]
    n = int(0.6 * SR)
    t = np.arange(n) / SR
    bend = f * (1 - rng.uniform(0.18, 0.3) * (t / 0.6) ** 1.3) * (1 + 0.012 * np.sin(2 * np.pi * rng.uniform(6, 9) * t))
    tone = np.sin(2 * np.pi * np.cumsum(bend) / SR) * np.exp(-t / 0.22) * np.minimum(1, t / 0.01)
    tone += 0.3 * np.sin(2 * np.pi * np.cumsum(bend * 2.0) / SR) * np.exp(-t / 0.1)
    puff = lp(nrng.standard_normal(int(0.25 * SR)), 900) * np.exp(-np.arange(int(0.25 * SR)) / (0.06 * SR))
    layers = [(tone, 0.0, 0.55), (crackle(0.5, rng.uniform(25, 45)), 0.02, 0.5), (puff, 0.03, 0.45),
              (lp(src(SOFT_H[i % len(SOFT_H)]), 1500), 0.05, 0.35)]
    if i % 10 in (1, 4, 7, 9):
        layers.append((lp(grunt(i), 3000), rng.uniform(0.08, 0.15), 0.4))
    return mix(layers)


def crate(i):
    """Ten cards: a small ritual completes. A rising run into a chord; the old crate sound lands at 0.55 s."""
    start = rng.choice([0, 1, 2])
    run = [SCALE[start + k] for k in (0, 1, 2, 3, 5)]
    layers = [(chime(f, 1.8, bright=1.1, decay=0.8), k * rng.uniform(0.07, 0.09), 0.55) for k, f in enumerate(run)]
    layers += [(pad(run[0], 2.0, 0.3), 0.1, 0.45), (pad(run[2], 2.0, 0.3), 0.15, 0.3),
               (shimmer(1.2, 3000, 10000), 0.1, 0.2), (hp(pitch(src("heal_rpg.wav"), 1.053), 1200), 0.3, 0.3)]
    layers += sparkles(7, 1.1)
    return mix(layers)


os.makedirs(OUT, exist_ok=True)
for f in glob.glob(os.path.join(OUT, "*.ogg")):
    os.remove(f)
kind("hit", 12, hit, rms_db=-17, wet=0.14)
kind("heavy", 5, heavy, rms_db=-15.5, wet=0.2)
kind("rally", 3, rally, rms_db=-17, wet=0.28)
kind("miss", 8, miss, rms_db=-16.5, wet=0.14)
kind("fall", 5, fall, rms_db=-16, wet=0.2)
kind("charge", 6, charge, rms_db=-15, wet=0.18, size=0.3)
kind("charge_big", 2, lambda i: charge(i, big=True), rms_db=-14, wet=0.2, size=0.35)
kind("heal", 10, heal, rms_db=-19, wet=0.3, size=0.35)
kind("heal_strong", 4, heal2, rms_db=-17.5, wet=0.32, size=0.4)
kind("fizzle", 10, fizzle, rms_db=-18, wet=0.22, size=0.3)
kind("crate", 4, crate, rms_db=-17, wet=0.32, size=0.4)
total = sum(os.path.getsize(p) for v in made.values() for p in v)
print(json.dumps({k: len(v) for k, v in made.items()}), "%d KB" % (total // 1024))
