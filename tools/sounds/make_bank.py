"""Builds the add-on's sounds from recorded instruments and objects (D83).

The takes made by make_sounds.py (v0.14) had the right character but no body: thin steel, thin chimes. Here each one is
layered with real recordings: a drum, a blow or an anvil under the steel; harp, hand chimes and strings under the
healing notes; paper, wood, coins and wax for what lies on the table. Every take starts with a moment of silence and a
soft edge, so that a sound card waking up can't bite off its beginning, and rings out to nothing at the end.

    python tools/sounds/make_bank.py OUT PREVIOUS VCSL VSCO-2-CE SFX_INDEX

PREVIOUS: the .ogg files of v0.15.0 (git show). The rest are CC0 libraries: see addon/web/sounds/CREDITS.txt.
"""
import glob
import os
import random
import re
import subprocess
import sys

import numpy as np
from scipy.signal import butter, fftconvolve, sosfilt

SR = 44100
OUT, OLD, VCSL, VSCO, SFX = sys.argv[1:6]
ONLY = sys.argv[6].split(",") if len(sys.argv) > 6 else None
PRE = 0.028  # silence before the first edge
rng, nrng = random.Random(1), np.random.default_rng(1)
CACHE = {}


# ---------------------------------------------------------------- basics (everything is stereo: n x 2)
def load(path):
    if path not in CACHE:
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
        CACHE[path] = np.frombuffer(raw, np.float32).astype(np.float64).reshape(-1, 2)
    return CACHE[path]


def trim(x, before=0.004, level=0.02):
    """From just before the sound starts."""
    a = np.abs(x).max(axis=1)
    on = int(np.argmax(a > level * a.max()))
    x = x[max(0, on - int(before * SR)):].copy()
    f = min(int(before * SR), len(x))
    x[:f] *= np.linspace(0, 1, f)[:, None]
    return x


def norm(x):
    return x / (np.abs(x).max() + 1e-9)


def pitch(x, semis):
    k = 2 ** (semis / 12)
    n = int(len(x) / k)
    t = np.arange(n) * k
    return np.stack([np.interp(t, np.arange(len(x)), x[:, c]) for c in range(2)], axis=1)


def filt(x, kind, hz, order=2):
    return sosfilt(butter(order, np.array(hz) / (SR / 2), kind, output="sos"), x, axis=0)


def lp(x, hz, o=2): return filt(x, "low", hz, o)
def hp(x, hz, o=2): return filt(x, "high", hz, o)


def cut(x, length, fade):
    """The first `length` seconds, the last `fade` of them dying away."""
    x = x[: int(length * SR)].copy()
    f = min(int(fade * SR), len(x))
    x[-f:] *= (0.5 + 0.5 * np.cos(np.linspace(0, np.pi, f)))[:, None]
    return x


def decay(x, tau, after=0.0):
    t = np.arange(len(x)) / SR
    return x * np.exp(-np.maximum(0, t - after) / tau)[:, None]


def swell(x, attack):
    f = min(int(attack * SR), len(x))
    x = x.copy()
    x[:f] *= (np.sin(np.linspace(0, np.pi / 2, f)) ** 2)[:, None]
    return x


def pan(x, p):
    a = (p + 1) * np.pi / 4
    return x * np.array([np.cos(a), np.sin(a)]) * np.sqrt(2)


def mix(layers):
    """[(signal, start in seconds, gain in dB)]"""
    layers = [l for l in layers if l is not None]
    n = max(int(s * SR) + len(x) for x, s, g in layers)
    out = np.zeros((n, 2))
    for x, s, g in layers:
        i = int(s * SR)
        out[i:i + len(x)] += x * 10 ** (g / 20)
    return out


ROOMS = {}


def room(x, wet, seconds, dark=4500, gap=0.012):
    """A plain hall: decaying noise, different left and right, darker as it dies."""
    key = (seconds, dark)
    if key not in ROOMS:
        g = np.random.default_rng(7)
        n = int(seconds * 1.3 * SR)
        t = np.arange(n) / SR
        w = g.standard_normal((n, 2))
        early, late = lp(w, dark), lp(w, dark * 0.4)
        k = np.exp(-t / (seconds * 0.12))[:, None]
        ir = (early * k + late * (1 - k) * 1.3) * np.exp(-6.9 * t / seconds)[:, None]
        ir = hp(ir, 260)  # no boom
        ir = np.concatenate([np.zeros((int(gap * SR), 2)), ir])
        ROOMS[key] = ir / np.sqrt((ir ** 2).sum(axis=0))
    ir = ROOMS[key]
    tail = np.stack([fftconvolve(x[:, c], ir[:, c]) for c in range(2)], axis=1)
    out = tail * wet
    out[: len(x)] += x
    return out


