"""Drums, brush, wind and ink for the fight, made from nothing but sines and noise. sound.py log.json out.wav seconds"""
import json, sys
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve
from scipy.io import wavfile
SR = 48000
ev, N = json.load(open(sys.argv[1])), int(float(sys.argv[3]) * SR)
r = np.random.default_rng(4)
mix = np.zeros((N + SR * 3, 2)); wet = np.zeros_like(mix)
T = lambda s: np.arange(int(s * SR)) / SR
def filt(x, kind, hz, o=2): return sosfilt(butter(o, hz, kind, fs=SR, output='sos'), x)
def put(x, t, g=1., pan=0., send=.25):
    i = max(0, int(t * SR)); x = x * g; s = np.c_[x * np.sqrt(.5 - pan / 2), x * np.sqrt(.5 + pan / 2)] * 1.2
    mix[i:i + len(s)] += s[:len(mix) - i]; wet[i:i + len(s)] += s[:len(mix) - i] * send
def taiko(f=62, s=1.1, slap=.5):
    t = T(s); fr = f * (1 + .9 * np.exp(-t * 38)); ph = 2 * np.pi * np.cumsum(fr) / SR
    x = np.sin(ph) * np.exp(-t * 4.2) + .45 * np.sin(ph * 1.59) * np.exp(-t * 8) + .25 * np.sin(ph * 2.14 + 1) * np.exp(-t * 12)
    k = filt(r.normal(size=len(t)), 'low', 1900) * np.exp(-t * 70) * 1.6 + filt(r.normal(size=len(t)), 'band', (300, 900)) * np.exp(-t * 26) * .8
    return np.tanh((x + k * slap) * 1.3)
def swish(s, lo, hi, peak=.6, rough=.0):   # air, rising and gone
    t = T(s); u = t / s; n = r.normal(size=len(t)); out = np.zeros(len(t)); m = 14
    for j in range(m):
        c = lo * (hi / lo) ** (j / (m - 1)); at = peak * (j / (m - 1)) * .9 + .06
        out += filt(n, 'band', (c * .8, min(c * 1.25, 20000))) * np.exp(-((u - at) / .17) ** 2)
    if rough: out *= 1 - rough + rough * np.clip(filt(r.normal(size=len(t)), 'low', 170) * 9 + .5, 0, 1.6)
    return out * np.sin(np.pi * np.clip(u, 0, 1)) ** .4
def stroke(s=.30):                          # hairs dragged over paper
    t = T(s); e = np.minimum(1, t / .012) * np.exp(-((t - .05) / (s * .46)).clip(0) ** 1.6)
    return filt(filt(r.normal(size=len(t)), 'high', 1500), 'low', 8200) * e * (1 + .7 * filt(r.normal(size=len(t)), 'low', 240) * 6)
def clack(f=1250):
    t = T(.35); return (np.sin(2 * np.pi * f * t) * np.exp(-t * 60) + .7 * np.sin(2 * np.pi * f * 2.42 * t) * np.exp(-t * 95) + .3 * np.sin(2 * np.pi * f * 3.9 * t) * np.exp(-t * 150)) * np.minimum(1, t / .0006)
def drop(f):
    t = T(.12); return np.sin(2 * np.pi * np.cumsum(f * (1 + 1.1 * t / .12)) / SR) * np.exp(-t * 46) * np.minimum(1, t / .002)
def splat(s=.5):
    t = T(s); x = np.zeros(len(t))
    for _ in range(90):
        a = int(abs(r.normal(0, .11)) * SR); g = T(.03); lo = 500 * 2 ** r.uniform(0, 2); b = filt(r.normal(size=len(g)), 'band', (lo, lo * 2.6)) * np.exp(-g * 190) * r.uniform(.2, 1); b = b[:max(0, len(x) - a)]; x[a:a + len(b)] += b
    return x
