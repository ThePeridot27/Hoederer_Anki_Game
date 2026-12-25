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

sys.path.insert(0, os.path.join(ROOT, "tools", "story"))
import backdrops  # noqa: E402

SEALED = os.path.join(ROOT, "story", "sealed")
OUT = os.path.join(ROOT, "addon", "story", "story.sealed")
DECK_WORDS = os.path.join(ROOT, "story", "deck_words.tsv")
CORE_WORDS = os.path.join(ROOT, "story", "core_words.txt")
WORK = os.path.join(ROOT, ".story_work")

SPEAKERS_RE = re.compile(r"^\s*//\s*SPEAKERS:\s*(.+)$", re.M)  # allowed speakers live in the sealed sources
JP_CHAR = re.compile(r"[぀-ヿ一-鿿]")
KANJI = re.compile(r"[一-鿿々]")
RUBY = re.compile(r"[一-鿿々]+《([^》]*)》")
WOVEN = re.compile(r"«([^/»]+)/([^/»]+)/([^»]+)»")
SPEAKER_LINE = re.compile(r"^\s*(?:[*+]\s*\[?)?([A-Z][A-Za-z]+):\s")
CHOICE = re.compile(r"^\s*[*+]+\s*\[(.*)\]\s*$")
KANA_ONLY = re.compile(r"^[぀-ヿー]+$")
# Tiered lines (D64): ⟦W: woven English⟧⟦S: simple Japanese⟨tr⟩⟧⟦F: full Japanese⟨tr⟩⟧ in one line.
# The build tags S and F with the deck words they use: ⟦S⦂水,飲む⦂…⟧. F! forces Full regardless of stage.
TIER = re.compile(r"⟦([WSF])(!?)(?:⦂([^⦂⟧]*)⦂)?:?\s*([^⟧]*)⟧")
FREE_POS = {"助詞", "助動詞", "補助記号", "記号", "空白", "接尾辞"}


def load_deck_words() -> dict[str, str]:
    words: dict[str, str] = {}
    with open(DECK_WORDS, encoding="utf-8") as f:
        for line in f:
            parts = line.rstrip("\n").split("\t")
            if len(parts) >= 3:
                words[parts[1]] = parts[2]
    return words


def load_core_words() -> set[str]:
    words: set[str] = set()
    if os.path.exists(CORE_WORDS):
        with open(CORE_WORDS, encoding="utf-8") as f:
            for line in f:
                if not line.startswith("#"):
                    words.update(line.split())
    return words


_TAGGER = None


def tagger():
    global _TAGGER
    if _TAGGER is None:
        import fugashi  # pip install fugashi unidic-lite

        _TAGGER = fugashi.Tagger()
    return _TAGGER


def tier_words(jp: str, deck: dict[str, str], core: set[str]) -> tuple[list[str], list[str]]:
    """Deck words used in one Japanese tier segment, and words that are in neither list."""
    text = WOVEN.sub(lambda m: m.group(1), jp.split("⟨", 1)[0])
    text = re.sub(r"《[^》]*》", "", text)
    kana_deck = {v: k for k, v in deck.items() if k == v}
    toks = list(tagger()(text))
    used: list[str] = []
    outside: list[str] = []
    skip = 0
    for i, w in enumerate(toks):
        if skip:
            skip -= 1
            continue
        f = w.feature
        base = f.orthBase or w.surface
        if f.pos1 in FREE_POS or not JP_CHAR.search(w.surface):
            continue
        nxt = toks[i + 1].feature.orthBase if i + 1 < len(toks) else ""
        if base + (nxt or "") in deck:  # 洗濯 + する, 勉強 + する
            used.append(base + nxt)
            skip = 1
        elif base in deck:
            used.append(base)
        elif w.surface in deck:
            used.append(w.surface)
        elif base in kana_deck:
            used.append(kana_deck[base])
        elif base in core or w.surface in core or (getattr(f, "pos2", "") == "固有名詞") or re.fullmatch(r"[ァ-ヿ]+", w.surface):
            continue
        else:
            outside.append(base)
    return sorted(set(used)), sorted(set(outside))


def tag_tiers(name: str, text: str, deck: dict[str, str], core: set[str]) -> tuple[str, list[str], list[str]]:
    """Writes each S/F segment's deck words into the source (for the game's vocab gate) and lints
    tiered lines. Returns (tagged text, errors, words outside both lists for .story_work)."""
    errors: list[str] = []
    outside_all: list[str] = []
    out_lines = []
    for no, raw in enumerate(text.splitlines(), 1):
        if "⟦" not in raw or raw.lstrip().startswith("//"):
            out_lines.append(raw)
            continue
        where = f"{name}:{no}"
        segs = TIER.findall(raw)
        tiers = [t for t, *_ in segs]
        if "W" not in tiers:
            errors.append(f"{where}: tiered line without a ⟦W⟧ tier")
        if len(set(tiers)) != len(tiers):
            errors.append(f"{where}: a tier appears twice")

        def tag(m: re.Match) -> str:
            tier, force, _old, body = m.groups()
            if tier == "W":
                return m.group(0)
            if "⟨" not in body:
                errors.append(f"{where}: {tier} tier without a ⟨translation⟩")
            if KANJI.search(RUBY.sub("", body.split("⟨", 1)[0])):
                errors.append(f"{where}: {tier} tier has kanji without furigana")
            used, outside = tier_words(body, deck, core)
            if outside:
                errors.append(f"{where}: {tier} tier uses {len(outside)} word(s) outside the deck and the core list")
                outside_all.extend(f"{where}\t{w}" for w in outside)
            return f"⟦{tier}{force}⦂{','.join(used)}⦂{body}⟧"

        out_lines.append(TIER.sub(tag, raw))
    return "\n".join(out_lines), errors, outside_all


def story_order(name: str) -> tuple[int, int, str]:
    """Act I, the chapters by number (10 after 9, not after 1), then the finale and what follows it."""
    chapter = re.match(r"ch(\d+)", name)
    if chapter:
        return (1, int(chapter.group(1)), name)
    return (0 if name.startswith("act") else 2, 0, name)


def sources() -> list[tuple[str, str]]:
    names = sorted((n for n in os.listdir(SEALED) if n.endswith(".ink.sealed")), key=story_order)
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
        if "⟦" in content:
            continue  # tiered lines are linted segment by segment in tag_tiers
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
    e, notes = backdrops.check(srcs)
    all_errors += e + backdrops.stale()
    for n in notes:
        print("note:", n)
    core = load_core_words()
    tagged: list[tuple[str, str]] = []
    outside: list[str] = []
    for name, text in srcs:
        e, w = lint(name, text, deck, speakers)
        all_errors += e
        all_warnings += w
        text2, e2, out2 = tag_tiers(name, text, deck, core)
        all_errors += e2
        outside += out2
        tagged.append((name, text2))
    if outside and os.path.isdir(WORK):
        # the words themselves go to the git-ignored work folder, never to the console
        with open(os.path.join(WORK, "lint_words.txt"), "w", encoding="utf-8") as f:
            f.write("\n".join(outside) + "\n")
        print("note: words outside the deck and core list are listed in .story_work/lint_words.txt")
    for w in all_warnings:
        print("warn ", w)
    for e in all_errors:
        print("ERROR", e)
    print(f"lint: {len(srcs)} file(s), {len(all_errors)} error(s), {len(all_warnings)} warning(s)")
    if all_errors:
        return 1
    if lint_only:
        return 0
    combined = "\n".join(text for _, text in tagged)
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
