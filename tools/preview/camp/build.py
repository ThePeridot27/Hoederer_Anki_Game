"""Lays the camp's test page together: python tools/preview/camp/build.py OUT. Nothing of it goes into the add-on."""
import os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__)); WEB = os.path.join(HERE, "..", "..", "..", "addon", "web")
def main(out, ground="toll", place="yard"):
    shutil.rmtree(out, ignore_errors=True); os.makedirs(out + "/js")
    for n in ("index.html", "test.js"): shutil.copy(os.path.join(HERE, n), out)
    for n in ("camp_art.js", "sky.js", "place.js", "around.js"):
        if os.path.exists(os.path.join(WEB, "js", n)): shutil.copy(os.path.join(WEB, "js", n), out + "/js")
    os.makedirs(f"{out}/img/camp/{ground}")
    for n in ("fire.webp", "torch.webp"): shutil.copy(os.path.join(WEB, "img", "camp", n), out + "/img/camp")
    shutil.copytree(os.path.join(WEB, "img", "camp", ground, place), f"{out}/img/camp/{ground}/{place}")
    if os.path.isdir(os.path.join(WEB, "sounds", "camp")): shutil.copytree(os.path.join(WEB, "sounds", "camp"), out + "/sounds/camp")
    print(sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(out) for f in fs) // 1024, "KB")
if __name__ == "__main__": main(sys.argv[1])
