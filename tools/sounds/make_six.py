"""The six themes he chose (D115, D116), each worked out: right (nine steps, in versions), the tenth in a row, and wrong (five ways).

    SAMPLES=/path/to/libraries python tools/sounds/make_six.py OUT [theme,theme]

One rule for all of them: right is the thing opening, starting or rising; wrong is the same thing shutting, stopping or sinking.
Everything is a recording; no chimes and no chords, in the wrong ones either. In the game a session draws one theme by lot.
Recordings stay as whole as they can: a sound classifier (AudioSet's names) called a real clock "tick-tock" at 0.9 and the same
ticks cut out and set on a beat "music", and a creaking door "synthesizer" as soon as it stood in a big echo. judge.py asks it.

On top of the libraries of palette.py, SAMPLES holds (each cloned without its history, only the files named here):
    ss14 (space-wizards/space-station-14), tgstation (tgstation/tgstation), cmss13 (cmss13-devs/cmss13),
    Paradise (ParadiseSS13/Paradise): game sounds, CC BY-SA 3.0 unless a file is listed otherwise; Paradise/sound/goonstation
        is CC BY-NC-SA 3.0
    BeeStation-Hornet (BeeStation/BeeStation-Hornet): its applause, CC BY-SA 3.0
    salamander (sfzinstruments/SalamanderGrandPiano): Alexander Holm's recordings of a Yamaha C5, CC BY 3.0
    recital.json, here: two pieces by Chopin as craftonautJP played them (imperfect-piano-performances, CC0): start, end, key, force
    songs/: Kevin MacLeod (incompetech.com), CC BY 4.0, from seanpm2001/Kevin-MacLeod_SoftwareRadioLIBrary
    tools/: VOICEVOX (voicevox_core, its onnxruntime, vvm 0 4 6 15) for the announcers; each voice used has to be credited
"""
import hashlib
import json
import os
import platform
import subprocess
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from palette import ESC, IDX, MISC, SAMPLES, SR, T, USED, V, H, Mix, cut, env, fade, filt, inst, load, loud, noise, pick, r, save, seed, small, speed, thud  # noqa: E402

SS, TG, CM, PA = "ss14/Resources/Audio/", "tgstation/sound/", "cmss13/sound/", "Paradise/sound/"
CROWD, CHEER, CLAPS = ESC + "3-130330-A-*.wav", ESC + "5-221568-A-*.wav", ESC + "1-115920-B-*.wav"
OUTSIDE = ((ESC + "5-210540-A-*.wav", .5, None), (ESC + "4-223127-A-*.wav", 1.6, 500), (ESC + "4-204618-A-*.wav", .5, None))  # a summer night, birds, the sea
RPG, HIT, STRUCK = IDX + "rpg-audio/", IDX + "impact-sounds/", V + "Idiophones/Struck Idiophones/"
THEMES = {}


def theme(key, name, versions, goes_on=0, loud=(-14.6, -12.2, -16.6), **says):
    """versions: how many of each right answer. goes_on: right is one thing that plays on, a piece further with every right answer
    of the session, whatever comes in between; so many pieces. loud: right, the tenth, wrong, in LUFS as weigh() counts."""
    def keep(c):
        c.key, c.name, c.versions, c.goes_on, c.loud, c.says = key, name, versions, goes_on, loud, says
        THEMES[key] = c
        return c
    return keep


# ---------------------------------------------------------------- songs and voices
_songs, _said = {}, {}


def song(name, at, sec, rate=1.0):
    """A stretch of a song, left and right."""
    k = (name, round(at, 3), sec)
    if k not in _songs:
        p = os.path.join(SAMPLES, "songs", name + ".mp3")
        USED["songs/" + name] = 1
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{at:.3f}", "-t", f"{sec + .3:.3f}", "-i", p, "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
        x = np.frombuffer(raw, np.float32).astype(np.float64).reshape(-1, 2)[:int(sec * SR)]
        _songs[k] = x / (np.abs(x).max() + 1e-9)
    return _songs[k].copy()


def both(f, x):
    """Something done to one channel, done to two."""
    return np.stack([f(x[:, 0]), f(x[:, 1])], axis=1)


def put(mix, x, at, v=1.0, wet=.0):
    i = int(at * SR)
    x = x[:max(0, mix.n - i)]
    mix.dry[i:i + len(x)] += v * x
    mix.bus[i:i + len(x)] += v * wet * x.mean(axis=1)


_engine = None


def say(text, who, rate=1.0, pitch=0.0, into=1.2):
    """who: VOICEVOX styles: 13 Aoyama Ryusei, 81 the same, fired up; 30 No.7, announcer; 11 Kurono Takehiro; 21 Kenzaki Mesuo."""
    global _engine
    p = os.path.join(SAMPLES, "voice", hashlib.md5(repr((text, who, rate, pitch, into)).encode()).hexdigest()[:12] + ".wav")
    if not os.path.exists(p):
        import glob
        import pyopenjtalk
        from voicevox_core.blocking import Onnxruntime, OpenJtalk, Synthesizer, VoiceModelFile
        if _engine is None:
            at = os.path.join(SAMPLES, "tools", "")
            _engine = Synthesizer(Onnxruntime.load_once(filename=sorted(glob.glob(at + "voicevox_onnxruntime-linux-" + ("arm64" if platform.machine() == "aarch64" else "x64") + "-*/lib/*.so.*.*"))[-1]), OpenJtalk(os.path.dirname(pyopenjtalk.__file__) + "/open_jtalk_dic_utf_8-1.11"))
            for f in ("4", "6", "15"):
                with VoiceModelFile.open(at + "vvm/vvms/" + f + ".vvm") as mf:
                    _engine.load_voice_model(mf)
        q = _engine.create_audio_query(text, who)
        q.speed_scale, q.pitch_scale, q.intonation_scale, q.pre_phoneme_length, q.post_phoneme_length = rate, pitch, into, .02, .05
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, "wb").write(_engine.synthesis(q, who))
    USED["VOICEVOX %d" % who] = 1
    x = load(os.path.relpath(p, SAMPLES))
    on = np.nonzero(np.abs(x) > .03)[0]
    return loud(x[max(0, on[0] - 300):on[-1] + 1200])


def crowd(sec, f=CROWD, up=.05, down=.8):
    a, b = {CROWD: (0, 2.2), CHEER: (0, 1.5), CLAPS: (.05, 2.2)}[f]
    return fade(loud(np.tile(load(f)[int(a * SR):int(b * SR)], 4)[:int(sec * SR)]), up, down)


def closing(x, t0, t1, dull=350):
    """The top goes away between t0 and t1: a door shuts on it, or water does."""
    lo = filt(x, "low", dull, 3)
    u = np.clip((T(len(x)) - t0) / (t1 - t0), 0, 1)
    return x * (1 - u) + lo * u


# ================================================================ 1. the right door
def key(x, at, v=1.0, pan=0.0, pitch=0, wet=.5):
    """The lock springs back."""
    f, a, b = pick((TG + "machines/closet/closet_unlock.ogg", .01, .34), (CM + "machines/lockenable.ogg", .08, .46), (CM + "machines/lockenable.ogg", 3.90, 4.35))
    x.add(cut(f, a, b, pitch=pitch), at, .85 * v, pan, wet)


LEAVES = {"wood": (RPG + "doorOpen_2.ogg", .02, None), "room": (RPG + "doorOpen_1.ogg", .02, None), "old": (ESC + "1-51805-A-33.wav", .38, 1.75), "steel": (CM + "handling/lockeropen.ogg", .06, None), "lift": (CM + "effects/metal_door_open.ogg", .12, None), "hatch": (PA + "machines/airlock_open.ogg", .01, None)}


def leaf(x, kind, at, v=1.0, pan=0.0, pitch=0, wet=.6):
    """The door itself comes open. "old" is the one with the hinges."""
    f, a, b = LEAVES[kind]
    x.add(cut(f, a, b, pitch=pitch, out=.12), at, v, pan, wet)


def hinge(x, at, v=.8, pan=0.0, pitch=1.0):
    """The long creak of a door that swings open. Every right answer has it and no wrong one does: that is how one tells them apart."""
    y = cut(ESC + "1-51805-A-33.wav", .72, 1.75, out=.15)
    x.add(speed(y, 2 ** ((pitch + np.linspace(-1, 2, int(.85 * SR))) / 12)), at, v, pan, .4)


