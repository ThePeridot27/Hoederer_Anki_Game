"""What is heard round the medic's shelf (the four themes): beds that go on, and single things that come now and then. Mono; the page puts them left or right.

    python tools/sounds/make_shelf.py OUT ESC

ESC: public domain clips out of ESC-50 (https://github.com/karolpiczak/ESC-50, audio/), only those its LICENSE marks CC0; who made them stands in CREDITS_shelf.txt.
Everything else the shelf plays (wind, trees, fire, crackle, drip, drops, creaks, canvas, crows, steps, lamps, paper) is already in the add-on.
"""
import os
import subprocess
import sys

import numpy as np
import scipy.io.wavfile as wavfile
from scipy.signal import butter, fftconvolve, resample_poly, sosfiltfilt

SR = 44100
OUT, ESC = sys.argv[1:3]
rng = np.random.default_rng(11)
os.makedirs(OUT, exist_ok=True)


def esc(n):
    r, x = wavfile.read(f"{ESC}/{n}.wav")
    x = x.astype(np.float64) / 32768
    x = x if x.ndim == 1 else x.mean(1)
    x = x if r == SR else resample_poly(x, SR, r)
    e = np.flatnonzero(np.abs(x) > 1e-4)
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
    return np.interp(np.linspace(0, len(x) - 1, int(len(x) * k)), np.arange(len(x)), x)


def chain(parts, fade=.9):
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
        np.add.at(out, (np.arange(len(q)) + at) % total, q)
        at += len(p) - f
    return out


def far(x, wet=.5, sec=1.8, hi=2200, lo=150):
    """Out of the distance: duller, and the air round it."""
    n = int(sec * SR)
    ir = band(rng.standard_normal(n) * np.exp(-np.linspace(0, 7, n)), lo, hi)
    ir /= np.sqrt((ir ** 2).sum())
    x = band(x, lo, hi)
    y = np.concatenate([x, np.zeros(n)])
    w = fftconvolve(x, ir)
    y[:len(w)] += wet * w
    return y


def edges(x, a=.02, b=.4):
    x = x.copy()
    n, m = int(a * SR), int(b * SR)
    x[:n] *= np.linspace(0, 1, n)
    x[-m:] *= np.linspace(1, 0, m) ** 2
    return x


def save(name, x, level, q=2, loop=False):
    x = x - x.mean()
    x = x / rms(x) * level if loop else x / (np.abs(x).max() + 1e-9) * level
    x = np.tanh(x / .92) * .92
    p = f"{OUT}/{name}.ogg"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "s16le", "-ar", str(SR), "-ac", "1", "-i", "-", "-ar", "32000", "-c:a", "libvorbis", "-q:a", str(q), p], input=(np.clip(x, -1, 1) * 32767).astype("<i2").tobytes(), check=True)
    print(f"{name:10s} {len(x) / SR:5.1f} s {os.path.getsize(p) // 1024:4d} kB  peak {np.abs(x).max():.2f} rms {rms(x):.3f}")


def noise(sec):
    return rng.standard_normal(int(sec * SR))


# beds
save("sea", chain([band(esc("sea_waves_4-182613-A-11"), 60, 5200), band(esc("sea_waves_2-133863-A-11"), 60, 5200), band(slower(esc("sea_waves_4-182613-A-11"), 1.18), 60, 4600)], 1.6), .10, loop=True)
g = esc("water_drops_2-124564-A-15")
save("stream", chain([band(g, 260, 3400) + .8 * band(noise(len(g) / SR)[:len(g)], 500, 1800) * rms(g), band(slower(g, .86), 260, 3400) + .8 * band(noise(9)[:int(len(g) * .86)], 500, 1800) * rms(g)], 1.0), .07, loop=True)
# a cat that sleeps: a small motor, out and in, with the breath over it
n = int(8.8 * SR)
t = np.arange(n) / SR
br = (t % 2.2) / 2.2
wave = np.where(br < .52, np.clip(np.sin(np.pi * br / .52), 0, 1) ** .5, .7 * np.clip(np.sin(np.pi * (br - .52) / .48), 0, 1) ** .5)
rate = np.where(br < .52, 25.5, 23.0) + .5 * np.sin(t * 1.3)
ph = np.cumsum(rate) / SR
puls = np.exp(-((ph % 1) * 5.5)) * (1 + .25 * np.sin(ph * 2.1))
hum = sum(a * np.sin(2 * np.pi * ph * k + k) for k, a in ((1, .5), (2, .9), (3, 1.0), (4, .8), (5, .6), (6, .4), (8, .25)))
save("purr", (band(noise(8.8) * puls, 60, 900) * 1.6 + .30 * hum * (.8 + .2 * band(noise(8.8), None, 6) * 12)) * wave + .02 * band(noise(8.8) * wave, 700, 2400), .10, loop=True)
# the wagon rolls: wood on snow, the turning of a wheel that is not quite round, the axle; it starts and comes to rest by itself
T = 7.4
n = int(T * SR)
t = np.arange(n) / SR
v = np.clip(np.minimum(t / 1.6, (T - t) / 1.9), 0, 1)
v = v * v * (3 - 2 * v)
turn = np.cumsum(.35 + .75 * v) / SR
rum = band(noise(T), 35, 170) * 5.5 + band(noise(T), 300, 1500) * .55
rum *= (.62 + .38 * np.sin(2 * np.pi * turn) ** 2) * v ** .8
bump = np.zeros(n)
for k in range(1, 13):
    i = int(np.searchsorted(turn, k * .47 + .1 * rng.random()))
    if i < n - 9000:
        bump[i:i + 9000] += (.5 + .5 * rng.random()) * v[i] * band(rng.standard_normal(9000), 60, 260) * np.exp(-np.linspace(0, 9, 9000)) * 6
cr = band(esc("door_wood_creaks_2-91912-A-33"), 300, 3000)
cr = cr[:n] if len(cr) >= n else np.concatenate([cr, np.zeros(n - len(cr))])
save("roll", edges(rum / rms(rum) * .5 + bump * .35 + cr / rms(cr) * .16 * v, .3, .7), .55)
# single things
bird = esc("chirping_birds_2-122616-A-14")
save("birds_1", edges(far(band(bird, 1500, 9000), .35, 1.2, 9000, 1500), .05, .8), .34)
save("birds_2", edges(far(band(esc("chirping_birds_4-223127-A-14"), 1300, 8000), .3, 1.2, 8000, 1300), .3, 1.2), .34)
save("birds_3", edges(far(band(esc("chirping_birds_3-181132-A-14"), 1300, 8000), .3, 1.2, 8000, 1300), .3, 1.2), .34)
save("bells", edges(far(esc("church_bells_3-87936-A-46"), .8, 2.6, 1500, 140), .5, 2.2), .34)
save("rooster", edges(far(esc("rooster_1-34119-A-1"), .9, 1.6, 1900, 400), .02, .6), .30)
save("sheep", edges(far(esc("sheep_2-182508-A-8"), .7, 1.4, 2000, 300), .2, .8), .28)
d = esc("door_wood_creaks_1-51805-A-33")
save("drawer", edges(far(d[:int(2.2 * SR)], .3, 1.0, 3000, 160), .05, .6), .36)