KW = None


def loudness(x):
    """The loudest 200 ms, weighted roughly the way ears do (K-weighting), in dB."""
    y = hp(x, 60) + 0.58 * hp(x, 1500, 1)
    e = (y ** 2).mean(axis=1)
    w = int(0.2 * SR)
    e = np.convolve(e, np.ones(w) / w, mode="full")
    return 10 * np.log10(e.max() + 1e-12)


def limit(x, ceiling=0.84):
    """Hold peaks down smoothly instead of clipping them."""
    from scipy.ndimage import maximum_filter1d, uniform_filter1d
    a = np.abs(x).max(axis=1)
    need = np.minimum(1, ceiling / np.maximum(maximum_filter1d(a, int(0.006 * SR)), 1e-9))
    return x * uniform_filter1d(np.minimum(need, np.minimum(np.roll(need, 60), np.roll(need, -60))), int(0.004 * SR))[:, None]


def finish(x, db, tail=0.25, low=45):
    x = hp(x, low)
    for _ in range(3):  # the limiter takes a little away: bring it back
        x = limit(x * 10 ** ((db - loudness(x)) / 20))
    a = np.abs(x).max(axis=1)
    end = np.where(a > 0.0009)[0][-1] + 1  # about -61 dB
    x = x[: min(len(x), end + int(0.05 * SR))]
    f = min(int(tail * SR), len(x) // 2)
    x[-f:] *= (0.5 + 0.5 * np.cos(np.linspace(0, np.pi, f)))[:, None]
    return np.concatenate([np.zeros((int(PRE * SR), 2)), x, np.zeros((int(0.03 * SR), 2))])


def write(name, i, x):
    p = subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f64le", "-ar", str(SR), "-ac", "2", "-i", "-", "-c:a", "libvorbis", "-q:a", "3.5",
                        os.path.join(OUT, "%s_%02d.ogg" % (name, i + 1))], input=np.ascontiguousarray(x).tobytes(), capture_output=True)
    if p.returncode:
        raise SystemExit(p.stderr.decode())


def kind(name, n, make, db, **fin):
    if ONLY and name not in ONLY:
        return
    global rng, nrng
    seed = sum(ord(c) * (k + 3) for k, c in enumerate(name))
    rng, nrng = random.Random(seed), np.random.default_rng(seed)
    for f in glob.glob(os.path.join(OUT, name + "_[0-9][0-9].ogg")):
        os.remove(f)
    d = []
    for i in range(n):
        x = finish(make(i), db, **fin)
        d.append(len(x) / SR)
        write(name, i, x)
    print("%-12s %2d takes, %.1f to %.1f s" % (name, n, min(d), max(d)))


# ---------------------------------------------------------------- the recordings
def old(name, i):
    fs = sorted(f for f in glob.glob(os.path.join(OLD, name + "_[0-9][0-9].ogg")))
    return trim(load(fs[i % len(fs)]), 0.006, 0.01)


def sfx(pattern, i=0):
    fs = sorted(glob.glob(os.path.join(SFX, "audio", pattern)))
    if not fs:
        raise FileNotFoundError(pattern)
    return norm(trim(load(fs[i % len(fs)])))


NAMES = {"C": 0, "C#": 1, "D": 2, "D#": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "G#": 8, "A": 9, "A#": 10, "B": 11}


def midi(name):
    m = re.fullmatch(r"([A-G]#?)(-?\d)", name)
    return NAMES[m.group(1)] + 12 * (int(m.group(2)) + 1)


