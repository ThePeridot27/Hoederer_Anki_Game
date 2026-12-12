"""Lint and compile the sealed Ink story into addon/story/story.sealed.

    python tools/build_story.py          # lint + compile (needs node)
    python tools/build_story.py --lint   # lint only

Reads the sealed sources in story/sealed/*.ink.sealed (the committed truth), never
.story_work/. Run `python tools/seal.py close` first if you edited there.
Prints only counts and line numbers: never story text, so the output is spoiler-safe.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "addon"))

from hoederer.seal import read_sealed, write_sealed  # noqa: E402

SEALED = os.path.join(ROOT, "story", "sealed")
OUT = os.path.join(ROOT, "addon", "story", "story.sealed")
DECK_WORDS = os.path.join(ROOT, "story", "deck_words.tsv")

SPEAKERS_RE = re.compile(r"^\s*//\s*SPEAKERS:\s*(.+)$", re.M)  # allowed speakers live in the sealed sources
JP_CHAR = re.compile(r"[぀-ヿ一-鿿]")
KANJI = re.compile(r"[一-鿿々]")
RUBY = re.compile(r"[一-鿿々]+《([^》]*)》")
WOVEN = re.compile(r"«([^/»]+)/([^/»]+)/([^»]+)»")
SPEAKER_LINE = re.compile(r"^\s*(?:[*+]\s*\[?)?([A-Z][A-Za-z]+):\s")
CHOICE = re.compile(r"^\s*[*+]+\s*\[(.*)\]\s*$")
KANA_ONLY = re.compile(r"^[぀-ヿー]+$")


def load_deck_words() -> dict[str, str]:
    words: dict[str, str] = {}
    with open(DECK_WORDS, encoding="utf-8") as f:
        for line in f:
            parts = line.rstrip("\n").split("\t")
            if len(parts) >= 3:
                words[parts[1]] = parts[2]
    return words


def sources() -> list[tuple[str, str]]:
    names = sorted(n for n in os.listdir(SEALED) if n.endswith(".ink.sealed"))
    return [(n[: -len(".sealed")], read_sealed(os.path.join(SEALED, n))) for n in names]


def speakers_in(texts: list[str]) -> set[str]:
    found: set[str] = set()
    for text in texts:
        for m in SPEAKERS_RE.finditer(text):
            found.update(x.strip() for x in m.group(1).split(",") if x.strip())
    return found


def lint(name: str, text: str, deck: dict[str, str], speakers: set[str]) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    for no, raw in enumerate(text.splitlines(), 1):
        line = raw.split("//", 1)[0] if raw.lstrip().startswith("//") else raw
        content = line.split(" # ", 1)[0]
        where = f"{name}:{no}"
        for ch_open, ch_close in (("《", "》"), ("⟨", "⟩"), ("«", "»"), ("「", "」")):
            if content.count(ch_open) != content.count(ch_close):
                errors.append(f"{where}: unbalanced {ch_open}{ch_close}")
        for m in WOVEN.finditer(content):
            word, kana = m.group(1), m.group(2)
            if word not in deck:
                errors.append(f"{where}: woven word not in the deck")
            elif deck[word] != kana:
                errors.append(f"{where}: woven reading differs from the deck")
        for m in RUBY.finditer(content):
            if not KANA_ONLY.match(m.group(1)):
                errors.append(f"{where}: furigana must be kana")
        sp = SPEAKER_LINE.match(content)
        if sp and sp.group(1) not in speakers:
            errors.append(f"{where}: unknown speaker {sp.group(1)}")
        is_choice = bool(CHOICE.match(content))
        spoken = content
        if sp:
            spoken = content[sp.end():]
        elif is_choice:
            spoken = CHOICE.match(content).group(1)
        else:
            continue  # narration may mention Japanese names freely
        jp_part = WOVEN.sub("", spoken.split("⟨", 1)[0])
        if not JP_CHAR.search(jp_part):
            continue
        if "「" in jp_part or re.search(r"[。？！…]", jp_part):
            if "⟨" not in spoken and not (sp and sp.group(1) == "Hugo"):
                errors.append(f"{where}: Japanese line without a ⟨translation⟩")
        bare = RUBY.sub("", jp_part)
        if KANJI.search(bare):
            warnings.append(f"{where}: kanji without furigana")
    return errors, warnings


def main() -> int:
    lint_only = "--lint" in sys.argv
    work = os.path.join(ROOT, ".story_work")
    if os.path.isdir(work):
        for n in os.listdir(work):
            if n.endswith(".ink"):
                target = os.path.join(SEALED, n + ".sealed")
                with open(os.path.join(work, n), encoding="utf-8") as f:
                    if not os.path.exists(target) or read_sealed(target) != f.read():
                        print(f"note: .story_work/{n} differs from its sealed copy (run tools/seal.py close)")
    deck = load_deck_words()
    srcs = sources()
    if not srcs:
        print("no sealed ink sources")
        return 1
    all_errors: list[str] = []
    all_warnings: list[str] = []
    speakers = speakers_in([text for _, text in srcs])
    if not speakers:
        print("ERROR no '// SPEAKERS:' line in the sealed sources")
        return 1
    for name, text in srcs:
        e, w = lint(name, text, deck, speakers)
        all_errors += e
        all_warnings += w
    for w in all_warnings:
        print("warn ", w)
    for e in all_errors:
        print("ERROR", e)
    print(f"lint: {len(srcs)} file(s), {len(all_errors)} error(s), {len(all_warnings)} warning(s)")
    if all_errors:
        return 1
    if lint_only:
        return 0
    combined = "\n".join(text for _, text in srcs)
    with tempfile.TemporaryDirectory() as tmp:
        src = os.path.join(tmp, "story.ink")
        out = os.path.join(tmp, "story.json")
        with open(src, "w", encoding="utf-8") as f:
            f.write(combined)
        proc = subprocess.run(
            ["node", os.path.join(ROOT, "tools", "story", "compile.js"), src, out],
            capture_output=True, text=True,
        )
        if proc.returncode != 0:
            # compiler errors carry line numbers and short messages only
            print(re.sub(r"'[^']{40,}'", "'…'", proc.stderr.strip())[:2000])
            return 1
        print(proc.stdout.strip())
        with open(out, encoding="utf-8") as f:
            data = json.load(f)
    words = set(data["woven"])
    data["woven"] = {w: deck[w] for w in sorted(words) if w in deck}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    write_sealed(OUT, json.dumps(data, ensure_ascii=False, separators=(",", ":")))
    print(f"wrote {os.path.relpath(OUT, ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