def locked(x, at, v=1.0, pitch=0.0, dead=.6):
    """The handle goes down, and the door stays where it is."""
    x.add(cut(CM + "machines/door_locked.ogg", .07, .50, pitch=pitch), at, v, .1, .3)
    x.add(cut(HIT + "impactWood_medium_*.ogg", on=True, b=.15, pitch=pitch - 5, lp=1300), at + .17, dead * v, .1, .3)


@theme("door", "The right door", "ab",
       right="It opens, every time: the handle, a key, a bolt, a chain, and then the long creak of the hinges. Further up two doors, then the locks of the whole corridor.",
       tenth="Now it opens onto somewhere else: the sea in summer, or a different place behind every door.",
       wrong="It doesn’t open, and it never creaks. The handle rattles, the key sticks, your shoulder bounces off, a bolt goes home on the other side, or it slams in your face.")
class Door:
    def right(n, v):
        x = Mix(2.4)
        a = v == "a"
        if n == 1:
            x.add(cut(RPG + "metalLatch.ogg", on=True), 0, .5, .1, .4)
            leaf(x, "wood" if a else "room", .05)
            hinge(x, .30, .7, 0, 1 if a else 2)
        elif n == 2:
            key(x, 0)
            leaf(x, "room" if a else "wood", .24, 1, 0, 1)
            hinge(x, .46, .7, 0, 2 if a else 1)
        elif n == 3:  # hinges
            x.add(cut(RPG + "metalLatch.ogg", on=True, pitch=1), 0, .5, .1, .4)
            leaf(x, "old", .02, 1, 0, 0 if a else 1.5)
        elif n == 4:  # the chain comes off
            x.move(cut(MISC + "chain_loop.wav", .2, .50, pitch=5), 0, .40, -.4, .2, .4)
            x.add(cut(TG + "machines/closet/closet_unlock.ogg", .14, .40), .24, .8)
            leaf(x, "wood" if a else "steel", .36, 1, 0, 1)
            hinge(x, .58, .7, 0, 1.5)
        elif n == 5:  # a bolt, and then a heavy one
            x.add(cut(TG + "machines/airlock/boltsup.ogg", .34, .80, pitch=2), 0, .8, 0, .6)
            leaf(x, "steel" if a else "hatch", .26, 1, 0, 0)
            leaf(x, "old", .46, .7, 0, -1)
        elif n == 6:  # both halves of a big one
            key(x, 0, .9)
            leaf(x, "wood", .20, 1, -.6, 0)
            leaf(x, "wood" if a else "room", .32, 1, .6, 1)
            leaf(x, "old", .46, .7, 0, 1)
        elif n == 7:
            x.add(cut(TG + "items/rattling_keys.ogg", .37, .75), 0, .70, .3, .3)
            key(x, .10, 1.2, .1, 0)
            key(x, .32, .9, -.1, 2)
            leaf(x, "old", .46, 1, 0, 1 if a else 0)
            leaf(x, "wood", .48, .8, 0, 0)
        elif n == 8:  # steel, all the way up the stairs
            x.add(cut(TG + "machines/airlock/boltsup.ogg", .34, .80), 0, .8, 0, .8)
            for j, (k, p) in enumerate((("steel", -.4), ("hatch", .4), ("steel" if a else "wood", 0))):
                leaf(x, k, .20 + .24 * j, 1, p, j, .6)
            hinge(x, .84, .7, 0, 0)
        else:  # every lock in the corridor lets go, one after another, and they swing open
            for j in range(5):
                key(x, .085 * j, .9 - .06 * j, -.8 + .4 * j, j * .7, .5)
            leaf(x, "wood", .40, 1, -.6, 0)
            leaf(x, "room", .54, 1, .6, 1)
            leaf(x, "old", .62, .9, 0, 1 if a else 0)
        return x.out(.025 + .004 * n, "near", .6)

    def tenth(v):
        x = Mix(5.6)
        if v == "a":
            for j, (f, a, hp) in enumerate(OUTSIDE + ((ESC + "4-181563-A-*.wav", .5, None), (CLAPS, .1, None), (CHEER, 0, None))):
                t0, pan = .19 * j, (-1) ** j * .7
                key(x, t0, .7, pan, j * .5)
                leaf(x, ("wood", "room", "steel")[j % 3], t0 + .08, 1, pan, j * .5)
                y = np.tile(load(f)[int(a * SR):int((a + 1.4) * SR)], 4)[:int((4.9 - t0) * SR)]
                u = np.clip((T(len(y)) - .05) / .3, 0, 1)
                x.add(fade(loud(filt(y, "high", hp) if hp else y), .02, 1.8) * u, t0 + .16, (.35, .55, .5, .4, .55, .75)[j], pan, .3)
            return x.out(.08, "long", 1.0)
        for j in range(3):
            key(x, .11 * j, 1.3, -.3 + .3 * j, 2 * j)
        leaf(x, "wood", .32, 1.1, 0, -2)
        leaf(x, "old", .36, 1.2, 0, -1)
        for f, a, w, p in ((ESC + "4-204618-A-*.wav", .5, .85, -.3), (ESC + "4-223127-A-*.wav", 1.5, .60, .5), (ESC + "2-122616-A-*.wav", .3, .40, -.6)):
            y = fade(loud(np.tile(load(f)[int(a * SR):int((a + 3.2) * SR)], 2)[:int(4.7 * SR)]), .02, 1.8)
            u = np.clip((T(len(y)) - .05) / .7, 0, 1) ** 1.5
            x.add(filt(y, "low", 500) * (1 - u) * .5 + y * u, .48, w, p, .15)
        return x.out(.06, "near", 1.0)

    def wrong(k):
        x = Mix(2.2)
        if k == 1:  # the handle, twice, and it stays shut
            locked(x, 0, 1, 0, .3)
            locked(x, .43, 1, -1, .8)
        elif k == 2:  # the key turns halfway, and sticks
            x.add(cut(TG + "machines/closet/closet_lock.ogg", .05, .20, pitch=-1), 0, .8, .1, .3)
            x.add(cut(HIT + "impactMetal_medium_*.ogg", on=True, b=.12, pitch=-7, lp=2000), .13, .5, .1, .3)
            locked(x, .30, 1, -2, .5)
            locked(x, .72, .9, -3, .8)
        elif k == 3:  # your shoulder against it, twice; it holds
            locked(x, 0, .8, 0, .3)
            for j, t0 in enumerate((.26, .60)):
                x.add(cut(HIT + "impactWood_heavy_*.ogg", on=True, b=.35, pitch=-6 - j, lp=1500), t0, 1.15, 0, .5)
                x.add(cut(HIT + "impactSoft_heavy_*.ogg", on=True, b=.2, pitch=-3), t0, .8, 0, .4)
                x.add(cut(CM + "machines/door_locked.ogg", .24, .48, pitch=-4 - j), t0 + .03, .5, .1, .3)
        elif k == 4:  # somebody bolts it from the other side
            x.add(cut(TG + "machines/airlock/boltsdown.ogg", .48, .94, pitch=-3, lp=3000), 0, 1, .1, .5)
            x.add(cut(HIT + "impactMetal_heavy_*.ogg", on=True, b=.25, pitch=-7, lp=1800), .23, .7, .1, .5)
            locked(x, .46, .95, -2, .9)
        else:  # in your face, and the lock turns, twice
            x.add(cut(PA + "machines/airlockforcedclose.ogg", 1.29, 2.3, pitch=-2, out=.3), 0, 1.1)
            x.add(cut(RPG + "doorClose_4.ogg", .09, None, pitch=-3), 0, .7)
            for j in range(2):
                x.add(cut(TG + "machines/closet/closet_lock.ogg", .05, None, pitch=-2 - 2 * j), .42 + .24 * j, 1, .1, .3)
        return x.out(.04, "near", .4)


# ================================================================ 2. the flooded hall
GASPS = ("female1", "male1", "female2", "male2", "female3")


def plips(x, at, k, v=.5, up=1.5):
    """Drops that run off you."""
    for j in range(k):
        a, b = pick((.02, .16), (.43, .70), (1.04, 1.30))
        x.add(cut(CM + "effects/water/shallowwading2.ogg", a, b, pitch=2 + up * j), at + .15 * j + r(0, .05), v, r(-.7, .7), 1)


# breaking the surface, one recording at a time, and the water that moves afterwards
SURFACES = {"wide": (CM + "effects/water/Splash.ogg", .05, 2.2), "slap": (ESC + "4-174797-A-*.wav", .85, 2.4), "big": (TG + "effects/bigsplash.ogg", .20, None), "small": (TG + "effects/fish_splash.ogg", .30, None)}