# instrument -> (files, note name in the file name, octaves between that name and what sounds)
INSTR = {
    "harp": (os.path.join(VCSL, "**", "Concert Harp", "**", "KSHarp_*_mf1.wav"), r"KSHarp_([A-G]#?\d)_", 0),
    "harpf": (os.path.join(VCSL, "**", "Concert Harp", "**", "KSHarp_*_f1.wav"), r"KSHarp_([A-G]#?\d)_", 0),
    "chime": (os.path.join(VCSL, "**", "Hand Chimes", "**", "sus_*_r01_main.wav"), r"sus_([A-G]#?\d)_", 1),
    "glock": (os.path.join(VCSL, "**", "Glockenspiel", "**", "glock_soft_*_01.wav"), r"glock_soft_([A-G]#?\d)_", 1),
    "violin": (os.path.join(VSCO, "Strings", "Violin Section", "**", "VlnEns_susVib_*_v1.wav"), r"susVib_([A-G]#?\d)_", 1),
    "viola": (os.path.join(VSCO, "Strings", "Viola Section", "**", "ViolaEns_susvib_*_v1_1.wav"), r"susvib_([A-G]#?\d)_", 1),
    "cello": (os.path.join(VSCO, "Strings", "Cello Section", "**", "susvib_*_v1_1.wav"), r"susvib_([A-G]#?\d)_", 1),
    "pizz": (os.path.join(VSCO, "Strings", "Cello Section", "**", "pizzT_*_v1_RR1.wav"), r"pizzT_([A-G]#?\d)_", 1),
    "horn": (os.path.join(VSCO, "Brass", "F Horn", "sus", "MOHorn_sus_*_v3_1.wav"), r"sus_([A-G]#?\d)_", 1),
    "hornsoft": (os.path.join(VSCO, "Brass", "F Horn", "sus", "MOHorn_sus_*_v2_1.wav"), r"sus_([A-G]#?\d)_", 1),
    "trombone": (os.path.join(VSCO, "Brass", "Tenor Trombone", "sus", "tenortbn_sus_*_v2_1.wav"), r"sus_([A-G]#?\d)_", 1),
}
LISTS = {}


def note(instr, name):
    """One note: the nearest recorded one, moved the rest of the way; its loudest moment at 0 dB."""
    if instr not in LISTS:
        pat, rx, octaves = INSTR[instr]
        LISTS[instr] = sorted((midi(re.search(rx, os.path.basename(f)).group(1)) + 12 * octaves, f) for f in glob.glob(pat, recursive=True))
        if not LISTS[instr]:
            raise FileNotFoundError(pat)
    want = midi(name)
    m, f = min(LISTS[instr], key=lambda p: abs(p[0] - want))
    return norm(pitch(trim(load(f), 0.004, 0.03), want - m + (0.1 if instr.startswith("harp") else 0)))  # that harp stands 10 cents flat


TIMP = {1: 41.5, 2: 46.72, 3: 49.54}  # what the drums were tuned to (measured), as MIDI numbers


def timpani(name, hard=3, rr=1):
    want = midi(name)
    d = min(TIMP, key=lambda k: abs(TIMP[k] - want))
    fs = glob.glob(os.path.join(VSCO, "Percussion", "Timpani", "**", "Timpani%d_Hit_v*_rr%d_Sum.wav" % (d, rr)), recursive=True)
    f = min(fs, key=lambda f: abs(int(re.search(r"_v(\d)", f).group(1)) - hard))
    return norm(cut(decay(pitch(trim(load(f)), want - TIMP[d]), 1.1), 2.6, 1.6))


def bassdrum(v, rr=1):
    return norm(trim(load(os.path.join(VSCO, "Percussion", "BDrumNewhit_v%d_rr%d_Sum.wav" % (v, rr)))))


def snareroll(v):
    return norm(trim(load(os.path.join(VSCO, "Percussion", "Snare2-rollNS_v%d_rr1_Sum.wav" % v))))


def anvil(i):
    fs = sorted(glob.glob(os.path.join(VCSL, "**", "Anvil", "**", "Anvil_Hit*_v[12]_rr1_Mid.wav"), recursive=True))
    return norm(trim(load(fs[i % len(fs)])))


def windchimes(name):
    return norm(trim(load(glob.glob(os.path.join(VCSL, "**", "windchimes_%s.wav" % name), recursive=True)[0])))


def ring(x, length, tau):
    return cut(decay(x, tau), length, length * 0.5)


# ---------------------------------------------------------------- the medic's shelf
SCALE = ["D4", "E4", "F#4", "A4", "B4", "D5", "E5", "F#5", "A5", "B5"]
ROOT = {"D4": "D3", "E4": "A2", "F#4": "D3", "A4": "A2", "B4": "B2", "D5": "D3", "E5": "A2", "F#5": "B2", "A5": "D3", "B5": "G2"}


