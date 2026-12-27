"""The save (D65): mirrored to the profile folder, exported and imported by hand."""

from __future__ import annotations

import json
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "addon"))

from anki.collection import Collection  # noqa: E402,F401  (first, avoids a circular import)

from hoederer.state import GameState, SaveError  # noqa: E402


def progress(state):
    state.data["supplies"] = 123
    state.data["stage"] = 2
    state.data["story"]["seen"]["prologue"] = 5
    state.data["story"]["unlocked"]["a1_night"] = 6
    state.data["story"]["vars"]["bond"] = 4
    state.save()


def test_every_save_is_mirrored_and_a_reinstall_restores_it(tmp_path):
    addon, profile = tmp_path / "user_files", tmp_path / "profile" / "hoederer_camp"
    st = GameState(str(addon), str(profile))
    progress(st)
    assert json.loads((profile / "save.json").read_text(encoding="utf-8"))["supplies"] == 123
    # the add-on is removed and reinstalled: user_files is gone, the profile copy is not
    for name in os.listdir(addon):
        p = addon / name
        if p.is_file():
            p.unlink()
    again = GameState(str(addon), str(profile))
    assert again.restored_from_mirror
    assert again.data["supplies"] == 123 and again.data["story"]["seen"] == {"prologue": 5} and again.data["stage"] == 2
    # an existing save always wins over the mirror
    again.data["supplies"] = 7
    again.save()
    (profile / "save.json").write_text(json.dumps({"version": 1, "days": {}, "supplies": 999}), encoding="utf-8")
    assert GameState(str(addon), str(profile)).data["supplies"] == 7


def test_export_and_import_roundtrip_with_a_backup_first(tmp_path):
    st = GameState(str(tmp_path / "a"))
    progress(st)
    out = tmp_path / "export.json"
    st.export_to(str(out))
    other = GameState(str(tmp_path / "b"))
    other.data["supplies"] = 1
    other.save()
    other.import_from(str(out))
    assert other.data["supplies"] == 123 and other.data["story"]["unlocked"] == {"a1_night": 6}
    assert other.data["story"]["vars"]["bond"] == 4
    backups = os.listdir(tmp_path / "b" / "save_backups")
    assert any(n.startswith("before-import-") for n in backups)
    assert GameState(str(tmp_path / "b")).data["supplies"] == 123  # written to disk


def test_import_refuses_files_that_are_not_saves(tmp_path):
    st = GameState(str(tmp_path / "a"))
    bad = tmp_path / "bad.json"
    bad.write_text("not json", encoding="utf-8")
    with pytest.raises(SaveError):
        st.import_from(str(bad))
    bad.write_text(json.dumps({"hello": 1}), encoding="utf-8")
    with pytest.raises(SaveError):
        st.import_from(str(bad))
    assert st.data["supplies"] == 0


def test_what_was_met_behind_the_cards_is_kept_by_name_and_day(tmp_path):
    st = GameState(str(tmp_path / "save.json"))
    assert st.data["halls"] == {"seen": {}}
    st.halls_seen("ink", 7)
    st.halls_seen("ink", 9)
    assert GameState(str(tmp_path / "save.json")).data["halls"]["seen"] == {"ink": 9}
    for bad in ("", "a b", "x" * 17, "<b>"):
        with pytest.raises(ValueError):
            st.halls_seen(bad, 9)


def test_the_halls_only_ever_go_deeper_with_days_and_story(tmp_path):
    """D109: how far in one is goes by days with kanji and by episodes, never by how the answers were."""
    st = GameState(str(tmp_path / "save.json"))
    last = st.halls_deep(0, 0)
    assert last == 0
    for day in range(1, 40):
        for n in range(3):
            st.record_answer(day, rating="again" if day % 2 else "good", reading_right=not day % 2, typo=False, override=False, time_ms=4000, momentum=0, track="language", cid=day * 10 + n)
        now = st.halls_deep(day, day // 3)
        assert last <= now <= 1
        last = now
    assert 0.5 < last < 0.7
    st.record_answer(41, rating="good", reading_right=True, typo=False, override=False, time_ms=4000, momentum=0, track="studies", cid=1)
    assert st.halls_deep(41, 13) == last  # the medic's shelf has nothing to do with it
    assert st.halls_deep(41, 60) > last
