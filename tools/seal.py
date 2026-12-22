"""Open or close the sealed story sources.

    python tools/seal.py open    # sealed files -> .story_work/ (plain text, git-ignored)
    python tools/seal.py open --all   # the archived review reports too (278,000 characters: rarely worth reading)
    python tools/seal.py close   # .story_work/* -> their sealed files
    python tools/seal.py status  # which files differ

Only Claude works in .story_work/. The player never needs to run this.
"""

from __future__ import annotations

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "addon"))

from hoederer.seal import read_sealed, write_sealed  # noqa: E402

SEALED = os.path.join(ROOT, "story", "sealed")
WORK = os.path.join(ROOT, ".story_work")
EXTS = (".md", ".ink", ".json")
ARCHIVE = {"review_reports.md"}  # decided long ago; review_log.md keeps the decisions
# story text the game reads directly: one sealed copy, inside the add-on
SHIPPED = {
    "camp_lines.json": os.path.join(ROOT, "addon", "content", "camp_lines.sealed"),
    "margins.json": os.path.join(ROOT, "addon", "story", "margins.sealed"),
    "road.json": os.path.join(ROOT, "addon", "story", "road.sealed"),
}


def target_of(name: str) -> str:
    return SHIPPED.get(name, os.path.join(SEALED, name + ".sealed"))


def sealed_files() -> list[str]:
    """Plain names of everything that is sealed."""
    names = [f[: -len(".sealed")] for f in os.listdir(SEALED) if f.endswith(".sealed")] if os.path.isdir(SEALED) else []
    return sorted(names + [n for n, path in SHIPPED.items() if os.path.exists(path)])


def work_files() -> list[str]:
    if not os.path.isdir(WORK):
        return []
    return sorted(f for f in os.listdir(WORK) if f.endswith(EXTS))


def open_all() -> None:
    os.makedirs(WORK, exist_ok=True)
    for name in sealed_files():
        if name in ARCHIVE and "--all" not in sys.argv:
            continue
        with open(os.path.join(WORK, name), "w", encoding="utf-8", newline="\n") as f:
            f.write(read_sealed(target_of(name)))
        print("opened", name)


def close_all() -> None:
    os.makedirs(SEALED, exist_ok=True)
    for name in work_files():
        with open(os.path.join(WORK, name), encoding="utf-8") as f:
            text = f.read()
        target = target_of(name)
        if os.path.exists(target) and read_sealed(target) == text:
            continue
        write_sealed(target, text)
        print("sealed", name)


def status() -> None:
    for name in work_files():
        target = target_of(name)
        with open(os.path.join(WORK, name), encoding="utf-8") as f:
            text = f.read()
        if not os.path.exists(target):
            print("new     ", name)
        elif read_sealed(target) != text:
            print("changed ", name)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    {"open": open_all, "close": close_all, "status": status}[cmd]()