def up_for_air(x, how, at, v=1.0, who=None, pan=0.0, pitch=0, after="plips"):
    """Dull and dark for a moment, and then your head is out, and the water runs off."""
    y = cut(TG + "effects/submerge.ogg", .40, .40 + at + .12, lp=800, pitch=-3)[::-1]
    x.add(y * np.linspace(.15, 1, len(y)) ** 1.5, max(0, at - len(y) / SR + .02), .32 * v, pan, 0)
    f, a, b = SURFACES[how]
    x.add(cut(f, a, b, pitch=pitch, out=.3), at, v, pan)
    if after == "plips":
        x.add(cut(CM + "effects/water/shallowwading2.ogg", 0, 1.65, pitch=1 + pitch, out=.3), at + .45, .65 * v, -.3)
    elif after == "lap":
        x.add(cut(CM + "effects/water/deepwading1.ogg", .6, 2.6, pitch=2 + pitch, out=.5), at + .30, .6 * v, -.2)
    if who:
        x.add(cut(SS + "Effects/Gasp/gasp_%s.ogg" % who), at + .15, .6 * v, pan, .9)


def breathing(x, at, v=.55, slow=False, sec=3.2, wet=.7):
    """In, and out, and in: somebody who has all the air they want."""
    f, a, p = (ESC + "4-205526-B-23.wav", .66, 0) if slow else (ESC + "1-30709-B-23.wav", .16, -1.5)
    y = filt(load(f)[int(a * SR):], "high", 160)
    y = speed(y, 2 ** (p / 12))[:int(sec * SR)]
    e = np.sqrt(np.convolve(y ** 2, np.ones(6000) / 6000, "same"))
    y = y / (e + .30 * e.max()) ** .6  # breath in and breath out about as clear as each other
    x.add(fade(loud(y), .10, 1.1), at, v, -.05, wet)


@theme("pool", "The flooded hall", "ab",
       right="Up. Your head breaks the water, and you breathe: in, out, steady, in a big tiled room.",
       tenth="A run along the edge, a dive, quiet, and up again with a whole pool cheering.",
       wrong="Down. The water closes over it, everything goes dull, and only bubbles are left.")
class Pool:
    def right(n, v):
        x = Mix(4.6)
        a = v == "a"
        who = GASPS[(n + 2 * (not a)) % 5]
        if n == 1:
            x.add(cut(CM + "effects/water/shallowwading2.ogg", .01, 1.65, pitch=2 if a else 3.5), 0, 1, -.1)
            x.add(cut(TG + "effects/fish_splash.ogg", .30, None, pitch=2), .10, .7, .2)
        elif n == 2:
            up_for_air(x, "small" if a else "wide", .15, 1, None if a else who, 0, 1, "lap")
        elif n == 3:
            up_for_air(x, "wide" if a else "slap", .15, 1, who, 0, 0)
        elif n == 4:  # two strokes, and air
            for j in range(2):
                x.add(cut(TG + "effects/footstep/water/water%d.ogg" % (1 + 2 * j + (not a)), pitch=2 * j), .19 * j, .9, -.5 + .6 * j)
            up_for_air(x, "slap" if a else "small", .40, 1, who, .2, 1)
        elif n == 5:
            up_for_air(x, "big" if a else "wide", .15, 1, who, 0, 0, "lap")
        elif n == 6:  # up the steps and out: wet feet
            up_for_air(x, "wide" if a else "slap", .12, .9, who, -.4, 1, None)
            for j in range(5):
                x.add(cut(TG + "effects/footstep/water/water%d.ogg" % (1 + j % 4), 0, .40, on=True, pitch=1.2 * j), .62 + .15 * j, .9, -.3 + .2 * j)
        elif n == 7:
            up_for_air(x, "slap" if a else "big", .15, 1, None, -.1, 1)
            x.add(cut(SS + "Voice/Human/womanlaugh.ogg"), .60, .5, .2, 1.8)
        elif n == 8:  # three of them
            for j in range(3):
                up_for_air(x, ("wide", "small", "slap")[(j + (not a)) % 3], .12 + .26 * j, 1 - .1 * j, GASPS[(j + 2 * (not a)) % 5] if j != 1 else None, (-.6, .6, 0)[j], j, "lap" if j == 2 else None)
        else:  # in, and out again
            x.add(cut(ESC + "4-174797-A-*.wav", .85, 1.45, pitch=-1), 0, .8, -.3)
            up_for_air(x, "big" if a else "wide", .45, 1.1, who, .1, 1)
            x.add(cut(ESC + "3-118487-A-*.wav", .95, 2.0, out=.3), 1.05, .4, .2, 1.8)
        breathing(x, {1: .55, 4: 1.05, 6: 1.15, 7: 1.35, 8: 1.05, 9: 1.7}.get(n, .70), .95, a, 3.3)
        return x.out(.05 + .004 * n, "long" if n > 6 else "near", 1.0)

    def tenth(v):
        x = Mix(6.2)
        for j in range(5):
            x.add(cut(TG + "effects/footstep/water/water%d.ogg" % (1 + j % 4), 0, .35, on=True, pitch=j), .12 * j, .75, -.9 + .2 * j, 1.8)
        x.add(cut(ESC + "4-174797-A-*.wav", .85, 1.8), .66, .9, 0, 1.4)
        x.add(cut(TG + "effects/bigsplash.ogg", .22, 1.2, pitch=-3), .66, 1, 0, 1.4)
        y = cut(TG + "effects/bubbles/bubbles.ogg", .1, 1.5, pitch=-2, lp=900)
        x.add(y, .95, .6, 0, .2)
        up_for_air(x, "wide" if v == "a" else "big", 1.95, 1.2, "female1" if v == "a" else "male1", 0, 1)
        x.add(cut(ESC + "3-118487-A-*.wav", .95, 2.4, out=.4), 2.5, .6, .1, 1.8)
        c = crowd(3.4, CHEER if v == "a" else CROWD, .05, 1.6)
        u = np.clip((T(len(c)) - .1) / .5, 0, 1)
        x.add(filt(c, "low", 450) * (1 - u) + c * u, 2.0, .60, -.2, 1.8)
        return x.out(.12, "long", 1.6)

    def wrong(k):
        x = Mix(2.4)
        if k == 1:  # it closes over you
            y = cut(TG + "effects/submerge.ogg", .30, 1.9, pitch=-2)
            x.add(closing(y, .10, .38, 260), 0, 1, 0, .3)
            x.add(cut(TG + "effects/bubbles/bubbles.ogg", .43, 1.3, pitch=-6, lp=700), .42, .7, .2, .2)
        elif k == 2:  # slipped
            x.add(cut(SS + "Effects/Gasp/gasp_%s.ogg" % pick("male2", "female2"), 0, .28), 0, .5, 0, 1)
            y = cut(TG + "effects/bigsplash.ogg", .22, 1.25, pitch=-4)
            x.add(closing(y, .12, .40, 280), .14, 1.1, 0, .4)
            x.add(thud(52, .16), .15, .5)
            x.add(cut(TG + "effects/bubbles/bubbles.ogg", .1, 1.0, pitch=-7, lp=600), .55, .6, 0, .2)
        elif k == 3:  # the drain takes it
            y = cut(ESC + pick("5-202020-A-18.wav", "1-28005-A-18.wav"), 1.6, 3.4, lp=1400)
            y = speed(y, 2 ** (np.linspace(0, -9, int(1.1 * SR)) / 12))
            x.add(fade(y, .02, .3), 0, 1, 0, .5)
            x.add(cut(TG + "effects/bubbles/bubbles.ogg", .43, 1.2, pitch=-9), .5, .7, 0, .4)
        elif k == 4:  # something large goes by underneath
            y = cut(TG + "effects/submerge.ogg", .30, 1.6, pitch=-9, lp=520)
            x.move(y, 0, 1, -.8, .7, .5)
            x.add(cut(MISC + "bubbles.wav", .6, 1.4, pitch=-7, lp=800), .3, .5, .3, .3)
        else:  # air, going
            for j in range(5):
                x.add(cut(TG + "effects/bubbles/bubbles.ogg", .43, .72, pitch=-3 - 2.5 * j, lp=1100 - 150 * j), .13 * j + .02 * j * j, .95 - .1 * j, .3 * (-1) ** j, .3)
            x.add(filt(noise(1.4), "low", 260, 3) * env(int(1.4 * SR), .15, .4), .1, .5, 0, .2)
        return x.out(.05, "long", .5)


