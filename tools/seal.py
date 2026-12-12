"""Open or close the sealed story sources.

    python tools/seal.py open    # story/sealed/*.sealed -> .story_work/ (plain text, git-ignored)
    python tools/seal.py close   # .story_work/* -> story/sealed/*.sealed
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
EXTS = (".md", ".ink")


def sealed_files() -> list[str]:
    if not os.path.isdir(SEALED):
        return []
    return sorted(f for f in os.listdir(SEALED) if f.endswith(".sealed"))


def work_files() -> list[str]:
    if not os.path.isdir(WORK):
        return []
    return sorted(f for f in os.listdir(WORK) if f.endswith(EXTS))


def open_all() -> None:
    os.makedirs(WORK, exist_ok=True)
    for name in sealed_files():
        plain = name[: -len(".sealed")]
        with open(os.path.join(WORK, plain), "w", encoding="utf-8", newline="\n") as f:
            f.write(read_sealed(os.path.join(SEALED, name)))
        print("opened", plain)


def close_all() -> None:
    os.makedirs(SEALED, exist_ok=True)
    for name in work_files():
        with open(os.path.join(WORK, name), encoding="utf-8") as f:
            text = f.read()
        target = os.path.join(SEALED, name + ".sealed")
        if os.path.exists(target) and read_sealed(target) == text:
            continue
        write_sealed(target, text)
        print("sealed", name)


def status() -> None:
    for name in work_files():
        target = os.path.join(SEALED, name + ".sealed")
        with open(os.path.join(WORK, name), encoding="utf-8") as f:
            text = f.read()
        if not os.path.exists(target):
            print("new     ", name)
        elif read_sealed(target) != text:
            print("changed ", name)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    {"open": open_all, "close": close_all, "status": status}[cmd]()