def heal(i):  # a harp string and a hand chime on the note, breath of strings under it, the old shimmer on top
    n = SCALE[i]
    return room(mix([
        (pan(ring(note("harp", n), 2.6, 0.9), -0.12), 0.0, -2),
        (pan(ring(note("harp", ROOT[n]), 2.4, 0.8), 0.1), 0.0, -8),
        (pan(ring(note("chime", n if midi(n) < 80 else n), 2.6, 0.75), 0.15), 0.006, -10),
        (swell(cut(lp(note("violin", n), 3200)[int(0.35 * SR):], 1.7, 1.1), 0.35), 0.03, -19),
        (cut(hp(norm(old("heal", i)), 300), 2.2, 1.0), 0.0, -9),
    ]), 0.30, 1.7)


CHORDS = [["D3", "A3", "D4", "F#4", "A4", "D5"], ["B2", "F#3", "B3", "D4", "F#4", "B4"], ["G2", "D3", "G3", "B3", "D4", "G4"], ["A2", "E3", "A3", "C#4", "E4", "A4"]]


def heal_strong(i):  # the end of a phrase: the harp rolls the chord, strings and chimes open under it
    ch = CHORDS[i]
    ls = [(pan(ring(note("harp", n), 3.2, 1.2), -0.3 + 0.12 * k), 0.045 * k, -5 + (1.5 if k == 5 else 0)) for k, n in enumerate(ch)]
    ls += [(pan(swell(cut(lp(note(ins, n), 3600)[int(0.25 * SR):], 2.7, 1.7), 0.5), p), 0.05, g) for ins, n, p, g in
           (("cello", ch[0], 0.25, -17), ("viola", ch[2], 0.1, -19), ("violin", ch[4], -0.2, -20), ("violin", ch[5], -0.3, -21))]
    ls += [(pan(ring(note("chime", ch[5]), 3.0, 1.0), 0.2), 0.24, -11), (pan(ring(note("glock", ch[3][:-1] + str(int(ch[3][-1]) + 2)), 2.0, 0.6), 0.35), 0.29, -21),
           (cut(lp(windchimes("fastAsc1"), 9000), 2.2, 1.4), 0.10, -27), (cut(hp(norm(old("heal_strong", i)), 900), 2.6, 1.3), 0.02, -14)]
    return room(mix(ls), 0.30, 2.1)


FALLS = [("F#3", "E3"), ("E3", "D3"), ("D3", "B2"), ("A3", "F#3"), ("F#3", "D3"), ("B3", "A3"), ("E3", "B2"), ("A3", "E3")]


def fizzle(i):  # not a punishment: the light goes out, and two low plucked notes step down
    a, b = FALLS[i]
    return room(mix([
        (swell(cut(lp(norm(old("fizzle", i)), 2600), 1.2, 0.7), 0.03), 0.0, -9),
        (pan(ring(note("pizz", a), 1.3, 0.35), -0.1), 0.02, -7), (pan(ring(note("pizz", b), 1.6, 0.45), 0.1), 0.19, -5),
        (ring(lp(note("harp", b), 1500), 1.8, 0.5), 0.19, -12),
    ]), 0.24, 1.3)


def paper_turn(i, bright=6800):
    """A page: lifted, carried over, laid down."""
    body = [sfx("rpg-audio/bookFlip2.ogg"), sfx("rpg-audio/bookFlip3.ogg"), sfx("rpg-audio/bookFlip1.ogg")][i % 3]
    body = pitch(body, [-1.5, -3.5, -1.0, -3.0, -5.0, -2.2][i % 6])
    air = lp(hp(nrng.standard_normal((int(0.34 * SR), 2)), 700), 3600) * (np.sin(np.linspace(0, np.pi, int(0.34 * SR))) ** 2)[:, None]
    return mix([(lp(body, bright), 0.03, 0), (norm(air), 0.0, -17), (cut(lp(sfx("rpg-audio/bookPlace%d.ogg" % (1 + i % 3)), 900), 0.16, 0.1), 0.03 + 0.72 * len(body) / SR, -13)])


def reveal(i): return room(paper_turn(i), 0.10, 0.6)


