"""Portrait slots: images the player supplies for Hoederer (several expressions) and the cast.

Files live in user_files/portraits as <slot>.<ext>. Choosing a new image for a slot
replaces any older file for that slot. Claude never supplies or edits these images.
"""

from __future__ import annotations

import os
import shutil

IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".webp", ".gif")
MAX_BYTES = 25 * 1024 * 1024

HOEDERER_SLOTS = ["hoederer", "hoederer_stern", "hoederer_soft", "hoederer_smile", "hoederer_troubled"]
CAST_SLOTS = ["luke", "ilse", "hugo", "marthe", "pim", "dagmar", "erich", "wenzel", "mirka", "rolf", "benno", "mercer", "halloran", "stoke", "jory"]
RENAMED_SLOTS = {"olga": "dagmar"}  # v0.6: a character renamed; her portrait file follows her
SLOTS = HOEDERER_SLOTS + CAST_SLOTS


class PortraitError(ValueError):
    pass


def check_slot(slot: str) -> str:
    if slot not in SLOTS:
        raise PortraitError("Unknown portrait slot.")
    return slot


def find(folder: str, slot: str) -> str | None:
    if not os.path.isdir(folder):
        return None
    for name in sorted(os.listdir(folder)):
        stem, ext = os.path.splitext(name)
        if stem.lower() == slot and ext.lower() in IMAGE_EXTS:
            return name
    return None


def remove(folder: str, slot: str) -> None:
    check_slot(slot)
    if not os.path.isdir(folder):
        return
    for name in os.listdir(folder):
        stem, ext = os.path.splitext(name)
        if stem.lower() == slot and ext.lower() in IMAGE_EXTS:
            os.remove(os.path.join(folder, name))


def install(folder: str, slot: str, source: str) -> str:
    """Copy an image file into the slot. Returns the new file name."""
    check_slot(slot)
    ext = os.path.splitext(source)[1].lower()
    if ext not in IMAGE_EXTS:
        raise PortraitError("Choose a PNG, JPG, WEBP or GIF image.")
    if not os.path.isfile(source):
        raise PortraitError("That file doesn't exist.")
    if os.path.getsize(source) > MAX_BYTES:
        raise PortraitError("That image is over 25 MB. Choose a smaller one.")
    os.makedirs(folder, exist_ok=True)
    target_name = slot + (".jpg" if ext == ".jpeg" else ext)
    target = os.path.join(folder, target_name)
    if os.path.abspath(source) == os.path.abspath(target):
        return target_name
    tmp = target + ".tmp"
    shutil.copyfile(source, tmp)
    remove(folder, slot)
    os.replace(tmp, target)
    return target_name


def rename_legacy(folder: str) -> None:
    """Move portrait files of renamed slots to their new slot, once."""
    if not os.path.isdir(folder):
        return
    for old, new in RENAMED_SLOTS.items():
        for name in os.listdir(folder):
            stem, ext = os.path.splitext(name)
            if stem == old and not find(folder, new):
                try:
                    os.replace(os.path.join(folder, name), os.path.join(folder, new + ext))
                except OSError:
                    pass


def listing(folder: str, url_base: str, frames: dict) -> dict:
    """slot -> {url (cache-busted), frame} for every slot that has an image."""
    rename_legacy(folder)
    out = {}
    for slot in SLOTS:
        name = find(folder, slot)
        if not name:
            continue
        mtime = int(os.path.getmtime(os.path.join(folder, name)))
        out[slot] = {"url": f"{url_base}/{name}?v={mtime}", "frame": frames.get(slot)}
    return out
