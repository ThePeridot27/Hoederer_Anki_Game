"""Checks that every scene has a place to play in: a ground, a backdrop somebody has drawn, an hour and a weather.

    # camp: march      on an episode: the camp stands on this ground after it, for every later episode too
    # bg: wall         the backdrop: one of STAGES in tools/art/camp/places.py, or black
    # hour: dusk       night, midnight, small, dawn, morning, day, noon, afternoon, dusk, evening, or 17:40
    # sky: snow        frost, clear, cloud, snow, mist, thaw, white (a whiteout)
    # fire: .1         how high the fire burns, if it isn't as usual (0 to 1)

Hour and sky hold until the scene says otherwise, and can change on any line. Prints line numbers only.
"""
from __future__ import annotations

import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "art", "camp"))
import places  # noqa: E402

FIRST = "toll"
TAG = re.compile(r"#\s*(camp|bg|hour|sky|fire):\s*([^#\n]+?)\s*(?=#|$)")
CLOCK = re.compile(r"^([01]?\d|2[0-3]):[0-5]\d$")


def drawn() -> set[str]:
    """The places there are pictures of."""
    path = os.path.join(ROOT, "addon", "web", "js", "camp_art.js")
    if not os.path.exists(path):
        return set()
    with open(path, encoding="utf-8") as f:
        text = f.read()
    return {k for k, v in json.loads(text[text.index("{"):text.rindex(";")]).get("places", {}).items() if v.get("sets", {}).get("n")}


def check(srcs: list[tuple[str, str]], pictures: set[str] | None = None) -> tuple[list[str], list[str]]:
    """(errors, notes) for all sources in story order."""
    pictures = drawn() if pictures is None else pictures
    errors: list[str] = []
    flat: dict[str, int] = {}
    ground, after, hour, sky = FIRST, None, "", ""
    for name, text in srcs:
        for no, raw in enumerate(text.splitlines(), 1):
            if raw.lstrip().startswith("//"):
                continue
            where = f"{name}:{no}"
            if raw.startswith("==="):
                ground, after, hour, sky = after or ground, None, "", ""
            tags = dict(TAG.findall(raw))
            if "camp" in tags:
                after = tags["camp"]
                if after not in places.GROUNDS:
                    errors.append(f"{where}: no such ground '{after}' (GROUNDS in tools/art/camp/places.py)")
            hour, sky = tags.get("hour", hour), tags.get("sky", sky)
            if "hour" in tags and hour not in places.HOURS and not CLOCK.match(hour):
                errors.append(f"{where}: no such hour '{hour}'")
            if "sky" in tags and sky not in places.SKIES:
                errors.append(f"{where}: no such weather '{sky}'")
            if "fire" in tags and not re.match(r"^(0|1|0?\.\d+|1\.0)$", tags["fire"]):
                errors.append(f"{where}: fire is a number from 0 to 1")
            bg = tags.get("bg")
            if not bg or bg == "black":
                continue
            stage = places.stage(ground, bg)
            if stage is None:
                errors.append(f"{where}: no backdrop '{bg}' on this ground (STAGES in tools/art/camp/places.py)")
                continue
            if not hour or not sky:
                errors.append(f"{where}: a backdrop needs # hour: and # sky:")
            if stage.get("place") not in pictures:
                if not stage.get("flat"):
                    errors.append(f"{where}: '{bg}' has neither a picture nor a painted silhouette")
                flat[bg] = flat.get(bg, 0) + 1
    notes = [f"{n} scene(s) still play before the painted silhouette of '{bg}'" for bg, n in sorted(flat.items())]
    return errors, notes
