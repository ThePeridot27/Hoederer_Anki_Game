"""Sorts the deck's words into places and lays the places out on the water. Writes page/deck.json.

Needs KanjiVG (github.com/KanjiVG/kanjivg, CC BY-SA 3.0) for which parts a kanji is made of: python data.py KANJIVG REPO
A word goes to the rarest part of its kanji that at least four kanji of the deck share and that a learner would know by
sight; words without kanji go by the sound they begin with. Recall numbers are made up here: the game will ask Anki.
"""
import collections, json, math, os, random, re, sys, xml.etree.ElementTree as ET
KVG, REPO = sys.argv[1], sys.argv[2]
rows = [l.rstrip("\n").split("\t") for l in open(os.path.join(REPO, "story/deck_words.tsv"), encoding="utf-8")]
isk = lambda c: "\u4e00" <= c <= "\u9fff"
K = sorted({c for r in rows for c in r[1] if isk(c)})
NS = "{https://kanjivg.tagaini.net/}"
KNOWN = set(K) | set("宀广疒艹艸竹罒网彳亻言糸金門雨頁食車貝辶廴尸戸刀力又攵女子寸巾弓心手日月木止歩水火牛犬王玉田目石示禾穴立米羊耳肉自舌色虫血行衣見角足身里阜隹青非音馬魚鳥口土大夕小山川工己干")
comp, strokes = {}, {}
for c in K:
    t = ET.fromstring(re.sub(r"<!DOCTYPE.*?\]>", "", open(f"{KVG}/kanji/{ord(c):05x}.svg", encoding="utf-8").read(), flags=re.S))
    n_ = lambda e: sum(1 for p in e.iter() if p.tag.endswith("path"))
    strokes[c] = n_(t); s = {c}
    for e in t.iter():
        if e.tag.endswith("}g") and e.get(NS + "element") and e.get(NS + "element") != c and n_(e) >= 2:
            s |= {x for x in (e.get(NS + "element"), e.get(NS + "original")) if x in KNOWN}
    comp[c] = s
cnt = collections.Counter(x for c in K for x in comp[c])
part = {}
for c in K:
    o = [x for x in comp[c] if cnt[x] >= 4]
    part[c] = min(o, key=lambda x: (cnt[x], -strokes.get(x, 0), x)) if o else None
ROWS = {"あ": "あいうえおぁぃぅぇぉ", "か": "かきくけこがぎぐげご", "さ": "さしすせそざじずぜぞ", "た": "たちつてとだぢづでどっ", "な": "なにぬねの", "は": "はひふへほばびぶべぼぱぴぷぺぽ", "ま": "まみむめも", "や": "やゆよ", "ら": "らりるれろ", "わ": "わをん"}
row = {k: r for r, s in ROWS.items() for k in s}
fam = collections.defaultdict(list)
for i, r in enumerate(rows):
    ks = [c for c in r[1] if isk(c)]
    if not ks:
        f = r[2][0]; f = chr(ord(f) - 0x60) if "ァ" <= f <= "ヶ" else f
        fam["~" + row.get(f, "わ")].append(i); continue
    o = [part[c] for c in ks if part[c]]
    fam[min(o, key=lambda x: (cnt[x], x)) if o else "他"].append(i)
for k in list(fam):
    if len(fam[k]) < 4 and not k.startswith("~") and k != "他": fam["他"] += fam.pop(k)
R = random.Random(11)
places = []
kinds = ["hall", "office", "hall", "station", "office", "hall", "station", "hall", "office"]
for j, (k, v) in enumerate(sorted(fam.items(), key=lambda x: -len(x[1]))):
    kana = k.startswith("~")
    places.append({"part": k.lstrip("~"), "kana": kana, "kind": "station" if kana else kinds[j % len(kinds)], "words": sorted(v), "r": .40 * math.sqrt(len(v)) + .55})
# pack the clusters into a wide oval, the largest near the middle but never in rows
done = []
order = sorted(places, key=lambda p: -p["r"] + R.uniform(-.9, .9))
for p in order:
    a = R.uniform(0, 6.28); d = 0.0
    while True:
        x, z = 1.50 * d * math.cos(a), d * math.sin(a)
        if all((x - q["x"]) ** 2 + (z - q["z"]) ** 2 > (p["r"] + q["r"] + .10) ** 2 for q in done): break
        a += .31; d += .035
    p["x"], p["z"] = round(x, 2), round(z, 2); done.append(p)
# made-up memory: about 1,400 words met; some places cared for, some let go
mem = [None] * len(rows)
for p in places:
    care = R.betavariate(1.1, .9)
    for i in p["words"]:
        if i >= 1415: mem[i] = ["n", 0, 0]; continue  # not met yet
        u = R.random()
        if u < .20 + .75 * care: mem[i] = ["h", round(math.exp(R.gauss(3.0 + 1.7 * care, .9)), 1), round(R.expovariate(1 / (7 + 38 * (1 - care))), 1)]  # held: how long it lasts, days since the last answer
        elif u < .55 + .42 * care: mem[i] = ["u", round(math.exp(R.gauss(2.6, .7)), 1), 180]  # not looked at since the pause
        else: mem[i] = ["l", 0, 0]  # lost
w = []; home = {}
for pi, p in enumerate(places):
    for i in p["words"]: home[i] = pi
for i, r in enumerate(rows): w.append([r[1], r[2], r[3], home[i]] + mem[i])
json.dump({"words": w, "places": places}, open("page/deck.json", "w"), ensure_ascii=False, separators=(",", ":"))
xs = [p["x"] for p in places]; zs = [p["z"] for p in places]
print(len(places), "places", collections.Counter(p["kind"] for p in places), "x", min(xs), max(xs), "z", min(zs), max(zs), collections.Counter(m[0] for m in mem), os.path.getsize("page/deck.json"))
