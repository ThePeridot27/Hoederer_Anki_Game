# Twelve looks for the medic's shelf (trial, 28 Dec 2026)

Stills to choose from, not part of the add-on. The player chooses on the canvas "The medic's shelf: twelve looks" (https://claude.ai/artifact/6tQzH6RGaoMLet7X5YM7YX).

Each scene is one module on the camp's own workshop (`../../camp`), lit in colour and rendered as one finished picture by `rig.py`. `late` renders the same place forty cards later.

```
pip install bpy opencv-python cairocffi
mkdir out && SCALE=.35 SAMPLES=14 python wagon.py          # a look in seconds; SCALE=1 SAMPLES=36 for the full picture (2 to 4 minutes)
SCALE=.35 SAMPLES=14 python wagon.py late
python sky.py && python sky.py late && python stars.py      # the camp first, then the stars over it
python house.py && python house.py late                     # drawn in ink, no Blender
```

`desk`, `wagon`, `cot`, `tags`, `records`, `garden`, `drawers`, `ice`, `hearth`, `jars`, `sky` + `stars`, `house`. Whatever is picked becomes a real place the way `../../camp/README.md` says: every light on its own, lit live by the page.

Picked on 28 Dec 2026: 11 (sky), 6 (garden), 2 (wagon), 5 (records), one a day. They were rebuilt from the ground up in `four/`.
