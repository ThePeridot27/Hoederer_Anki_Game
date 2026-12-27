"""What the sounds of make_six.py and make_goods.py are made of: free recordings, a few things made from nothing, and a desk to mix them on.

SAMPLES (an environment variable) is a folder with four public domain libraries side by side (make_six.py names a few more):
    VCSL, VSCO-2-CE (sgossner), open-game-sfx-index (Mcamento8), ESC-50 (karolpiczak; only its CC0 clips are used here)
instruments.json says which file of an instrument holds which note, measured, because every library counts octaves its own way.
"""
import glob
import json
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SAMPLES = os.environ.get("SAMPLES", "/home/claude/samples")
_argv = sys.argv
sys.argv = [sys.argv[0], sys.argv[1] if len(sys.argv) > 1 else "/tmp", "none"]
sys.path.insert(0, HERE)
import make_halls as H  # noqa: E402  (its helpers; "none" makes nothing)
sys.argv = _argv

SR, T, filt, fade = H.SR, H.T, H.filt, H.fade
IDX, ESC, V, S = "open-game-sfx-index/audio/", "ESC-50/audio/", "VCSL/", "VSCO-2-CE/"
MISC = S + "Miscellania Raw/Misc 1/"
NAMES = {"C": 0, "Db": 1, "D": 2, "Eb": 3, "E": 4, "F": 5, "Gb": 6, "G": 7, "Ab": 8, "A": 9, "Bb": 10, "B": 11}
THINGS, BED = [1.0], [1.0]  # how much there is of what happens, and of what only lies underneath
USED = {}  # which recordings went into what is being made


def seed(name):
    """Every sound has dice of its own, always the same ones."""
    H.rng = np.random.default_rng(sum(ord(c) * 131 ** (i % 5) for i, c in enumerate(name)) % (2 ** 32))
    USED.clear()


def r(a=0.0, b=1.0):
    return H.rng.uniform(a, b)


def pick(*a):
    return a[H.rng.integers(0, len(a))]


def m(name):
    """'Bb4' -> its number."""
    return NAMES[name[:-1]] + 12 * (int(name[-1]) + 1)


def hz(n):
    return 440 * 2 ** (((m(n) if isinstance(n, str) else n) - 69) / 12)


def notes(s, up=0):
    return [m(x) + up for x in s.split()]


# ---------------------------------------------------------------- recordings
_cache = {}


def load(path):
    """A file as mono; '*' takes any that fits."""
    p = os.path.join(SAMPLES, path)
    if "*" in p:
        fs = sorted(glob.glob(p))
        assert fs, p
        p = fs[H.rng.integers(0, len(fs))]
    USED[os.path.relpath(p, SAMPLES)] = 1
    if p not in _cache:
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-ac", "1", "-ar", str(SR), "-t", "14", "-f", "f32le", "-"], capture_output=True, check=True).stdout
        x = np.frombuffer(raw, np.float32).astype(np.float64)
        _cache[p] = x / (np.abs(x).max() + 1e-9)
    return _cache[p]


def loud(x):
    return x / (np.abs(x).max() + 1e-9)


def speed(x, k):
    """k: a number, or a curve as long as wanted (1 = as it is)."""
    if np.isscalar(k):
        k = np.full(int(len(x) / k), float(k))
    assert len(k) and len(x) > 1, "nothing left of this recording"
    pos = np.cumsum(k) - k[0]
    pos = pos[pos < len(x) - 1]
    i = pos.astype(int)
    f = pos - i
    return x[i] * (1 - f) + x[i + 1] * f


def semis(x, n):
    return speed(x, 2 ** (n / 12))


def cut(path, a=0.0, b=None, pitch=0, hp=None, lp=None, on=False, out=.03, inn=.002):
    """A piece of a recording. on: from where it is first loud, a and b with it."""
    x = load(path)
    if on:
        late = max(0, np.argmax(np.abs(x[int(a * SR):]) > .12 * np.abs(x[int(a * SR):]).max()) / SR - .004)
        a, b = a + late, b + late if b else None
    x = x[int(a * SR):int(b * SR) if b else None].copy()
    if pitch:
        x = semis(x, pitch)
    if hp:
        x = filt(x, "high", hp)
    if lp:
        x = filt(x, "low", lp, 3)
    return THINGS[0] * loud(fade(x, inn, min(out, len(x) / SR / 2)))


