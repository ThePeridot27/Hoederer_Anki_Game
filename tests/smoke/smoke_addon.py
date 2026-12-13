"""Integration smoke test: runs inside a real Anki 26.09.3 (offscreen), drives the camp window."""
import json, os, traceback
from aqt import mw, gui_hooks
from aqt.qt import QTimer

OUT = os.environ["SMOKE_OUT"]
LOG = open(os.path.join(OUT, "smoke.log"), "w")
FIX = os.environ["SMOKE_FIXTURE"]
FIELDS = ["Optimized-Voc-Index", "Vocabulary-Kanji", "Vocabulary-Furigana", "Vocabulary-Kana", "Vocabulary-English",
          "Vocabulary-Audio", "Vocabulary-Pos", "Caution", "Expression", "Reading", "Sentence-Kana", "Sentence-English",
          "Sentence-Clozed", "Sentence-Audio", "Notes", "Core-Index", "Optimized-Sent-Index", "Frequency"]
DECK = "KANJI::Core 2000 kanji vocab"
results = {}

def L(*a):
    LOG.write(" ".join(str(x) for x in a) + "\n"); LOG.flush()

def populate():
    from anki.collection import Collection  # noqa
    from anki.cards import Card
    from anki.scheduler.v3 import CardAnswer
    col = mw.col
    col.set_config("fsrs", True)
    mm = col.models
    nt = mm.new("Core 2000")
    for f in FIELDS: mm.add_field(nt, mm.new_field(f))
    t = mm.new_template("Recognition"); t["qfmt"] = "{{Vocabulary-Kanji}}"; t["afmt"] = "{{FrontSide}}<hr id=answer>{{Vocabulary-Kana}}"
    mm.add_template(nt, t); mm.add(nt); nt = mm.by_name("Core 2000")
    did = col.decks.id(DECK)
    rows = [l.rstrip("\n").split("\t") for l in open(FIX, encoding="utf-8") if not l.startswith("#")]
    for r in rows:
        n = col.new_note(nt)
        for i, f in enumerate(FIELDS): n[f] = r[i]
        col.add_note(n, did)
    conf = col.decks.config_dict_for_deck_id(did); conf["new"]["perDay"] = 30; col.decks.update_config(conf)
    col.decks.select(did)
    for _ in range(4):
        for _ in range(200):
            qc = col.sched.get_queued_cards(fetch_limit=1)
            if not qc.cards: break
            top = qc.cards[0]; c = Card(col, backend_card=top.card); c.start_timer()
            col.sched.answer_card(col.sched.build_answer(card=c, states=top.states, rating=CardAnswer.GOOD))
        col.db.execute("update cards set due = due - 100000 where queue = 1")
    ids = col.find_cards(f'"deck:{DECK}" is:review')
    col.db.execute(f"update cards set due = ? where id in ({','.join(map(str, ids))})", col.sched.today - 40)
    L("populated; overdue", len(ids))
    psy = col.decks.id("Psychology::Social")
    n = col.new_note(col.models.by_name("Basic")); n["Front"] = "Who proposed the hierarchy of needs?"; n["Back"] = "Abraham Maslow"; col.add_note(n, psy)
    n = col.new_note(col.models.by_name("Basic")); n["Front"] = "What is the fundamental attribution error?"
    n["Back"] = "Overestimating dispositional causes and underestimating situational causes of other people's behaviour"; col.add_note(n, psy)
    n = col.new_note(col.models.by_name("Cloze")); n["Text"] = "{{c1::Classical conditioning}} pairs a neutral stimulus with an unconditioned one."; col.add_note(n, psy)
    results["overdue"] = len(ids)

def finish(ok=True):
    results["ok"] = ok
    json.dump(results, open(os.path.join(OUT, "results.json"), "w"), indent=1)
    L("done", ok)
    os._exit(0)

