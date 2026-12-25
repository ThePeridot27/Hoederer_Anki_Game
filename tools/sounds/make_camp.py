"""Builds what is heard in the camp (D101): each sound is one thing in one place, mono; js/around.js puts them where they are.

    python tools/sounds/make_camp.py OUT ESC TALK

ESC: public domain clips out of ESC-50 (https://github.com/karolpiczak/ESC-50, audio/), only those its LICENSE marks CC0.
TALK: public domain readings from LibriVox. They are played backwards, slowed and heard through canvas or a wall: nobody
is meant to make out a word, and there is none to make out.
"""
import os
import subprocess
import sys

import numpy as np
import scipy.io.wavfile as wavfile
from scipy.signal import butter, fftconvolve, resample_poly, sosfiltfilt

SR = 44100
OUT, ESC, TALK = sys.argv[1:4]
rng = np.random.default_rng(5)
os.makedirs(OUT, exist_ok=True)


def load(path):
    r, x = wavfile.read(path)
    x = x.astype(np.float64) / 32768
    x = x if x.ndim == 1 else x.mean(1)
    return x if r == SR else resample_poly(x, SR, r)


def esc(n):
    x = load(f"{ESC}/{n}.wav")
    e = np.flatnonzero(np.abs(x) > 1e-4)  # some clips are filled up with silence
    return x[:e[-1] + 1] if len(e) else x


def band(x, lo=None, hi=None, n=2):
    if lo:
        x = sosfiltfilt(butter(n, lo, "hp", fs=SR, output="sos"), x)
    if hi:
        x = sosfiltfilt(butter(n, hi, "lp", fs=SR, output="sos"), x)
    return x


def rms(x):
    return float(np.sqrt(np.mean(x ** 2)) + 1e-9)


def slower(x, k):
    """Lower and slower by k, like a tape."""
    n = int(len(x) * k)
    return np.interp(np.linspace(0, len(x) - 1, n), np.arange(len(x)), x)


def chain(parts, fade=.6):
    """One after another, blended, and the end into the beginning: a loop without a seam."""
    f = int(fade * SR)
    up = np.sin(np.linspace(0, np.pi / 2, f))
    parts = [p / rms(p) for p in parts]
    total = sum(len(p) - f for p in parts)
    out = np.zeros(total)
    at = 0
    for p in parts:
        q = p.copy()
        q[:f] *= up
        q[-f:] *= up[::-1]
        i = (np.arange(len(q)) + at) % total
        np.add.at(out, i, q)
        at += len(p) - f
    return out


def soft(x, top=.9):
    return np.tanh(x / top) * top


def edges(x, a=.012, b=.12):
    x = x.copy()
    n, m = int(a * SR), min(len(x), int(b * SR))
    x[:n] *= np.linspace(0, 1, n)
    x[-m:] *= np.cos(np.linspace(0, np.pi / 2, m)) ** 2
    return x


def room(x, sec=1.6, wet=.35, lp=2600, early=()):
    n = int(sec * SR)
    ir = rng.standard_normal(n) * np.exp(-np.linspace(0, 7, n))
    ir = band(ir, 120, lp)
    ir /= np.sqrt((ir ** 2).sum())
    for t, g in early:
        ir[int(t * SR)] += g
    y = np.concatenate([x, np.zeros(n)])
    w = fftconvolve(x, ir)
    y[:len(w)] += wet * w
    return y


def save(name, x, level, q=2, loop=False):
    """level: loudness of a loop (rms), top of a single sound (peak)."""
    x = x - x.mean()
    x = x / rms(x) * level if loop else x / (np.abs(x).max() + 1e-9) * level
    x = soft(x, .92)
    a = (np.clip(x, -1, 1) * 32767).astype("<i2").tobytes()
    p = f"{OUT}/{name}.ogg"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "s16le", "-ar", str(SR), "-ac", "1", "-i", "-", "-ar", "32000", "-c:a", "libvorbis", "-q:a", str(q), p], input=a, check=True)
    print(f"{name:12s} {len(x) / SR:5.1f} s {os.path.getsize(p) // 1024:4d} kB  peak {np.abs(x).max():.2f} rms {rms(x):.3f}")


def noise(sec):
    return rng.standard_normal(int(sec * SR))


# ------------------------------------------------------------ fire: its breath, and what cracks in it
save("fire", chain([band(esc(n), 45, 950) for n in ("4-181563-A-12", "4-182369-A-12", "1-17808-B-12")], 1.0), .14, 2, True)