def book(i):  # the shelf opens: a cover, then a page
    return room(mix([(lp(pitch(sfx("rpg-audio/bookPlace%d.ogg" % (2 + i)), -4), 2600), 0.0, -3), (pitch(sfx("rpg-audio/bookOpen.ogg"), -2), 0.10, -7), (paper_turn(2 + i), 0.24, -2)]), 0.14, 0.7)


def close(i):  # the shelf's last page: the book shuts, and the tune comes home
    ch = [CHORDS[0], ["D3", "A3", "E4", "F#4", "A4", "D5"]][i % 2]
    ls = [(lp(pitch(sfx("rpg-audio/bookClose.ogg"), -3), 3200), 0.0, -1), (cut(bassdrum(1), 0.6, 0.4), 0.01, -15)]
    ls += [(pan(ring(note("harp", n), 3.6, 1.4), -0.3 + 0.12 * k), 0.42 + 0.11 * k, -7) for k, n in enumerate(ch)]
    ls += [(pan(swell(cut(lp(note(ins, n), 3200)[int(0.25 * SR):], 3.4, 2.2), 0.7), p), 0.5, g) for ins, n, p, g in (("cello", ch[0], 0.25, -17), ("viola", ch[1], 0.1, -19), ("violin", ch[3], -0.2, -20))]
    ls += [(pan(ring(note("chime", ch[-1]), 3.2, 1.1), 0.2), 1.02, -13)]
    return room(mix(ls), 0.28, 2.1)


def crate(i):  # a crate set down, the latch, coins counted out, and the old tune
    t = 0.0
    return room(mix([
        (lp(sfx("impact-sounds/impactWood_heavy_00%d.ogg" % i), 3800), t, -3), (cut(bassdrum(2), 0.5, 0.35), t, -11), (lp(sfx("impact-sounds/impactPlank_medium_00%d.ogg" % i), 3000), t + 0.05, -10),
        (lp(sfx("rpg-audio/metalLatch.ogg"), 7000), t + 0.24, -13), (lp(pitch(sfx("rpg-audio/handleCoins%s.ogg" % ("" if i % 2 == 0 else "2")), -2), 8500), t + 0.40, -13),
        (cut(norm(old("crate", i)), 3.0, 1.2), t + 0.16, -5), (pan(ring(note("harp", "D4"), 2.2, 0.8), -0.15), t + 0.62, -11), (pan(ring(note("harp", "A4"), 2.2, 0.8), 0.0), t + 0.74, -11), (pan(ring(note("harp", "D5"), 2.4, 0.9), 0.15), t + 0.88, -9),
    ]), 0.18, 1.2)


# ---------------------------------------------------------------- the Siege and the watch
def hit(i):  # the old steel, with something behind it
    s = i % 4
    low = [lambda: lp(sfx("impact-sounds/impactPunch_heavy_00%d.ogg" % (i % 5)), 900), lambda: cut(bassdrum(2, 1 + i % 2), 0.35, 0.25),
           lambda: lp(sfx("impact-sounds/impactSoft_heavy_00%d.ogg" % (i % 5)), 1100), lambda: lp(sfx("impact-sounds/impactPlate_medium_00%d.ogg" % (i % 5)), 1600)][s]()
    return room(mix([
        (lp(norm(old("hit", i)), 9500), 0.0, -2), (low, 0.115, [-4, -5, -3, -6][s]),
        (pan(ring(lp(pitch(anvil(i), rng.uniform(-5, 1)), 5200), 0.9, 0.16), rng.uniform(-0.3, 0.3)), 0.118, -15 if s != 2 else -21),
        (lp(sfx("rpg-audio/cloth%d.ogg" % (1 + i % 4)), 3000), 0.02, -20),
    ]), 0.13, 0.9)


def heavy(i):
    return room(mix([
        (lp(norm(old("heavy", i)), 9000), 0.0, -2), (cut(bassdrum(5, 1 + i % 2), 0.9, 0.6), 0.14, -4), (lp(sfx("impact-sounds/impactPunch_heavy_00%d.ogg" % i), 1200), 0.145, -5),
        (pan(ring(lp(pitch(anvil(i + 2), rng.uniform(-7, -3)), 4600), 1.3, 0.28), rng.uniform(-0.3, 0.3)), 0.148, -11), (lp(sfx("impact-sounds/impactPlate_heavy_00%d.ogg" % i), 3500), 0.16, -12),
    ]), 0.17, 1.2)


