"""Writes addon/content/kanji_parts.tsv: which parts every kanji is made of, for sorting words into places (reflection.py).

    python tools/kanji_parts.py KANJIVG

Needs a copy of KanjiVG (github.com/KanjiVG/kanjivg, by Ulrich Apel, CC BY-SA 3.0). The file made from it is under the same
licence. One line for each kanji: the kanji, its number of strokes, and its parts of two strokes or more; for a part that is
the short form of another kanji (the water in 海), the kanji too.
"""
import glob
import os
import re
import sys
import xml.etree.ElementTree as ET

NS = "{https://kanjivg.tagaini.net/}"
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main(root: str) -> None:
    out = []
    for path in sorted(glob.glob(os.path.join(root, "kanji", "?????.svg"))):
        c = chr(int(os.path.basename(path)[:5], 16))
        if not "\u4e00" <= c <= "\u9fff":
            continue
        with open(path, encoding="utf-8") as f:
            tree = ET.fromstring(re.sub(r"<!DOCTYPE.*?\]>", "", f.read(), flags=re.S))
        strokes = lambda e: sum(1 for p in e.iter() if p.tag.endswith("path"))  # noqa: E731
        parts = []
        for e in tree.iter():
            name = e.get(NS + "element")
            if e.tag.endswith("}g") and name and name != c and strokes(e) >= 2:
                for x in (name, e.get(NS + "original")):
                    if x and len(x) == 1 and x != c and x not in parts:
                        parts.append(x)
        out.append(f"{c}\t{strokes(tree)}\t{''.join(parts)}")
    with open(os.path.join(HERE, "addon", "content", "kanji_parts.tsv"), "w", encoding="utf-8", newline="\n") as f:
        f.write("# Made by tools/kanji_parts.py from KanjiVG (kanjivg.tagaini.net), (c) Ulrich Apel, CC BY-SA 3.0. This file: CC BY-SA 3.0.\n")
        f.write("\n".join(out) + "\n")
    print(len(out), "kanji")


if __name__ == "__main__":
    main(sys.argv[1])