# ================================================================ 3. the clock starts again
# real clocks as they go, whole: recording, where one of its ticks begins, how fast it is played (in half tones), its beat in seconds
CLOCKS = {"watch": ("5-209698-A-38.wav", .165, 0), "small": ("1-35687-A-38.wav", .185, 0), "kitchen": ("3-150363-A-38.wav", .430, 5), "wall": ("3-164688-A-38.wav", .070, 5),
          "alarm": ("2-131943-A-38.wav", .260, 0), "tall": ("4-198965-A-38.wav", .280, 5), "mantel": ("4-181865-A-38.wav", 1.725, 0), "hall": ("1-48413-A-38.wav", .575, 5)}


def going(x, clock, at, sec, v=1.0, pan=0.0, up=0.0, wet=.4):
    """A clock that goes, from one of its ticks on, for as long as wanted."""
    f, a, p = CLOCKS[clock]
    y = load(ESC + f)[int(a * SR):]
    y = speed(filt(y, "high", 90), 2 ** ((p + up) / 12))[:int(sec * SR)]
    top = np.sort(np.abs(y))[-int(.004 * len(y))]  # one hard tick mustn't make the others small
    x.add(fade(np.tanh(1.3 * y / top), .001, min(.35, sec / 3)), at, v, pan, wet)


def wind_up(x, at, v=.6, k=2):
    for j in range(k):
        x.add(cut(STRUCK + "Ratchet/Ratchet1_Crank_rr%d_Mid.wav" % (1 + 2 * (j % 2)), 0, .16, on=True, pitch=1 + 3 * j), at + .15 * j, v, .3, .3)


def cuckoo(x, at, v=1.0, pan=0.0, up=0):
    """Its little door, and the two pipes of the bellows."""
    x.add(cut(HIT + "impactWood_light_*.ogg", on=True, pitch=3), at - .05, .45 * v, pan)
    for d, n, L in ((0, 77, .17), (.23, 73, .26)):
        y = inst("flute", n + up, L + .1, .8, .06, .02, .06)
        x.add(y + .25 * filt(noise(len(y) / SR), "band", [600, 1600]) * env(len(y), .01, .1), at + d, .70 * v, pan)


def strike(x, at, v=1.0, pan=0.0, pitch=0, sec=1.8):
    """The gong rod of a tall clock, and its hammer."""
    x.add(inst("tubular", 58 + pitch, sec, .9, 0, .001, .8) * env(int(sec * SR), .001, sec / 3), at, .6 * v, pan, .8)
    x.add(cut(HIT + "impactWood_light_*.ogg", on=True, b=.06, pitch=-4), at, .5 * v, pan, .5)


def church(x, at, v=1.0, pitch=0.0, pan=.6):
    """The bell of a church that is far too large, and the town giving it back."""
    y = cut(SS + "Effects/church_bell%d.ogg" % pick(1, 2, 3), out=.8, pitch=pitch - 10)
    low = cut(ESC + "3-87936-A-46.wav", 0, 3.0, on=True, out=1.2, pitch=pitch - 9)
    n = max(len(y), len(low))
    y = filt(np.pad(y, (0, n - len(y))) + .8 * np.pad(low, (0, n - len(low))), "low", 1500, 2)
    room = H.ROOMS["long"].mean(axis=1)
    far = H.fftconvolve(np.pad(y, (0, int(1.5 * SR))), room)[:n + int(1.5 * SR)]
    far = filt(far, "low", 1100, 2)
    x.add(loud(y), at, .55 * v, pan, 0)
    for d, g, p in ((.05, .60, pan), (.48, .38, -pan), (.95, .24, pan), (1.45, .14, -pan)):
        x.add(loud(far), at + d, g * v, p, 0)


def breaks(x, at, v=1.0):
    """Something inside gives way: two gong rods that were never meant to sound together, bent, and a wheel that comes off."""
    n = int(.9 * SR)
    bend = 2 ** (np.linspace(0, -3.5, n) / 12)
    for note, w in ((45.0, 1), (46.35, .9), (51.5, .45)):
        y = inst("tubular", note, 1.4, .9, 0, .001, .4)
        x.add(np.tanh(1.5 * speed(y, bend)) * env(len(speed(y, bend)), .001, .22), at, .55 * v * w, 0, .3)
    x.add(cut(MISC + "metal_hit7.wav", on=True, b=.4, pitch=-6), at, .45 * v, .1, .3)
    y = cut(STRUCK + "Ratchet/Ratchet2_Crank_v1_rr1_Mid.wav", 0, .45, on=True)
    x.add(fade(speed(y, 2 ** (np.linspace(5, -9, int(.35 * SR)) / 12)), .002, .08), at + .05, .40 * v, -.1, .3)
    for j in range(3):
        x.add(cut(HIT + "impactMetal_light_*.ogg", on=True, b=.09, pitch=-4 - 2 * j), at + .30 + .11 * j, .30 * v, .2 * (-1) ** j, .3)


@theme("clock", "The clock starts again", "ab",
       right="Tick, tock, tick, tock. A real clock that goes, a different one each time. Some have to be wound first. Further up a second one joins in, and a third.",
       tenth="All of them, and then it strikes: the tall clock, the cuckoos, and from outside a church bell, deep and dark, that echoes over the whole town.",
       wrong="The ticking drags, and something in there breaks, off key. Or it sticks on one tooth, or the spring lets go and the inside falls out.")
class Clock:
    def right(n, v):
        x = Mix(3.0)
        first = 0
        if n in (2, 5, 8):  # somebody winds it
            wind_up(x, 0, .5)
            first = .24
        a = ("kitchen", "mantel", "wall", "small", "mantel", "kitchen", "wall", "small", "mantel")[n - 1]
        b = ("mantel", "small", "kitchen", "wall", "wall", "mantel", "small", "kitchen", "kitchen")[n - 1]
        a, b = (a, b) if v == "a" else (b, a)
        going(x, a, first, 2.6, 1, 0, .15 * n)
        if n > 3:  # and a second one, and a third
            going(x, b, first + .11, 2.4, .40, -.7)
        if n > 6:
            going(x, "watch", first + .05, 2.4, .30, .7)
        return x.out(.02 + .002 * n, "near", .4)

    def tenth(v):
        x = Mix(8.2)
        for c, w, p in (("watch", .9, 0), ("kitchen", .5, -.6), ("mantel", .5, .6), ("wall", .4, -.9), ("tall", .5, .9)):
            f, a, up = CLOCKS[c]
            going(x, c, .02, min(5.0, (4.9 - a) / 2 ** (up / 12)), w, p)
        if v == "a":
            for j in range(4):
                strike(x, 1.0 + .95 * j, .7, -.3, -3)
                cuckoo(x, 1.35 + .95 * j, .35, .5, (0, 2, 0, -3)[j])
            for j in range(3):
                church(x, 1.5 + 1.25 * j, 1.0, -.5 * j)
        else:  # it strikes ten, and can't wait to
            for j in range(10):
                strike(x, 1.0 + .34 * j, .7, .3 * (-1) ** j, -3 if j < 9 else -8, 1.6)
            cuckoo(x, 4.5, .4, .4)
            for j in range(2):
                church(x, 1.3 + 1.9 * j, .9, -1.0 * j)
        return x.out(.08, "near", 1.6)

    def wrong(k):
        x = Mix(2.4)
        ts = (.585, 1.195, 1.635, 2.225, 2.665, 3.265)  # the ticks of the clock in the hall
        def one(j, at, v=1.0, pitch=0, L=.42):
            y = cut(ESC + "1-48413-A-38.wav", ts[j % 6] - .01, ts[j % 6] + L, pitch=pitch, hp=60, out=.12, inn=.001)
            x.add(np.tanh(1.6 * y), at, v, 0, .3)
        if k == 1:  # it runs down
            t0 = 0
            for j, d in enumerate((.24, .34, .50, 0)):
                one(j, t0, 1 - .1 * j, 2 - 2 * j)
                t0 += d
            breaks(x, 1.16, .55)
        elif k == 2:  # the spring lets go
            one(0, 0)
            y = np.concatenate([cut(STRUCK + "Ratchet/Ratchet2_Crank_v1_rr1_Mid.wav", 0, .5, on=True)] * 2)
            y = speed(y, 2 ** (np.linspace(6, -12, int(.60 * SR)) / 12))
            x.add(fade(y, .002, .1), .14, 1, .1, .3)
            for j in range(5):
                x.add(cut(pick(HIT + "impactMetal_light_*.ogg", CM + "items/synth_reset_key/release.ogg", MISC + "metal_hit7.wav"), on=True, b=.12, pitch=-3 - j), .62 + .08 * j + r(0, .03), .45 - .06 * j, r(-.5, .5), .4)
        elif k == 3:  # stuck on one tooth, and it gives up
            for j in range(6):
                x.add(cut(ESC + "5-209698-A-38.wav", .165, .25, pitch=-1 - j, inn=.001), .08 * j, 1, 0, .3)
            one(1, .56, 1, -7)
            x.add(cut(HIT + "impactWood_heavy_*.ogg", on=True, pitch=-6, lp=900), .56, .7, 0, .4)
        elif k == 4:  # the weight drops inside the case
            one(0, 0)
            one(1, .24, .9, -2)
            x.add(cut(MISC + "chain_loop.wav", .2, .5, pitch=-2, lp=2500), .34, .5, 0, .3)
            x.add(cut(HIT + "impactWood_heavy_*.ogg", on=True, pitch=-5), .56, 1.1, 0, .5)
            x.add(cut(HIT + "impactGlass_heavy_*.ogg", on=True, b=.2, pitch=-7, lp=1800), .57, .3, 0, .4)
        else:  # it goes slower than any clock should
            y = load(ESC + "1-48413-A-38.wav")[int(.575 * SR):]
            y = speed(y, 2 ** (np.linspace(3, -22, int(1.5 * SR)) / 12))
            x.add(fade(np.tanh(2 * y / np.abs(y).max()), .001, .15), 0, 1, 0, .3)
            breaks(x, 1.36, .55)
        return x.out(.04, "near", .4)