def cracks(x):
    """Only what cracks: the hiss of the tape between is let down."""
    x = x / np.median(np.abs(x))
    e = np.sqrt(np.convolve(x ** 2, np.ones(260) / 260, "same"))
    e = np.maximum.reduce([np.roll(e, k) for k in (0, 200, 500, 900)])
    return x * np.clip((e - 1.3) / 4.5, .05, 1)


save("crackle", chain([cracks(band(esc(n), 420)) for n in ("4-182368-A-12", "3-158476-A-12", "3-145774-A-12", "5-189212-A-12")], .5), .075, 3, True)
# ------------------------------------------------------------ wind: low over the wall, and high in the spruces
low = chain([band(esc(n), 60, 1500) for n in ("3-117504-A-16", "3-117504-B-16", "5-179496-A-16")], 1.4)
save("wind", low, .13, 1, True)
h = band(esc("1-29532-A-16"), 420, 2300, 3)
save("trees", chain([h, slower(h, 1.13), slower(h, .92)[::-1]], 1.0), .10, 1, True)


# ------------------------------------------------------------ canvas: a slack side fills and falls back
def flap(n, sec):
    x = np.zeros(int(sec * SR))
    t = 0
    k = rng.uniform(.8, 1.1)
    for i in range(n):
        d = int(rng.uniform(.10, .20) * SR)
        b = band(noise(d / SR + .1), 60, rng.uniform(420, 900))[:d] * np.exp(-np.linspace(0, 5.5, d)) * np.minimum(1, np.linspace(0, 14, d))
        b += .8 * np.sin(2 * np.pi * np.cumsum(np.linspace(95, 58, d)) / SR) * np.exp(-np.linspace(0, 7, d)) * b.std() * 2
        at = int(t * SR)
        m = min(d, len(x) - at)
        if m > 0:
            x[at:at + m] += b[:m] * k * rng.uniform(.5, 1) * .8 ** i
        t += rng.uniform(.07, .17)
    return edges(x + .10 * band(noise(sec), 900, 4200) * np.abs(band(x, None, 12)) / (np.abs(x).max() + 1e-9) * 6, .01, .3)


for i, (n, s) in enumerate(((2, .8), (4, 1.1), (3, 1.0), (6, 1.6)), 1):
    save(f"canvas_{i}", room(flap(n, s), .5, .12), .5)
# a pennant in the wind
sec = 7.0
t = np.arange(int(sec * SR)) / SR
beat = np.interp(t, np.linspace(0, sec, 60), rng.uniform(7, 15, 60))
fl = band(noise(sec), 260, 2100) * (.25 + .75 * np.clip(np.sin(2 * np.pi * np.cumsum(beat) / SR), 0, 1) ** 2.2) * np.interp(t, np.linspace(0, sec, 24), rng.uniform(.3, 1, 24))
save("flag", chain([fl], .8), .10, 1, True)


# ------------------------------------------------------------ people: no words, only that somebody is there
def phrases(files, k, seed):
    r = np.random.default_rng(seed)
    out = []
    for f in files:
        x = slower(load(f"{TALK}/{f}.wav")[::-1], k)
        x = band(x, 85, 3000)
        x /= rms(x)
        e = np.convolve(np.abs(x), np.ones(2200) / 2200, "same")
        quiet = np.flatnonzero(e < .25)
        at = 0
        while at < len(x) - SR * .5:  # cut where the reader breathes
            want = at + int(r.uniform(.9, 2.6) * SR)
            q = quiet[(quiet > want) & (quiet < want + SR * 1.5)]
            end = int(q[0]) if len(q) else min(len(x), want)
            out.append(edges(x[at:end], .03, .08))
            at = end
    r.shuffle(out)
    return out


def talk(a, b, sec, seed, lp, gap=(.25, 1.5)):
    r = np.random.default_rng(seed)
    x = np.zeros(int((sec + 6) * SR))
    t, who = .6, 0
    piles = [list(a), list(b)]
    while t < sec - 3:
        if not piles[who]:
            break
        p = piles[who].pop() * r.uniform(.6, 1)
        x[int(t * SR):int(t * SR) + len(p)] += p
        t += len(p) / SR + (r.uniform(*gap) if r.random() < .75 else r.uniform(2, 4.5))
        if r.random() < .6:
            who = 1 - who
    x = band(x, 90, lp, 4) + .05 * band(x, 90, lp * 2.6)
    return edges(room(x, .5, .35, 900)[:int(sec * SR)], .3, .6)


