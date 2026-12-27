"""Puts the six themes and the three crates of the Siege into the add-on, and says in CREDITS_answers.txt what is in them.

    SAMPLES=/path/to/libraries python tools/sounds/build_answers.py SIX GOODS

SIX and GOODS: the folders make_six.py and make_goods.py (winch,drag,drop) made their sounds into."""
import json
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SAMPLES = os.environ.get("SAMPLES", "/home/claude/samples")
WEB = os.path.join(HERE, "..", "..", "addon", "web", "sounds")
THEMES = ("door", "pool", "clock", "tape", "signal", "siren")
CRATES = ("winch", "drag", "drop")  # Down on chains, Something drags it to you, Set down hard: his choice (D117)
VOICES = {"13": "青山龍星", "81": "青山龍星", "30": "No.7", "11": "玄野武宏", "21": "剣崎雌雄"}
LIBRARIES = (  # folder in SAMPLES, how its sounds are licensed, who made it
    ("VCSL/", "CC0", "Versilian Studios, Versilian Community Sample Library, https://github.com/sgossner/VCSL"),
    ("VSCO-2-CE/", "CC0", "Versilian Studios, VSCO 2 Community Edition, https://github.com/sgossner/VSCO-2-CE"),
    ("open-game-sfx-index/", "CC0", "Kenney (kenney.nl) and artisticdude, through https://github.com/Mcamento8/open-game-sfx-index"),
    ("ESC-50/", "CC0", "clips from Freesound, through https://github.com/karolpiczak/ESC-50"),
    ("salamander/", "CC BY 3.0", "Alexander Holm, Salamander Grand Piano (Yamaha C5), https://github.com/sfzinstruments/SalamanderGrandPiano"),
    ("songs/", "CC BY 4.0", "Kevin MacLeod (incompetech.com)"),
    ("tgstation/", "CC BY-SA 3.0", "the contributors of https://github.com/tgstation/tgstation"),
    ("cmss13/", "CC BY-SA 3.0", "the contributors of https://github.com/cmss13-devs/cmss13"),
    ("BeeStation-Hornet/", "CC BY-SA 3.0", "the contributors of https://github.com/BeeStation/BeeStation-Hornet"),
    ("Paradise/sound/goonstation/", "CC BY-NC-SA 3.0", "the contributors of Goonstation, through https://github.com/ParadiseSS13/Paradise"),
    ("Paradise/", "CC BY-SA 3.0", "the contributors of https://github.com/ParadiseSS13/Paradise"),
    ("ss14/", "CC BY-SA 3.0", "the contributors of https://github.com/space-wizards/space-station-14 (files listed otherwise there: as noted)"),
)


def main(six: str, goods: str) -> None:
    into = os.path.join(WEB, "answers")
    shutil.rmtree(into, ignore_errors=True)
    used = {}
    logs = json.load(open(os.path.join(six, "used.json"), encoding="utf-8"))
    for f in sorted(os.listdir(six)):
        m = re.match(r"(%s)_(.+)\.ogg$" % "|".join(THEMES), f)
        if m:
            os.makedirs(os.path.join(into, m[1]), exist_ok=True)
            shutil.copyfile(os.path.join(six, f), os.path.join(into, m[1], m[2] + ".ogg"))
            for p in logs[f[:-4]]:
                used.setdefault(p, set()).add(m[1])
    for f in os.listdir(WEB):
        if re.match(r"charge_\d+\.ogg$", f):
            os.remove(os.path.join(WEB, f))
    logs = json.load(open(os.path.join(goods, "used.json"), encoding="utf-8"))
    for i, k in enumerate(CRATES):
        for t in range(3):
            name = next(n for n in logs if n.endswith("-%s_%d" % (k, t + 1)))
            shutil.copyfile(os.path.join(goods, name + ".ogg"), os.path.join(WEB, "charge_%02d.ogg" % (3 * i + t + 1)))
            for p in logs[name]:
                used.setdefault(p, set()).add("crate")

    cc0 = json.load(open(os.path.join(SAMPLES, "esc_cc0.json"), encoding="utf-8"))
    ss14 = json.load(open(os.path.join(SAMPLES, "ss14.json"), encoding="utf-8"))
    out = ["What is in the sounds of right and wrong (answers/, one folder for each theme) and in the kanji crate (charge_01 to 09).",
           "They are mixed by tools/sounds/make_six.py and make_goods.py from the recordings below: cut, filtered, slowed or sped up,",
           "laid over one another, and set in rooms made by the scripts. After each recording stands where it is heard.", "",
           "The mixes hold recordings under share-alike licences, some of them for non-commercial use only (the radio sweeps in",
           "\"signal\"). This add-on is private. Whoever wants to pass these files on has to follow every licence named here.", "",
           "The recital on the tape: Chopin, Prelude op. 28 no. 7 and Waltz in A minor (public domain), as craftonautJP played them,",
           "https://github.com/craftonautJP/imperfect-piano-performances (CC0), sounded with the Salamander Grand Piano.", ""]
    voices = sorted({VOICES[p.split()[1]] for p in used if p.startswith("VOICEVOX")})
    out += ["Announcers: " + ", ".join("VOICEVOX:" + v for v in voices) + " (https://voicevox.hiroshiba.jp).", ""]
    left = {p for p in used if not p.startswith(("VOICEVOX", "voice/"))}
    for folder, licence, who in LIBRARIES:
        mine = sorted(p for p in left if p.startswith(folder))
        left -= set(mine)
        if not mine:
            continue
        out.append(f"{licence}: {who}")
        for p in mine:
            note = ""
            if folder == "ESC-50/":
                q = cc0.get(re.match(r"(\d-\d+-[A-Z])", os.path.basename(p))[1] + ".ogg")
                assert q, p + " isn't public domain"
                note = f" = \"{q[1]}\" by {q[2]}, Freesound {q[3]}"
            if folder == "ss14/" and p[5:] in ss14:
                q = ss14[p[5:]]
                note = f" ({q[0]}; {q[1].strip(chr(39))}, {q[2]})"
            out.append("  - " + p[len(folder):] + note + "  [" + ", ".join(sorted(used[p])) + "]")
        out.append("")
    assert not left, left
    with open(os.path.join(WEB, "CREDITS_answers.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(out).rstrip() + "\n")
    print(sum(len(fs) for _, _, fs in os.walk(into)), "answers,", len(used), "recordings credited")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