INST = json.load(open(os.path.join(HERE, "instruments.json"), encoding="utf-8"))
for _p in INST["tubular"]:
    _p[1] -= 24  # the note one hears in a tubular bell lies two octaves under its loudest partial


def inst(name, note, sec=1.4, v=1.0, start=0.0, att=.0015, rel=.35, detune=0.0):
    """One note of a recorded instrument, from the file nearest to it."""
    n = m(note) if isinstance(note, str) else note
    near = sorted(INST[name], key=lambda p: abs(p[1] - n))
    p = near[0] if len(near) < 2 or abs(near[1][1] - n) > 4 or r() < .6 else near[1]
    x = load(p[0])
    a = max(0, np.argmax(np.abs(x) > .05) - int(.003 * SR)) + int(start * SR)
    k = 2 ** ((n + detune - p[1]) / 12)
    x = speed(x[a:a + int((sec + .1) * k * SR) + 8], k)[:int(sec * SR)]
    x = x / (np.abs(x[:int(.5 * SR)]).max() + 1e-9)
    return v * (BED[0] if name == "vibow" else 1) * fade(x, att, min(rel, sec * .6))


# ---------------------------------------------------------------- things made from nothing
def noise(sec):
    return H.noise(sec)


def env(n, a, d, hold=0.0):
    t = T(n)
    return np.clip(t / a, 0, 1) * np.exp(-np.clip(t - a - hold, 0, None) / d)


def bed(f, sec, v=1.0, up=.35):
    return BED[0] * H.swell(f, sec, v, up)


def sweep(f0, f1, sec, v=1.0, shape=1.0, harm=(1, .3, .1), d=None):
    """A tone that goes from one pitch to another."""
    n = int(sec * SR)
    u = np.linspace(0, 1, n) ** shape
    ph = 2 * np.pi * np.cumsum(f0 * (f1 / f0) ** u) / SR
    x = sum(g * np.sin((k + 1) * ph + k) for k, g in enumerate(harm))
    return v * fade(x * (np.exp(-T(n) / d) if d else 1), .003, min(.08, sec / 3))


def thud(f=62, d=.10, v=1.0, drop=60):
    n = int(6 * d * SR)
    t = T(n)
    x = np.sin(2 * np.pi * np.cumsum(f + drop * np.exp(-t / .016)) / SR) * np.exp(-t / d)
    x += .35 * np.sin(2 * np.pi * np.cumsum(2.9 * f + drop * np.exp(-t / .01)) / SR) * np.exp(-t / (d * .4))  # so that a small speaker says something too
    return v * fade(x, .001, .03)


def ah(f, sec, v=1.0, vowel="ah", glide=0.0, at=.10, people=5, up=.05, down=.5, dark=1.0):
    """A few people sing one note. glide: how many half tones below it they begin (or above it, if less than nothing)."""
    f = hz(f) if isinstance(f, (str, int, np.integer)) else f
    n = int(sec * SR)
    t = T(n)
    form = {"ah": ((760, 130, 1), (1220, 160, .62), (2700, 260, .30), (3500, 300, .16)), "oh": ((480, 110, 1), (860, 130, .42), (2500, 260, .10)), "mm": ((230, 90, 1), (700, 200, .07)), "ee": ((310, 80, 1), (2300, 220, .5), (3100, 300, .3))}[vowel]
    x = np.zeros(n)
    for p in range(people):
        vib = 1 + .0042 * np.sin(2 * np.pi * r(4.9, 5.9) * t + r(0, 6)) * np.clip(t / .5, 0, 1)
        ph = 2 * np.pi * np.cumsum(f * vib * 2 ** ((-glide * np.clip(1 - t / at, 0, 1) ** 1.6 + r(-.10, .10)) / 12)) / SR + r(0, 6)
        for h in range(1, int(min(24, 5200 / f)) + 1):
            e = sum(a * np.exp(-.5 * ((f * h - c * dark) / w) ** 2) for c, w, a in form) + .05 / h
            x += e * h ** -.35 * np.sin(h * ph + p * h)
    x /= people * .8
    e = np.sin(np.clip(t / up, 0, 1) * np.pi / 2) ** 2 * np.exp(-np.clip(t - .12, 0, None) / down)
    return v * fade((x + filt(noise(sec), "band", [900, 4200])[:n] * .03) * e, .001, .15 * sec)