# ================================================================ 4. found tape
# songs.json: where the beats of the songs lie, in seconds
_BEATS = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "songs.json"), encoding="utf-8"))
# the beat it starts on (where the band is in), how many beats each right answer goes on, how many it plays, where the best part is
# and what is on the one that plays when you are right: somebody's practice, on a real grand piano. The Prelude in A, phrase by phrase, and
# then the beginning of the Waltz in A minor: where each piece begins
RECITAL = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "recital.json"), encoding="utf-8"))
PHRASES = [("prelude", t) for t in (6.45, 13.68, 20.45, 29.08, 32.68, 38.36, 46.74, 49.18, 53.04, 58.84, 61.68, 69.88, 76.18)] + [("waltz", t) for t in (6.38, 10.36, 14.98, 18.74, 31.16)]
LOWER = 4  # half tones: up there a piano rings like a bell
TAPES = {"a": ("George Street Shuffle", 16, 8, 7, 88, 13), "b": ("Funky Chunk", 33, 4, 5, 93, 10), "c": ("Sock Hop", 17, 4, 5, 113, 10)}


def beats(name, first, k):
    """Where a beat lies, and how long k beats from there are."""
    b = _BEATS[name]["beats"]
    return b[first] - .015, b[first + k] - b[first]


_keys = {}


def struck(n, force, sec):
    """One key of the grand, from the recording nearest to it, as hard as it was struck."""
    if not _keys:
        import re
        for f in os.listdir(os.path.join(SAMPLES, "salamander", "Samples")):
            q = re.match(r"([A-G]#?)(\d)v(5|8|11)\.flac$", f)
            if q:
                _keys.setdefault(int(q[3]), {})[("C C# D D# E F F# G G# A A# B".split()).index(q[1]) + 12 * (int(q[2]) + 1)] = "salamander/Samples/" + f
    those = _keys[5 if force < 54 else 8 if force < 80 else 11]
    k = min(those, key=lambda q: abs(q - n))
    x, up = load(those[k]), 2 ** ((n - k) / 12)
    a = max(0, np.argmax(np.abs(x) > .02) - int(.004 * SR))
    return speed(x[a:a + int((sec + .1) * up * SR) + 8], up)[:int(sec * SR)]


def played(piece, at, sec, down=LOWER, rate=1.0, more=()):
    """A stretch of the recital, as the pianist played it: every key, how hard, how long, and the wood behind it. more: notes besides."""
    y = np.zeros((int(sec * SR), 2))
    for t, e, n, f in [q for q in RECITAL[piece] if at - .03 <= q[0] < at + sec * rate] + [(at + a, at + b, n, f) for a, b, n, f in more]:
        t0, held = max(0, (t - at) / rate), (e - t) / rate
        L = min(sec - t0 - .002, max(.3, held + .7))
        if L < .06:
            continue
        x = struck(n - down, f, L)
        x = x * np.exp(-np.clip(T(len(x)) - held, 0, None) / .14) * (f / 100) ** 1.6
        q = (np.clip((n - 62) / 60, -.5, .5) + 1) * np.pi / 4
        for z, at_, w in ((x, t0, 1), (load("salamander/Samples/rel%d.flac" % np.clip(n - down - 20, 1, 88))[:int(.25 * SR)], t0 + held, .05)):
            i = int(at_ * SR)
            z = z[:max(0, len(y) - i)]
            y[i:i + len(z)] += w * np.stack([z * np.cos(q), z * np.sin(q)], axis=1)
    return y / (np.abs(y).max() + 1e-9)


def old_tape(y, top=6000, wow=.0016):
    """It runs a little unevenly and the very top is gone, but a hammer is still a hammer."""
    k = 1 + wow * np.sin(2 * np.pi * .8 * T(len(y))) + .3 * wow * np.sin(2 * np.pi * 6.3 * T(len(y)))
    return both(lambda c: filt(filt(speed(c, k), "high", 70), "low", top, 2), y)


def deck(y, good=1.0, wow=.0012):
    """How a tape deck gives it back. good: 0 a little machine on a shelf … 1 the good one in the living room."""
    n = len(y)
    k = np.interp(np.arange(n), [0, .055 * SR, n], [.72, 1, 1]) * (1 + wow * np.sin(2 * np.pi * 1.3 * T(n)) + wow * .4 * np.sin(2 * np.pi * 7 * T(n)))
    y = both(lambda c: speed(c, k), y)
    lo, hi = 170 - 120 * good, 6500 + 5500 * good
    y = both(lambda c: c + .7 * filt(c, "high", 1800, 1), y)  # laptop speakers, so: the horns and the guitar, not only the bass
    y = both(lambda c: np.tanh(1.5 * filt(filt(c, "high", lo), "low", hi)) / np.tanh(1.5), y)
    wide = .4 + .6 * good
    mid = y.mean(axis=1, keepdims=True)
    return mid + (y - mid) * wide


def deck_click(x, at, f="play", v=.8, pitch=0):
    a, b = {"play": (0, .2), "stop": (.03, .35), "open": (.04, .6), "close": (.20, .6), "flip": (.19, .6)}[f]
    name = "tape_flip" if f == "flip" else "taperecorder_" + f
    x.add(cut(TG + "items/taperecorder/%s.ogg" % name, a, b, pitch=pitch), at, v, .15, .2)


def hiss(x, at, sec, v=.02):
    x.add(filt(noise(sec), "band", [2500, 9000]) * env(int(sec * SR), .03, sec / 2), at, v, 0, 0)


@theme("tape", "Found tape", "abc", goes_on=18, loud=(-19.0, -15.0, -16.6),
       right="A soft click, hiss, and somebody plays a real piano, slowly, a long time ago, in a room you don’t know. Every right answer lets the same tape run a little further.",
       tenth="The piano sweeps up from its lowest keys to its highest, and a dark hall full of people applauds.",
       wrong="A song, eaten: it drags, it sags, it’s chewed, and the machine stops.")