def miss(i):  # a blow taken: heavier, with the breath left in
    return room(mix([
        (norm(old("miss", i)), 0.0, -2), (cut(bassdrum(3, 1 + i % 2), 0.5, 0.35), 0.012, -7), (lp(sfx("impact-sounds/impactSoft_heavy_00%d.ogg" % (i % 5)), 1300), 0.012, -5),
        (lp(sfx("rpg-audio/clothBelt%s.ogg" % ("" if i % 2 else "2")), 5000), 0.16, -17),
    ]), 0.13, 0.9)


def fall(i):
    return room(mix([
        (norm(old("fall", i)), 0.0, -2), (cut(bassdrum(4, 1 + i % 2), 0.7, 0.5), 0.45 + 0.02 * i, -5), (lp(sfx("rpg-audio/cloth1.ogg"), 1800), 0.40, -11), (lp(sfx("impact-sounds/impactWood_heavy_00%d.ogg" % i), 700), 0.47, -9),
        (lp(sfx("rpg-audio/clothBelt.ogg"), 4200), 0.5, -18),
    ]), 0.16, 1.2)


def call(notes, soft=False):
    """Two horns and a trombone below: [(note, start, length)]"""
    ls = []
    for n, s, d in notes:
        x = note("hornsoft" if soft else "horn", n)
        ls.append((pan(swell(cut(x, d + 0.35, 0.4), 0.02), -0.2), s, -4))
        ls.append((pan(swell(cut(pitch(x, 0.07), d + 0.3, 0.35), 0.03), 0.25), s + 0.012, -7))
        ls.append((swell(cut(lp(note("trombone", n[:-1] + str(int(n[-1]) - 1)), 1500), d + 0.35, 0.4), 0.04), s, -9))
    return ls


def rally(i):  # every tenth in a row: the horns answer, and the line with them
    c = [[("A3", 0.0, 0.16), ("D4", 0.2, 0.9)], [("D4", 0.0, 0.14), ("D4", 0.17, 0.14), ("A4", 0.34, 0.8)], [("F#3", 0.0, 0.16), ("A3", 0.18, 0.16), ("D4", 0.36, 0.85)]][i]
    return room(mix(call(c) + [(timpani("D2", 3), c[-1][1], -5), (timpani("A2", 1), 0.0, -9), (cut(lp(snareroll(3), 6000), 0.5, 0.2), 0.0, -22), (norm(old("rally", i)), 0.05, -7)]), 0.26, 1.9)


def complete(i):  # a session done: drums, then the horns bring it home
    c = [[("D3", 0.62, 0.3), ("A3", 0.98, 0.3), ("D4", 1.34, 1.5)], [("A3", 0.62, 0.22), ("B3", 0.88, 0.22), ("D4", 1.14, 0.3), ("A4", 1.5, 1.3)], [("D4", 0.62, 0.3), ("A3", 0.98, 0.3), ("D4", 1.34, 0.24), ("F#4", 1.62, 1.3)]][i]
    land = c[-1][1]
    ls = call(c) + [(timpani("D2", 3), 0.0, -4), (timpani("A2", 1), 0.26, -8), (timpani("D2", 3, 2), 0.42, -6), (timpani("D2", 4), land, -2), (cut(bassdrum(5), 1.1, 0.8), land, -7)]
    ls += [(pan(swell(cut(lp(note(ins, n), 3400)[int(0.2 * SR):], 2.4, 1.5), 0.3), p), land, g) for ins, n, p, g in (("cello", "D3", 0.3, -14), ("viola", "A3", 0.1, -16), ("violin", "F#4", -0.25, -17))]
    return room(mix(ls), 0.28, 2.2)


# ---------------------------------------------------------------- things on the table
def paper(i): return room(mix([(paper_turn(1 + i, 5200), 0.0, -3), (lp(pitch(sfx("casino-audio/cards-pack-open-2.ogg"), -6), 3000), 0.02, -19)]), 0.10, 0.6)


def seal(i):  # wax cracks, the letter opens
    crack = mix([(lp(sfx("impact-sounds/impactGlass_light_00%d.ogg" % i), 3800), 0.0, -8), (lp(sfx("impact-sounds/impactWood_light_00%d.ogg" % i), 2600), 0.0, -2), (lp(sfx("impact-sounds/impactGeneric_light_00%d.ogg" % (i + 1)), 3000), 0.055, -7)])
    return room(mix([(crack, 0.0, 0), (paper_turn(i, 5600), 0.2, -4), (paper_turn(i + 3, 4800), 0.55, -8)]), 0.14, 0.9)