_spoken = {}


def tts(text, half=0.0, rate=1.0):
    import pyopenjtalk
    k = (text, half, rate)
    if k not in _spoken:
        x, sr = pyopenjtalk.tts(text, speed=rate, half_tone=half)
        x = np.interp(np.arange(0, len(x), sr / SR), np.arange(len(x)), x) / 32768
        on = np.nonzero(np.abs(x) > .02 * np.abs(x).max())[0]
        _spoken[k] = loud(x[max(0, on[0] - 400):on[-1] + 900])
    return _spoken[k]


def whisper(text, size=1.0, rate=1.0, v=1.0):
    """The same words without a voice: the shape of the mouth, and only breath in it. size > 1: a bigger head."""
    x = tts(text, 0, rate)
    n, hop = 1024, 256
    w = np.hanning(n)
    x = np.concatenate([np.zeros(n), x, np.zeros(n)])
    out, tot = np.zeros(len(x) + n), np.zeros(len(x) + n)
    f = np.fft.rfftfreq(n, 1 / SR)
    for i in range(0, len(x) - n, hop):
        X = np.abs(np.fft.rfft(x[i:i + n] * w)) + 1e-7
        c = np.fft.irfft(np.log(X))
        c[46:-46] = 0
        e = np.exp(np.fft.rfft(c).real)
        e = np.interp(f * size, f, e) * np.clip(f / 900, .12, 1) * (1 + f / 5000)
        N = np.fft.rfft(H.rng.standard_normal(n) * w)
        out[i:i + n] += np.fft.irfft(N * e) * w
        tot[i:i + n] += w ** 2
    y = loud(out / np.maximum(tot, .2))
    on = np.nonzero(np.abs(y) > .03)[0]
    return v * fade(np.tanh(1.6 * y[on[0]:on[-1]]), .004, .03)


def crush(x, bits=6, rate=9000):
    k = max(1, int(SR / rate))
    return np.repeat(np.round(x[::k] * 2 ** bits) / 2 ** bits, k)[:len(x)]


def small(x, lo=380, hi=3300, dirt=1.6):
    """Out of a loudspeaker the size of a hand."""
    return np.tanh(dirt * filt(filt(loud(x), "high", lo, 3), "low", hi, 3)) / np.tanh(dirt) * np.abs(x).max()


def opening(x, t0=.03, t1=.25, dull=420, wide=1.0):
    """Behind a door that opens: the top comes in between t0 and t1. t1 < t0: it closes."""
    lo = filt(x, "low", dull, 2)
    t = T(len(x))
    u = np.clip((t - t0) / (t1 - t0), 0, 1) if t1 > t0 else np.clip(1 - (t - t1) / (t0 - t1), 0, 1)
    u = wide * u * u * (3 - 2 * u)
    return lo * (1 - u) + x * u