def run():
    try:
        populate()
        from hoederer_camp.hoederer import window as W
        W.open_game(mw)
        win = W.GameWindow.instance
        win.resize(1280, 860)
        steps = []
        def js(code, key=None):
            def step(next_):
                def cb(val):
                    if key: results[key] = val
                    next_()
                win.web.evalWithCallback(code, cb)
            steps.append(step)
        def wait(ms):
            steps.append(lambda next_: QTimer.singleShot(ms, next_))
        def grab(name):
            def step(next_):
                win.web.grab().save(os.path.join(OUT, name)); next_()
            steps.append(step)
        def until(cond, ms=20000):
            """Poll a JS condition until it is true (or time runs out)."""
            def step(next_, left=[ms]):
                def check(val):
                    if val or left[0] <= 0:
                        if not val: results.setdefault("timeouts", []).append(cond)
                        next_(); return
                    left[0] -= 200
                    QTimer.singleShot(200, lambda: win.web.evalWithCallback(cond, check))
                win.web.evalWithCallback(cond, check)
            steps.append(step)
        def py(fn):
            def step(next_):
                try: fn()
                except Exception: L(traceback.format_exc()); results.setdefault("errors", []).append(traceback.format_exc())
                next_()
            steps.append(step)
        key = "document.dispatchEvent(new KeyboardEvent('keydown', {key: '%s', shiftKey: %s, ctrlKey: %s, bubbles: true}));"
        js("""window.__drive = function (pick, stopSel) { return new Promise(function (res) { var n = 0; (function tick() {
              if (!Scene.active() || n++ > 4000 || (stopSel && document.querySelector(stopSel))) { res(n); return; }
              var k = document.querySelector('.sc-choice') ? (pick || '1') : 'Enter';
              document.dispatchEvent(new KeyboardEvent('keydown', {key: k, bubbles: true})); setTimeout(tick, 12); })(); }); };""")
        until("!!(window.Scene && Scene.active())", 15000)   # the prologue plays by itself on first launch
        wait(1200); grab("a_scene.png")
        js("document.querySelector('.sc-title') && document.querySelector('.sc-title').textContent", "scene_title")
        js("window.__d1 = null; __drive('1').then(function (n) { window.__d1 = n; });")
        until("window.__d1 !== null && !!document.querySelector('[data-action=\\'siege-begin\\']')", 30000)
        js("document.querySelector('.big-number') && document.querySelector('.big-number').textContent", "camp_number")
        def check_prologue():
            prog = win.state.data["story"]
            results["seen"] = sorted(prog["seen"]); results["met"] = sorted(prog["met"]); results["story_vars"] = sorted(prog["vars"])
        py(check_prologue)
        grab("b_orders.png")
        js(key % ("Enter", "false", "false"))
        until("!!(Game._state.card && document.getElementById('answer'))"); wait(400)
        grab("c_prompt.png")
        js("JSON.stringify({word: Game._state.card.word, readings: Game._state.card.readings, kana_only: Game._state.card.kana_only, screen: Game._state.screen})", "first_card")
        js("(function(){var i=document.getElementById('answer'); i.value=Game._state.card.readings[0]; })()")
        js(key % ("Enter", "false", "false")); wait(800); grab("d_reveal.png")
        js("window.__first = Game._state.card.cid")
        js(key % ("Enter", "false", "false"))   # keep
        until("!!(Game._state.card && Game._state.card.cid !== window.__first && document.getElementById('answer'))"); wait(300)
        js("Game._state.card && Game._state.card.word", "second_word")
        js(key % ("Enter", "true", "false")); wait(600)     # don't know
        grab("e_wrong.png")
        js("window.__second = Game._state.card.cid")
        js(key % ("Enter", "false", "false"))   # lost
        until("!!(Game._state.card && Game._state.card.cid !== window.__second)"); wait(300)
        def check_after():
            st = win.state.data["siege"]; results["kept"] = st["kept"]; results["lost"] = st["lost"]
            results["tagged_lost"] = len(mw.col.find_cards("tag:siege::lost"))
            results["backups"] = len(os.listdir(mw.pm.backupFolder()))
        py(check_after)
        js(key % ("z", "false", "true"))        # undo
        until("!!(Game._state.card && Game._state.card.cid === window.__second)"); wait(300)
        def check_undo():
            results["tagged_after_undo"] = len(mw.col.find_cards("tag:siege::lost"))
            results["lost_after_undo"] = win.state.data["siege"]["lost"]
        py(check_undo)
        grab("f_after_undo.png")
        js(key % ("Escape", "false", "false")); wait(500); grab("g_pause.png")
        js(key % ("Escape", "false", "false")); wait(300)
        def set_studies():
            win.state.settings["studies_deck"] = "Psychology"; win.state.settings["studies_goal"] = 30; win.state.save()
        py(set_studies)
        js("""window.__st = null; (async function(){ var r = await Bridge.call('studies.next'); var n = 0, checks = {}, distinct = {};
              while (!r.done && n < 40) { checks[r.card.check] = 1; distinct[r.card.cid] = 1; await Bridge.call('studies.answer', {cid: r.card.cid, rating: 'good', meta: {}}); n++; r = await Bridge.call('studies.next'); }
              var plan = await Bridge.call('studies.plan', {new: 1, goal: 30});
              var cleared = await Bridge.call('studies.plan', {new: 'usual', goal: 0});
              window.__st = {answered: n, distinct: Object.keys(distinct).length, bonus: r.bonus, today: r.today.answered, checks: Object.keys(checks).sort().join(','),
                             limit_set: plan.studies.limits.new_today, limit_cleared: cleared.studies.limits.new_today, goal_set: plan.settings.studies_goal}; })().catch(function(e){ window.__st = {error: (e && e.error) || String(e)}; });""")
        until("!!window.__st")
        js("JSON.stringify(window.__st)", "studies")
        # a Siege scene replayed from the journal: Japanese lines render with furigana in Anki's own Chromium
        js("window.__d2 = null; Game._playScene(Game._state.sceneIndex[1].id, true).then(function () { window.__d2 = 'done'; });")
        until("!!(window.Scene && Scene.active())", 10000)
        js("__drive('1', '.sc-text.jp ruby')")
        until("!!document.querySelector('.sc-text.jp ruby')", 20000); wait(700)
        js("!!document.querySelector('.sc-text.jp ruby')", "jp_ruby")
        grab("h_scene_jp.png")
        js("__drive('2')")
        until("window.__d2 === 'done'", 30000)
        def check_replay():
            results["replay_not_saved"] = sorted(win.state.data["story"]["seen"]) == ["prologue"]
        py(check_replay)
        # Customize: install a portrait from a file path (the dialog itself can't be clicked headless)
        def portrait():
            import base64, tempfile
            png = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8DwHwAFBQIAX8jx0gAAAABJRU5ErkJggg==")
            path = os.path.join(tempfile.mkdtemp(), "face.png"); open(path, "wb").write(png)
            win.cmd_portrait_choose("hoederer", path)
            win.cmd_portrait_frame("hoederer", {"zoom": 1.4, "x": 40, "y": 20, "backdrop": "parchment"})
        py(portrait)
        js("Game._reload()"); wait(800)
        js("!!document.querySelector('.portrait .pframe.bd-parchment img')", "portrait_img")
        js("document.querySelector('#btnCustomize').click()"); wait(600); grab("i_customize.png")
        js("!!document.querySelector('.cz-preview.live img')", "customize_preview")
        js(key % ("Escape", "false", "false")); wait(300)
        js("window.__snd = 0; Sfx.prepare().then(function () { window.__snd = Sfx._count(); })")
        until("window.__snd > 0", 8000)
        js("window.__snd", "sound_takes")
        js("Sfx._decoded()", "sound_recorded")
        js("document.querySelector('#btnMap').click()"); wait(700); grab("j_map.png")
        js("document.querySelector('.mp-svg') ? document.querySelectorAll('.ep-row').length : 0", "map_rows")
        js("window.__unl = null; Bridge.call('story.unlock', {id: Game._state.camp.story.map.next.id}).then(function (r) { window.__unl = 'opened'; }, function (e) { window.__unl = (e && e.error) || 'err'; })")
        until("window.__unl !== null", 5000)
        js("window.__unl", "unlock_gate")
        js("JSON.stringify(Game._state.camp.meters || null)", "meters")
        js("Game._state.camp.line || ''", "camp_line")
        js(key % ("m", "false", "false")); wait(300)
        def save_checks():
            import tempfile
            mirror = win.state.mirror
            results["save_mirrored"] = bool(mirror) and os.path.exists(os.path.join(mirror, "save.json"))
            out = os.path.join(tempfile.mkdtemp(), "export.json")
            win.cmd_save_export(out)
            results["save_exported"] = json.load(open(out, encoding="utf-8")).get("version") == 1
            col = win.mw.col
            fd = col.sched.get_or_create_filtered_deck(deck_id=0)
            fd.name = "Smoke filtered"
            fd.config.search_terms[0].search = "deck:Psychology"
            col.sched.add_or_update_filtered_deck(fd)
            results["filtered_listed"] = "Smoke filtered" in win.cmd_camp()["study_decks"]
            win.cmd_settings_set("studies_deck", "Smoke filtered")
            results["filtered_limits"] = bool(win.cmd_camp()["studies"]["limits"].get("filtered"))
        py(save_checks)
        js("Game._state.restart === false", "no_restart_notice")
        js("Bridge.call('log', {message: 'smoke: page error logging works', where: 'smoke'}).then(function () { window.__logok = 1; })")
        until("window.__logok === 1", 5000)
        def check_log():
            p = os.path.join(os.path.dirname(W.__file__), "..", "user_files", "error.log")
            results["page_log_written"] = os.path.exists(p) and "page error logging works" in open(p, encoding="utf-8").read()
        py(check_log)
        js("document.body.innerText.indexOf('Something went wrong') >= 0", "error_toast_seen")
        def esc_stays():
            from aqt.qt import QApplication, QEvent, QKeyEvent, Qt
            QApplication.sendEvent(win, QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Escape, Qt.KeyboardModifier.NoModifier))
            results["esc_keeps_open"] = win.isVisible()
        py(esc_stays)
        py(lambda: win.web.eval("Bridge.call('quit')"))  # the page's "Back to Anki"; no callback: the window goes away
        wait(1200)
        def closed():
            try:
                visible = win.isVisible()
            except RuntimeError:  # deleted on close
                visible = False
            results["closed"] = W.GameWindow.instance is None and not visible
        py(closed)
        def chain(i=0):
            if i >= len(steps): finish(True); return
            steps[i](lambda: chain(i + 1))
        chain()
    except Exception:
        L(traceback.format_exc()); results["fatal"] = traceback.format_exc(); finish(False)

gui_hooks.main_window_did_init.append(lambda: QTimer.singleShot(1500, run))
QTimer.singleShot(150000, lambda: (L("timeout"), finish(False)))
