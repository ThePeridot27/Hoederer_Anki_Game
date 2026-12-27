"""The recorded sounds of the Siege and the watch (D108), measured: they begin after a moment of silence, never clip, and
what still rings when the word is spoken (0.32 s after the answer) is far below a voice. Needs ffmpeg; skipped without."""
import glob
import math
import os
import re
import shutil
import subprocess
import sys

import pytest

np = pytest.importorskip("numpy")
signal = pytest.importorskip("scipy.signal")
if not shutil.which("ffmpeg"):
    pytest.skip("ffmpeg isn't here", allow_module_level=True)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FOLDER = os.path.join(ROOT, "addon", "web", "sounds")
SR = 44100
TAKES = {"hit": 10, "heavy": 4, "rally": 3, "miss": 8, "fall": 6, "guard": 2, "charge": 9, "charge_big": 1, "complete": 3, "far": 6, "deep": 7, "tread": 4, "latch": 3, "home": 6, "mutter": 3, "tune": 6, "sough": 3, "tap": 3, "spark": 3}


def load(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2)


def takes(kind):
    return [p for p in sorted(glob.glob(os.path.join(FOLDER, kind + "_*.ogg"))) if re.fullmatch(kind + r"_\d+\.ogg", os.path.basename(p))]


def db(x):
    return 20 * math.log10(math.sqrt(float((x ** 2).mean())) + 1e-9)


def test_every_kind_has_its_takes():
    for kind, n in TAKES.items():
        assert len(takes(kind)) >= n, kind
    for loop in ("ambience_halls", "halls_music", "halls_weight"):
        assert os.path.exists(os.path.join(FOLDER, loop + ".ogg")), loop


def test_the_game_hands_out_every_sound_there_is():
    with open(os.path.join(ROOT, "addon", "hoederer", "window.py"), encoding="utf-8") as f:
        kinds = re.search(r"SOUND_KINDS = \((.*?)\)", f.read(), re.S).group(1)
    for path in glob.glob(os.path.join(FOLDER, "*.ogg")):
        assert '"%s"' % re.sub(r"(_\d+)?\.ogg$", "", os.path.basename(path)) in kinds, path


# how right and wrong sound, theme by theme (D115 to D117): (right answers, of the tenth, of the wrong ones)
ANSWERS = {"door": (18, 2, 5), "pool": (18, 2, 5), "clock": (18, 2, 5), "tape": (18, 3, 15), "signal": (18, 2, 5), "siren": (18, 2, 5)}


def of_theme(theme, kind=""):
    return sorted(glob.glob(os.path.join(FOLDER, "answers", theme, kind + "*.ogg")))


def test_every_theme_is_whole():
    sys.path.insert(0, os.path.join(ROOT, "addon"))
    from hoederer.state import ANSWER_THEMES
    assert set(ANSWERS) == set(ANSWER_THEMES) == set(os.listdir(os.path.join(FOLDER, "answers")))
    for theme, counts in ANSWERS.items():
        assert tuple(len(of_theme(theme, k)) for k in ("right_", "tenth_", "wrong_")) == counts, theme


@pytest.mark.parametrize("theme", sorted(ANSWERS))
def test_the_themes_start_softly_never_clip_and_leave_the_word_alone(theme):
    band = signal.butter(4, [500 / (SR / 2), 4000 / (SR / 2)], "band", output="sos")
    for path in of_theme(theme):
        x, name = load(path), theme + "/" + os.path.basename(path)
        assert np.abs(x).max() < 0.99, name
        assert np.abs(x[: int(0.010 * SR)]).max() < 0.03, name + " begins without its moment of silence"
        assert np.abs(x[-int(0.004 * SR):]).max() < 0.03, name + " is cut off"
        at = 1.2 if "tenth" in name else 0.6  # answers.js: when the word begins
        t = np.arange(len(x)) / SR
        held = np.where(t < at - 0.12, 1.0, 0.12 + 0.88 * np.exp(-(t - at + 0.12) / 0.035))
        y = signal.sosfilt(band, x.mean(1) * held)[int((at + 0.02) * SR): int((at + 1.3) * SR)]
        assert len(y) < 2000 or db(y) < -38, (name, db(y))
        assert db(x[: int(0.6 * SR)]) > -42, name + " says nothing before the word"


def test_every_recording_is_credited():
    with open(os.path.join(FOLDER, "CREDITS_answers.txt"), encoding="utf-8") as f:
        text = f.read()
    for theme in list(ANSWERS) + ["crate"]:
        assert re.search(r"\[[a-z, ]*\b%s\b[a-z, ]*\]" % theme, text), theme
    for who in ("VOICEVOX:", "Kevin MacLeod", "Salamander", "craftonautJP", "CC BY-SA 3.0", "CC BY-NC-SA 3.0"):
        assert who in text, who


def test_nothing_of_the_battle_is_left():
    with open(os.path.join(ROOT, "addon", "web", "js", "app.js"), encoding="utf-8") as f:
        assert '"battle"' not in f.read()
    with open(os.path.join(ROOT, "addon", "web", "js", "sfx.js"), encoding="utf-8") as f:
        assert "steel" not in f.read().lower()


@pytest.mark.parametrize("kind", sorted(TAKES))
def test_it_starts_softly_and_never_clips(kind):
    for path in takes(kind):
        x = load(path)
        name = os.path.basename(path)
        assert np.abs(x).max() < 0.99, name
        assert np.abs(x[: int(0.015 * SR)]).max() < 0.02, name + " begins without its moment of silence"
        assert np.abs(x[-int(0.004 * SR):]).max() < 0.02, name + " is cut off"


@pytest.mark.parametrize("kind", ["hit", "heavy", "rally", "miss", "fall", "guard"])
def test_the_word_is_not_covered(kind):
    band = signal.butter(4, [500 / (SR / 2), 4000 / (SR / 2)], "band", output="sos")  # where speech lives
    for path in takes(kind):
        x = load(path).mean(1)
        t = np.arange(len(x)) / SR
        held = np.where(t < 0.2, 1.0, 0.12 + 0.88 * np.exp(-(t - 0.2) / 0.035))  # Sfx.duck: the halls' own bus while a word is spoken
        y = signal.sosfilt(band, x * held)[int(0.34 * SR): int(1.6 * SR)]
        assert db(y) < -40, (os.path.basename(path), db(y))  # a voice is about -20


@pytest.mark.parametrize("name", ["ambience_halls", "halls_music", "halls_weight"])
def test_the_loops_have_no_seam(name):
    x = load(os.path.join(FOLDER, name + ".ogg"))
    jump = np.abs(x[0] - x[-1]).max()
    usual = np.percentile(np.abs(np.diff(x, axis=0)), 99.9)
    assert jump <= 3 * usual + 0.004, (jump, usual)
    a, b = db(x[: SR // 2]), db(x[-SR // 2:])
    assert abs(a - b) < 9, (a, b)


@pytest.mark.parametrize("kind", ["far", "deep", "tread", "latch", "home", "mutter", "tune", "sough", "tap", "spark"])
def test_nothing_that_comes_by_itself_is_loud(kind):
    """D96, D109: no sudden loud sounds. What answers a card may be loud; what is only there never comes near it."""
    answer = max(db(load(p)[: int(0.5 * SR)]) for p in takes("hit"))
    for path in takes(kind):
        x = load(path)
        n = int(0.1 * SR)
        loudest = max(db(x[i: i + n]) for i in range(0, max(1, len(x) - n), n // 2))
        assert loudest < answer + 1, (os.path.basename(path), loudest, answer)