def chest(i):  # the latch, then the lid
    return room(mix([(lp(sfx("rpg-audio/metalLatch.ogg"), 6000), 0.0, -6), (lp(pitch(sfx("rpg-audio/creak%d.ogg" % (2 - i)), -5), 2600), 0.12, -7), (lp(sfx("impact-sounds/impactWood_medium_00%d.ogg" % i), 1800), 0.66, -8)]), 0.16, 0.9)


def stamp(i):  # a seal pressed into the map: a thud through the paper, the wax letting go
    return room(mix([(lp(sfx("impact-sounds/impactSoft_medium_00%d.ogg" % i), 1500), 0.0, -2), (cut(bassdrum(1), 0.3, 0.22), 0.0, -9), (lp(sfx("impact-sounds/impactWood_medium_00%d.ogg" % (i + 1)), 1300), 0.004, -8),
                     (lp(pitch(sfx("impact-sounds/impactGeneric_light_00%d.ogg" % i), -4), 2600), 0.16, -15)]), 0.10, 0.7)


def step(i):  # the company, walking on through snow
    return room(cut(lp(sfx("impact-sounds/footstep_snow_00%d.ogg" % i), 5200), 0.4, 0.2), 0.06, 0.5)


def click(i): return room(cut(lp(pitch(sfx("impact-sounds/impactWood_light_00%d.ogg" % i), 3), 3600), 0.16, 0.12), 0.08, 0.4)


# ---------------------------------------------------------------- Dagmar's stall and the satchel (D86)
def hiss(seconds, lo, hi):
    n = nrng.standard_normal((int(seconds * SR), 2))
    return hp(lp(n, hi), lo) / 3


def coin(i):  # coppers counted out on the board, and the thing pushed across it
    return room(mix([
        (lp(pitch(sfx("rpg-audio/handleCoins%s.ogg" % ("" if i % 2 == 0 else "2")), -1.5 - i * 0.4), 8000), 0.0, -4), (lp(sfx("impact-sounds/impactWood_medium_00%d.ogg" % i), 2600), 0.42, -6),
        (cut(bassdrum(1), 0.3, 0.2), 0.42, -14), (pan(ring(note("harp", "A4" if i % 2 else "D5"), 1.8, 0.6), 0.1), 0.50, -15),
    ]), 0.14, 0.9)


def satchel(i):
    return room(mix([(lp(sfx("rpg-audio/handleSmallLeather%s.ogg" % ("" if i else "2")), 6000), 0.0, -3), (lp(sfx("rpg-audio/beltHandle%d.ogg" % (1 + i)), 5500), 0.10, -9)]), 0.09, 0.5)


def shield(i):  # the blow lands on boards and iron, and stops there
    return room(mix([
        (lp(sfx("impact-sounds/impactWood_heavy_00%d.ogg" % i), 3200), 0.012, -2), (cut(bassdrum(5, 1 + i % 2), 0.8, 0.55), 0.012, -4), (lp(sfx("impact-sounds/impactPlate_heavy_00%d.ogg" % i), 4200), 0.02, -9),
        (pan(ring(lp(pitch(anvil(i), -7), 3400), 1.1, 0.26), 0.15), 0.02, -14), (lp(sfx("rpg-audio/clothBelt.ogg"), 4200), 0.22, -18),
    ]), 0.16, 1.1)


def match(i):  # the strike, the flare, and the wick taking it
    scratch = hiss(0.17, 2600, 8500) * (0.45 + 0.55 * np.abs(np.sin(np.linspace(0, 58 + 9 * i, int(0.17 * SR)))))[:, None]
    flare = decay(swell(hiss(1.3, 300, 3200), 0.09), 0.34, 0.12)
    return room(mix([(cut(scratch, 0.17, 0.05), 0.0, -7), (flare, 0.13, -5), (cut(lp(hiss(1.6, 60, 420), 420), 1.6, 1.2), 0.2, -9), (pan(ring(note("harp", "D5"), 2.0, 0.7), 0.0), 0.62, -14)]), 0.10, 0.7)