# wind over the whole of it
t = np.arange(N) / SR; w = filt(filt(r.normal(size=N), 'low', 620), 'high', 130); sl = np.interp(t, np.arange(0, t[-1] + 1, .5), r.uniform(.35, 1, int(t[-1] * 2) + 3)[:len(np.arange(0, t[-1] + 1, .5))])
hush = 1 - .75 * np.exp(-((t - (ev['c'] + .55)) / .42) ** 2)
for p, d in ((-.6, 0), (.6, 2600)): put(np.roll(w, d) * sl * hush * np.minimum(1, t / .5) * np.minimum(1, (t[-1] - t) / .7), 0, .55, p, .1)
put(swish(.5, 1500, 7000, .5), ev['open'] - .1, .10, -.1, .8); put(taiko(74, .9, .15), ev['open'], .32)
put(taiko(50, 1.3, .3), ev['foe'], .50, .25, .4); put(swish(.7, 160, 700, .7), ev['foe'], .55, .3)
put(taiko(66, .6, .5), ev['coil'], .42, -.1); put(taiko(66, .5, .6), ev['coil'] + .25, .30, -.1); put(taiko(66, .5, .6), ev['coil'] + .375, .38, -.1)
put(swish(.26, 300, 1500, .5, .3), ev['coil'] + .02, .40, -.3)
for k, h, p, f, g in (('d1', 'a', .15, 60, .95), ('d2', 'b', -.1, 56, 1.0), ('d3', 'c', .2, 48, 1.25)):
    put(swish(.30, 500, 6500, .55, .25), ev[k] - .10, .85, -p); put(stroke(.34 if k != 'd3' else .5), ev[k] + .03, .42, p); put(taiko(f, 1.4, .95), ev[h], g, p * .5, .45); put(splat(.35), ev[h] + .01, .65, p)
put(taiko(40, 1.2, 1.2), ev['m'], .62, -.45, .3); put(filt(r.normal(size=SR // 3), 'low', 420) * np.exp(-T(1 / 3) * 14)[:SR // 3], ev['m'], .8, -.45)
put(swish(.34, 350, 2600, .4, .2), ev['jump'], .5, .3); put(filt(r.normal(size=SR // 5), 'low', 900) * np.exp(-T(.2) * 24)[:SR // 5], ev['land'], .5, -.4)
put(swish(.16, 900, 8000, .5), ev['f'] - .08, .55, .4); put(clack(1180), ev['f'] + .01, .55, .35, .9)
put(taiko(36, 2.0, .7), ev['x'] + .02, 1.2, 0, .6); put(splat(.7), ev['x'], 1.5, -.1); put(swish(.7, 200, 2400, .25), ev['x'], .5, -.1)
for _ in range(46): put(drop(r.uniform(500, 1900)), ev['x'] + .3 + abs(r.normal(0, .55)), r.uniform(.03, .15), r.uniform(-.6, .3), .5)
put(swish(.8, 500, 2400, .5), ev['turn'] - .1, .10, .4)
# a wide, dark room
d = T(2.2); ir = np.c_[filt(r.normal(size=len(d)), 'low', 3200), filt(r.normal(size=len(d)), 'low', 3200)] * (np.exp(-d * 3.1) * np.minimum(1, d / .012))[:, None]; ir /= np.sqrt((ir ** 2).sum(0))
out = mix + np.c_[fftconvolve(wet[:, 0], ir[:, 0])[:len(mix)], fftconvolve(wet[:, 1], ir[:, 1])[:len(mix)]] * .9
out = np.c_[filt(out[:, 0], 'high', 30), filt(out[:, 1], 'high', 30)][:N]
out = np.tanh(out * .9 / np.percentile(abs(out), 99.9) * .95); out *= .89 / abs(out).max(); f = np.minimum(1, (N - np.arange(N)) / (SR * .4)); out *= f[:, None]
wavfile.write(sys.argv[2], SR, (out * 32767).astype(np.int16))
for k in ('open', 'a', 'b', 'c', 'x'): i = int(ev[k] * SR); print(k, round(ev[k], 3), 'peak near it %.2f' % abs(out[i:i + SR // 8]).max())
print('quiet before the end: %.3f' % np.sqrt((out[int((ev['f'] - .3) * SR):int((ev['f'] - .1) * SR)] ** 2).mean()))
