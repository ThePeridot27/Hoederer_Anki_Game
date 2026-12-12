"""Sealed story files.

Story files (the story bible, Ink sources, the compiled story) hold spoilers. They
are stored compressed and base64-encoded behind a one-line warning header, so
opening one by accident shows nothing readable. This isn't encryption, just a
spoiler guard. The game unseals them in memory and never writes them back out in
plain text.
"""

from __future__ import annotations

import base64
import textwrap
import zlib

MAGIC = "HOEDERER-SEALED-1"
HEADER = (
    MAGIC
    + " | Sealed story file: spoilers inside. The game reads this for you; you never need to open it."
)


class SealError(ValueError):
    pass


def seal(text: str) -> str:
    packed = base64.b64encode(zlib.compress(text.encode("utf-8"), 9)).decode("ascii")
    return HEADER + "\n" + "\n".join(textwrap.wrap(packed, 76)) + "\n"


def unseal(blob: str) -> str:
    lines = blob.strip().splitlines()
    if not lines or not lines[0].startswith(MAGIC):
        raise SealError("not a sealed story file")
    try:
        return zlib.decompress(base64.b64decode("".join(lines[1:]))).decode("utf-8")
    except (ValueError, zlib.error) as err:
        raise SealError(f"damaged sealed file: {err}") from err


def read_sealed(path: str) -> str:
    with open(path, encoding="ascii") as f:
        return unseal(f.read())


def write_sealed(path: str, text: str) -> None:
    with open(path, "w", encoding="ascii", newline="\n") as f:
        f.write(seal(text))