# ---------------------------------------------------------------- the desk
class Mix:
    """Two channels and a way into the room. pan -1 … 1; wet: how much of it the room gets; ear: right at one ear."""

    def __init__(self, sec):
        self.n = int(sec * SR)
        self.dry, self.bus = np.zeros((self.n, 2)), np.zeros(self.n)

    def add(self, x, at=0.0, v=1.0, pan=0.0, wet=1.0, ear=0):
        i = int(max(0, at) * SR)
        x = x[:max(0, self.n - i)]
        if not len(x):
            return self
        if ear:  # the far ear hears it later, softer and duller
            d = int(.00063 * SR)
            far = np.concatenate([np.zeros(d), filt(x, "low", 1500, 1)])[:len(x)] * .32
            y = np.stack([x, far] if ear < 0 else [far, x], axis=1) * 1.2
        else:
            a = (np.clip(pan, -1, 1) + 1) * np.pi / 4
            y = np.stack([x * np.cos(a), x * np.sin(a)], axis=1) * 1.2
        self.dry[i:i + len(x)] += v * y
        self.bus[i:i + len(x)] += v * wet * x
        return self

    def move(self, x, at, v, p0, p1, wet=1.0):
        """Goes from one side to the other while it sounds."""
        i = int(at * SR)
        x = x[:self.n - i]
        a = (np.linspace(p0, p1, len(x)) + 1) * np.pi / 4
        self.dry[i:i + len(x)] += v * 1.2 * np.stack([x * np.cos(a), x * np.sin(a)], axis=1)
        self.bus[i:i + len(x)] += v * wet * x
        return self

    def out(self, wet=.3, where="near", tail=1.4):
        ir = H.ROOMS[where]
        w = np.stack([H.fftconvolve(self.bus, ir[:, c]) for c in range(2)], axis=1)
        y = np.zeros_like(w)
        y[:self.n] = self.dry
        y += wet * 2.2 * w
        n = min(len(y), self.n + int(tail * SR))
        return y[:n] * np.minimum(1, np.linspace(1, 0, n) * n / (.3 * SR))[:, None]


def weigh(x):
    """How loud its loudest 0.3 s are, in LUFS: on a small laptop's speakers (nothing under 200 Hz), or on headphones if that is
    more than 3 dB above it, so that nothing low is ever a blow."""
    return max(_weigh(x, 200, 4), _weigh(x, 60, 2) - 3)


def _weigh(x, lowest, order):
    y = filt(x, "high", lowest, order)
    y = y + .6 * filt(y, "high", 1500, 1)
    n = int(.3 * SR)
    p = np.cumsum((y ** 2).sum(axis=1))
    k = np.arange(0, max(1, len(p) - n), 400)
    return -.691 + 10 * np.log10((p[np.minimum(k + n - 1, len(p) - 1)] - p[k]).max() / n + 1e-12)


def hold_down(x, top=.80):
    """A limiter that sees 2 ms ahead: a blow keeps its edge and doesn't crackle."""
    from scipy.ndimage import maximum_filter1d, uniform_filter1d
    k = int(.004 * SR)
    g = np.minimum(1, top / (maximum_filter1d(np.abs(x).max(axis=1), 2 * k + 1) + 1e-9))
    back = np.exp(-1 / (.055 * SR))
    low = 1.0
    out = np.empty(len(g))
    for i, v in enumerate(g.tolist()):  # down at once, back up slowly
        low = v if v < low else 1 - (1 - low) * back if 1 - (1 - low) * back < v else v
        out[i] = low
    return x * uniform_filter1d(out, k)[:, None]


def save(name, x, level, q=3, ring=None):
    """A set loudness; what would clip is held down. ring: how fast it dies away once it has been said."""
    if ring:
        x = x * np.exp(-np.clip(T(len(x)) - .42, 0, None) / ring)[:, None]
    x = x / (np.abs(x).max() + 1e-9)
    for _ in range(4):
        x = x * 10 ** ((level - weigh(x)) / 20)
        x = hold_down(x) if np.abs(x).max() > .80 else x
    x = filt(x, "high", 28)
    end = np.nonzero(np.abs(x).max(axis=1) > 10 ** (-52 / 20))[0]
    x = x[:min(len(x), end[-1] + int(.05 * SR))]
    x[-int(.05 * SR):] *= np.linspace(1, 0, int(.05 * SR))[:, None]
    x = np.concatenate([np.zeros((int(H.PRE * SR), 2)), x])
    H.write(name, np.clip(x, -.95, .95), q)
    return x
