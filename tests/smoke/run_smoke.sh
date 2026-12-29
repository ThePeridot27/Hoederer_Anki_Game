#!/usr/bin/env bash
# Headless end-to-end check inside a real Anki (pip install anki==26.9.3 aqt==26.9.3).
# Starts Anki offscreen with the add-on plus a driver add-on, plays a few Siege turns,
# writes screenshots and results.json to tests/smoke/out.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"; ROOT="$(cd "$HERE/../.." && pwd)"
BASE="$(mktemp -d)"; OUT="$HERE/out"; rm -rf "$OUT"; mkdir -p "$OUT" "$BASE/addons21"
cp -r "$ROOT/addon" "$BASE/addons21/hoederer_camp"
mkdir -p "$BASE/addons21/zz_smoke" && cp "$HERE/smoke_addon.py" "$BASE/addons21/zz_smoke/__init__.py"
python3 - "$BASE" <<'PY'
import sys
from anki.collection import Collection  # noqa: F401  (import order)
import anki.lang; anki.lang.set_lang("en_US")
from aqt.profiles import ProfileManager
pm = ProfileManager(ProfileManager.get_created_base_folder(sys.argv[1])); pm.setupMeta(); pm.setLang("en_US")
PY
export SMOKE_OUT="$OUT" SMOKE_FIXTURE="$ROOT/tests/fixtures/core2000_sample.txt" QT_QPA_PLATFORM=offscreen \
  QTWEBENGINE_CHROMIUM_FLAGS="--no-sandbox --use-gl=angle --use-angle=swiftshader --enable-unsafe-swiftshader --ignore-gpu-blocklist" QTWEBENGINE_DISABLE_SANDBOX=1 ANKI_NOHIGHDPI=1
timeout 400 python3 -c "import sys, aqt; sys.argv=['anki','-b','$BASE','-l','en']; aqt.run()" > "$OUT/anki_stdout.txt" 2>&1 || true
cat "$OUT/results.json"
python3 - "$OUT/results.json" <<'PY'
import json, sys
r = json.load(open(sys.argv[1]))
checks = {"camp rendered": bool(r.get("camp_number")), "the game opens in the camp, by the fire": str(r.get("camp_place")).startswith("toll.yard,") and str(r.get("camp_place")).endswith("true,true"), "the war table, whole, with every place on it": str(r.get("table")).startswith("true,"), "a place's pictures are read as files": isinstance(r.get("camp_file"), int) and r.get("camp_file") > 1000, "a number goes there": r.get("travelled") == "toll.hall", "kept one": r.get("kept") == 1, "lost one": r.get("lost") == 1,
          "lost card tagged": r.get("tagged_lost") == 1, "backup made": r.get("backups", 0) >= 1,
          "undo removed tag": r.get("tagged_after_undo") == 0, "no error toast": r.get("error_toast_seen") is False,
          "studies session paid": (lambda st: st.get("answered", 0) >= 4 and st.get("bonus") == 10 and st.get("today") == st.get("distinct") and st.get("checks") == "self,typed")(json.loads(r.get("studies") or "{}")),
          "today's limits from the game": (lambda st: st.get("limit_set") == 1 and st.get("limit_cleared") is None and st.get("goal_set") == 30)(json.loads(r.get("studies") or "{}")),
          "prologue played": "prologue" in (r.get("seen") or []) and r.get("scene_title", "").startswith("Prologue"),
          "story choices saved": "answered_name" in (r.get("story_vars") or []) and "ilse" in (r.get("met") or []),
          "japanese scene renders": r.get("jp_ruby") is True and r.get("replay_not_saved") is True,
          "portrait installed": r.get("portrait_img") is True and r.get("customize_preview") is True,
          "campaign map shows the Siege episodes": int(r.get("map_rows") or 0) == 9,
          "an episode waits for its learning gate": str(r.get("unlock_gate", "")).startswith("Opens"),
          "meters and a camp line": '"trust"' in str(r.get("meters")) and bool(r.get("camp_line")),
          "save mirrored to the profile and exported": r.get("save_mirrored") is True and r.get("save_exported") is True,
          "filtered deck on the medic's shelf": r.get("filtered_listed") is True and r.get("filtered_limits") is True,
          "three stars alone on the shelf, out of the filtered deck": r.get("shelf_filter") == "Psychology,4,3/1/0,false,false",
          "the sounds are ready in Anki": int(r.get("sound_takes") or 0) >= 30,
          "the recorded sounds load in Anki": int(r.get("sound_recorded") or 0) >= 60,
          "the halls behind the cards are heard in Anki": r.get("halls_takes") == "true,true,true,true",
          "a theme's sounds are unpacked and played in Anki": r.get("answers_ready") == "26,true,true,true,true,6",
          "what was met behind a card is remembered": r.get("halls_remembered") is True,
          "the window fits the screen": r.get("window_fits") is True and r.get("zoom_set") is True and r.get("zoom_changes") is True,
          "a pinch magnifies the picture and leaves the page's scale alone": float(r.get("pinch_zoom") or 1) > 1.05 and r.get("pinch_factor_kept") is True,
          "the page keeps its scale to the window": r.get("resize_fits") is True,
          "a trade at Dagmar's stall": r.get("stall_trade") == "true,1,1,2",
          "the stall and its pictures show in Anki": str(r.get("stall_screen")) == "stores,5,true",
          "the almanac reads ahead and a candle burns": r.get("almanac") == 7 and r.get("candle") == 25,
          "the well counts the lit words": "lit" in str(r.get("mind_bowl")),
          "the water is drawn in Anki, one light a word": (lambda a: a[0] == "false" and int(a[1]) >= 60 and int(a[2]) >= 2 and int(a[3]) > 20 and int(a[4]) >= 1)((str(r.get("mind_water")) + ",0,0,0,0").split(",")),
          "a place opens and its doors have names": str(r.get("mind_place", "")).startswith("true,") and int(str(r.get("mind_place")).split(",")[1]) > 5,
          "R leads back to the table": r.get("mind_left") == "camp,off",
          "a card has its own word's lamp beside it": (lambda a: a[0] == a[1] and a[2] == "u")((str(r.get("mind_beside")) + ",,").split(",")),
          "a right reading lights it": r.get("mind_lit") == "h1",
          "Anki's answer reaches the lamp": r.get("mind_answered") == "1,h,true",
          "the lights come on after a session": "1 lamp is lit" in str(r.get("mind_caption")),
          "looking changes no card, answering changes one": r.get("mind_changed") == 1,
          "the place one studies in is drawn in Anki, today's, with its sounds": r.get("shelf_place") == "true,true,0,1,true,true",  # the day's goal was reached further up
          "a card moves it on": r.get("shelf_moves") is True,
          "all four places open in Anki": r.get("shelf_places") == ",".join(f"{t}:true:0" for t in ("sky", "garden", "wagon", "records")),
          "a held key reveals and never grades": r.get("held_key_graded") == 0 and r.get("held_key_phase") == "scompare",
          "no timeouts": not r.get("timeouts"),
          "versions match (no restart notice)": r.get("no_restart_notice") is True,
          "page errors reach error.log": r.get("page_log_written") is True,
          "Esc stays in the game": r.get("esc_keeps_open") is True,
          "Back to Anki really closes the window": r.get("closed") is True}
for k, v in checks.items(): print(("PASS " if v else "FAIL ") + k)
sys.exit(0 if all(checks.values()) else 1)
PY
