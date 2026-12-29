"""Integration smoke test: runs inside a real Anki 26.09.3 (offscreen), drives the camp window."""
import json, os, time, traceback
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
    # really answered sixty days ago, not a moment before the game was first opened
    col.db.execute("update revlog set id = id - 5184000000")
    for cid, data in col.db.all("select id, data from cards where data like '%lrt%'"):
        info = json.loads(data); info["lrt"] -= 5184000; col.db.execute("update cards set data = ? where id = ?", json.dumps(info), cid)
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
        room = win.screen().availableGeometry()
        results["window_fits"] = win.width() <= max(room.width(), W.MIN_SIZE[0]) and win.height() <= max(room.height(), W.MIN_SIZE[1])
        fit = lambda: max(0.6, min(2.6, win.web.width() / W.DESIGN[0], win.web.height() / W.DESIGN[1]))  # noqa: E731
        results["zoom_set"] = abs(win.web.zoomFactor() - fit()) < 0.01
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
        wait(3000)  # what is asked while the page is still being put up goes to the empty page before it, and is lost now and then
        js("""window.__drive = function (pick, stopSel) { return new Promise(function (res) { var n = 0; (function tick() {
              if (!Scene.active() || n++ > 4000 || (stopSel && document.querySelector(stopSel))) { res(n); return; }
              var k = document.querySelector('.sc-choice') ? (pick || '1') : 'Enter';
              document.dispatchEvent(new KeyboardEvent('keydown', {key: k, bubbles: true})); setTimeout(tick, 12); })(); }); };""")
        js("document.hidden", "page_hidden")  # Qt sometimes takes the offscreen window for hidden: then timers run once a minute and nothing here means anything
        until("!!(window.Scene && Scene.active())", 15000)   # the prologue plays by itself on first launch
        wait(1200); grab("a_scene.png")
        js("document.querySelector('.sc-title') && document.querySelector('.sc-title').textContent", "scene_title")
        js("window.__d1 = null; __drive('1').then(function (n) { window.__d1 = n; });")
        until("window.__d1 !== null && !!document.querySelector('[data-action=\\'siege-begin\\']')", 30000)
        until("Camp.on && Place.key === Camp.here", 30000)
        js("document.querySelector('.cp-first p b').textContent", "camp_number")
        js("[Camp.here, !!Place.plain, !!document.querySelector('.cp-view .pl-view'), !!document.querySelector('.cp-man .speech')].join()", "camp_place")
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
        js("window.__hl = null; Promise.all(['halls_music', 'halls_weight', 'far', 'deep'].map(function (k) { return Sfx.take(k, 0); })).then(function (b) { window.__hl = b.map(function (x) { return !!x && x.duration > 1; }).join(); })")
        until("window.__hl !== null", 10000)
        js("window.__hl", "halls_takes")
        js("Answers.begin({ want: 'tape' })")
        until("Answers._state().ready >= 26", 20000)
        js("[Answers._state().ready, Answers.right(1), Answers.right(2), Answers.right(10), Answers.wrong(false), Object.keys(Answers.NAMES).length].join()", "answers_ready")
        js("Answers.end()")
        js("window.__hs = null; Bridge.call('halls.seen', {id: 'smoke'}).then(function () { return Bridge.call('camp'); }).then(function (c) { window.__hs = c.halls.seen.smoke === c.halls.day; })")
        until("window.__hs !== null", 5000)
        js("window.__hs", "halls_remembered")
        js("document.querySelector('#btnMap').click()"); until("!!document.querySelector('.mv.ready') && !CampaignMap._look().walking", 40000); wait(1500); grab("j_map.png")
        js("CampaignMap._look().seals", "map_rows"); js("CampaignMap._look().kind", "map_kind")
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
        # stars on the shelf, through the real bridge (D118): out of the filtered deck, then three stars alone
        def rate():
            col = win.mw.col
            col.sched.unbury_deck(col.decks.id("Psychology"))
            for i in range(6):
                n = col.new_note(col.models.by_name("Basic")); n["Front"] = f"Rated {i}?"; n["Back"] = "An answer long enough to be read rather than typed, in several words"; n.tags = ["P1" if i < 4 else "P3"]; col.add_note(n, col.decks.id("Psychology"))
        py(rate)
        js("window.__sf = null; Bridge.call('studies.home').then(function (h) { return Bridge.call('studies.plan', {stars: [3]}).then(function (p) { return Bridge.call('studies.next').then(function (n) {"
           " return Bridge.call('studies.answer', {cid: n.card.cid, rating: 'good', meta: {}}).then(function () { return Bridge.call('undo'); }).then(function () { return Bridge.call('studies.plan', {stars: []}); }).then(function (e) {"
           " window.__sf = [h.studies.deck, p.studies.counts.new, p.studies.filter.ranks.map(function (r) { return r.stars; }).join('/'), n.done, e.studies.filter.active].join(); }); }); }); }).catch(function (e) { window.__sf = 'error: ' + ((e && e.error) || e); })")
        until("window.__sf !== null", 8000)
        js("window.__sf", "shelf_filter")
        # Dagmar's stall, through the real bridge: one lasting thing and one provision, then the satchel is used
        def supplies(): win.state.data["supplies"] = 400; win.state.save()
        py(supplies)
        js("window.__ch = null; Bridge.call('camp').then(function (c) { var g = c.stores.goods, a = g.filter(function (x) { return x.kind !== 'provision'; })[0], b = g.filter(function (x) { return x.kind === 'provision'; })[0];"
           " return Bridge.call('stores.buy', {item: a.id}).then(function () { return Bridge.call('stores.buy', {item: b.id}); }).then(function (r) {"
           " window.__ch = [400 - a.price - b.price === r.supplies, r.stores.yours.length, r.stores.satchel.used, r.stores.goods.filter(function (x) { return x.sold; }).length].join(); }); })")
        until("window.__ch !== null", 5000)
        js("window.__ch", "stall_trade")
        js("Bridge.call('camp').then(function (c) { Game._state.camp = c; Stores.open(); })"); wait(900)
        js("[Game._state.screen, document.querySelectorAll('.stall .s-item[data-action]').length, [].every.call(document.querySelectorAll('.stall img'), function (i) { return i.complete && i.naturalWidth > 0; })].join()", "stall_screen")
        def give(): win.state.data["stores"]["satchel"]["candle"] = 1; win.state.data["kit"]["almanac"] = 1; win.state.data["kit"]["index"] = 1; win.state.save(); results["almanac"] = len(win.cmd_stores_almanac()["days"]); results["candle"] = win.cmd_stores_use("candle")["stores"]["pack"]["candle"]["left"]
        py(give)
        js("Game._state.screen === 'stores' && document.querySelector('[data-action=st-leave]').click()"); wait(300)
        # Space held down on the shelf, as real key events with auto-repeat: it may reveal, never grade
        def fresh_cards():
            col = win.mw.col
            did = col.decks.id("Held keys")
            for i in range(12):
                n = col.new_note(col.models.by_name("Basic")); n["Front"] = f"Held {i}?"; n["Back"] = "An answer long enough to be read rather than typed, in several words"; col.add_note(n, did)
            win.cmd_settings_set("studies_deck", "Held keys")
        py(fresh_cards)
        js("Game._state.storySnooze = true; Game._reload()"); wait(700)
        js(key % ("2", "false", "false"))
        js("(Game._state.mode === 'studies') || document.querySelector('[data-action=studies-start]').click()")
        until("Game._state.screen === 'encounter' && Game._state.mode === 'studies' && !Game._state.busy", 5000); wait(300)
        def held_key(next_):
            from aqt.qt import QApplication, QEvent, QKeyEvent, Qt
            target = win.web.focusProxy() or win.web
            before = win.state.data["totals"]["studies_answered"]
            def press(repeat): QApplication.sendEvent(target, QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Space, Qt.KeyboardModifier.NoModifier, " ", repeat))
            press(False)
            left = [20]
            def again():
                press(True); left[0] -= 1
                if left[0]: QTimer.singleShot(33, again)
                else: QTimer.singleShot(400, done)
            def done():
                results["held_key_graded"] = win.state.data["totals"]["studies_answered"] - before
                win.web.evalWithCallback("Game._state.phase", lambda v: (results.__setitem__("held_key_phase", v), next_()))
            QTimer.singleShot(400, again)
        steps.append(held_key)
        # the place one studies in (D120): its pictures and sounds through Anki's own server, drawn by Anki's Chromium, and moved on by a card
        until("!!(window.Study && Study.ready)", 40000); wait(1200)
        js("[Study.name === Shelf.themeFor(Study.place.day), Shelf.pictures > 4, Shelf.fault(), Study.place.p, ShelfSound.on, !!document.querySelector('.encounter.themed .sh-card #plate')].join()", "shelf_place")
        grab("s_shelf.png")
        js("window.__cid = Game._state.card.cid"); js(key % ("Enter", "false", "false"))
        until("Game._state.card && Game._state.card.cid !== window.__cid && !Game._state.busy", 8000); wait(300)
        js("Study.place.p > 0 && Shelf.state.p === Study.place.p", "shelf_moves")
        # every place there is, one after the other, by the setting
        js("window.__pl = []; (async function () { for (var t of Shelf.names) { await Bridge.call('settings.set', {key: 'shelf_theme', value: t}); Game._state.settings.shelf_theme = t; Study.again(); for (var i = 0; i < 300 && !Study.ready; i++) await new Promise(function (r) { setTimeout(r, 100); }); window.__pl.push(Study.name + ':' + Study.ready + ':' + Shelf.fault()); } await Bridge.call('settings.set', {key: 'shelf_theme', value: 'lot'}); window.__plDone = true; })()")
        until("window.__plDone === true", 60000)
        js("window.__pl.join()", "shelf_places")
        def zoomed(): win.cmd_settings_set("ui_zoom", 110); results["zoom_changes"] = abs(win.web.zoomFactor() - 1.1 * fit()) < 0.01; win.cmd_settings_set("ui_zoom", 100)
        py(zoomed)
        def pinch():  # a touchpad pinch reaches Qt as Ctrl + wheel: the page magnifies, the page's own scale stays put
            from aqt.qt import QApplication, QPoint, QPointF, QWheelEvent, Qt
            box, factor = win.web.focusProxy() or win.web, win.web.zoomFactor()
            mid = QPointF(win.web.width() / 2, win.web.height() / 2)
            for _ in range(6):
                QApplication.sendEvent(box, QWheelEvent(mid, QPointF(box.mapToGlobal(mid.toPoint())), QPoint(0, 0), QPoint(0, 120), Qt.MouseButton.NoButton,
                                                        Qt.KeyboardModifier.ControlModifier, Qt.ScrollPhase.NoScrollPhase, False))
            results["_factor"] = factor
        py(pinch); wait(700)
        js("Stage.zoom()", "pinch_zoom")
        py(lambda: results.__setitem__("pinch_factor_kept", abs(win.web.zoomFactor() - results["_factor"]) < 0.001))
        js("Stage.reset()")
        def resized(): win.resize(1000, 640)
        py(resized); wait(400)
        py(lambda: results.__setitem__("resize_fits", abs(win.web.zoomFactor() - fit()) < 0.01 and win.web.width() < 1010)); js("innerWidth + 'x' + innerHeight", "page_size_small")
        # Reflection (D98): the water, a place and a card's lamp, drawn by Anki's own Chromium from the real collection
        def wide(): win.resize(1280, 800); win.cmd_settings_set("studies_deck", "Psychology")
        py(wide); js("Game._reload()"); wait(700)
        js("Game._state.view", "home_view")
        until("Camp.on && Place.key === Camp.here", 30000)
        # the war table with the way to every place, and a place's pictures read as files, both from Anki's own address (D105, D106)
        js("window.__file = null; fetch(Place.url(Camp.here, 'n_c')).then(function (x) { return x.blob(); }).then(function (b) { return createImageBitmap(b); }).then(function (i) { window.__file = i.width; }).catch(function (e) { window.__file = String(e); })")
        until("window.__file !== null"); js("window.__file", "camp_file")
        js(key % (" ", "false", "false")); until("!!document.querySelector('#screen > .table') && [].slice.call(document.querySelectorAll('.table img')).every(function (i) { return i.complete && i.naturalWidth > 0; })", 15000); wait(500); grab("b_table.png")
        js("[document.querySelectorAll('.t-way').length === Camp.places().length, document.querySelectorAll('.t-back img').length, document.querySelectorAll('.t-small').length].join()", "table")
        js(key % ("3", "false", "false")); until("Camp.on && Place.key === Camp.here && Camp.here === Camp._row()[0]", 30000); js("Camp.here", "travelled")
        js("Camp.to(Camp._row().indexOf('toll.yard'))"); until("Camp.on && Place.key === 'toll.yard' && Camp.here === 'toll.yard'", 30000); wait(300)
        js("(document.querySelector('.t-bowl p') || [].slice.call(document.querySelectorAll('.cp-spot em')).filter(function (e) { return / lit$/.test(e.textContent); })[0]).textContent", "mind_bowl")
        # without a graphics card a frame takes a second: the clock is stopped and stepped, and only the last picture is drawn
        js("""window.LK = Reflection._look; LK.hold(true); window.fast = function (sec) { var g = LK.gl; if (!g) return; var n = Math.max(2, Math.round(sec / .05)); g.drawArrays = g.drawElements = function () {}; LK.step(.05, n - 1); delete g.drawArrays; delete g.drawElements; LK.step(.05, 1); };
              window.till = function (cond) { window.__til = 0; (function go() { if (cond()) { window.__til = 1; return; } fast(.4); setTimeout(go, 60); })(); }; 1""")
        def till(cond): js("till(function () { return " + cond + "; }); 1"); until("window.__til === 1", 60000)  # noqa: E731
        js(key % ("r", "false", "false"))
        until("LK.mode === 'water' || LK.dead", 20000); js("fast(2)"); wait(500); grab("k_water.png")
        js("[LK.dead, LK.W.length, LK.P.length, LK.W.filter(function (w) { return w.st === 'u'; }).length, LK.W.filter(function (w) { return w.st === 'h'; }).length].join()", "mind_water")
        js("LK.sink(0)")
        till("LK.mode === 'place'"); js(key % ("ArrowRight", "false", "false")); js("fast(3)"); wait(500); grab("l_place.png")
        js("LK.place && LK.place.k.v.every(function (v) { return v.m.idx > 0; }) + ',' + document.querySelector('.mn-word').innerText.length", "mind_place")
        js(key % ("r", "false", "false")); wait(400); js("[Game._state.screen, LK.mode].join()", "mind_left")
        def clean(): results["_cards"] = win.mw.col.db.all("select id, type, due, ivl, data from cards order by id")
        py(clean)
        js("startLang = document.querySelector('[data-action=siege-start]'); startLang && startLang.click()")
        until("LK.mode === 'beside'", 20000); till("LK.side && LK.side.ready && LK.veil >= 1"); js("fast(.5)"); wait(500); grab("n_beside.png")
        js("[Game._state.card.word, LK.side.w.w, LK.side.w.st].join()", "mind_beside")
        js("(function(){var i=document.getElementById('answer'); i.value=Game._state.card.readings[0]; })()"); js(key % ("Enter", "false", "false")); js("fast(1.5)"); wait(500); grab("o_lit.png")
        js("LK.side.w.st + LK.side.w.L", "mind_lit"); js("window.__third = Game._state.card.cid"); js(key % ("Enter", "false", "false"))
        until("Game._state.card && Game._state.card.cid !== window.__third"); wait(600)
        js("(function (l) { var w = LK.W.filter(function (w) { return w.id === l.id; })[0]; return [LK.session().list.length, l.st, l.ago < .01].join(); })(LK.session().list[0])", "mind_answered")
        js(key % ("Escape", "false", "false")); js("document.querySelector('[data-action=fall-back]').click()"); until("LK.mode === 'lights'", 8000); till("!document.querySelector('.mn-cap').hidden"); js("fast(.8)"); wait(500); grab("p_lights.png")
        js("document.querySelector('.mn-cap').innerText", "mind_caption"); js(key % ("Enter", "false", "false")); until("Game._state.screen === 'debrief'", 15000)
        def one_answer():  # looking changed nothing; only the answered card did
            now = win.mw.col.db.all("select id, type, due, ivl, data from cards order by id"); results["mind_changed"] = sum(1 for a, b in zip(results.pop("_cards"), now) if a != b)
        py(one_answer)
        js("Game._reload()"); wait(400)
        js("Game._state.restart === false", "no_restart_notice")
        js("Bridge.call('log', {message: 'smoke: page error logging works', where: 'smoke'}).then(function () { window.__logok = 1; })")
        until("window.__logok === 1", 5000)
        def check_log():
            p = os.path.join(os.path.dirname(W.__file__), "..", "user_files", "error.log")
            results["page_log_written"] = os.path.exists(p) and "page error logging works" in open(p, encoding="utf-8").read()
            if os.path.exists(p): open(os.path.join(OUT, "error.log"), "w").write(open(p, encoding="utf-8").read())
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
        begun = time.time()
        def chain(i=0):
            if i >= len(steps): finish(True); return
            if i % 10 == 0: L(f"step {i} of {len(steps)} after {time.time() - begun:.0f} s")
            steps[i](lambda: chain(i + 1))
        chain()
    except Exception:
        L(traceback.format_exc()); results["fatal"] = traceback.format_exc(); finish(False)

gui_hooks.main_window_did_init.append(lambda: QTimer.singleShot(1500, run))
QTimer.singleShot(280000, lambda: (L("timeout"), finish(False)))
