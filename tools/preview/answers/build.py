"""Lays together the page on which the player chooses how right, wrong, a crate and a bundle sound:

    SAMPLES=/path/to/libraries python tools/preview/answers/build.py OUT [MADE]

MADE keeps the rendered sounds (half an hour of work for nobody: about five minutes); what is already in it isn't made again.
Nothing of it goes into the add-on. The spoken words are made by Open JTalk (pip install pyopenjtalk; voice "Mei" of the
MMDAgent project, CC BY 3.0) and stand in for his cards' recordings; the whispers of one theme are made from the same voice."""
import base64
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..", "..")
TOOLS = os.path.join(ROOT, "tools", "sounds")
WORDS = [("思い出す", "to remember"), ("静か", "quiet"), ("約束", "a promise"), ("明かり", "a light"), ("届く", "to reach"), ("言葉", "a word"), ("覚える", "to learn by heart"), ("近い", "near")]
NOW = [f"hit_{i:02d}" for i in range(1, 11)] + ["heavy_01", "rally_01", "rally_02", "miss_01", "miss_04", "miss_07", "fall_01", "fall_04", "fall_06"]
FIRST = [("a", "Glass", "Struck glass, climbing, with something warm under it.", "A cracked pair, under a hand."),
         ("b", "Voices", "People somewhere in the halls take the note up.", "A low hum that lets go of it."),
         ("c", "Current", "A switch, current rising, an electric piano.", "The current dies.")]


def b64(path: str) -> str:
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode()


def write(path: str, pack: dict) -> None:
    with open(path, "w", encoding="utf-8") as f:
        f.write("{" + ",\n".join(json.dumps(k) + ":" + json.dumps(v) for k, v in pack.items()) + "}\n")


def main(out: str, made: str) -> None:
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(os.path.join(out, "packs"))
    for script, folder in (("make_answers.py", "first"), ("make_themes.py", "themes"), ("make_events.py", "events"), ("make_goods.py", "goods")):
        if not os.path.isdir(os.path.join(made, folder)):
            subprocess.run([sys.executable, os.path.join(TOOLS, script), os.path.join(made, folder)], check=True, stdout=subprocess.DEVNULL)
    sys.path.insert(0, TOOLS)
    sys.argv = [sys.argv[0], made]
    from make_events import SAYS, TELLS
    from make_goods import GOODS
    from make_themes import THEMES
    game = os.path.join(ROOT, "addon", "web", "sounds")

    themes = []
    for key, t in THEMES.items():
        themes.append(dict(id=key, group=t["group"], name=t["name"], right=SAYS[key], tenth=TELLS[key], wrong=t["wrong"]))
        # right and the tenth are the things themselves (make_events.py); the wrong ones he liked as they were
        write(os.path.join(out, "packs", key + ".json"), {n[len(key) + 1:-4]: b64(os.path.join(made, d, n)) for d, k in (("events", ""), ("themes", "wrong")) for n in sorted(os.listdir(os.path.join(made, d))) if n.startswith(key + "_" + k)})
    for key, name, right, wrong in FIRST:
        themes.append(dict(id=key, group="From the first page", name=name, right=right, wrong=wrong))
        pack = {}
        for n in sorted(os.listdir(os.path.join(made, "first"))):
            if n.startswith(key + "_"):
                k = n[len(key) + 1:-4]
                pack["right_" + str(int(k[6:])) + "a" if k.startswith("right") else "tenth_a" if k == "tenth" else k] = b64(os.path.join(made, "first", n))
        write(os.path.join(out, "packs", key + ".json"), pack)
    themes.append(dict(id="now", group="From the first page", name="As it is now", right="What the game plays today, to compare.", wrong="The same."))
    write(os.path.join(out, "packs", "now.json"), {n: b64(os.path.join(game, n + ".ogg")) for n in NOW})

    goods = [dict(id="now", name="As it is now", about="To compare.")]  # all of them for one thing: the crate of the Siege
    pack = {f"now_{i}": b64(os.path.join(game, f"charge_0{i}.ogg")) for i in (1, 2, 3)}
    for key, g in GOODS.items():
        goods.append(dict(id=key, name=g["name"], about=g["about"]))
        pack.update({f"{key}_{i}": b64(os.path.join(made, "goods", f"{g['kind']}-{key}_{i}.ogg")) for i in (1, 2, 3)})
    write(os.path.join(out, "packs", "crate.json"), pack)

    import numpy as np
    import pyopenjtalk
    words = {"halls": b64(os.path.join(game, "ambience_halls.ogg"))}
    for i, (w, _) in enumerate(WORDS):
        x, sr = pyopenjtalk.tts(w)
        x = x / np.sqrt((x[np.abs(x) > .05 * np.abs(x).max()] ** 2).mean()) * .115
        k = np.nonzero(np.abs(x) > .004)[0]
        x = x[max(0, k[0] - int(.02 * sr)):k[-1] + int(.08 * sr)]
        p = os.path.join(out, "word.ogg")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(sr), "-ac", "1", "-i", "-", "-c:a", "libvorbis", "-q:a", "5", p], input=np.clip(x, -1, 1).astype(np.float32).tobytes(), check=True)
        words[f"word_{i}"] = b64(p)
        os.remove(p)
    write(os.path.join(out, "packs", "words.json"), words)

    page = open(os.path.join(HERE, "index.html"), encoding="utf-8").read()
    for mark, what in (("/*WORDS*/[]", WORDS), ("/*THEMES*/[]", themes), ("/*GOODS*/[]", goods)):
        assert page.count(mark) == 1, mark
        page = page.replace(mark, json.dumps(what, ensure_ascii=False))
    with open(os.path.join(out, "index.html"), "w", encoding="utf-8") as f:
        f.write(page)
    size = sum(os.path.getsize(os.path.join(out, "packs", n)) for n in os.listdir(os.path.join(out, "packs")))
    print(len(themes), "themes,", len(goods), "crates,", size // 1024 // 1024, "MB")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else os.path.join(sys.argv[1] + "_made"))