class Tape:
    def right(n, v):
        piece, a = PHRASES[n - 1]
        x = Mix(3.8)
        deck_click(x, 0, "play", .25, -2)
        x.add(cut("salamander/Samples/pedalD1.flac", 0, .4, on=True), .02, .10, 0, .5)
        y = both(lambda c: fade(c, .002, 1.3), old_tape(played(piece, a, 3.3)))
        put(x, y, .05, 1.0, .5)
        hiss(x, 0, 2.6, .045)
        x.add(filt(noise(2.6), "band", [70, 180]) * env(int(2.6 * SR), .1, 1.2), 0, .06, 0, 0)  # the room it was made in
        if n in (5, 11, 16):  # and somebody in it, who says something
            w = filt(say("正解。", 21, .85, -.08, .5)[::-1], "low", 900)
            x.add(w, .75, .09, -.5, 1.5)
        return x.out(.10, "near", .8)

    def tenth(v):
        x = Mix(8.0)
        deck_click(x, 0, "play", .25, -2)
        a, top = (71.76, 2.86) if v == "b" else (49.58, 3.12)  # the waltz goes up there twice; top: when it comes down on its lowest notes
        rate = 1.12
        run = [q for q in RECITAL["waltz"] if a - .03 <= q[0] < a + top - .1]
        more = [(q[0] - a, q[1] - a + .5, q[2] - 12, min(127, q[3] + 6)) for q in run if q[2] > 50]  # the same sweep an octave lower with it
        more += [(0, 2.6, 40 - 12, 84), (top, top + 4.5, 45 - 12, 96), (top, top + 4.5, 45, 88), (top + .02, top + 4, 52, 70)]
        y = played("waltz", a, 6.6, LOWER, rate, more)
        t = T(len(y))
        y = y * np.interp(t, [0, top / rate, 6.6], [.62, 1.0, .9])[:, None]
        near = both(lambda c: fade(c, .002, 2.4), old_tape(y, 9500, .0008))
        thin = both(lambda c: filt(filt(c, "high", 220), "low", 2600), near).mean(axis=1, keepdims=True)
        u = np.clip((t[:len(near)] - .15) / (top / rate * .8), 0, 1)[:, None]  # out of the little machine and into the hall
        put(x, thin * (1 - u) + near * u, .05, 1.0, .55)
        hiss(x, 0, 4, .03)
        c = cut("BeeStation-Hornet/sound/effects/applause.ogg", .12, None, pitch=-1.5 if v != "c" else -2.5, out=1.6)  # a real audience, a little too slow
        c = filt(c, "low", 4200)
        at = top / rate - .25
        x.add(c, at, .50, -.35, .9)
        x.add(filt(c[int(.21 * SR):], "low", 2600), at + .06, .34, .45, .9)
        return x.out(.22, "long", 1.0)

    def wrong(k, v):
        name, first, step = TAPES[v][:3]
        a, _ = beats(name, first + step * (2 + k), 1)
        x = Mix(2.2)
        y = song(name, a, 2.6)
        n = int(1.05 * SR)
        t = T(n)
        if k == 1:  # the motor gives up
            c = np.interp(t, [0, .10, .85, 1.05], [1, .97, .22, .05])
            z = both(lambda q: speed(q, c), y)
            put(x, z * np.interp(T(len(z)), [0, .85, 1.05], [1, .8, 0])[:, None], 0, 1, .05)
            deck_click(x, .98, "stop", .9, -2)
        elif k == 2:  # chewed
            c = .80 + .32 * np.sin(2 * np.pi * 5.5 * t) * np.linspace(.4, 1, n) - .25 * t
            z = both(lambda q: speed(q, np.maximum(.2, c)), y) * (np.sin(2 * np.pi * 9 * T(n)) > -.6)[:, None][:n]
            put(x, both(lambda q: filt(q, "low", 2600), z), 0, 1, .05)
            for j in range(7):
                x.add(cut(TG + "items/handling/tape_pickup.ogg", on=True, b=.12, pitch=r(-4, 2)), .1 + .12 * j, .5, r(-.3, .3), .2)
            deck_click(x, 1.0, "stop", .9, -3)
        elif k == 3:  # torn: the reel goes on turning with nothing on it
            put(x, y[:int(.20 * SR)], 0, 1)
            x.add(cut(TG + "items/duct_tape/duct_tape_snap.ogg", on=True), .19, .9)
            for j in range(6):
                x.add(cut(TG + "items/handling/tape_drop.ogg", on=True, b=.08, pitch=-3 - .8 * j), .32 + .115 * j + .008 * j * j, .8 - .1 * j, .2, .2)
        elif k == 4:  # half as fast, and out it comes
            z = both(lambda q: filt(speed(q, np.full(int(.75 * SR), .46)), "low", 1500), y)
            put(x, both(lambda q: fade(q, .01, .05), z), 0, 1, .05)
            deck_click(x, .74, "open", 1.0, -2)
        else:  # backwards, and stop
            z = both(lambda q: speed(q[::-1], np.linspace(1.9, .5, int(.7 * SR))), y)
            put(x, both(lambda q: filt(fade(q, .01, .04), "band", [200, 2600]), z), 0, 1, .05)
            deck_click(x, .70, "stop", 1.0, -3)
            x.add(cut(HIT + "impactPlank_medium_*.ogg", on=True, b=.15, pitch=-6), .71, .5)
        hiss(x, 0, 1.2, .025)
        return x.out(.08, "near", .4)


# ================================================================ 5. a station on no map
STATIC = TG + "items/radiostatic.ogg"


def tuning(x, sec, v=.55, up=True):
    """The needle goes past other stations."""
    y = cut(STATIC, 1.0 + r(0, 6), None)[:int((sec + .10) * SR)]
    x.add(fade(y, .004, .09), 0, v)
    f = PA + "goonstation/effects/radio_sweep%d.ogg" % pick(1, 3, 5)
    y = cut(f, .02, .02 + sec)
    y = speed(y, 2 ** (np.linspace(-3, 6, len(y)) / 12) if up else 2 ** (np.linspace(4, -8, len(y)) / 12))
    x.add(fade(y, .004, .03), 0, v * .9, .1, .1)


def am(y, clear=.6):
    """Through an old set. clear: how well it comes in."""
    f = (lambda c: small(c, 260 - 90 * clear, 3600 + 2200 * clear, 1.7))
    return both(f, y) if y.ndim > 1 else f(y)


def programme(sec, music=None, at=0.0, words=(), mv=1.0, under=.35, people=None, pv=.5):
    """What is on: music, somebody talking over it, people in the hall."""
    n = int(sec * SR)
    y = np.zeros(n)
    said = np.zeros(n)
    for t0, w in words:
        i = int(t0 * SR)
        w = w[:n - i]
        said[i:i + len(w)] += w
    if music:
        s = song(music, at, sec).mean(axis=1)
        s = loud(s)
        from scipy.ndimage import uniform_filter1d
        talk = np.clip(uniform_filter1d(np.abs(said), int(.12 * SR)) * 14, 0, 1) if len(words) else 0
        y[:len(s)] += mv * s * (1 - (1 - under) * talk)
    if people is not None:
        y += pv * crowd(sec, people, .08, .8)[:n]
    return loud(y + 1.15 * said)


def pips(sec, gap=.21):
    """The time signal: three short, one long and higher."""
    n = int(sec * SR)
    y = np.zeros(n)
    for j in range(4):
        L = .10 if j < 3 else 1.0
        t = T(int(L * SR))
        H.put(y, fade(np.sin(2 * np.pi * (440 if j < 3 else 880) * t) * (np.exp(-t / .5) if j == 3 else 1), .002, .02), gap * j)
    return y


# one quiet dance band, all evening, and now and then the woman who reads between the pieces
READS = {2: "正解です。", 6: "その調子です。", 8: "明日は、よく晴れるでしょう。", 10: "はい、正解です。", 14: "よくできました。", 16: "続けて、お聴きください。", 18: "こちらは、地図にない放送局です。"}


@theme("signal", "A station on no map", "ab", goes_on=18, loud=(-18.6, -12.2, -16.6),
       right="The static clears, and there it is again, faint: the same late dance band, a little further into its evening. Now and then a woman reads a line, or the time signal sounds.",
       tenth="They’ve broken off the programme for you: ten in a row, and the whole hall cheers.",
       wrong="The station slips away into static. Or somebody reads that it was wrong, and the set goes dead.")