A = phrases(["l01", "l03", "l05", "l07"], 1.52, 1)   # a deep voice
B = phrases(["a0870", "a0890", "a0920", "l09"], 1.34, 2)  # a lighter man
C = phrases(["l10", "l12", "a0880", "a0930"], 1.12, 3)  # a woman
save("talk_1", talk(A, B, 24, 11, 430), .42, 1)
save("talk_2", talk(B[len(B) // 2:], C, 22, 12, 520), .42, 1)
save("talk_3", talk(C[len(C) // 2:], A[len(A) // 2:], 20, 13, 380, (.8, 3)), .42, 1)
save("cough_1", room(band(esc("2-98676-A-24"), 120, 2400), .8, .3), .5)
save("cough_2", room(band(esc("3-125418-A-24")[:int(2.4 * SR)], 110, 1500), .8, .35), .5)
save("laugh", room(band(esc("3-119459-A-26"), 100, 900), .7, .4, 900), .45)


# ------------------------------------------------------------ boots in the snow, one step at a time
def steps(name, first, lo=70, hi=6500):
    x = band(esc(name), lo, hi)
    e = np.sqrt(np.convolve(x ** 2, np.ones(900) / 900, "same"))
    g = np.convolve(e, np.ones(18000) / 18000, "same")
    on = (e > g * 1.12).astype(int)
    d = np.flatnonzero(np.diff(on) == 1)
    cut, last = [], -SR
    for i in d:
        if i - last > .36 * SR and i + .5 * SR < len(x):
            cut.append(i)
            last = i
    got = [(e[i:i + int(.3 * SR)].max(), i) for i in cut]
    got.sort(reverse=True)
    for k, (_, i) in enumerate(got[:4]):
        s = x[max(0, i - int(.03 * SR)):i + int(.46 * SR)]
        save(f"step_{first + k}", edges(s, .015, .16), .5, 2)
    return len(got)


print("steps", steps("5-263490-A-25", 1), steps("5-263491-A-25", 5))
# ------------------------------------------------------------ wood, birds, water, and far off
x = esc("5-191497-A-33")
save("creak_1", room(edges(band(x[:int(1.3 * SR)], 140, 5000), .03, .3), .6, .15), .4)
save("creak_2", room(edges(band(x[int(2.6 * SR):int(4.2 * SR)], 140, 5000), .05, .3), .6, .15), .4)
save("hinge", room(edges(band(esc("3-94355-A-33")[int(.1 * SR):int(2.6 * SR)], 120, 3800), .04, .4), 1.0, .3), .4)
far = ((.19, .30), (.41, .16), (.77, .08))
save("crow_1", room(edges(band(esc("4-138344-A-9")[:int(1.9 * SR)], 500, 3600), .02, .2), 2.2, .30, 3000, far), .4)
save("crow_2", room(edges(band(esc("1-56234-A-9")[:int(2.6 * SR)], 500, 3200), .02, .3), 2.2, .35, 3000, far), .4)
save("dog", room(edges(band(esc("2-122104-A-0"), 250, 1500), .02, .4), 2.6, .8, 1200, far), .3, 1)
save("drip", chain([band(esc("2-139748-A-15"), 250), band(esc("2-139749-A-15"), 250)], .5), .05, 2, True)
for i, (a, b) in enumerate(((0.02, .55), (1.3, 1.9)), 1):
    y = band(esc("5-257349-A-15"), 200)
    save(f"drop_{i}", room(edges(y[int(a * SR):int(b * SR)], .004, .2), 1.4, .6, 4000), .35)


def chop():
    """An axe on the block, across the yard: the blow, the wood, the wall answering."""
    n = int(.35 * SR)
    tt = np.arange(n) / SR
    y = band(noise(.35), 500, 3800)[:n] * np.exp(-tt * 95) * 1.2
    for f, g, d in ((178, 1.0, 26), (331, .7, 34), (742, .45, 60), (1190, .25, 85)):
        y += g * np.sin(2 * np.pi * f * rng.uniform(.96, 1.04) * tt + rng.uniform(0, 6)) * np.exp(-tt * d)
    return room(y, 1.1, .22, 2600, ((.085, .28), (.16, .12)))


for i in (1, 2, 3):
    save(f"chop_{i}", chop(), .5)
