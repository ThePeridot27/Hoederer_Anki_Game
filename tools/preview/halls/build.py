"""Lays the test page for the halls behind the cards together: python tools/preview/halls/build.py OUT.
Nothing of it goes into the add-on. The strongest of the seldom things are kept for the game (TEST.kept)."""
import base64
import json
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..", "..")
WEB = os.path.join(ROOT, "addon", "web")
PLACES = ["門", "見", "食", "干", "生", "車"]
SOUNDS = r"(hit|heavy|rally|miss|fall|guard|charge|complete|far|deep|click)_\d+\.ogg|(ambience_halls|halls_music|halls_weight)\.ogg"


def main(out: str) -> None:
    shutil.rmtree(out, ignore_errors=True)
    for d in ("js", "css"):
        os.makedirs(os.path.join(out, d))
    for n in ("index.html", "test.js"):
        shutil.copy(os.path.join(HERE, n), out)
    for n in ("sfx.js", "hush.js", "dread.js", "halls.js", "reflection_art.js", "reflection.js"):
        shutil.copy(os.path.join(WEB, "js", n), os.path.join(out, "js"))
    shutil.copy(os.path.join(WEB, "css", "reflection.css"), os.path.join(out, "css"))
    # pictures, models and sounds in one file: a page may not hold too many, nor every kind of them
    pack, sounds = {}, {}

    def keep(folder: str, name: str) -> None:
        with open(os.path.join(WEB, *folder.split("/"), name), "rb") as f:
            pack[folder + "/" + name] = base64.b64encode(f.read()).decode()

    for n in sorted(os.listdir(os.path.join(WEB, "img", "reflection"))):
        keep("img/reflection", n)
    for n in sorted(os.listdir(os.path.join(WEB, "sounds"))):
        if re.fullmatch(SOUNDS, n):
            keep("sounds", n)
            sounds.setdefault(re.sub(r"(_\d+)?\.ogg$", "", n), []).append("sounds/" + n)
    with open(os.path.join(ROOT, "tools", "preview", "mock_data.js"), encoding="utf-8") as f:
        mind = json.loads(f.read()[len("window.MOCK_DATA = "):].rstrip().rstrip(";"))["mind"]["siege"]
    mind["places"] = [p for p in mind["places"] if p["title"] in PLACES]
    dread = open(os.path.join(WEB, "js", "dread.js"), encoding="utf-8").read()
    kept = {k: 9 for k in re.findall(r"(\w+): \{ cost: 3", dread)}
    with open(os.path.join(out, "data.js"), "w", encoding="utf-8") as f:
        f.write("window.TEST = " + json.dumps({"mind": mind, "sounds": sounds, "kept": kept}, ensure_ascii=False) + ";\n")
    with open(os.path.join(out, "pack.json"), "w", encoding="utf-8") as f:
        f.write("{" + ",\n".join(json.dumps(k) + ":" + json.dumps(v) for k, v in pack.items()) + "}\n")
    files = [os.path.join(d, n) for d, _, ns in os.walk(out) for n in ns]
    print(len(files), "files,", sum(os.path.getsize(p) for p in files) // 1024, "KB")


if __name__ == "__main__":
    main(sys.argv[1])
