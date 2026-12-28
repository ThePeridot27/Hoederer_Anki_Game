"""The trial page with its pictures and sounds in a few bundles instead of two hundred files: python pack.py OUT. Only for the hosted page; pack.js hands the parts out."""
import glob, json, os, re, shutil, sys
OUT = sys.argv[1]; shutil.rmtree(OUT, ignore_errors=True); os.makedirs(OUT + "/packs"); os.makedirs(OUT + "/art"); shutil.copytree("page/fonts", OUT + "/fonts")
for f in glob.glob("page/*.*"): shutil.copy(f, OUT)
for f in glob.glob("page/art/*.json") + ["page/art/sprig.webp"]: shutil.copy(f, OUT + "/art")
Q = {n: i + 1 for i, q in enumerate(json.load(open("page/art/road.json"))["quarters"]) for n in q}
def home(p):
    n = os.path.basename(p)
    if p.startswith("snd/"): return "snd"
    if m := re.match(r"(garden\d|records[A-E]|inside|air|sky)_", n): return m.group(1)
    if n.startswith("road_"): return "road%d" % Q[n.split("_")[1]]
    return "sky"
B = {}
for f in sorted(glob.glob("page/art/*.webp") + glob.glob("page/snd/*.ogg")):
    p = f[5:]
    if p != "art/sprig.webp": B.setdefault(home(p), []).append(p)
where = {}
for b, L in B.items():
    head = (json.dumps({"format": "shelf bundle 1", "parts": [[p, os.path.getsize("page/" + p)] for p in L]}) + "\n").encode(); at = len(head)  # says itself what is in it
    with open(f"{OUT}/packs/{b}.bin", "wb") as o:
        o.write(head)
        for p in L: d = open("page/" + p, "rb").read(); o.write(d); where[p] = [b, at, len(d)]; at += len(d)
open(OUT + "/pack.js", "w").write("/* Hands out the pictures and sounds that lie bundled in packs/ (see pack.py). */\n(function () {\n  \"use strict\";\n  var W = " + json.dumps(where, separators=(",", ":")) + ", got = {}, real = window.fetch.bind(window);\n"
  "  window.fetch = function (u, o) { var w = typeof u === \"string\" && W[u]; if (!w) return real(u, o); if (!got[w[0]]) got[w[0]] = real(\"packs/\" + w[0] + \".bin\").then(function (r) { if (!r.ok) throw new Error(w[0]); return r.blob(); }).catch(function (e) { delete got[w[0]]; throw e; }); return got[w[0]].then(function (b) { return new Response(b.slice(w[1], w[1] + w[2])); }); };\n})();\n")
h = open(OUT + "/index.html").read(); open(OUT + "/index.html", "w").write(h.replace('<script src="night.js">', '<script src="pack.js"></script>\n<script src="night.js">')); print({b: os.path.getsize(f"{OUT}/packs/{b}.bin") // 1024 for b in B})