class Station:
    def right(n, v):
        x = Mix(3.4)
        y = cut(STATIC, 1.0 + .5 * n, None)[:int(.34 * SR)]
        x.add(filt(fade(y, .006, .26), "low", 3400), 0, .30)
        words = ((.10, say(READS[n], 30, 1.0, -.02, .9)),) if n in READS else ()
        sec = 1.9 + (len(words[0][1]) / SR * .55 if words else 0)
        b = programme(sec, "Crinoline Dreams", .915 + 2.045 * (n - 1), words, under=.30)
        if n in (4, 12):  # the time signal, as if from the next room
            p = filt(pips(sec), "low", 1300)
            b = loud(.55 * b + .38 * p[:len(b)])
        y = fade(small(b, 230, 3300, 1.3), .05, .95)
        x.add(y, .10, 1.0, 0, .5)
        x.add(filt(noise(2.2), "band", [900, 3000]) * env(int(2.2 * SR), .05, .9), .1, .05)
        return x.out(.07, "near", .5)

    def tenth(v):
        x = Mix(6.4)
        tuning(x, .16)
        if v == "a":
            y = programme(5.9, "Winner Winner!", .05, ((.70, say("十問連続、正解です！", 81, 1.0, .02, 1.4)), (2.75, say("おめでとうございます！", 81, 1.1, .02, 1.4))), under=.22, people=CROWD, pv=.30)
        else:
            y = programme(6.0, "News Theme", .05, ((.55, say("ただ今、入りました。", 30, 1.15)), (2.0, say("十問連続、正解です。", 30, 1.1)), (3.9, say("おめでとうございます！", 81, 1.15, .02, 1.4))), under=.22, people=CHEER, pv=.20)
        x.add(am(fade(y, .015, 1.4), 1.0), .16, 1.0, 0, .4)
        return x.out(.07, "near", .6)

    def wrong(k):
        x = Mix(2.5)
        n = int(1.4 * SR)
        st = loud(cut(STATIC, 3.0, 3.0 + 1.5))
        if k in (1, 4):  # it drifts off
            y = programme(1.0, *(("Olde Timey", 8.0) if k == 1 else ("Grammophone Taps", .6)))
            y = am(speed(y, 2 ** (np.linspace(0, -5 if k == 1 else -8, int(.8 * SR)) / 12)), .1)
            x.add(y * np.linspace(1, 0, len(y)) ** 1.3, 0, .95)
            x.add(st[:n] * np.interp(T(n), [0, .1, .55, .95, 1.0], [.1, .3, 1, .8, 0]), 0, .75)
            t = T(int(.9 * SR))
            x.add(np.sin(2 * np.pi * np.cumsum(1500 * np.exp(-t / .45) + 180) / SR) * np.sin(np.pi * t / .9), 0, .12)
            x.add(cut(RPG + "metalClick.ogg", on=True, pitch=-6), .98, .8)
        elif k == 2:  # a voice that doesn't care
            tuning(x, .12, .5, False)
            x.add(am(say("違います。", 21, 1.0, -.06, .5), 0), .12, 1.0)
            x.add(st[:n] * np.interp(T(n), [0, .1, .9, 1.0], [.5, .22, .5, 0]), 0, .5)
            x.add(cut(RPG + "metalClick.ogg", on=True, pitch=-6), 1.0, .8)
        elif k == 3:  # numbers, read to nobody
            y = say("よん、きゅう、よん、よん。", 30, 1.35, -.08, .1)
            y = am(speed(y, 2 ** (np.linspace(-1, -8, int(1.45 * SR)) / 12)), 0)
            x.add(fade(y, .004, .1), .04, 1.0)
            x.add(st[:n] * np.interp(T(n), [0, .1, 1.2, 1.3], [.6, .25, .5, 0]), 0, .5)
        else:  # switched off: the set thumps, and the tube goes on whispering
            y = am(programme(.30, "Tango de Manzana", 24.0), .2)
            x.add(fade(y, .004, .004), 0, .9)
            x.add(cut(RPG + "metalClick.ogg", on=True, pitch=-4), .29, 1.0)
            x.add(thud(70, .10), .30, 1.0)
            x.add(filt(st, "low", 900) * env(len(st), .005, .25), .31, .5)
        return x.out(.05, "near", .3)


# ================================================================ 6. the sirens
# a real siren at full speed: its recording, from where, how long it holds, its note in Hz
HORNS = {"old": (TG + "announcer/alarm/airraid.ogg", 5.2, 3.2, 574), "town": (TG + "effects/siren.ogg", 3.2, 2.8, 773), "dock": (ESC + "3-51909-B-42.wav", 2.6, 2.3, 389), "far": (ESC + "5-133989-A-42.wav", 1.8, 3.0, 755), "near": (ESC + "5-117120-A-42.wav", 3.4, 1.5, 838)}


def siren(horn, sec, f0, f1, up=.35, hold=None, down=None, end=.5):
    """The wheel in it runs up from f0 to f1 (that is what a siren is: its note is how fast it turns), holds, and runs down."""
    f, a, L, hz0 = HORNS[horn]
    y = loud(load(f)[int(a * SR):int((a + L) * SR)])
    c = int(.12 * SR)  # round and round, one end laid over the other
    w = np.linspace(0, 1, c)
    ring = np.concatenate([y[:c] * w + y[-c:] * (1 - w), y[c:-c]])
    y = np.tile(ring, 1 + int(3 * (sec + 1) * SR / len(ring)))
    n = int(sec * SR)
    t = T(n)
    note = f1 - (f1 - f0) * np.exp(-t / (up / 2.2))
    g = .25 + .75 * np.clip((note - f0 * .9) / (f1 - f0 * .9 + 1e-9), 0, 1) if f1 > f0 else np.ones(n)
    if hold is not None:
        q = np.clip(t - hold, 0, None)
        k = np.exp(-q / down)
        note = note * (end + (1 - end) * k)
        g = g * (.12 + .88 * k)
    return fade(loud(speed(y, note / hz0)[:n] * g[:len(speed(y, note / hz0)[:n])]), .02, min(.4, sec / 4))


UPS = {"yard": (ESC + "5-117120-A-42.wav", .55, 4.6, 1.25), "hill": (ESC + "4-121532-A-42.wav", 2.15, 4.9, 1.15), "roof": (TG + "announcer/alarm/airraid.ogg", 1.55, 6.5, 1.7), "street": (ESC + "1-54084-A-42.wav", .75, 4.9, 1.3), "works": (ESC + "5-117118-A-42.wav", .85, 4.9, 1.5), "mill": (ESC + "5-117122-A-42.wav", .95, 3.6, 1.4)}


def runs_up(which, sec, up=0.0):
    """A real siren being switched on, whole: from low to its full note, and it holds."""
    f, a, b, k = UPS[which]
    y = speed(load(f)[int(a * SR):int(b * SR)], k * 2 ** (up / 12))[:int(sec * SR)]
    e = np.sqrt(np.convolve(y ** 2, np.ones(4000) / 4000, "same")) + .05 * np.abs(y).max()
    return fade(loud(y / e ** .5), .015, min(.45, sec / 3))  # its beginning is soft in the recordings: a little nearer


def horn_voice(y, dirt=1.8, lo=360, hi=3700):
    """Out of a grey horn on a pole."""
    return small(y, lo, hi, dirt)


def speak(x, at, y, v=1.3, pan=0.0, far=.7, under=.34):
    """Somebody talks over the loudspeakers: what was sounding steps back for as long as it takes."""
    n, a, b = int(.06 * SR), int(at * SR), int(at * SR) + len(y)
    g = np.ones(x.n + 2 * n)
    g[a:b + n] = under
    g = np.convolve(g, np.ones(n) / n, "same")[:x.n]
    x.dry *= g[:, None]
    x.bus *= g
    field(x, at, y, v, pan, far)


def soften(y, top=1500):
    """A siren at the other end of the town: what cuts is gone, what calls stays."""
    y = filt(y, "low", top, 2)
    return loud(y + .25 * filt(y, "low", 500))


def skips(y, at, L, times, step=0.0, gap=.012):
    """The recording catches: the same moment over and over, each time step half tones higher or lower, and then it goes on."""
    a, k = int(at * SR), int(L * SR)
    bit = y[a:a + k]
    out = [fade(y[:a].copy(), .001, .003)]
    for j in range(times):
        b = speed(bit, 2 ** (step * j / 12)) if step else bit.copy()
        b = crushed(b) if j % 3 == 1 else b
        out += [fade(b, .002, .004), np.zeros(int(gap * SR))]
    out.append(fade(y[a:].copy(), .003, .001))
    return np.concatenate(out)


def crushed(y, bits=5, rate=5200):
    k = int(SR / rate)
    z = np.repeat(np.round(y[::k] * 2 ** bits) / 2 ** bits, k)[:len(y)]
    return filt(np.pad(z, (0, len(y) - len(z))), "low", 3000)


def field(x, at, y, v=1.0, pan=0.0, far=1.0):
    """Over open ground: it comes back from the houses."""
    x.add(y, at, v, pan, far)
    for d, g, p in ((.31, .20, .7), (.58, .11, -.7)):
        x.add(filt(y, "low", 1800), at + d, v * g, p, far)


