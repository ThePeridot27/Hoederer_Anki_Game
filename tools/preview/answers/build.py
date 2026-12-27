"""Lays together the page on which the player chooses how right and wrong sound: python tools/preview/answers/build.py OUT.
Nothing of it goes into the add-on. The spoken words are made by Open JTalk (pip install pyopenjtalk; voice "Mei" of the
MMDAgent project, CC BY 3.0) and stand in for his cards' recordings."""
import base64
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..", "..")
WORDS = [("思い出す", "to remember"), ("静か", "quiet"), ("約束", "a promise"), ("明かり", "a light"), ("届く", "to reach"), ("言葉", "a word"), ("覚える", "to learn by heart"), ("近い", "near")]
NOW = [f"hit_{i:02d}" for i in range(1, 11)] + ["heavy_01", "rally_01", "rally_02", "miss_01", "miss_04", "miss_07", "fall_01", "fall_04", "fall_06", "ambience_halls"]


def main(out: str) -> None:
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(os.path.join(out, "made"))
    subprocess.run([sys.executable, os.path.join(ROOT, "tools", "sounds", "make_answers.py"), os.path.join(out, "made")], check=True, stdout=subprocess.DEVNULL)
    pack = {}

    def keep(name: str, path: str) -> None:
        with open(path, "rb") as f:
            pack[name] = base64.b64encode(f.read()).decode()

    for n in sorted(os.listdir(os.path.join(out, "made"))):
        keep(n[:-4], os.path.join(out, "made", n))
    for n in NOW:
        keep(n, os.path.join(ROOT, "addon", "web", "sounds", n + ".ogg"))
    import numpy as np
    import pyopenjtalk
    for i, (w, _) in enumerate(WORDS):
        x, sr = pyopenjtalk.tts(w)
        x = x / np.sqrt((x[np.abs(x) > .05 * np.abs(x).max()] ** 2).mean()) * .115
        k = np.nonzero(np.abs(x) > .004)[0]
        x = x[max(0, k[0] - int(.02 * sr)):k[-1] + int(.08 * sr)]
        p = os.path.join(out, "made", f"word_{i}.ogg")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(sr), "-ac", "1", "-i", "-", "-c:a", "libvorbis", "-q:a", "5", p], input=np.clip(x, -1, 1).astype(np.float32).tobytes(), check=True)
        keep(f"word_{i}", p)
    shutil.rmtree(os.path.join(out, "made"))
    with open(os.path.join(out, "pack.json"), "w", encoding="utf-8") as f:
        f.write("{" + ",\n".join(json.dumps(k) + ":" + json.dumps(v) for k, v in pack.items()) + "}\n")
    page = open(os.path.join(HERE, "index.html"), encoding="utf-8").read().replace("/*WORDS*/[]", json.dumps(WORDS, ensure_ascii=False))
    with open(os.path.join(out, "index.html"), "w", encoding="utf-8") as f:
        f.write(page)
    print(len(pack), "sounds,", os.path.getsize(os.path.join(out, "pack.json")) // 1024, "KB")


if __name__ == "__main__":
    main(sys.argv[1])
