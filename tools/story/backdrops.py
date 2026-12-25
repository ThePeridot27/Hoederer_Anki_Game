"""Checks that every scene has a place to play in: a ground, a backdrop somebody has drawn, an hour and a weather.

    # camp: march      on an episode: the camp stands on this ground after it, for every later episode too
    # bg: wall         the backdrop: one of STAGES in tools/art/camp/places.py, or black
    # hour: dusk       night, midnight, small, dawn, morning, day, noon, afternoon, dusk, evening, or 17:40
    # sky: snow        frost, clear, cloud, snow, mist, thaw, white (a whiteout)
    # fire: .1         how high the fire burns, if it isn't as usual (0 to 1)

    # camp:            stands with the episode's other headings, right under its ===, and nowhere else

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
# every tag the build and the page know (compile.js, scene.js). A misspelt one would be ignored without a word.
KNOWN = {"title", "part", "trigger", "pace", "after", "stage", "rev", "leg", "cost", "count", "map", "camp",
         "bg", "hour", "sky", "fire", "fx", "meet", "expr", "title_card"}
ANY = re.compile(r"(?<![\w\[])#\s*([A-Za-z][\w ]*?)\s*(?::|$|(?=#))")
CLOCK = re.compile(r"^([01]?\d|2[0-3]):[0-5]\d$")


def packed() -> dict:
    """What the page knows (js/camp_art.js)."""
    path = os.path.join(ROOT, "addon", "web", "js", "camp_art.js")
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as f:
        text = f.read()
    return json.loads(text[text.index("{"):text.rindex(";")])


def drawn() -> set[str]:
    """The places there are pictures of."""
    return {k for k, v in packed().get("places", {}).items() if v.get("sets", {}).get("n")}


def stale() -> list[str]:
    """The page reads what was packed, not places.py: both have to say the same."""
    art = packed()
    if not art:
        return []
    plain = lambda x: json.loads(json.dumps(x))  # noqa: E731  tuples become lists
    old = [name for name, mine in (("grounds", places.GROUNDS), ("stages", places.STAGES), ("fallback", places.FALLBACK)) if art.get(name) != plain(mine)]
    old += [k for k, v in art.get("places", {}).items() if k in places.PLACES and any(v.get(n) != plain(places.PLACES[k].get(n)) for n in ("name", "spots", "sounds") if places.PLACES[k].get(n))]
    return [f"camp_art.js is older than places.py ({', '.join(old)}): run  python tools/art/camp/pack.py data"] if old else []


def check(srcs: list[tuple[str, str]], pictures: set[str] | None = None) -> tuple[list[str], list[str]]:
    """(errors, notes) for all sources in story order."""
    pictures = drawn() if pictures is None else pictures
    errors: list[str] = []
    flat: dict[str, int] = {}
    ground, after, hour, sky = FIRST, None, "", ""
    head = False  # still among the headings of an episode
    strangers: set[str] = set()
    for name, text in srcs:
        for no, raw in enumerate(text.splitlines(), 1):
            if raw.lstrip().startswith("//"):
                continue
            where = f"{name}:{no}"
            if raw.startswith("==="):
                ground, after, hour, sky, head = after or ground, None, "", "", True
            elif raw.strip() and not raw.lstrip().startswith("#"):
                head = False
            tags = dict(TAG.findall(raw))
            for key in ANY.findall(re.sub(r"«[^»]*»|⟦[^⟧]*⟧", "", raw)):
                if key.strip() not in KNOWN:
                    errors.append(f"{where}: unknown tag '# {key.strip()}' (nothing would read it; the known ones are in tools/story/backdrops.py)")
            if "camp" in tags:
                if not head:
                    errors.append(f"{where}: '# camp:' belongs to the headings right under ===; here nobody reads it")
                after = tags["camp"]
                if after not in places.GROUNDS:
                    errors.append(f"{where}: no such ground '{after}' (GROUNDS in tools/art/camp/places.py)")
                elif not any(k in pictures for k in places.GROUNDS[after]["row"]):
                    strangers.add(after)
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
            if stage.get("own") and bg not in places.STAGES.get(ground, {}) and not str(stage.get("place", "")).startswith(ground + "."):
                home = any(k in pictures for k in places.GROUNDS.get(ground, {}).get("row", ()))
                if home:
                    errors.append(f"{where}: '{bg}' on this ground would show another camp ({stage['place']}): give it a line in STAGES['{ground}']")
            if not hour or not sky:
                errors.append(f"{where}: a backdrop needs # hour: and # sky:")
            if stage.get("place") not in pictures:
                if not stage.get("flat"):
                    errors.append(f"{where}: '{bg}' has neither a picture nor a painted silhouette")
                flat[bg] = flat.get(bg, 0) + 1
    notes = [f"{n} scene(s) still play before the painted silhouette of '{bg}'" for bg, n in sorted(flat.items())]
    notes += [f"the ground '{g}' has no pictures yet: until then the camp looks like '{places.FALLBACK}'" for g in sorted(strangers)]
    return errors, notes