@theme("siren", "The sirens", "ab", loud=(-20.0, -16.4, -20.0),
       right="A siren far off runs up to its note, and the recording skips on the way: up, up, up, and there. Further in a row another answers from across the town, and the loudspeakers begin to talk.",
       tenth="All of them at once, and over the fields a voice: 警報、解除. The alarm is lifted.",
       wrong="It catches, stutters and sinks. Or a horn sounds, low, and the voice in it is broken.")
class Sirens:
    def right(n, v):
        x = Mix(3.4)
        a = ("yard", "hill", "roof", "street", "yard", "roof", "hill", "yard", "roof")
        b = ("hill", "yard", "street", "roof", "roof", "yard", "works", "roof", "yard")
        a, b = (a[n - 1], b[n - 1]) if v == "a" else (b[n - 1], a[n - 1])
        def one(which, up, first=True):
            y = soften(runs_up(which, 1.25 + .05 * n, up), 1500 if first else 1000)
            y = y * np.exp(-np.clip(T(len(y)) - .75, 0, None) / .45)  # it is said, and it goes
            y = skips(y, r(.16, .26), r(.055, .085), int(r(3, 5)), r(.5, 1.1))
            if n > 3:
                y = skips(y, r(.70, .85), r(.045, .07), int(r(2, 5)), 0)
            return fade(y, .07, .2)
        field(x, 0, one(a, .3 * n - 2), 1, 0, 1.0)
        if n > 2:
            field(x, .26, one(b, .3 * n - 3, False), .45, -.8, 2.0)
        if n > 5:
            field(x, .46, one("mill" if n % 2 else "works", .3 * n - 2, False), .45, .8, 2.4)
        if n in (4, 5, 7, 8, 9):
            w = {4: "はい。", 5: "正解。", 7: "正解。", 8: "そのまま、進みなさい。", 9: "正解。"}[n]
            q = say(w, 13, .95, -.03, 1.1)
            # it catches on the last syllable, so that the word itself stays clear
            speak(x, .50, horn_voice(skips(q, len(q) / SR - .17, .055, 4, -.4)), 1.0, .1)
        return x.out(.05 + .005 * n, "far", 1.2)

    def tenth(v):
        x = Mix(7.6)
        for j, (h, p) in enumerate((("yard", 0), ("roof", -.7), ("street", .7), ("mill", -.4))):  # one after another, over the town
            y = skips(soften(runs_up(h, 2.4, j - 2), 1600 - 200 * j), .22, .075, 4, .8)
            field(x, .30 * j, fade(y, .06, .8), (1, .6, .55, .5)[j], p, 1 + .5 * j)
        for j, (h, f1, p) in enumerate((("dock", 389, .2), ("old", 519, -.6))):  # and they hold, until they may run down
            sec = 5.0 - .3 * j
            field(x, .9 + .3 * j, soften(siren(h, sec, f1 * .5, f1, .6, sec - 2.4, 1.1, .3), 1100), (.6, .5)[j], p, 1.6)
        if v == "a":
            speak(x, 1.9, horn_voice(say("警報、解除。", 13, .85, -.03, 1.1)), 1.7)
        else:
            speak(x, 1.7, horn_voice(say("十問連続、正解。", 13, .9, -.03, 1.1)), 1.7)
            speak(x, 4.2, horn_voice(say("警報、解除。", 13, .85, -.03, 1.1)), 1.6)
        return x.out(.12, "far", 1.8)

    def wrong(k):
        x = Mix(2.8)
        if k == 1:  # the current is gone
            y = cut(ESC + "2-70938-A-42.wav", .25, 3.0, lp=2200)
            y = speed(y, np.linspace(1.9, .55, int(1.15 * SR)))
            y = y * np.linspace(1, .15, len(y))
            y = skips(soften(np.tanh(1.5 * y), 1500), .14, .075, 4, -1.4)
            y = skips(y, .85, .11, 3, -2.0)
            field(x, 0, fade(y, .03, .3), 1, 0, .8)
        elif k == 2:  # the low one
            y = cut(PA + "items/teri_horn.ogg", 0, 1.2, pitch=-11, inn=.01, out=.2)
            z = cut(TG + "items/airhorn/airhorn.ogg", 0, .8, pitch=-14, inn=.01, out=.2)
            y = np.pad(y, (0, max(0, len(z) - len(y))))
            y[:len(z)] += .7 * z
            y = np.tanh(1.8 * loud(y))
            y = speed(y, 2 ** (np.interp(T(int(1.15 * SR)), [0, .75, 1.15], [0, 0, -4]) / 12))
            y = skips(soften(y, 900), .30, .10, 3, -1.0)
            field(x, 0, fade(y, .05, .35), 1, 0, 1.0)
        elif k == 3:  # 違います, and it breaks up
            y = say("違います。", 13, .85, -.12, .4)
            y = speed(y, 2 ** (np.linspace(-2, -9, int(len(y) / .72 / 1)) / 12))
            y = y * (np.sin(2 * np.pi * 13 * T(len(y))) > -.75)
            field(x, .02, horn_voice(skips(y, .03, .10, 3, -.6), 3, 380, 2600), 1, 0, .8)
            x.add(cut(STATIC, 2, 2.9, lp=2500) * np.linspace(.8, .1, int(.9 * SR))[:len(cut(STATIC, 2, 2.9))], 0, .22)
        elif k == 4:  # something talks backwards in it, and it sinks
            y = np.concatenate([say("進みなさい。", 21, 1.1, -.08, .8)[::-1][:int(.5 * SR)], say("違います。", 13, 1.1, -.1, .5)[::-1][:int(.4 * SR)]])
            field(x, 0, horn_voice(speed(y, 2 ** (np.linspace(0, -8, int(1.0 * SR)) / 12)), 4, 420, 2700), .9, 0, .8)
            z = siren("old", 1.1, 420, 419, .1, .15, .4, .3)
            field(x, 0, filt(z, "low", 1500), .55, -.3, .8)
        else:  # it gets halfway up, and sinks
            f, a, b, _ = UPS["yard"]
            y = load(f)[int(a * SR):int(b * SR)]
            c = np.interp(T(int(1.25 * SR)), [0, .35, .55, 1.25], [.75, .85, .60, .16])
            y = speed(y, c)
            y = skips(soften(np.tanh(1.6 * loud(y)), 1400), .34, .065, 5, -.9)
            field(x, 0, fade(y, .04, .3), 1, 0, .8)
            x.add(cut(HIT + "impactMetal_heavy_*.ogg", on=True, b=.4, pitch=-9), .95, .5, 0, .8)
        return x.out(.06, "far", .7)


if __name__ == "__main__":
    import inspect
    import traceback
    os.makedirs(sys.argv[1], exist_ok=True)
    log = os.path.join(sys.argv[1], "used.json")  # build_answers.py writes the credits from it
    used = json.load(open(log, encoding="utf-8")) if os.path.exists(log) else {}
    for key_ in (sys.argv[2].split(",") if len(sys.argv) > 2 else THEMES):
        c = THEMES[key_]
        R, X, W = c.loud
        if c.goes_on:
            jobs = [(f"{key_}_right_{n}", R, lambda n=n: c.right(n, "")) for n in range(1, c.goes_on + 1)]
        else:
            jobs = [(f"{key_}_right_{n}{v}", R - .2 + .25 * n, lambda n=n, v=v: c.right(n, v)) for n in range(1, 10) for v in c.versions]
        jobs += [(f"{key_}_tenth_{v}", X, lambda v=v: c.tenth(v)) for v in c.versions]
        own = len(inspect.signature(c.wrong).parameters) == 2  # wrong in the voice of the version that is playing
        jobs += [(f"{key_}_wrong_{k}{v}", W, (lambda k=k, v=v: c.wrong(k, v)) if own else (lambda k=k: c.wrong(k))) for k in range(1, 6) for v in (c.versions if own else ("",))]
        for nm, level, make in jobs:
            seed(nm)
            try:
                save(nm, make(), level)
                used[nm] = sorted(USED)
            except Exception as e:  # say all that is wrong at once
                q = [z for z in traceback.extract_tb(e.__traceback__) if "make_" in z.filename][-1]
                print("BROKEN", nm, q.lineno, repr(e)[:140], (q.line or "")[:110], flush=True)
    json.dump(used, open(log, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