def snuff(i):  # it burns to the last mark: a breath, two notes and the coppers
    return room(mix([
        (cut(swell(hiss(0.5, 350, 1900), 0.16), 0.5, 0.3), 0.0, -9), (pan(ring(note("harp", "D4"), 2.4, 0.9), -0.15), 0.34, -6), (pan(ring(note("harp", "A4"), 2.6, 0.9), 0.15), 0.56, -6),
        (lp(pitch(sfx("rpg-audio/handleCoins%s.ogg" % ("" if i else "2")), -2), 7500), 0.74, -11),
    ]), 0.18, 1.2)


def boots(i):  # two of them, going off through the snow
    out = []
    for k in range(9):
        far = k / 9
        x = cut(lp(sfx("impact-sounds/footstep_snow_00%d.ogg" % ((k + i) % 5)), 5200 - 3600 * far), 0.4, 0.2)
        out.append((pan(x, -0.25 + 0.7 * far + (0.12 if k % 2 else -0.12)), max(0.0, 0.30 * k + rng.uniform(-0.03, 0.03) + (0.09 if k % 2 else 0)), -3 - 15 * far))
    return room(mix(out + [(lp(sfx("rpg-audio/clothBelt2.ogg"), 4000), 0.05, -14)]), 0.12, 0.8)


def pour(i):  # the lid, the water, the cup set down
    n = int(1.9 * SR)
    t = np.arange(n) / SR
    drops = np.zeros((n, 2))
    for _ in range(170):
        at, f, d = rng.uniform(0, 1.75), rng.uniform(420, 1500), rng.uniform(0.012, 0.04)
        q = t - at
        w = np.where(q > 0, np.exp(-np.maximum(q, 0) / d) * np.sin(2 * np.pi * f * (1 + 2.2 * np.maximum(q, 0)) * np.maximum(q, 0)), 0) * rng.uniform(0.2, 1)
        p = rng.uniform(0.35, 0.65)
        drops += np.stack([w * (1 - p), w * p], axis=1)
    env = (np.clip(t / 0.15, 0, 1) * np.clip((1.9 - t) / 0.35, 0, 1))[:, None]
    return room(mix([(lp(sfx("rpg-audio/metalPot%d.ogg" % (1 + i)), 4200), 0.0, -12), (norm(drops * env), 0.35, -6), (norm(hiss(1.9, 500, 3000) * env), 0.35, -17), (lp(sfx("impact-sounds/impactWood_light_00%d.ogg" % i), 2600), 2.35, -9)]), 0.10, 0.7)


kind("coin", 4, coin, -21.0, tail=0.3)
kind("satchel", 2, satchel, -25.0, tail=0.12)
kind("shield", 3, shield, -15.5, tail=0.3)
kind("match", 2, match, -23.0, tail=0.3)
kind("snuff", 2, snuff, -20.5, tail=0.5)
kind("boots", 2, boots, -24.0, tail=0.2)
kind("pour", 2, pour, -24.0, tail=0.2)
kind("heal", 10, heal, -20.5, tail=0.5)
kind("heal_strong", 4, heal_strong, -18.5, tail=0.6)
kind("fizzle", 8, fizzle, -22.0, tail=0.35)
kind("reveal", 6, reveal, -27.0, tail=0.12)
kind("book", 2, book, -24.0, tail=0.15)
kind("close", 2, close, -20.5, tail=0.7)
kind("crate", 4, crate, -19.0, tail=0.5)
if ONLY:  # the battle under the Siege and the watch until v0.24; since then make_halls.py makes these kinds (D108)
    kind("hit", 12, hit, -15.5)
    kind("heavy", 5, heavy, -13.5, tail=0.35)
    kind("miss", 8, miss, -16.5)
    kind("fall", 5, fall, -15.5, tail=0.3)
    kind("rally", 3, rally, -14.5, tail=0.5)
    kind("complete", 3, complete, -15.0, tail=0.6)
kind("paper", 3, paper, -28.0, tail=0.12)
kind("seal", 2, seal, -22.0, tail=0.2)
kind("chest", 2, chest, -22.0, tail=0.2)
kind("click", 4, click, -27.0, tail=0.06, low=120)
kind("stamp", 3, stamp, -21.0, tail=0.12)
kind("step", 5, step, -30.0, tail=0.08, low=90)
