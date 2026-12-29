/* A Spared Life — game screens and flow: camp, Siege, watch, shelf, summaries, settings, map, Customize.
 * Keys: a held key never answers (onKey ignores repeats), and long cards scroll from the keyboard (D73). */
(function () {
  "use strict";

  // ---------- helpers ----------
  var APP_VERSION = "0.30.0"; // must match VERSION in hoederer/window.py (a test checks this)
  var $ = function (sel, root) { return (root || document).querySelector(sel); };
  var ESC = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return ESC[c]; }); }
  function fmt(n) { return Number(n || 0).toLocaleString("en-US"); }
  function pct(a, b) { return b ? Math.round((100 * a) / b) + "%" : "—"; }
  function mins(ms) {
    var m = Math.round((ms || 0) / 60000);
    return m < 1 && ms > 0 ? "<1 min" : m < 60 ? m + " min" : Math.floor(m / 60) + " h" + (m % 60 ? " " + (m % 60) + " min" : "");
  }
  function kbd(k) { return '<span class="kbd">' + esc(k) + "</span>"; }
  function btn(label, key, cls, action, more) {
    return '<button class="btn ' + (cls || "") + '" data-action="' + action + '"' + (more || "") + ">" + (key ? kbd(key) : "") + "<span>" + esc(label) + "</span></button>";
  }

  // ---------- state ----------
  var G = {
    camp: null, settings: {}, screen: "boot", mode: null, card: null, phase: null, check: null,
    momentum: 0, session: null, status: null, counts: null, overlay: null, busy: false,
    supplies: 0, history: [], shownAt: 0, pendingRefresh: false, audio: null,
    storyLoaded: false, storyPlaying: false, storySnooze: false, cz: { who: "Hoederer", slot: "hoederer" },
  };

  // ---------- drawing a screen ----------
  // The same screen keeps its elements when it is drawn again: only what changed is touched, so pictures don't
  // reload, no entrance plays twice and nothing blinks (D81). A new screen, or a new card, replaces the old one.
  function draw(html, key) {
    var scr = $("#screen"), was = scr.dataset.key || "";
    if (key !== "place" && window.Camp) Camp.leave(key === "camp");
    if (was === key && scr.firstElementChild) {
      var t = document.createElement("template");
      t.innerHTML = html;
      morph(scr, t.content);
    } else {
      if (window.Stage && was.split(":")[0] !== key.split(":")[0]) Stage.reset();
      scr.innerHTML = html;
      scr.dataset.key = key;
    }
    document.body.classList.toggle("on-table", !!$("#screen > .table"));
    document.body.classList.toggle("on-map", !!$("#screen > .map-screen"));
    if (["encounter", "mind", "lights"].indexOf(key.split(":")[0]) < 0) Reflection.close(); // the water lies under these only
    var part = key.split(":")[0]; if (window.Study && !(G.mode === "studies" && (part === "encounter" || part === "shelf"))) Study.leave();
    if (window.Embers) Embers.hide(key === "place" || !!(window.Study && Study.on()) || document.body.classList.contains("on-table") || document.body.classList.contains("on-map") || key.split(":")[0] === "mind");
    if (window.Stage) Stage.fit();
  }
  function morph(from, to) {
    var a = from.firstChild, b = to.firstChild, na, nb;
    for (; b; a = na, b = nb) {
      nb = b.nextSibling; na = a ? a.nextSibling : null;
      if (!a) from.appendChild(b);
      else if (a.nodeName !== b.nodeName || a.id !== b.id) from.replaceChild(b, a);
      else if (a.nodeType !== 1) { if (a.nodeValue !== b.nodeValue) a.nodeValue = b.nodeValue; }
      else if (a.dataset.keep && b.dataset.keep) continue; // looked after by its own file (the map)
      else if (!a.isEqualNode(b)) {
        var typing = (a.nodeName === "INPUT" || a.nodeName === "TEXTAREA") && !b.disabled; // what is being typed stays
        Array.prototype.slice.call(a.attributes).forEach(function (at) { if (!b.hasAttribute(at.name)) a.removeAttribute(at.name); });
        Array.prototype.slice.call(b.attributes).forEach(function (at) { if (a.getAttribute(at.name) !== at.value) a.setAttribute(at.name, at.value); });
        if ("value" in a && !typing && a.nodeName !== "BUTTON" && a.nodeName !== "LI") a.value = b.value;
        if (a.nodeName !== "TEXTAREA") morph(a, b);
      }
    }
    while (a) { na = a.nextSibling; from.removeChild(a); a = na; }
  }

  // ---------- chrome ----------
  function setLocus(text) { $("#locus").textContent = text; }
  function setSupplies() { $("#supplies").textContent = fmt(G.supplies); }
  function setMomentum() {
    $("#momentum").textContent = G.momentum;
    // momentum counts checked answers in a row, so it shows only where answers are checked
    $("#momentumBox").hidden = !G.mode || (G.mode === "studies" && (G.settings.studies_commit || "think") === "think");
    $("#momentumBox").classList.toggle("hot", G.momentum >= 5);
    if (window.Embers) Embers.setIntensity(G.momentum);
  }
  function setProgress(done, total, label) {
    var box = $("#progress");
    if (done == null) { box.hidden = true; return; }
    box.hidden = false;
    $("#progressFill").style.width = Math.min(100, total ? (100 * done) / total : 0) + "%";
    $("#progressLabel").textContent = label;
  }
  function setHotkeys(items) {
    $("#hotkeys").innerHTML = items.map(function (it) { return "<span>" + kbd(it[0]) + esc(it[1]) + "</span>"; }).join("");
  }
  var toastTimer = null;
  function toast(html, ms) {
    var t = $("#toast");
    t.innerHTML = html;
    t.classList.add("show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { t.classList.remove("show"); }, ms || 2600);
  }
  function toastLine(line) { toast('<span class="who">Hoederer</span><span class="said">' + esc(line) + "</span>", 4200); }
  function toastError(err) { toast(esc((err && err.error) || String(err)), 4200); }

  function applySettings() {
    var s = G.settings || {};
    document.body.classList.toggle("quick", !!s.quick_mode);
    document.body.classList.toggle("reduce", !!s.reduce_motion);
    ["s", "m", "l"].forEach(function (z) { document.body.classList.toggle("ts-" + z, (s.text_size || "m") === z); });
    if (window.Sfx) { heard(); }
    if (window.Embers) Embers.setReduced(!!s.reduce_motion);
    Reflection.options(s); if (window.Study) Study.options(); if (window.Volume) Volume.fill();
  }
  function heard() { // a volume was changed, or has just been read
    var s = G.settings || {}; if (window.Sfx) { Sfx.setVolume(s.sfx_volume == null ? 0.5 : s.sfx_volume); Sfx.setAmbienceOn(s.ambience !== false); Sfx.setAround(Volume.around()); }
    if (window.Camp && Camp.loud) Camp.loud(); Reflection.options(s); if (G.screen === "encounter" && !G.overlay) ambience(G.mode === "studies" ? "tent" : "halls");
  }

  function sfx(name, arg) { try { if (window.Sfx) Sfx[name](arg); } catch (e) { /* audio is optional */ } }
  function ambience(kind) {
    try { // at the shelf, the place one studies in has its own (shelf_sounds.js); without one, or if it can't, the fire
      if (window.Study && Study.sound(kind === "tent" && G.mode === "studies" && (G.screen === "encounter" || G.screen === "shelf"))) kind = null;
      if (window.Sfx) Sfx.ambience(kind); if (window.Halls) { if (kind === "halls") Halls.start({ horror: (G.settings || {}).horror_effects || "full" }); else Halls.stop(); } } catch (e) { /* audio is optional */ }
  }

  function play(files) {
    if (!files || !files.length) return Promise.resolve();
    if (G.audio) { G.audio.pause(); }
    var queue = files.slice();
    return new Promise(function (resolve) {
      function next() {
        if (!queue.length) { resolve(); return; }
        var a = new Audio(queue.shift());
        G.audio = a;
        a.onended = next;
        a.onerror = next;
        a.play().catch(next);
      }
      next();
    });
  }
  function autoplay() {
    var c = G.card, s = G.settings;
    if (!c) return;
    var says = (s.autoplay_word_audio && (c.word_audio || []).length) || (s.autoplay_sentence_audio && (c.sentence_audio || []).length);
    if (!says) return;
    // the answer's own sound first, then the word, with everything else held down: at the same instant, one covered the other
    var at = 0.32;
    try { if (window.Answers) at = Math.max(at, Answers.wait()); if (window.Sfx) Sfx.duck(3 + at, at); } catch (e) { /* audio is optional */ }
    setTimeout(function () {
      if (G.card !== c) return;
      var p = s.autoplay_word_audio ? play(c.word_audio) : Promise.resolve();
      if (s.autoplay_sentence_audio) p = p.then(function () { return G.card === c ? play(c.sentence_audio) : null; });
      p.then(function () { if (G.card === c) sfx("unduck"); });
    }, at * 1000);
  }

  // ---------- boot & camp ----------
  // Errors in the page go to error.log (through Python) instead of failing silently.
  var reported = 0;
  function reportError(err, where) {
    var msg = (err && (err.message || err.error)) || String(err);
    try {
      if (reported < 8) Bridge.call("log", { message: String(msg).slice(0, 500), stack: String((err && err.stack) || "").slice(0, 3000), where: where || "" }).catch(function () {});
    } catch (e) { /* the bridge itself may be the problem */ }
    reported++;
    if (reported === 1 || where === "action") toast("Something went wrong. Details saved to error.log in the add-on's user_files folder.", 6000);
  }
  window.addEventListener("error", function (e) { reportError(e.error || e.message, "page"); });
  window.addEventListener("unhandledrejection", function (e) {
    var r = e.reason;
    if (r && r.error && !r.stack) return; // game errors carry their own message and are shown where they happen
    reportError(r, "promise");
  });

  // Anki only loads an add-on's Python code at start-up. If the files were replaced while Anki was
  // running, the old code serves the new page: say so instead of half-working.
  function showRestartNotice() {
    openOverlay('<section class="panel dialog"><div class="eyebrow">Update not finished</div><h2>Restart Anki to finish the update</h2>' +
      "<p>The game's files were updated while Anki was running, so Anki is still running the old version underneath. " +
      "Close Anki completely (not just this window) and open it again. Your progress and your cards are safe.</p>" +
      '<p class="muted small">Loaded: ' + esc(G.loadedVersion || "unknown") + " · Files: " + esc(APP_VERSION) + "</p>" +
      '<div class="row">' + btn("Back to Anki", "", "primary", "quit") + btn("Continue anyway", "Esc", "ghost", "close-overlay") + "</div></section>", function () {});
  }
  function guarded(fn) {
    return function () {
      if (G.restart) { showRestartNotice(); return; }
      try { fn.apply(null, arguments); } catch (err) { reportError(err, "action"); }
    };
  }

  function boot(data) {
    Table.use({ G: G, picked: pickedLabel, esc: esc, fmt: fmt, mins: mins, btn: btn, kbd: kbd, metric: metric, chart: inkChart });
    Camp.use({ G: G, picked: pickedLabel, esc: esc, fmt: fmt, btn: btn, kbd: kbd, draw: draw, act: act, lead: lead, letter: storyLetter, story: storyReady, locus: setLocus, keys: setHotkeys, report: function (e) { reportError(e, "camp"); },
      refresh: refreshCamp, go: function (k, side) { renderCamp(true, { at: k, side: side }); }, table: function () { G.view = "table"; renderCamp(true); }, visit: function (k) { G.view = "place"; renderCamp(true, { at: k }); } });
    if (window.Study) Study.use({ G: G, report: function (e) { reportError(e, "shelf"); }, redraw: function () { if (G.mode === "studies" && G.screen === "encounter" && G.card) renderEncounter(); } });
    Stores.use({ G: G, esc: esc, fmt: fmt, btn: btn, kbd: kbd, draw: draw, art: Table.art, sfx: sfx, toast: toast, error: toastError, hotkeys: setHotkeys, overlay: openOverlay, close: closeOverlay,
      call: function (cmd, args) { return Bridge.call(cmd, args); }, camp: function () { renderCamp(true); }, leave: leaveCamp, take: takeStores, redraw: function () { if (G.screen === "encounter" && G.card) renderEncounter(); },
      ambience: function (kind) { ambience(kind || (G.screen !== "encounter" ? "tent" : G.mode === "studies" ? "tent" : "halls")); }, studyFront: studyFront, studyAnswer: function (c) { return studyAnswerBlock(c); }, ruby: wordRuby });
    Reflection.init({ call: function (cmd, args) { return Bridge.call(cmd, args); }, report: function (e) { reportError(e, "reflection"); }, clarity: function () { return ((G.camp || {}).clarity || {}).tier || 0; },
      crossed: function (side) { var c = document.body.classList; c.remove("crossed", "from-left"); void document.body.offsetWidth; c.toggle("from-left", side < 0); c.add("crossed"); setTimeout(function () { c.remove("crossed", "from-left"); }, 1900); },
      leave: function () { renderCamp(true); }, study: startLanguage, studyLabel: studyLabel });
    G.loadedVersion = String(data.version || "");
    G.restart = G.loadedVersion.split(" ")[0] !== APP_VERSION;
    applyCamp(data);
    try { if (window.Sfx) { Sfx.setOverrides(data.sounds || {}); Sfx.prepare(); if (window.Answers) Answers.init(data.answers, data.sounds); } } catch (e) { /* audio is optional */ }
    if (window.Embers) Embers.start($("#embers"));
    if (window.Stage) Stage.init($("#app"), function (z) { toast(Math.round(z * 100) + "%" + (z > 1 ? " · Ctrl+0 to go back" : ""), 900); });
    Volume.begin({ G: G, kbd: kbd, heard: heard, save: function (k, v) { return saveSetting(k, v); } });
    applySettings();
    $("#btnSettings").addEventListener("click", function () { openSettings(); });
    $("#btnPause").addEventListener("click", function () { if (G.overlay) closeOverlay(); else openPause(); });
    $("#btnJournal").addEventListener("click", guarded(function () { if (!G.storyPlaying && G.screen !== "encounter") openJournal(); }));
    $("#btnMap").addEventListener("click", guarded(function () { if (!G.storyPlaying && G.screen !== "encounter") { closeOverlay(); openMap(); } }));
    $("#btnCustomize").addEventListener("click", guarded(function () { if (!G.storyPlaying && G.screen !== "encounter") openCustomize(); }));
    document.addEventListener("keydown", onKey, true);
    document.addEventListener("click", onClick);
    window.addEventListener("focus", function () { if (G.pendingRefresh) refreshCard(); refreshCamp(); });
    window.addEventListener("resize", showMore);
    $("#overlay").addEventListener("change", onSettingChange);
    $("#overlay").addEventListener("input", function (e) {
      var key = e.target.dataset.setting;
      if (key === "siege_daily_cap") $("#capVal").textContent = e.target.value;
      if (e.target.dataset.cz === "zoom") czZoom(Number(e.target.value), false);
    });
    $("#screen").addEventListener("scroll", showMore, { passive: true, capture: true }); // also what scrolls inside a card
    window.addEventListener("wheel", function (e) { var s = scroller(); if (s.id !== "screen" && !e.ctrlKey && !G.overlay && !s.contains(e.target) && !(e.target.closest && e.target.closest(".vol"))) s.scrollTop += e.deltaY; }, { passive: true }); // beside the card too
    $("#overlay").addEventListener("pointerdown", czDragStart);
    $("#overlay").addEventListener("wheel", czWheel, { passive: false });
    renderCamp(G.restart);
    if (G.restart) showRestartNotice();
  }

  function applyCamp(data) {
    G.camp = data; G.campAt = Date.now();
    G.settings = data.settings || {};
    G.supplies = data.supplies || 0;
    setSupplies();
    applyKit();
    Stores.hud();
  }
  // what a trade, or anything else at the stall, changed
  function takeStores(r) {
    G.camp.stores = r.stores; G.camp.chest = r.chest; G.supplies = G.camp.supplies = r.supplies;
    setSupplies(); applyKit();
  }
  function leaveCamp(locus) {
    if (window.Unease) Unease.stop();
    ambience("tent");
    G.card = null; G.mode = null; setMomentum();
    setLocus(locus); setProgress(null);
  }

  // what is in the medic's chest shows and sounds at the shelf
  function owns(id) { return !!(G.kit && G.kit[id]); }
  function applyKit() {
    G.kit = {};
    ((G.camp.chest || {}).items || []).forEach(function (i) {
      if (i.owned) G.kit[i.id] = 1;
      document.body.classList.toggle("kit-" + i.id, !!i.owned);
    });
    try { if (window.Sfx) Sfx.setKit(G.kit); } catch (e) { /* audio is optional */ }
  }

  // left open over night, or for a while: another day, another weather, other cards. Asked for quietly when somebody looks again
  function refreshCamp() {
    var now = Date.now(); if (G.screen !== "camp" || G.busy || now - (G.campAt || now) < 600000) return; G.campAt = now;
    Bridge.call("camp").then(function (data) { if (G.screen !== "camp" || !$("#overlay").hidden || Scene.active()) return; var was = JSON.stringify([G.camp.place, G.camp.counts, G.camp.siege, G.camp.studies, G.camp.stores]); applyCamp(data); if (JSON.stringify([data.place, data.counts, data.siege, data.studies, data.stores]) !== was) renderCamp(true); }, function () { /* next time */ });
  }

  function reloadCamp() {
    return Bridge.call("camp").then(function (data) { applyCamp(data); atHome(); renderCamp(); }, toastError);
  }

  function portraitHtml() {
    var entry = G.camp && G.camp.portraits && G.camp.portraits.hoederer;
    var inner = entry ? Portrait.frameHtml(entry, "portrait-frame") : '<svg class="placeholder"><use href="#i-sigil"/></svg>';
    return '<div class="portrait">' + inner +
      '<div class="nameplate"><div class="role">Commander</div><div class="who">Hoederer</div></div></div>';
  }

  // What he says: plain text (one line or several), or a line in the tongue with its translation.
  function speechHtml(line, quiet, jp) {
    var body = jp ? jpLine(line, jp) : [].concat(line).map(esc).join("<br><br>");
    return '<div class="speech' + (quiet ? " quiet" : "") + (jp ? " jp-line" : "") + (body.length > 150 ? " long" : "") + '">' + body + "</div>";
  }
  // A camp line in the tongue: furigana from 漢字《かな》, the translation underneath, hidden until hover or T.
  function jpLine(text, tr) {
    var html = esc(text).replace(/([\u4e00-\u9fff\u3005]+)《([^》]+)》/g, "<ruby>$1<rt>$2</rt></ruby>");
    return '<span class="jp">' + html + '</span><span class="tr">' + esc(tr) + "</span>";
  }

  // The letter on the table: an episode to play, one to open, or what the next one waits for.
  function storyLetter() {
    if (!storyReady()) return null;
    var st = G.camp.story, nx = (st.map || {}).next;
    if (storyDue()) return { state: "due", title: sceneTitleShort(st.due[0]) };
    if (nx && nx.status === "open") return { state: "open", title: nx.title, cost: nx.cost };
    return { state: "wait", why: nx ? nx.reason : "The road ahead isn't written yet." };
  }
  function sceneTitleShort(id) {
    var nodes = [];
    ((G.camp.story.map || {}).legs || []).forEach(function (l) { nodes = nodes.concat(l.nodes || []); });
    var n = nodes.filter(function (x) { return x.id === id; })[0];
    return (n && n.title) || "the story";
  }

  // ---------- the ledgers' charts: hand-ruled, hatched in ember ink ----------
  function niceMax(v) {
    var m = Math.max(10, v), p = Math.pow(10, Math.floor(Math.log10(m))), f = m / p;
    return (f <= 1 ? 1 : f <= 2 ? 2 : f <= 5 ? 5 : 10) * p;
  }
  // A clerk's page: a slip of ledger paper, ruled and hatched by quill. Every stroke is tapered and drawn on its own,
  // with its own weight and ink load, so nothing is uniform; rust-red for the counts, iron-gall brown for the ruling.
  function inkChart(days, id, what) {
    days = days || [];
    var W = 320, H = 152, L = 36, R = 12, T = 26, B = 30, pw = W - L - R, ph = H - T - B, n = days.length || 1;
    var top = niceMax(Math.max.apply(null, [0].concat(days.map(function (d) { return d.answers; }))));
    var slot = pw / n, bw = Math.max(3.4, slot * 0.6), base = T + ph;
    var RUST = "#a3411d", RED = "#7c2812", IRON = "#3a2718";
    var seed = id.charCodeAt(2) * 97 + 13;
    function rnd() { seed = (seed * 9301 + 49297) % 233280; return seed / 233280; }
    function r(a, b) { return a + (b - a) * rnd(); }
    function f(v) { return v.toFixed(2); }
    function y(v) { return T + ph - (ph * v) / top; }
    // one quill stroke from (x0,y0) to (x1,y1): heavy where the nib lands, thinning out, with a slight bow
    function quill(x0, y0, x1, y1, w, op, col, blot) {
      var dx = x1 - x0, dy = y1 - y0, len = Math.sqrt(dx * dx + dy * dy) || 1, nx = -dy / len, ny = dx / len;
      var bow = r(-0.5, 0.5) * Math.min(1, len / 20), mx = (x0 + x1) / 2 + nx * bow, my = (y0 + y1) / 2 + ny * bow;
      var a = w * r(0.55, 0.7), m = w * r(0.42, 0.52), e = w * r(0.1, 0.22);
      var d = "M" + f(x0 + nx * a) + " " + f(y0 + ny * a) + " Q" + f(mx + nx * m * 2) + " " + f(my + ny * m * 2) + " " + f(x1 + nx * e) + " " + f(y1 + ny * e) +
        " L" + f(x1 - nx * e) + " " + f(y1 - ny * e) + " Q" + f(mx - nx * m * 2) + " " + f(my - ny * m * 2) + " " + f(x0 - nx * a) + " " + f(y0 - ny * a) + " Z";
      var out = '<path d="' + d + '" fill="' + col + '" fill-opacity="' + f(op) + '"/>';
      if (blot) out += '<circle cx="' + f(x0) + '" cy="' + f(y0) + '" r="' + f(a * r(0.9, 1.4)) + '" fill="' + col + '" fill-opacity="' + f(op * 0.85) + '"/>';
      return out;
    }
    var rules = "", grid = "", labels = "", bars = "", hits = "", xl = "", nums = "", seals = "", bestAgo = -1, bestN = 0;
    days.forEach(function (d) { if (d.answers > bestN && d.ago !== 0) { bestN = d.answers; bestAgo = d.ago; } });
    for (var ry = T - 10; ry < H - 6; ry += 11) rules += "M6 " + f(ry) + " H" + (W - 6) + " ";
    [0, 0.5, 1].forEach(function (fr) {
      var yy = y(top * fr);
      if (fr) for (var gx = L; gx < W - R; gx += 4.2) grid += quill(gx, yy, gx + 1.6, yy + r(-0.15, 0.15), 0.55, r(0.25, 0.45), IRON);
      labels += '<text class="ic-y" x="' + (L - 7) + '" y="' + f(yy + 3.5) + '">' + Math.round(top * fr) + "</text>";
    });
    var sum7 = 0, n7 = 0, any = false;
    days.forEach(function (d, i) {
      var cx = L + slot * (i + 0.5), x0 = cx - bw / 2, x1 = cx + bw / 2, today = d.ago === 0;
      if (d.answers) any = true;
      if (d.answers) { sum7 += d.answers; n7 += 1; }
      if (d.answers > 0) {
        var yt = Math.min(base - 2, y(d.answers)), col = today ? RED : RUST, k = today ? 1.25 : 1;
        // hatching first, slanting a little, each line its own weight and ink
        for (var hy = base - 1.2; hy > yt + 2.4; hy -= r(2.3, 2.9))
          bars += quill(x0 + r(0.5, 0.9), hy + r(-0.2, 0.2), x1 - r(0.4, 0.8), hy - r(1.9, 2.5), r(0.5, 0.85) * k, r(0.35, 0.7), col);
        // the lost cards: crossed through, in the darker ink
        if (d.lost) {
          var yn = Math.max(yt + 1, base - (base - y(d.lost)));
          for (var cy = base - 1.0; cy > yn + 1.8; cy -= r(2.2, 2.7))
            bars += quill(x1 - r(0.5, 0.9), cy + r(-0.2, 0.2), x0 + r(0.4, 0.8), cy - r(1.8, 2.4), r(0.5, 0.75), r(0.5, 0.78), RED);
        }
        // the outline: up the left (the nib is loaded), across the top past the corner, down the right (running dry)
        var o = r(-0.4, 0.4);
        bars += quill(x0 + o, base - 0.2, x0 + r(-0.3, 0.3), yt, r(1.15, 1.5) * k, r(0.72, 0.92), col, rnd() < 0.12);
        bars += quill(x0 - r(0.2, 0.9), yt + r(-0.3, 0.3), x1 + r(0.3, 1.1), yt + r(-0.4, 0.4), r(0.9, 1.2) * k, r(0.65, 0.9), col);
        bars += quill(x1 + r(-0.3, 0.3), yt + r(-0.2, 0.5), x1 + r(-0.4, 0.4), base - r(0.2, 1.2), r(0.7, 1.0) * k, r(0.5, 0.78), col);
        if (today || d.ago === bestAgo) nums += '<text class="ic-n' + (today ? " today" : "") + '" x="' + f(cx) + '" y="' + f(yt - 4) + '">' + fmt(d.answers) + "</text>";
      }
      if (d.done && owns("wax")) seals += '<circle cx="' + f(cx + r(-0.3, 0.3)) + '" cy="' + f(base + 6.6) + '" r="' + f(Math.min(3.1, slot * 0.36)) + '" fill="#a02a1c"/><circle cx="' + f(cx) + '" cy="' + f(base + 6.6) + '" r="' + f(Math.min(1.7, slot * 0.2)) + '" fill="none" stroke="#5e1a10" stroke-width=".5"/>';
      var tip = d.label + ": " + (d.answers ? fmt(d.answers) + " " + what +
        (d.lost == null ? " (held and lost not recorded that day)" : " · " + fmt(d.answers - (d.intro || 0) - d.lost) + " held, " + fmt(d.lost) + " lost") +
        (d.new ? " · " + fmt(d.new) + " new" : "") + " · " + (d.estimated ? "about " : "") + mins(d.minutes * 60000) + (d.done && owns("wax") ? " · a day's work, sealed" : "") : "nothing");
      hits += '<rect class="ic-hit" x="' + f(cx - slot / 2) + '" y="' + T + '" width="' + f(slot) + '" height="' + ph + '"><title>' + esc(tip) + "</title></rect>";
      if (d.ago % 7 === 0) xl += '<text class="ic-x' + (today ? " today" : "") + '" x="' + f(cx) + '" y="' + (H - 11) + '">' +
        esc(today ? "today" : d.label.replace(/^\S+ /, "")) + "</text>";
    });
    var avg = n7 ? sum7 / n7 : 0, avgLine = "";
    if (avg > 0) {
      var ya = y(avg);
      for (var ax = L + 1; ax < W - R; ax += r(4.2, 5.4)) avgLine += '<circle cx="' + f(ax) + '" cy="' + f(ya + r(-0.35, 0.35)) + '" r="' + f(r(0.45, 0.85)) + '" fill="' + RED + '" fill-opacity="' + f(r(0.45, 0.85)) + '"/>';
      labels += '<text class="ic-avg-t" x="' + (W - R) + '" y="' + (T - 9) + '">a day you study, on average: ' + Math.round(avg) + "</text>";
    }
    // the base ruled twice with a straight edge, the second pass lighter
    var baseLine = quill(L - 5, base + 0.4, W - R + 3, base - 0.2, 1.5, 0.85, IRON) + quill(L - 3, base + 1.1, W - R + 1, base + 0.8, 0.7, 0.35, IRON);
    var paper = '<rect class="ic-paper" x="3" y="3" width="' + (W - 6) + '" height="' + (H - 6) + '" rx="2" filter="url(#' + id + 'e)"/>' +
      '<rect x="3" y="3" width="' + (W - 6) + '" height="' + (H - 6) + '" rx="2" filter="url(#' + id + 'g)" opacity=".42"/>' +
      '<ellipse cx="' + f(W * r(0.6, 0.8)) + '" cy="' + f(H * r(0.3, 0.7)) + '" rx="70" ry="38" fill="url(#' + id + 's)"/>' +
      '<path class="ic-rules" d="' + rules + '"/><path class="ic-margin" d="M' + (L - 14) + " 4 V" + (H - 4) + " M" + (L - 11.5) + " 4 V" + (H - 4) + '"/>' +
      '<rect x="3" y="3" width="' + (W - 6) + '" height="' + (H - 6) + '" rx="2" fill="url(#' + id + 'v)"/>';
    return '<svg class="inkchart" viewBox="0 0 ' + W + " " + H + '" role="img" aria-label="' + esc(what) + ' a day">' +
      "<defs>" +
      '<filter id="' + id + 'g" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" seed="5"/>' +
      '<feColorMatrix values="0 0 0 0 0.33  0 0 0 0 0.22  0 0 0 0 0.11  0 0 0 0.6 0"/></filter>' +
      '<filter id="' + id + 'e" x="-2%" y="-2%" width="104%" height="104%"><feTurbulence type="fractalNoise" baseFrequency="0.06" numOctaves="2" seed="2" result="n"/>' +
      '<feDisplacementMap in="SourceGraphic" in2="n" scale="2"/></filter>' +
      '<filter id="' + id + 'r" x="-3%" y="-3%" width="106%" height="106%"><feTurbulence type="fractalNoise" baseFrequency="0.7" numOctaves="1" seed="8" result="n"/>' +
      '<feDisplacementMap in="SourceGraphic" in2="n" scale="0.7"/></filter>' +
      '<radialGradient id="' + id + 's"><stop offset="0" stop-color="#8a6a3c" stop-opacity=".14"/><stop offset="1" stop-color="#8a6a3c" stop-opacity="0"/></radialGradient>' +
      '<radialGradient id="' + id + 'v" cx="50%" cy="50%" r="75%"><stop offset=".6" stop-color="#3a2410" stop-opacity="0"/><stop offset="1" stop-color="#3a2410" stop-opacity=".35"/></radialGradient>' +
      "</defs>" + paper +
      '<g filter="url(#' + id + 'r)">' + grid + bars + avgLine + baseLine + seals + "</g>" + labels + nums + xl + hits +
      (any ? "" : '<text class="ic-empty" x="' + (L + pw / 2) + '" y="' + f(T + ph / 2 + 4) + '">nothing written yet</text>') + "</svg>";
  }

  function metric(k, v, unit, sub) {
    return '<div class="metric"><div class="k">' + esc(k) + '</div><div class="v">' + v + (unit ? '<span class="u">' + esc(unit) + "</span>" : "") + "</div>" +
      (sub ? '<div class="s">' + esc(sub) + "</div>" : "") + "</div>";
  }

  // Which deck is in front: the one studied last, unless there is nothing left to do there today.
  function lead() {
    var c = G.camp, siege = c.phase === "siege", k = c.counts || {}, st = c.studies || {};
    var langOpen = siege ? !c.siege.started || c.siege.today < c.siege.cap : (k.new || 0) + (k.learning || 0) + (k.review || 0) > 0;
    if (!st.deck) return "language";
    if (c.first === "studies") return studiesTotal() || !langOpen ? "studies" : "language";
    return langOpen || !studiesTotal() ? "language" : "studies";
  }

  // ---------- what comes up on the shelf (D118): stars and topics; the choosing itself is in shelf.py ----------
  function starRow(n) { return n ? new Array(n + 1).join("★") : "no stars"; }
  /** The choice in a few words, for the shelf's lines at camp and the header of a card. */
  function pickedLabel() {
    var f = ((G.camp || {}).studies || {}).filter || {};
    if (!f.active) return "";
    var t = f.topics || [], out = [];
    if ((f.stars || []).length) out.push(f.stars.map(starRow).join(" "));
    if (t.length) out.push(t.length === 1 ? t[0] : t.length + " topics");
    if (f.first) out.push(out.length ? "most stars first" : "★★★ first");
    return out.join(" · ");
  }
  function pickRow(f, k) { // one row of Plan today
    if (f.filtered) {
      return '<div class="plan-warn"><p><b>This is a filtered deck.</b> Anki takes each card out of it once it’s done and sends it back to its own deck, so tomorrow’s reviews never show up here. ' +
        (f.home ? "Study <b>" + esc(f.home) + "</b> itself and choose by stars here instead: nothing gets lost that way.</p>" + btn("Study " + esc(f.home) + " instead", "", "primary", "studies-home") : "Choose the deck its cards come from in the list above, then pick stars here.</p>") + "</div>";
    }
    var away = f.away || [], ranks = f.ranks || [], names = f.names || [], html = "";
    if (away.length) {
      var n = away.reduce(function (a, d) { return a + d.cards; }, 0);
      html += '<div class="plan-warn"><p><b>' + fmt(n) + " card" + (n === 1 ? " of this deck is" : "s of this deck are") + "</b> away in " + (away.length === 1 ? "the filtered deck “" + esc(away[0].name) + "”" : away.length + " filtered decks") + " and can’t come up here.</p>" + btn("Bring them home", "", "", "studies-home") + "</div>";
    }
    function chip(kind, v, label, count, on) { return '<button class="plan-chip pick' + (on ? " on" : "") + (count === 0 ? " none" : "") + '" data-action="pick" data-k="' + kind + '" data-v="' + esc(String(v)) + '">' + label + (count == null ? "" : "<i>" + fmt(count) + "</i>") + "</button>"; }
    if (ranks.length) {
      html += '<div class="plan-row"><span class="plan-k">Stars</span><div class="plan-chips">' + chip("stars", "", "All", null, !f.stars.length) + ranks.map(function (r) { return chip("stars", r.stars, r.stars ? '<span class="stars">' + starRow(r.stars) + "</span>" : "none", r.new, f.stars.indexOf(r.stars) >= 0); }).join("") +
        '<span class="plan-gap"></span>' + chip("first", f.first ? "0" : "1", "Most stars first", null, f.first) + "</div></div>";
    }
    if (names.length) html += '<div class="plan-row top"><span class="plan-k">Topics</span><div class="plan-chips topics">' + chip("topics", "", "All", null, !f.topics.length) + names.map(function (t) { return chip("topics", t.name || "—", esc(t.name || "no topic"), t.new, f.topics.indexOf(t.name) >= 0); }).join("") + "</div></div>";
    if (!ranks.length && !names.length) return html + '<p class="muted small">This deck has no star ratings, topics or subdecks to choose by.</p>';
    return html + '<p class="muted small">The numbers are new cards you haven’t met. The choice is about new cards only: <b>whatever you’ve already studied comes back on its day</b>, even if it’s outside the choice (those come last' + (f.outside ? "; today " + fmt(f.outside) : "") + "). No card leaves its deck.</p>";
  }
  function pick(kind, v) {
    var f = (G.camp.studies || {}).filter || {}, args = {}, all = kind === "stars" ? f.ranks.map(function (r) { return r.stars; }) : (f.names || []).map(function (t) { return t.name; });
    if (kind === "first") args.first = v === "1";
    else if (v === "") args[kind] = [];
    else {
      var val = kind === "stars" ? Number(v) : v === "—" ? "" : v, now = f[kind].slice(), at = now.indexOf(val);
      if (at >= 0) now.splice(at, 1); else now.push(val);
      args[kind] = now.length === all.length ? [] : now; // all of them is the same as no choice
    }
    G.picked = true;
    var box = $("#overlay .plan"), top = box ? box.scrollTop : 0;
    sfx("click");
    Bridge.call("studies.plan", args).then(function (res) { G.camp.studies = res.studies; openStudiesPlan(); box = $("#overlay .plan"); if (box) box.scrollTop = top; }, toastError);
  }
  function studiesHome() {
    Bridge.call("studies.home").then(function (res) {
      G.camp.studies = res.studies; G.settings = res.settings; G.picked = true;
      toast(res.count ? fmt(res.count) + " card" + (res.count === 1 ? "" : "s") + " back in " + esc(res.deck) + "." : "The shelf now holds " + esc(res.deck) + ".");
      openStudiesPlan();
    }, toastError);
  }
  /** From the middle of a sitting: the numbers may have moved since camp. */
  function planInSession() { Bridge.call("studies.plan", {}).then(function (res) { G.camp.studies = res.studies; openStudiesPlan(); }, toastError); }
  function planClosed() { // a card nobody has looked behind yet makes room for one that fits the new choice
    if (!G.picked) return; G.picked = false;
    if (G.screen === "encounter" && G.mode === "studies" && !G.busy && (G.phase === "scommit" || G.phase === "sprompt")) nextCard();
  }

  // The medic's shelf planner: what comes up, Anki's today-only limits, today's goal, answer style.
  function openStudiesPlan() {
    var st = G.camp.studies || {};
    if (!st.deck) { openSettings(); return; }
    if (!G.overlay) sfx("paper");
    var lim = st.limits || {}, k = st.counts || { new: 0, learning: 0, review: 0 }, t = st.today || {};
    var goal = Number(G.settings.studies_goal || 0), commit = G.settings.studies_commit || "think";
    function chip(key, value, label, on) {
      return '<button class="plan-chip' + (on ? " on" : "") + '" data-action="plan" data-k="' + key + '" data-v="' + esc(String(value)) + '">' + esc(label) + "</button>";
    }
    var newNow = lim.new_today, revNow = lim.review_today;
    var newRow = chip("new", "usual", "Usual (" + fmt(lim.new_usual) + ")", newNow == null) + [0, 10, 20, 30, 45, 60, 90].map(function (v) { return chip("new", v, String(v), newNow === v); }).join("") +
      '<input class="text-in num" type="number" min="0" max="9999" data-plan="new" placeholder="other" value="' + (newNow != null && [0, 10, 20, 30, 45, 60, 90].indexOf(newNow) < 0 ? newNow : "") + '">';
    var revRow = chip("review", "usual", "Usual (" + fmt(lim.review_usual) + ")", revNow == null) + [50, 100, 200, 500].map(function (v) { return chip("review", v, String(v), revNow === v); }).join("") +
      chip("review", 9999, "No limit", revNow === 9999) +
      '<input class="text-in num" type="number" min="0" max="9999" data-plan="review" placeholder="other" value="' + (revNow != null && [50, 100, 200, 500, 9999].indexOf(revNow) < 0 ? revNow : "") + '">';
    var goalRow = chip("goal", 0, "Clear the shelf", goal === 0) + [20, 30, 45, 60, 90, 120].map(function (v) { return chip("goal", v, v + " cards", goal === v); }).join("") +
      '<input class="text-in num" type="number" min="1" max="1000" data-plan="goal" placeholder="other" value="' + (goal && [20, 30, 45, 60, 90, 120].indexOf(goal) < 0 ? goal : "") + '">';
    var styleRow = chip("commit", "think", "Reveal, no typing", commit === "think") + chip("commit", "short", "Type short answers", commit === "short") + chip("commit", "type", "Write everything", commit === "type");
    openOverlay('<section class="panel dialog plan"><div class="eyebrow">The medic\'s shelf · ' + esc(st.deck) + "</div><h2>Plan today</h2>" +
      '<div class="plan-now">On the shelf now: <b>' + fmt(k.new + k.learning + k.review) + "</b> cards (" + fmt(k.new) + " new, " + fmt(k.learning) + " unsteady, " + fmt(k.review) + " held) · answered today: <b>" + fmt(t.answered || 0) + "</b></div>" +
      '<div class="plan-row"><span class="plan-k">Deck</span><div class="plan-chips">' + studyDeckSelect() +
      (lim.filtered ? '<button class="plan-chip" data-action="studies-rebuild">Rebuild</button>' : "") + "</div></div>" +
      (st.filter ? '<h3 class="cz-h">What comes up</h3>' + pickRow(st.filter) : "") +
      '<h3 class="cz-h">Cards today</h3>' +
      (lim.filtered
        ? '<p class="muted small">This is a <b>filtered deck</b>: it holds whatever its search gathered, and has no daily limits of its own. Rebuild gathers it again, the same as in Anki. To study more or fewer cards, change its search or its card limit in Anki first.</p>'
        : '<div class="plan-row"><span class="plan-k">New cards</span><div class="plan-chips">' + newRow + "</div></div>" +
          '<div class="plan-row"><span class="plan-k">Reviews</span><div class="plan-chips">' + revRow + "</div></div>" +
          '<p class="muted small">These are Anki\'s own <b>Today only</b> limits for this deck, the same setting as Deck options → Daily limits → Today only. Tomorrow the usual limits come back by themselves. Edit → Undo in Anki reverses a change.</p>') +
      '<h3 class="cz-h">Today\'s goal</h3><div class="plan-row"><span class="plan-k">Goal</span><div class="plan-chips">' + goalRow + "</div></div>" +
      '<p class="muted small">Supplies come by the crate: every 10 cards pays 10 if they were new, 5 if they were reviews. Each card pays once a day, the first time you answer it, whether you mark it Again or Good. Reaching the goal, or emptying the shelf if that comes first, pays 10 more and counts as a full day for Clarity. Stopping halfway loses nothing: today\'s count is saved, even if you close Anki.</p>' +
      '<h3 class="cz-h">Answers</h3><div class="plan-row"><span class="plan-k">Style</span><div class="plan-chips">' + styleRow + "</div></div>" +
      '<p class="muted small">Reveal: think of the answer, reveal, mark it. Type short answers: one-word answers are typed and checked. Write everything: long answers are written out first, then compared.</p>' +
      '<div class="row">' + btn("Done", "Esc", "primary", "close-overlay") + "</div></section>", function () {});
    G.overlay.onClose = function () { if ($("#overlay").hidden) planClosed(); };
  }

  function studyDeckSelect() {
    var s = G.settings, decks = (G.camp && G.camp.decks) || [];
    return '<select data-setting="studies_deck"><option value="">None</option>' + ((G.camp && G.camp.study_decks) || decks).filter(function (d) { return d !== s.deck; }).map(function (d) {
      return '<option value="' + esc(d) + '"' + (d === s.studies_deck ? " selected" : "") + ">" + esc(d) + (decks.indexOf(d) < 0 ? " (filtered)" : "") + "</option>";
    }).join("") + "</select>";
  }
  function rebuildShelf() {
    if (G.busy) return;
    G.busy = true;
    Bridge.call("studies.rebuild").then(function (res) {
      G.busy = false;
      G.camp.studies = res.studies;
      toast(res.count ? "Rebuilt: " + fmt(res.count) + " card" + (res.count === 1 ? "" : "s") + " on the shelf." : "Rebuilt: nothing matches its search right now.");
      openStudiesPlan();
    }, function (err) { G.busy = false; toastError(err); });
  }

  function planSet(key, value) {
    var args = {};
    args[key] = value;
    return Bridge.call("studies.plan", args).then(function (res) {
      G.camp.studies = res.studies;
      if (res.settings) { G.settings = res.settings; }
      openStudiesPlan();
    }, toastError);
  }

  function studiesTotal() {
    var st = (G.camp && G.camp.studies) || {};
    var k = st.counts;
    return st.deck && k ? k.new + k.learning + k.review : 0;
  }

  /** The camp is a place (camp.js); the war table is one of the things in it, brought close. Which of the two is up is G.view. */
  function atHome() { G.view = G.settings.camp_home === "table" ? "table" : "place"; if (window.Camp) Camp.home(); }
  function renderCamp(skipStory, how) {
    ambience(null); if (!G.view) atHome();
    G.screen = "camp"; G.mode = null; G.card = null; G.session = null; G.history = []; G.momentum = 0; setMomentum(); hallsEnd();
    var inPlace = G.view === "place" && Camp.can();
    if (!inPlace) setLocus("The war table");
    setProgress(null);
    var c = G.camp;
    var jb = $("#btnJournal");
    if (jb) jb.classList.toggle("has-revised", !!(c.story && (c.story.journal || []).some(function (e) { return e.revised; })));
    var siege = c.phase === "siege";
    var line = c.line || (siege && !c.siege.started ? "He has not looked up from the map yet." : "");
    var quiet = !c.line || c.line_kind === "narr";
    var studies = lead() === "studies", chest = c.chest && (c.studies || {}).deck;
    var said = speechHtml(line, quiet, c.line_kind === "jp" ? (c.line_tr || " ") : null);
    if (inPlace) Camp.open({ portrait: portraitHtml(), speech: said }, how);
    else {
      draw(Table.camp({ camp: c, studies: studies, portrait: portraitHtml(), speech: said, story: storyLetter(), places: Camp.places() }), "camp"); Table.alive();
      // every key is printed on the thing it opens; the line at the bottom is only for what lies nowhere
      setHotkeys(c.line_kind === "jp" ? [["T", "What he said"]] : []);
      if (Camp.can()) { Camp.sound(); clearTimeout(G.campWarm); G.campWarm = setTimeout(function () { if (G.screen === "camp" && G.view === "table" && !Scene.active() && !document.hidden) Camp.warm(); }, 1400); }
    }
    $("#screen").scrollTop = 0;
    if (window.Unease) Unease.start(c.clarity ? c.clarity.tier : 0, G.settings.horror_effects || "full");
    if (!skipStory) { maybeStory(); if (!G.storyPlaying) Stores.letter(); }
    if (Reflection.day != null && c.mind && Reflection.day !== c.mind.day) Reflection.stale();
    clearTimeout(G.mindWarm);
    if (G.settings.lamp_beside || G.settings.lights_after) G.mindWarm = setTimeout(function () { if (G.screen === "camp" && !Scene.active()) warmMind(); }, inPlace ? 5000 : 1500);
    if (storyReady() && !G.mapWarm) { G.mapWarm = true; setTimeout(function () { if (G.screen === "camp" && !Scene.active()) CampaignMap.warm(); else G.mapWarm = false; }, inPlace ? 9000 : 2600); }
  }

  // ---------- Reflection (D98): what reflection.js can't know ----------
  function warmMind() { return Reflection.warm().catch(function (e) { reportError(e, "reflection"); }); }
  function studyLabel() {
    var c = G.camp, k = c.counts || {};
    if (c.phase === "siege") return !c.siege.started || c.siege.today >= c.siege.cap ? "" : c.past_siege ? "Count" : "Hold the line";
    return (k.new || 0) + (k.learning || 0) + (k.review || 0) ? "Take the watch" : "";
  }
  function openMind() {
    if (!G.camp.mind || !G.camp.mind.met) { toast("No words on the water yet. Study some first."); return; }
    ambience(null); if (window.Unease) Unease.stop();
    G.screen = "mind"; G.card = null; G.mode = null; setLocus("Reflection"); setProgress(null); setHotkeys([]);
    draw('<div class="mind-screen"></div>', "mind");
    Reflection.open();
  }
  /** The word's own door and lamp beside its card. The card never waits for it, and without it the card stands in the middle. */
  function lampBeside() {
    var c = G.card, asks = ["prompt", "typo"].indexOf(G.phase) >= 0;
    // a card that asks for the word itself must not have it written on the door
    G.hall = !!(G.settings.lamp_beside && Reflection.can(c.nid) && Reflection.beside(c.nid, { secret: c.kana_only && asks, other: !!G.otherPlace })); if (!G.hall) Reflection.close();
  }

  // ---------- the halls behind the cards (D108, D109) ----------
  // dread.js decides, reflection.js shows it, halls.js and sfx.js let it be heard. None of it can hold a card up, and nothing
  // but the lamp of its own word hangs on an answer: the rest comes by a clock of its own (hallTick).
  function sec() { return performance.now() / 1000; }
  function hallsBegin() {
    var h = (G.camp || {}).halls || { seen: {}, day: 0 }, s = G.settings || {}; hallsEnd(); if (G.mode === "studies" || !window.Dread) return;
    document.body.classList.add("on-halls");
    try { // how right and wrong sound today: by lot, unlike the last two sessions
      var theme = window.Answers && s.sfx_volume !== 0 && Answers.begin({ want: s.answer_theme || "lot", before: s.answers_last || [] });
      if (theme) { s.answers_last = (s.answers_last || []).concat(theme).slice(-2); Bridge.call("settings.set", { key: "answers_last", value: s.answers_last }).catch(function () { /* it may only come again a little sooner */ }); }
    } catch (e) { /* audio is optional */ }
    Reflection.deep(h.deep); G.touched = sec(); G.rhythm = []; G.hallClock = setInterval(hallTick, 1000);
    G.dread = Dread.make({ horror: s.horror_effects || "full", tier: ((G.camp || {}).clarity || {}).tier || 0, depth: h.deep, day: h.day, seen: h.seen, door: function () { return G.hall; }, still: !!(s.reduce_motion || s.quick_mode),
      remember: function (id) { h.seen[id] = h.day; Bridge.call("halls.seen", { id: id }).catch(function () { /* it may only come again a little sooner */ }); } });
    hallMood(true);
  }
  function hallsEnd() { try { if (window.Answers) Answers.end(); } catch (e) { /* audio is optional */ } G.dread = null; clearInterval(G.hallClock); document.body.classList.remove("on-halls"); }
  /** How it stands now, for everything that shows or sounds it. */
  function hallMood(fresh) {
    if (!G.dread) return null; var m = { dread: G.dread.value, warm: (1 - Math.pow(0.8, G.momentum)) * (1 - 0.8 * G.dread.value), arc: G.dread.arc, now: fresh }; Reflection.mood(m); if (window.Halls) Halls.mood(m);
    document.body.style.setProperty("--dread", m.dread.toFixed(2)); document.body.style.setProperty("--warm", m.warm.toFixed(2)); return m;
  }
  function began(x) { if (G.dread) G.dread.began(x, sec()); }
  function hallMoment(id, wait) { if (id) Reflection.moment(id, { wait: wait, name: ((G.camp || {}).player || {}).name_jp, voice: ((G.card || {}).word_audio || [])[0], seen: began }); }
  /** Once a second behind a card: what presses comes and goes, and sometimes something is there. */
  function hallTick() {
    if (!G.dread || G.screen !== "encounter" || G.overlay || !G.card || document.visibilityState !== "visible") return;
    var asks = G.phase === "prompt" || G.phase === "typo", at = G.hall && Reflection.scene() || {}, before = G.dread.value;
    var e = G.dread.tick(sec(), { idle: sec() - G.touched, asks: asks, dark: at.dark, pane: at.pane, own: at.own, busy: at.busy || !!G.busy || !!(window.Sfx && Sfx.speaking), mute: !(window.Halls && Halls.on), typed: G.rhythm.length > 4, note: !!(window.Sfx && Sfx.lastHit && Sfx.lastHit()), voice: !!(G.phase === "right" && (G.card.word_audio || []).length && G.settings.autoplay_word_audio) });
    if (Math.abs(G.dread.value - before) > 0.004) hallMood();
    if (!e) return; if (e.kind === "moment") { hallMoment(e.id, e.id === "repeats" ? 1.5 : 0.4); return; }
    e.rhythm = G.rhythm; e.seen = began; if (window.Halls && Halls.HEARD[e.id]) { if (Halls.trace(e.id, e)) began(e.id); } else Reflection.trace(e.id, e);
  }
  /** A key or the mouse: somebody is there, and looks. It only listens. */
  function looked(e) {
    if (!G.dread) return; var t = sec(); if (e.type === "keydown") { if (e.repeat) return; if (e.key.length === 1 && !e.ctrlKey && !e.metaKey && e.target && e.target.id === "answer") { if (t - (G.typedAt || 0) > 2.5) G.rhythm = []; else G.rhythm.push((t - G.typedAt) * 1000); G.typedAt = t; if (G.rhythm.length > 16) G.rhythm.shift(); } }
    else if (Math.abs(e.movementX) + Math.abs(e.movementY) < 3) return;
    G.touched = t; Reflection.flinch();
  }
  window.addEventListener("keydown", looked, { capture: true, passive: true }); window.addEventListener("pointermove", looked, { capture: true, passive: true });
  /** The theme of this session says it (answers.js), if it can. */
  function answered(what, a, b) { try { return !!(window.Answers && Answers[what](a, b)); } catch (e) { return false; } }
  function hallRight() { // relief: the light runs, what pressed lets go
    flash("warm"); if (!answered("right", G.momentum)) sfx("hit", G.momentum); var r = G.dread && G.dread.right(G.momentum, sec()), m = hallMood(); if (m && window.Halls) { Halls.ease(m); if (r.eased) Halls.release(); }
    Reflection.show(true, false, r || {}); autoplay();
  }
  function hallMiss(held) {
    var d = G.dread && G.dread.miss({ guess: !!(G.check && G.check.typed), card: G.card.cid }, sec()); flash("dim"); hallMood();
    if (!answered("wrong", held, G.mode === "siege")) sfx(held ? "guard" : G.mode === "siege" ? "fall" : "miss"); Reflection.show(false, G.mode === "siege" && G.card.kind === "review", d || {}); autoplay();
  }
  /** The end of a sitting: the lights of the kanji that were answered, then the summary. */
  function sessionEnd(res) {
    hallsEnd();
    var s = G.session || {};
    if (window.Study && G.mode === "studies" && !res.fell && s.answered && res.place && res.place.p >= 1 && !G.settings.quick_mode && Study.finish(res.place)) { // the day is done: first the place alone, as it has become
      G.screen = "shelf"; G.card = null; G.shelfEnd = { res: res, at: performance.now() }; setProgress(null); setHotkeys([]); setLocus("The medic's shelf"); sfx("close"); s.closed = true;
      draw('<div class="sh-end" data-action="shelf-on"><p>' + (res.bonus || !(res.today || {}).goal ? "The shelf is clear for today" : "Today’s goal is reached") + "</p><span>Any key goes on</span></div>", "shelf:end"); ambience("tent"); return;
    }
    if (G.settings.lights_after && !G.settings.quick_mode && s.answered && Reflection.lights(function () { renderDebrief(res); })) {
      ambience(null); if (window.Unease) Unease.stop();
      G.screen = "lights"; G.card = null; setProgress(null); setHotkeys([]);
      draw('<div class="mind-screen"></div>', "lights");
    } else renderDebrief(res);
  }

  function shelfOn(e) {
    if (e && (e.ctrlKey || e.metaKey) && (e.key === "z" || e.key === "Z")) { e.preventDefault(); undo(); return; }
    if (e && (/^(Control|Shift|Alt|AltGraph|Meta|CapsLock)$/.test(e.key) || e.ctrlKey || e.metaKey || e.altKey)) return;
    if (e) { e.preventDefault(); e.stopPropagation(); } var end = G.shelfEnd; if (!end || performance.now() - end.at < 500) return; // not with the key that answered the last card
    G.shelfEnd = null; renderDebrief(end.res);
  }

  function campPrimary() {
    if (lead() === "studies") { if (studiesTotal()) startSession("studies"); } else startLanguage();
  }
  function startLanguage() {
    var c = G.camp;
    if (c.phase === "siege") {
      if (!c.siege.started) openSiegeIntro();
      else if (c.siege.today < c.siege.cap) startSession("siege");
    } else {
      var k = c.counts || {};
      if ((k.new || 0) + (k.learning || 0) + (k.review || 0) > 0) startSession("contract");
    }
  }

  // ---------- sessions ----------
  function startSession(mode) {
    G.mode = mode;
    G.session = { answered: 0, right: 0, checked: 0, again: 0, good: 0, met: 0, kept: 0, lost: 0, typos: 0, overrides: 0, timeMs: 0, bestMomentum: 0, slipped: [] };
    G.history = [];
    G.momentum = 0; setMomentum(); G.hall = false; hallsBegin();
    if (mode === "studies") sfx("book");
    clearTimeout(G.mindWarm); Reflection.forget();
    nextCard(); // before the water is asked for: Python answers in turn, and a card never waits
    if (mode !== "studies" && (G.settings.lamp_beside || G.settings.lights_after)) warmMind();
  }

  function nextCard() {
    G.busy = true;
    return Bridge.call(G.mode + ".next").then(function (res) {
      G.busy = false;
      if (window.Study && G.mode === "studies" && res.place) { var held = G.history[G.history.length - 1]; if (!res.done) Study.enter(res.place, !!held && held.rating === "good"); }
      if (res.done) { sessionEnd(res); return; }
      G.card = res.card;
      G.status = res.status || null;
      G.counts = res.counts || null;
      G.check = null; G.kin = null; G.shielded = false; G.flashed = "";
      G.commitText = "";
      if (G.mode === "studies") G.phase = G.card.check === "typed" && (G.settings.studies_commit || "think") !== "think" ? "sprompt" : "scommit";
      if (G.mode === "studies" && res.today) G.studiesToday = res.today;
      else G.phase = G.mode === "contract" && G.card.kind === "new" ? "dossier" : "prompt";
      G.shownAt = performance.now();
      G.cardKey = G.card.cid + "." + Math.round(G.shownAt);
      if (window.Answers) Answers.settle();
      $("#screen").scrollTop = 0; // a long card before this one may have been read to its end
      var on = G.dread && G.phase === "prompt" ? G.dread.next(sec()) : {}; G.otherPlace = !!on.other;
      hallMood(); renderEncounter(); if (on.moment) hallMoment(on.moment, 1.2 + Math.random() * 3);
      if (G.phase === "dossier") autoplay();
    }, function (err) { G.busy = false; toastError(err); reloadCamp(); });
  }

  function badgeFor(c) {
    if (c.leech) return ["elite", "Frayed"];
    if (c.kind === "new") return ["recruit", G.mode === "studies" ? "New card" : "New word"];
    if (c.kind === "learning" || c.kind === "relearning") return ["skirmisher", "Unsteady"];
    return ["soldier", "Held"];
  }

  function updateProgress() {
    if (G.mode === "siege" && G.status) {
      var done = G.status.today;
      setProgress(done, G.status.cap, fmt(done) + " / " + fmt(G.status.cap) + " today");
    } else if (G.counts) {
      var left = G.counts.new + G.counts.learning + G.counts.review;
      var answered = G.session ? G.session.answered : 0;
      setProgress(answered, answered + left, fmt(answered) + " done · " + fmt(left) + " left");
    }
  }

  function wordRuby(c) {
    if (c.word_furigana) return c.word_furigana;
    return "<ruby>" + esc(c.word) + "<rt>" + esc(c.readings[0] || "") + "</rt></ruby>";
  }

  function revealHtml(c) {
    var audio = '<div class="audio-row">' +
      (c.word_audio.length ? '<button class="audio-btn" data-action="play-word"><svg><use href="#i-sound"/></svg>Word ' + kbd("A") + "</button>" : "") +
      (c.sentence_audio.length ? '<button class="audio-btn" data-action="play-sentence"><svg><use href="#i-sound"/></svg>Sentence ' + kbd("Shift+A") + "</button>" : "") +
      "</div>";
    return '<div class="reveal">' +
      '<div class="meaning">' + c.meaning + "</div>" +
      (c.caution ? '<div class="caution">' + esc(c.caution) + "</div>" : "") +
      (c.sentence_furigana ? '<div class="sentence jp" lang="ja">' + c.sentence_furigana + "</div>" : "") +
      (c.sentence_english ? '<div class="translation">' + c.sentence_english + "</div>" : "") +
      audio + "</div>";
  }

  function plateHtml() {
    var c = G.card, ph = G.phase, ck = G.check || {};
    var promptLike = ph === "prompt" || ph === "typo";
    var answered = ph === "reveal" || ph === "wrong" || ph === "final";
    var head;
    if (c.kana_only && ph !== "dossier") {
      head = answered
        ? '<div class="word jp small" lang="ja">' + esc(c.word) + "</div>" + (c.pos ? '<div class="pos">' + esc(c.pos) + "</div>" : "")
        : '<div class="word kana-only-prompt">' + c.meaning + "</div>" +
          (c.pos ? '<div class="pos">' + esc(c.pos) + "</div>" : "") +
          (c.sentence_clozed ? '<div class="context" lang="ja">' + c.sentence_clozed + "</div>" : "");
    } else {
      head = (ph === "dossier" ? '<div class="dossier-tag">A new word · take it into your keeping</div>' : "") +
        '<div class="word jp' + (answered ? " small" : "") + '" lang="ja">' + (answered || ph === "dossier" ? wordRuby(c) : esc(c.word)) + "</div>" +
        (c.pos ? '<div class="pos">' + esc(c.pos) + "</div>" : "") +
        (promptLike && G.settings.context_on_prompt && c.sentence ? '<div class="context" lang="ja">' + c.sentence + "</div>" : "");
    }
    var input = "";
    if (promptLike) {
      input = '<div class="answer-wrap"><input id="answer" class="answer" lang="ja" autocomplete="off" spellcheck="false" ' +
        (ph === "prompt" ? "" : "disabled ") + 'value="' + esc(ph === "prompt" ? "" : ck.typed || "") + '" placeholder="' +
        (c.kana_only ? "the missing word, in kana" : "reading — type in romaji") + '"></div>' +
        '<div class="hint" id="hint">' + (ph === "prompt" ? "Enter to answer · Shift+Enter if you don't know it" : "") + "</div>";
    }
    var typed = ck.typed ? '<span class="typed ' + (ph === "wrong" ? "bad" : "good") + '" lang="ja">' + esc(ck.typed) + "</span>" : "";
    var verdict = "";
    if (ph === "typo") verdict = '<div class="verdict warn">One slip from <span class="jp">' + esc(ck.closest) + "</span>. A slip of the tongue?</div>";
    if (ph === "wrong") verdict = '<div class="verdict bad">' + typed + "Lost. " + 'The reading is <span class="jp">' + esc(c.readings.join("・")) + "</span></div>" + shieldLine() + Stores.kinHtml();
    if (ph === "reveal" || ph === "final") {
      var note = ck.typo ? "Held · a slip of the tongue" : ck.override ? "Held · another valid reading" : "Held" + (G.momentum >= 3 ? " · " + G.momentum + " in a row" : "");
      verdict = '<div class="verdict ' + (ck.typo || ck.override ? "warn" : "good") + '">' + typed + esc(note) + "</div>";
    }
    var reveal = ph === "dossier" || answered ? revealHtml(c) : "";
    return head + input + verdict + reveal + (answered || ph === "dossier" ? Stores.pinHtml(c) : "");
  }
  function shieldLine() { return G.shielded ? '<div class="shield-line">' + Stores.icon("shield", 40) + "The shield takes it. Your streak of " + G.momentum + " holds.</div>" : ""; }
  function pinHint() { return Stores.canPin() && ["wrong", "reveal", "final", "swrong", "sright", "scompare"].indexOf(G.phase) >= 0 ? (G.card.pin ? "N change the note · " : "N pin a note · ") : ""; }

  function actionsHtml() {
    var ph = G.phase, siege = G.mode === "siege";
    switch (ph) {
      case "dossier": return btn("I already know it", "T", "ghost", "test-now") + btn("Take it", "Enter", "primary", "learn");
      case "prompt": return btn("Don't know", "Shift+Enter", "ghost", "dont-know") + btn("Answer", "Enter", "primary", "submit");
      case "typo": return btn("Another valid reading", "V", "ghost", "override") + btn("No, I didn't know it", "Enter", "bad", "not-typo") + btn("Yes, a slip", "T", "primary", "typo");
      case "wrong": return btn("My reading is also valid", "V", "ghost", "override") + btn("Lost — continue", "Enter", "primary", "continue-wrong");
      case "reveal": return btn("Didn't know the meaning", "1", "bad", "meaning-no") + btn("I know what it means — hold", "Enter", "primary", "meaning-yes");
      case "final": return btn("Held — continue", "Enter", "primary", "continue-right");
    }
    return "";
  }

  function renderEncounter() {
    G.screen = "encounter";
    ambience(G.mode === "studies" ? "tent" : "halls");
    if (window.Unease) Unease.stop();
    if (G.mode === "studies") { Reflection.close(); renderStudy(); return; }
    lampBeside();
    var c = G.card, b = badgeFor(c);
    setLocus(G.mode === "siege" ? (G.camp.past_siege ? "The unfinished count" : "The Siege") : "The watch");
    updateProgress();
    var meta = [];
    if (c.lapses) meta.push("slipped " + c.lapses + "×");
    if (c.kana_only) meta.push("kana word");
    var right = G.mode === "siege" && G.status
      ? fmt(G.status.remaining) + " unaccounted for"
      : G.counts ? "New " + G.counts.new + " · Unsteady " + G.counts.learning + " · Held " + G.counts.review : "";
    draw('<div class="encounter">' +
      '<div class="enc-head"><span class="badge ' + b[0] + '">' + b[1] + "</span><span>" + esc(meta.join(" · ")) + "</span>" +
      (c.flag === 1 ? '<span class="flagged">● flagged</span>' : "") + '<span class="spacer"></span><span>' + esc(right) + "</span></div>" +
      '<section class="panel plate' + (c.leech ? " elite" : "") + (G.flashed ? " " + G.flashed : "") + '" id="plate">' + plateHtml() + "</section>" +
      '<div class="actions">' + actionsHtml() + "</div>" +
      '<div class="enc-foot"><span>' + (G.mode === "siege" ? "Held " + G.session.kept + " · Lost " + G.session.lost : "Held " + G.session.good + " · Lost " + G.session.again) +
      "</span><span>" + (G.history.length ? "Ctrl+Z undo · " : "") + pinHint() + "E edit · B bury · S suspend · F flag</span></div></div>", "encounter:" + G.cardKey);
    setHotkeys([["Esc", "Pause"]]);
    var input = $("#answer");
    if (input && G.phase === "prompt") {
      if (window.wanakana && !input.bound) { wanakana.bind(input, { IMEMode: true }); input.bound = true; }
      input.focus();
    }
  }

  function flash(cls) {
    var p = $("#plate");
    if (!p) return;
    p.classList.remove("hit", "miss", "warm", "dim");
    void p.offsetWidth;
    p.classList.add(cls); G.flashed = cls; // drawn again under the same card, it must not lose it
  }

  function hint(text) { var h = $("#hint"); if (h) h.textContent = text; }

  // ---------- answering ----------
  function submit() {
    var input = $("#answer");
    if (!input) return;
    var res = Checker.check(input.value, G.card.readings, G.card.alt_readings);
    if (res.verdict === "empty") { hint("Type the reading first · Shift+Enter if you don't know it"); return; }
    if (res.verdict === "kanji") { hint("Type the reading in kana, not kanji"); return; }
    G.check = res;
    if (res.verdict === "right") {
      G.momentum += 1; setMomentum();
      G.phase = G.card.kana_only ? "final" : "reveal";
      renderEncounter(); hallRight();
    } else if (res.verdict === "typo") {
      G.phase = "typo"; renderEncounter(); sfx("click");
    } else {
      markWrong();
    }
  }

  /** A lost reading ends the streak, unless there is a shield to take it. The card is lost all the same. */
  function breakStreak() {
    G.shielded = G.momentum >= 5 && (((G.camp.stores || {}).pack || {}).satchel || {}).shield > 0;
    if (!G.shielded) { G.momentum = 0; setMomentum(); }
    return G.shielded;
  }
  function markWrong() {
    var held = breakStreak();
    G.phase = "wrong"; renderEncounter(); hallMiss(held);
    Stores.kinAsk();
  }

  function dontKnow() { G.check = { verdict: "wrong", typed: "" }; markWrong(); }

  function acceptTypo() {
    G.check.typo = true;
    G.phase = G.card.kana_only ? "final" : "reveal";
    renderEncounter(); hallRight();
  }

  function acceptOverride() {
    if (!G.check || !G.check.typed) { toast("There is nothing typed to accept."); return; }
    G.check.override = true;
    G.phase = G.card.kana_only ? "final" : "reveal";
    renderEncounter(); sfx("click"); if (G.dread) { G.dread.undo(); hallMood(); } Reflection.show(true, false, G.dread ? { reach: 1 } : {}); // the miss is taken back, and so is what it did
    toast("Accepted. <span class='jp'>" + esc(G.check.typed) + "</span> now counts as a reading for this word.");
  }

  function finish(rating, opts) {
    if (G.busy || !G.card) return;
    opts = opts || {};
    var ck = G.check || {};
    var readingRight = ck.verdict === "right" || !!ck.typo || !!ck.override;
    var meta = {
      reading_right: readingRight && !opts.dossier,
      typo: !!ck.typo,
      override: !!ck.override,
      accept_reading: ck.override ? ck.typed : "",
      dossier: !!opts.dossier,
      nid: G.card.nid,
      time_ms: Math.round(performance.now() - G.shownAt),
      momentum: G.momentum,
      shield: rating === "again" && !!G.shielded,
    };
    var studies = G.mode === "studies", lost = rating === "again" && !opts.dossier ? G.card : null;
    if (studies) { meta.nid = G.card.cid; meta.checked = G.card.check === "typed"; }
    if (studies && rating === "again" && window.Study) Study.missed();
    var call = G.mode === "siege"
      ? Bridge.call("siege.answer", { cid: G.card.cid, outcome: rating === "good" ? "keep" : "lost", meta: meta })
      : Bridge.call(studies ? "studies.answer" : "contract.answer", { cid: G.card.cid, rating: rating, meta: meta });
    G.busy = true;
    call.then(function (res) {
      G.busy = false;
      var s = G.session;
      s.answered += 1; s.timeMs += meta.time_ms;
      if (meta.reading_right) s.right += 1;
      if (rating === "good") { s.good += 1; s.kept += G.mode === "siege" ? 1 : 0; } else { s.again += 1; s.lost += G.mode === "siege" ? 1 : 0; }
      if (opts.dossier) { s.again -= 1; s.met += 1; } // introduced, not lost
      if (lost && !s.slipped.some(function (x) { return x.cid === lost.cid; })) s.slipped.push(lost);
      if (ck.typo) s.typos += 1;
      if (ck.override) s.overrides += 1;
      s.bestMomentum = Math.max(s.bestMomentum, G.momentum);
      if (studies && meta.checked) s.checked += 1;
      G.history.push({ rating: rating, reading_right: meta.reading_right, typo: !!ck.typo, override: !!ck.override, time: meta.time_ms, studies: studies, checked: !!meta.checked, dossier: !!opts.dossier, lost: lost && lost.cid });
      if (!studies && res) {
        if (res.lang_today) G.langToday = res.lang_today;
        if (res.paid) {
          G.supplies += res.paid; setSupplies();
          s.paid = (s.paid || 0) + res.paid;
          var bundle = payLine(res, "A crate of supplies");
          toast(bundle.text, 2200);
          sfx(bundle.sound || "charge");
        }
      }
      if (studies && res) {
        if (res.today) G.studiesToday = res.today;
        if (res.paid) {
          G.supplies += res.paid; setSupplies();
          s.paid = (s.paid || 0) + res.paid;
          G.history[G.history.length - 1].paid = res.paid;
          var crate = payLine(res, res.goal ? "Today's goal reached" : "A crate of supplies");
          toast(crate.text, 2600);
          sfx(crate.sound || "crate");
        }
      }
      if (res && res.pack) Stores.hud(res.pack);
      if (res && res.line) toastLine(res.line);
      if (res) Reflection.answered(res.light);
      nextCard();
    }, function (err) {
      // whatever went wrong, never leave the player on a card that can't be answered: show what Anki has next
      G.busy = false; toastError(err); nextCard();
    });
  }

  // What an answer brought: its crate, and what the stall's things added (D86).
  var EXTRA = { sledge: "on the sledge", tea: "after the tea", pot: "from the warm pot", baskets: "for both baskets", whetstone: "for a frayed card", candle: "The candle is out", order: "The order is done" };
  function payLine(res, what) {
    var extras = res.extras || [], more = extras.reduce(function (a, e) { return a + e.n; }, 0), base = res.paid - more;
    var parts = base > 0 ? [what + ": +" + base] : [];
    extras.forEach(function (e) { parts.push(e.k === "candle" || e.k === "order" ? EXTRA[e.k] + ": +" + e.n : "+" + e.n + " " + EXTRA[e.k]); });
    var kinds = extras.map(function (e) { return e.k; });
    return { text: parts.join(" · "), sound: kinds.indexOf("order") >= 0 ? "seal" : kinds.indexOf("candle") >= 0 ? "snuff" : base > 0 ? "" : "coin" };
  }

  // ---------- card tools ----------
  function undo() {
    if (G.busy || !G.history.length) { toast("Nothing to undo."); return; }
    G.busy = true;
    Bridge.call("undo").then(function (res) {
      G.busy = false;
      var h = G.history.pop(), s = G.session;
      s.answered -= 1; s.timeMs -= h.time;
      if (h.reading_right) s.right -= 1;
      if (h.rating === "good") { s.good -= 1; if (G.mode === "siege") s.kept -= 1; } else { s.again -= 1; if (G.mode === "siege") s.lost -= 1; }
      if (h.dossier) { s.again += 1; s.met -= 1; }
      if (h.typo) s.typos -= 1;
      if (h.override) s.overrides -= 1;
      if (h.checked) s.checked -= 1;
      if (h.lost) s.slipped = s.slipped.filter(function (x) { return x.cid !== h.lost; });
      if (res && res.pack) Stores.hud(res.pack);
      var refund = res && res.refund != null ? res.refund : (h.studies ? 0 : 1);
      if (refund) { G.supplies = Math.max(0, G.supplies - refund); setSupplies(); }
      if (refund) G.session.paid = Math.max(0, (G.session.paid || 0) - refund);
      if (res && res.today) G.studiesToday = res.today;
      if (res) Reflection.undone(res.light);
      if (G.dread) G.dread.undo();
      G.history = []; // one step back, like Anki's own reviewer: the game only takes back the latest answer
      toast("Undone. That card is back.");
      nextCard();
    }, function (err) { G.busy = false; toastError(err); });
  }

  function cardTool(cmd, message, advance) {
    if (G.busy || !G.card) return;
    G.busy = true;
    Bridge.call(cmd, { cid: G.card.cid }).then(function (res) {
      G.busy = false;
      G.history = []; // Anki's undo now points at this action, not at an answer
      if (cmd === "card.flag") { G.card.flag = res.flag; renderEncounter(); toast(res.flag ? "Flagged." : "Flag removed."); return; }
      if (message) toast(message);
      if (advance) nextCard();
    }, function (err) { G.busy = false; toastError(err); });
  }

  function editCard() {
    if (!G.card) return;
    G.pendingRefresh = true;
    Bridge.call("card.edit", { cid: G.card.cid }).catch(toastError);
  }

  function refreshCard() {
    G.pendingRefresh = false;
    if (G.screen !== "encounter" || !G.card) return;
    Bridge.call("card.refresh").then(function (res) {
      if (res && res.card) { G.card = res.card; renderEncounter(); }
    }, toastError);
  }

  // ---------- debrief ----------
  function renderDebrief(res) {
    ambience(null);
    G.screen = "debrief";
    if (window.Unease) Unease.stop();
    if (G.mode === "studies") { renderStudyDebrief(res); return; }
    var s = G.session || { answered: 0 };
    if (res.broken) sfx("charge", true); else if (s.answered && !res.fell) sfx("complete");
    setProgress(null);
    var siege = G.mode === "siege";
    setLocus(res.fell ? "Fallen back" : siege ? (res.broken ? "The siege is broken" : "End of the day's share") : "End of the watch");
    var lines = res.lines || (res.line ? [res.line] : []);
    var speech = lines.length ? lines : "…"; // plain text: the panel escapes it
    var st = res.status || {};
    var grid = metric("Answered", fmt(s.answered)) +
      metric("Readings right", pct(s.right, s.answered)) +
      metric("Time", mins(s.timeMs)) +
      (siege ? metric("Held", fmt(s.kept)) + metric("Lost", fmt(s.lost)) + metric("Unaccounted for", fmt(st.remaining))
             : metric("Held", fmt(s.good)) + metric("Lost", fmt(s.again)) + (s.met ? metric("Met for the first time", fmt(s.met)) : metric("Best momentum", fmt(s.bestMomentum))));
    var extra = res.waiting ? '<div class="facts">' + esc(res.waiting) + "</div>" : "";
    if (siege && !res.broken && st.remaining) extra += '<div class="facts">About <b>' + fmt(st.days_left) + "</b> more day" + (st.days_left === 1 ? "" : "s") + " at <b>" + fmt(st.cap) + "</b> a day.</div>";
    if (!siege && res.later) extra = '<div class="facts"><b>' + fmt(res.later) + "</b> unsteady word" + (res.later === 1 ? "" : "s") + " need you again later today. Open the camp again then.</div>";
    if (s.typos || s.overrides) extra += '<div class="facts">Slips accepted: <b>' + s.typos + "</b> · Readings you added: <b>" + s.overrides + "</b></div>";
    var wb = res.watch_bonus || 0;
    if (wb) { G.supplies += wb; setSupplies(); }
    var dl = res.day_ledger || {};
    extra += '<div class="facts">Supplies today: <b>' + fmt(dl.supplies_earned || 0) + "</b>" +
      (dl.bundles ? " · " + fmt(dl.bundles) + " crate" + (dl.bundles === 1 ? "" : "s") : "") +
      (wb ? " · <b>+" + wb + "</b> for finishing the " + (siege ? "day's share" : "watch") : "") +
      (res.siege_bonus ? " · <b>+" + res.siege_bonus + "</b> for " + (G.camp.past_siege ? "finishing the count" : "breaking the Siege") : "") + "</div>";
    if (res.siege_bonus) { G.supplies += res.siege_bonus; setSupplies(); }
    report(speech, siege ? (G.camp.past_siege ? "The unfinished count" : "The Siege") : "The watch",
      res.fell ? "Enough for now" : siege ? (G.camp.past_siege ? (res.broken ? "The book balances" : "Counted for today") : (res.broken ? "The siege is broken" : "The wall holds")) : "Watch done", grid, extra);
    G.card = null;
  }
  function report(speech, eyebrow, title, grid, facts) {
    draw(Table.report({ portrait: portraitHtml(), speech: speechHtml(speech, false), story: storyLetter(), eyebrow: eyebrow, title: title, grid: grid, facts: facts, row: debriefRow() }), "report:" + Math.round(performance.now())); Table.alive();
  }
  // The last answer can still be taken back from the summary, like any other.
  function debriefRow() {
    var can = G.history.length > 0;
    setHotkeys([]);
    var slipped = ((G.session || {}).slipped || []).length;
    return '<div class="row">' + btn("Back to camp", "Enter", "primary", "to-camp") + (slipped && (G.camp.stores || {}).board ? btn("What slipped · " + slipped, "W", "", "board") : "") + (can ? btn("Undo the last answer", "Ctrl+Z", "ghost", "undo") : "") + "</div>";
  }

  function fallBack() {
    closeOverlay();
    if (G.screen !== "encounter") return;
    Bridge.call("fell_back").then(function (res) {
      sessionEnd({ line: res.line, status: res.status || G.status, later: 0, today: res.today, day_ledger: res.day_ledger, fell: true });
    }, toastError);
  }


  // ---------- studies mode ----------
  var STOP = {};
  ("about above after again against because before being below between could during every their there these those through " +
   "under which while where would should other another however into than then them they this that with from have were what " +
   "when your yours also such more most some only very just over each both same many much less").split(" ").forEach(function (w) { STOP[w] = 1; });

  function stems(textValue) {
    var out = {};
    (Checker.normText(textValue).match(/[\p{L}\p{N}]{5,}/gu) || []).forEach(function (w) { if (!STOP[w]) out[w.slice(0, 5)] = 1; });
    return out;
  }

  function markTerms(root, otherText) {
    if (!root || !otherText) return 0;
    var wanted = stems(otherText), count = 0;
    if (!Object.keys(wanted).length) return 0;
    var walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT), nodes = [], n;
    while ((n = walker.nextNode())) nodes.push(n);
    nodes.forEach(function (node) {
      var textValue = node.nodeValue, re = /[\p{L}\p{N}'’-]{5,}/gu, m, last = 0, frag = null;
      while ((m = re.exec(textValue))) {
        var key = Checker.normText(m[0]).replace(/[^\p{L}\p{N}]/gu, "").slice(0, 5);
        if (!wanted[key] || STOP[Checker.normText(m[0])]) continue;
        frag = frag || document.createDocumentFragment();
        frag.appendChild(document.createTextNode(textValue.slice(last, m.index)));
        var mark = document.createElement("mark");
        mark.className = "term"; mark.textContent = m[0];
        frag.appendChild(mark); count++;
        last = m.index + m[0].length;
      }
      if (frag) { frag.appendChild(document.createTextNode(textValue.slice(last))); node.parentNode.replaceChild(frag, node); }
    });
    return count;
  }

  function plainLen(html) { return String(html || "").replace(/<[^>]+>/g, "").replace(/&[a-z]+;/g, " ").length; }

  /** o: what the place it lies in does with it (shelf_page.js): stars drawn there, the field they came from left out, the labels on a tab of their own. */
  function studyFront(c, o) {
    o = o || {};
    var parts = c.prompt_parts && c.prompt_parts.length ? c.prompt_parts : [{ role: "question", html: c.prompt, field: "" }];
    var labels = o.tab ? [] : parts.filter(function (p) { return p.role === "label" && p.field !== o.hide; });
    var badges = parts.filter(function (p) { return p.role === "badge" && p.field !== o.hide; });
    var qs = parts.filter(function (p) { return p.role === "question"; });
    if (!qs.length) qs = [{ html: c.prompt }];
    var meta = labels.length || badges.length || o.stars || o.said
      ? '<div class="sq-meta">' + labels.map(function (p) { return '<span class="sq-label" title="' + esc(p.field) + '">' + p.html + "</span>"; }).join('<span class="sq-sep">/</span>') +
        '<span class="spacer"></span>' + badges.map(function (p) { return '<span class="sq-badge" title="' + esc(p.field) + '">' + p.html + "</span>"; }).join("") + (o.stars || "") + (o.said || "") + "</div>"
      : "";
    var q = qs.map(function (p) { return p.html; }).join('<div class="sq-qsep"></div>');
    var len = plainLen(q);
    return meta + '<div class="sq-question' + (len > 180 ? " long" : len < 70 ? " short" : "") + '">' + q + "</div>" +
      (c.prompt_audio.length ? '<div class="audio-row"><button class="audio-btn" data-action="play-prompt"><svg><use href="#i-sound"/></svg>Listen</button></div>' : "");
  }

  function studyAnswerBlock(c, narrow) {
    var html = '<div class="sa-main" id="cardAnswer">' + c.answer + "</div>"; // one column, never split (D72)
    var extras = c.extra_parts || (c.extra ? [{ field: "", html: c.extra }] : []);
    if (extras.length) {
      html += '<div class="sa-extras">' + extras.map(function (p) {
        return '<div class="sa-extra">' + (p.field ? '<div class="sa-extra-h">' + esc(p.field) + "</div>" : "") + p.html + "</div>";
      }).join("") + "</div>";
    }
    if (c.answer_audio.length) html += '<div class="audio-row"><button class="audio-btn" data-action="play-answer"><svg><use href="#i-sound"/></svg>Answer ' + kbd("A") + "</button></div>";
    return html;
  }

  function renderStudy() {
    var c = G.card, b = badgeFor(c), ph = G.phase, ck = G.check || {};
    var style = G.settings.studies_commit || "think";
    setLocus("The medic's shelf");
    updateProgress();
    var meta = [c.card_type === "cloze" ? "cloze" : "question"];
    if (c.check === "typed" && style !== "think") meta.push("typed answer");
    if (c.lapses) meta.push("slipped " + c.lapses + "×");
    if (c.outside) meta.push("outside your choice, but due today");
    var t = G.studiesToday, picked = pickedLabel();
    var today = t ? "Today " + t.answered + (t.completed ? " · goal reached" : " · crate in " + t.to_next_crate) + (t.worked ? " · a day's work done" : " · " + (t.minutes || 0) + " of " + (t.needed || 30) + " min") : "";
    var writing = style === "type" && c.check !== "typed", most = (((G.camp || {}).studies || {}).filter || {}).ranks || [];
    var look = window.Study ? Study.look(c, most.reduce(function (a, r) { return Math.max(a, r.stars); }, 0), writing) : { cls: "", mark: "" }, tab = "";
    if (look.name === "records") { // the folder's tab says what is in it
      tab = (c.prompt_parts || []).filter(function (p) { return p.role === "label" && p.field !== look.hide; }).map(function (p) { return p.html; }).join(" / ") || esc(c.topic || String(c.deck || "").split("::").pop());
      look.tab = !!tab; tab = tab ? '<div class="sh-tab">' + tab + "</div>" : "";
    }
    var body = studyFront(c, look);
    if (ph === "sprompt" || ph === "stypo") {
      body += '<div class="answer-wrap wide"><input id="answer" class="answer study-input" autocomplete="off" spellcheck="false" ' +
        (ph === "sprompt" ? "" : "disabled ") + 'value="' + esc(ph === "sprompt" ? "" : ck.typed || "") + '" placeholder="type the answer"></div>' +
        '<div class="hint" id="hint">' + (ph === "sprompt" ? "Enter to answer · Shift+Enter if you don't know it" : "") + "</div>";
    }
    if (ph === "scommit") {
      body += writing
        ? '<textarea id="commit" class="commit" placeholder="Write your answer roughly, in your own words"></textarea><div class="hint">Ctrl+Enter to reveal</div>'
        : '<div class="hint sq-hint">Answer it in your head, then reveal</div>';
    }
    var typed = ck.typed ? '<span class="typed ' + (ph === "swrong" ? "bad" : "good") + '">' + esc(ck.typed) + "</span>" : "";
    if (ph === "stypo") body += '<div class="verdict warn">One slip from <b>' + esc(ck.closest) + "</b>. A typo?</div>";
    if (ph === "swrong") body += '<div class="verdict bad">' + typed + "Lost.</div>" + shieldLine();
    if (ph === "sright") body += '<div class="verdict ' + (ck.typo || ck.override ? "warn" : "good") + '">' + typed +
      (ck.typo ? "Held · a typo" : ck.override ? "Held · another valid answer" : "Held" + (G.momentum >= 3 ? " · " + G.momentum + " in a row" : "")) + "</div>";
    if (ph === "sright" || ph === "swrong" || ph === "scompare") body += Stores.slip(c, (t || {}).answered || 0) + Stores.pinHtml(c);
    if (ph === "sright" || ph === "swrong") body += '<div class="sa-wrap">' + studyAnswerBlock(c) + "</div>";
    if (ph === "scompare") {
      if (G.commitText) {
        body += '<div class="compare"><div class="compare-col"><div class="eyebrow">Yours</div><div class="yours" id="yours">' + esc(G.commitText).replace(/\n/g, "<br>") + "</div></div>" +
          '<div class="compare-col"><div class="eyebrow">The card</div>' + studyAnswerBlock(c, true) + "</div></div>";
      } else {
        body += '<div class="sa-wrap">' + studyAnswerBlock(c) + "</div>";
      }
    }
    var actions = {
      sprompt: btn("Don't know", "Shift+Enter", "ghost", "s-dontknow") + btn("Answer", "Enter", "primary", "s-submit"),
      stypo: btn("Another valid answer", "V", "ghost", "s-override") + btn("No, I didn't know it", "Enter", "bad", "s-nottypo") + btn("Yes, a typo", "T", "primary", "s-typo"),
      swrong: btn("My answer is also valid", "V", "ghost", "s-override") + btn("Lost — continue", "Enter", "primary", "s-again"),
      sright: btn("Held — continue", "Enter / Space", "primary", "s-good"),
      scommit: btn("Reveal", writing ? "Ctrl+Enter" : "Enter / Space", "primary", "s-reveal"),
      scompare: btn("Missed something — Again", "1", "bad", "s-again") + btn("Had it all — Good", "Enter / Space", "primary", "s-good") +
        '<span class="rule-inline">Anything partly missing counts as Again</span>',
    }[ph] || "";
    draw('<div class="encounter study' + look.cls + (/^s(right|wrong|compare)$/.test(ph) ? " open" : "") + '">' +
      '<div class="enc-head"><span class="badge ' + b[0] + '">' + b[1] + '</span><span class="eh-what">' + esc(meta.join(" · ")) + "</span>" +
      (c.flag === 1 ? '<span class="flagged">● flagged</span>' : "") + '<span class="spacer"></span><span class="eh-day">' + esc(today) + "</span>" + (t && owns("glass") ? Chest.glass(t.minutes || 0, t.needed || 30, t.worked) : "") +
      '<button class="link-btn' + (picked ? " picked" : "") + '" data-action="s-plan" title="Choose stars and topics (P)">' + (picked ? esc(picked) : "All cards") + "</button>" +
      '<button class="link-btn" data-action="s-layout" title="Choose which field is the question">Layout</button></div>' +
      '<div class="sh-card">' + tab + look.mark + '<section class="panel plate study-plate page' + (c.leech ? " elite" : "") + '" id="plate"><i class="sh-edge"></i>' + (t && owns("ribbon") ? Chest.ribbon((t.crate_size || 10) - t.to_next_crate, t.crate_size || 10) : "") + body + "</section></div>" +
      '<div class="actions study-actions">' + actions + '<button class="more-below" data-action="read-on" hidden>' + kbd("Space") + " read on</button></div>" +
      '<div class="enc-foot"><span>This sitting: held ' + G.session.good + " · lost " + G.session.again + "</span><span>" +
      (G.history.length ? "Ctrl+Z undo · " : "") + pinHint() + "P stars · L layout · E edit · B bury · S suspend · F flag · Esc pause</span></div></div>", "encounter:" + G.cardKey);
    setHotkeys([]);
    var scr = $("#screen"), bar = $(".study-actions");
    if (scr && bar) bar.classList.toggle("stuck", !look.name && scr.scrollHeight > scr.clientHeight + 4);
    var inner = scroller(); if (inner !== scr && inner.scrollHeight > inner.clientHeight + 4) $(".encounter").classList.add("long"); // more than fits: a little smaller
    showMore();
    G.phaseAt = performance.now();
    if (ph === "scompare" && G.commitText) {
      var marked = markTerms($("#cardAnswer"), G.commitText);
      markTerms($("#yours"), $("#cardAnswer") ? $("#cardAnswer").textContent : "");
      if (!marked) toast("No key terms in common with your answer.", 2200);
    }
    var focus = $("#answer") && ph === "sprompt" ? $("#answer") : $("#commit");
    if (focus) focus.focus();
  }

  // Which front field is the question, a label, a star rating, or hidden: per note type.
  function openStudyLayout() {
    var c = G.card;
    if (!c || G.mode !== "studies") return;
    var parts = c.prompt_parts || [];
    var roles = [["question", "Question"], ["label", "Label"], ["badge", "Rating"], ["hide", "Hide"]];
    var rows = parts.map(function (p) {
      return '<div class="lay-row"><div class="lay-f"><b>' + esc(p.field) + "</b><span>" + esc(String(p.html).replace(/<[^>]+>/g, " ").slice(0, 90)) + "</span></div>" +
        '<div class="plan-chips">' + roles.map(function (r) {
          return '<button class="plan-chip' + (p.role === r[0] ? " on" : "") + '" data-action="lay" data-field="' + esc(p.field) + '" data-role="' + r[0] + '">' + r[1] + "</button>";
        }).join("") + '<button class="plan-chip ghost' + (p.auto ? " on" : "") + '" data-action="lay" data-field="' + esc(p.field) + '" data-role="auto">Auto</button></div></div>';
    }).join("");
    openOverlay('<section class="panel dialog layout"><div class="eyebrow">Card layout · ' + esc(c.note_type || "") + "</div><h2>What is each field?</h2>" +
      '<p class="muted small">The question is shown large; labels sit small above it; ratings (like stars) go to the side. This applies to every card of this note type. "Auto" lets the game decide.</p>' +
      rows + '<div class="row">' + btn("Done", "Esc", "primary", "close-overlay") + "</div></section>", function () {});
  }

  function setLayout(field, role) {
    Bridge.call("studies.layout", { note_type: G.card.note_type, field: field, role: role }).then(function (res) {
      if (res.card) { G.card = res.card; }
      openStudyLayout();
      renderStudy();
    }, toastError);
  }

  function studySubmit() {
    var input = $("#answer");
    if (!input) return;
    var res = Checker.checkText(input.value, G.card.answers, G.card.alt_answers);
    if (res.verdict === "empty") { hint("Type the answer first · Shift+Enter if you don't know it"); return; }
    G.check = res;
    if (res.verdict === "right") {
      G.momentum += 1; setMomentum();
      G.phase = "sright"; renderEncounter(); flash("hit"); sfx("heal", G.momentum);
    } else if (res.verdict === "typo") {
      G.phase = "stypo"; renderEncounter(); sfx("click");
    } else {
      studyMarkWrong();
    }
  }
  function studyMarkWrong() { if (window.Study) Study.missed(); var held = breakStreak(); G.phase = "swrong"; renderEncounter(); flash("miss"); sfx(held ? "shield" : "fizzle"); }
  function studyDontKnow() { G.check = { verdict: "wrong", typed: "" }; studyMarkWrong(); }
  function studyAcceptTypo() { G.check.typo = true; G.phase = "sright"; renderEncounter(); flash("hit"); sfx("heal", G.momentum); }
  function studyOverride() {
    if (!G.check || !G.check.typed) { toast("There is nothing typed to accept."); return; }
    G.check.override = true; G.phase = "sright"; renderEncounter(); sfx("click");
    toast("Accepted. “" + esc(G.check.typed) + "” now counts as an answer for this card.");
  }
  function studyReveal() {
    var area = $("#commit");
    G.commitText = area ? area.value.trim() : "";
    G.check = { verdict: "self", typed: "" };
    G.phase = "scompare"; renderEncounter(); sfx("reveal");
  }

  // ---------- reading long cards from the keyboard ----------
  // How much of the card is still hidden below (behind the grade buttons counts as hidden).
  /** What moves when one reads on: the page, or the answer inside the card where the card lies in a place. */
  function scroller() { return (document.body.classList.contains("on-shelf") && $("#plate .sa-wrap, #plate .compare")) || $("#screen"); }
  function below() {
    var inner = scroller(); if (inner.id !== "screen") return inner.scrollHeight - inner.scrollTop - inner.clientHeight;
    var scr = $("#screen"), end = $("#plate .sa-wrap") || $("#plate .compare"), bar = $(".actions");
    if (!scr || !end || !bar) return 0;
    return end.getBoundingClientRect().bottom - Math.min(bar.getBoundingClientRect().top + (bar.classList.contains("stuck") ? 14 : 0), scr.getBoundingClientRect().bottom);
  }
  function showMore() { var m = $(".more-below"), s = scroller(); if (m) m.hidden = !(G.phase === "scompare" || G.phase === "sright" || G.phase === "swrong") || below() < 10; if (s.id !== "screen") s.classList.toggle("more", below() > 6); }
  function readOn(dir, small) {
    var scr = scroller(), step = small ? 70 : Math.max(120, scr.clientHeight * (scr.id === "screen" ? 0.62 : 0.8));
    scr.scrollBy({ top: dir * step, behavior: small || document.body.classList.contains("reduce") || document.body.classList.contains("quick") ? "auto" : "smooth" });
  }
  // Arrows, Page Up/Down, Home and End move the page; typing in a box keeps its own arrows and Home/End.
  function scrollKey(e) {
    var k = e.key, tag = e.target && e.target.tagName, typing = tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT";
    if (e.ctrlKey || e.metaKey || e.altKey) return false;
    if (k === "PageDown" || k === "PageUp") readOn(k === "PageDown" ? 1 : -1);
    else if (typing) return false;
    else if (k === "ArrowDown" || k === "ArrowUp") readOn(k === "ArrowDown" ? 1 : -1, true);
    else if (k === "Home") scroller().scrollTop = 0;
    else if (k === "End") scroller().scrollTop = scroller().scrollHeight;
    else return false;
    e.preventDefault();
    return true;
  }

  function studyKey(e) {
    var k = e.key, lower = k.length === 1 ? k.toLowerCase() : k, ph = G.phase;
    var active = document.activeElement || {};
    var inInput = ph === "sprompt" && active.id === "answer";
    var inCommit = ph === "scommit" && active.id === "commit";
    if ((e.ctrlKey || e.metaKey) && lower === "z") {
      var field = inInput ? $("#answer") : inCommit ? $("#commit") : null;
      if (!field || !field.value) { e.preventDefault(); undo(); }
      return;
    }
    if (ph === "sprompt") {
      if (k === "Enter") { e.preventDefault(); if (e.shiftKey) studyDontKnow(); else studySubmit(); }
      return;
    }
    if (ph === "scommit") {
      // Enter or Space reveals; while writing in the box, Space types and Ctrl+Enter reveals
      if ((k === "Enter" && (e.ctrlKey || e.metaKey || !inCommit)) || (k === " " && !inCommit)) { e.preventDefault(); studyReveal(); return; }
      if (!inCommit && lower === "l") { e.preventDefault(); openStudyLayout(); }
      if (!inCommit && lower === "p") { e.preventDefault(); planInSession(); }
      return;
    }
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    var handled = true;
    if (ph === "stypo") {
      if (lower === "t") studyAcceptTypo(); else if (k === "Enter") studyMarkWrong(); else if (lower === "v") studyOverride(); else handled = false;
    } else if (ph === "swrong") {
      if (k === "Enter") finish("again"); else if (lower === "v") studyOverride(); else handled = false;
    } else if (ph === "sright") {
      if (k === " " && below() >= 10) readOn(1);
      else if (k === "Enter" || k === " ") finish("good"); else handled = false;
    } else if (ph === "scompare") {
      // the key that reveals also grades, so a bounce or a double tap must not reach the grade
      if (performance.now() - (G.phaseAt || 0) < 250) { e.preventDefault(); return; }
      if (k === " " && below() >= 10) { e.preventDefault(); readOn(1); return; } // more to read: Space reads on first
      // self-graded: the sound follows the grade (it pays nothing; rewards stay with checked answers)
      if (k === "Enter" || k === " " || k === "2") { G.soundRun = (G.soundRun || 0) + 1; sfx("heal", G.soundRun); finish("good"); }
      else if (k === "1") { G.soundRun = 0; sfx("fizzle"); finish("again"); } else handled = false;
    } else handled = false;
    if (!handled) {
      handled = true;
      if (lower === "a") play(G.card.answer_audio.length ? G.card.answer_audio : G.card.prompt_audio);
      else if (lower === "l") openStudyLayout();
      else if (lower === "p") planInSession();
      else if (lower === "e") editCard();
      else if (lower === "b") cardTool("card.bury", "Buried until tomorrow.", true);
      else if (lower === "s") cardTool("card.suspend", "Suspended. Unsuspend it in Anki's browser.", true);
      else if (lower === "f") cardTool("card.flag", "", false);
      else if (lower === "n" && pinHint()) Stores.pinEdit();
      else handled = false;
    }
    if (handled) e.preventDefault();
  }

  function renderStudyDebrief(res) {
    var s = G.session || { answered: 0 };
    var bonus = res.bonus || 0, t = res.today || G.studiesToday || {};
    if (bonus) { G.supplies += bonus; setSupplies(); s.paid = (s.paid || 0) + bonus; }
    if (s.answered && !s.closed) sfx("close");
    setProgress(null);
    setLocus("The medic's shelf");
    var grid = metric("This sitting", fmt(s.answered) + " cards") +
      metric("Today", fmt(t.answered || 0) + " cards") +
      metric("Crates today", fmt(t.crates || 0)) +
      metric("Held", fmt(s.good)) + metric("Lost", fmt(s.again)) +
      metric("Supplies", s.paid ? "+" + fmt(s.paid) : "—");
    var goalLine = t.completed
      ? '<div class="facts"><b>Today\'s goal is reached.</b> It counts as a full day for Clarity.' + (bonus ? " The shelf is clear: +" + bonus + "." : "") + "</div>"
      : '<div class="facts">Next crate in <b>' + (t.to_next_crate || 10) + "</b> cards · goal: " + (t.goal ? fmt(t.answered || 0) + " / " + fmt(t.goal) + " cards" : "clear the shelf") +
        ". Nothing is lost if you stop now; today's count is saved.</div>";
    var extra = goalLine;
    if (res.later) extra += '<div class="facts"><b>' + fmt(res.later) + "</b> card" + (res.later === 1 ? "" : "s") + " come back later today.</div>";
    if ((res.left || []).length) extra += '<div class="facts">Done with <b>' + esc(pickedLabel()) + "</b>. Still new outside it: " + res.left.map(function (r) { return "<b>" + fmt(r.new) + "</b> " + starRow(r.stars); }).join(" · ") + '. <button class="link-btn" data-action="studies-plan">Change what comes up</button></div>';
    report(res.line || "…", "Studies", bonus ? "The shelf is clear" : "The books are closed", grid, extra);
    G.card = null;
  }

  // ---------- overlays ----------
  function openOverlay(html, onKey) {
    var o = $("#overlay");
    if (G.overlay && G.overlay.onClose) G.overlay.onClose();
    o.innerHTML = html;
    o.hidden = false;
    G.overlay = { onKey: onKey };
  }
  function closeOverlay() {
    var o = $("#overlay"), was = G.overlay;
    var wasCustomize = !!o.querySelector(".customize, .plan");
    o.hidden = true; o.innerHTML = "";
    G.overlay = null;
    if (was && was.onClose) was.onClose();
    if (wasCustomize && G.screen === "camp") renderCamp(true);
    var input = $("#answer");
    if (input && !input.disabled) input.focus();
  }

  function openPause() {
    var inSession = G.screen === "encounter";
    openOverlay('<section class="panel dialog"><div class="eyebrow">Paused</div><h2>The camp waits</h2>' +
      '<p>Your progress is saved after every answer.</p><div class="row">' +
      btn("Resume", "Esc", "primary", "close-overlay") +
      (inSession ? btn("Fall back for today", "", "", "fall-back") : "") +
      (inSession ? "" : btn("Journal", "", "", "journal") + btn("Customize", "", "", "customize")) +
      btn("Settings", "", "", "open-settings") +
      btn("Back to Anki", "", "ghost", "quit") + "</div></section>", function () {});
  }

  function toggle(key) {
    return '<button class="toggle' + (G.settings[key] ? " on" : "") + '" data-action="toggle" data-key="' + key + '" aria-pressed="' + !!G.settings[key] + '"></button>';
  }
  function setting(label, desc, control) {
    return '<div class="setting"><div><div class="label">' + esc(label) + '</div><div class="desc">' + esc(desc) + "</div></div><div>" + control + "</div></div>";
  }

  function openSettings() {
    var s = G.settings, decks = (G.camp && G.camp.decks) || [];
    var deckSel = '<select data-setting="deck">' + decks.map(function (d) {
      return "<option" + (d === s.deck ? " selected" : "") + ">" + esc(d) + "</option>";
    }).join("") + "</select>";
    var cap = '<input type="range" min="20" max="250" step="10" value="' + s.siege_daily_cap + '" data-setting="siege_daily_cap"> <span class="range-val" id="capVal">' + s.siege_daily_cap + "</span>";
    var pickOne = function (key, opts, cur) {
      return '<select data-setting="' + key + '">' + opts.map(function (o) { return '<option value="' + o[0] + '"' + (String(cur) === String(o[0]) ? " selected" : "") + ">" + o[1] + "</option>"; }).join("") + "</select>";
    };
    function group(name, open, rows) { return "<details" + (open ? " open" : "") + '><summary>' + name + "</summary>" + rows.join("") + "</details>"; }
    openOverlay('<section class="panel dialog settings"><div class="eyebrow">Settings</div><h2>Orders and comforts</h2>' +
      group("Decks and study", true, [
        setting("Language deck", "The Japanese deck the camp works from. A Siege already begun stays with its own deck.", deckSel),
        setting("Siege share per day", "Words you account for per day in the Siege (20 to 250). Finishing the share counts as a day's work.", cap),
        setting("Studies deck", "Psychology or any other subject, studied at the medic's shelf (also in Plan today).", studyDeckSelect()),
        setting("Studies answers", "How you answer on the medic's shelf (also in Plan today).", pickOne("studies_commit", [["think", "Reveal, no typing"], ["short", "Type short answers"], ["type", "Write everything"]], s.studies_commit || "think")),
        setting("Context sentence on the prompt", "Show the example sentence (no furigana) under the word.", toggle("context_on_prompt")),
      ]) +
      group("Look and comfort", true, [
        setting("Interface size", "Everything in the camp, cards included.", pickOne("ui_zoom", [[90, "Smaller"], [100, "Normal"], [110, "Larger"], [125, "Largest"]], s.ui_zoom || 100)),
        setting("Where you arrive", "By the fire, in the camp itself, or at the war table with everything on it. Space goes from one to the other.", pickOne("camp_home", [["fire", "By the fire"], ["table", "At the war table"]], s.camp_home || "fire")),
        setting("How the camp is drawn", "Smooth, or with fewer pictures a second and a little coarser: easier on the battery. Also for the medic's shelf.", pickOne("camp_power", [["full", "Smooth"], ["low", "Sparing"]], s.camp_power || "full")),
        setting("Where you study", "The medic's shelf: one of four places each day, by lot, and it changes as the day's cards get done.", pickOne("shelf_theme", [["lot", "Another place each day"]].concat(window.Study ? Object.keys(Study.NAMES).map(function (t) { return [t, "Always: " + Study.NAMES[t].replace(/^The/, "the")]; }) : [], [["plain", "No place, only the page"]]), s.shelf_theme || "lot")),
        setting("Finished constellations", "At the shelf, in the sky over the camp: what a constellation does once its cards are done. Point at one to see its name.", pickOne("shelf_lines", [["stay", "Keep a faint outline"], ["once", "Outline and name, once"], ["none", "Only the stars"]], s.shelf_lines || "stay")),
        setting("Lamp beside the card", "The word's own door in Reflection, next to its card. Its lamp catches when you know the reading.", toggle("lamp_beside")),
        setting("Lights after a session", "The kanji words you answered come on over the water before the summary. Any key goes on.", toggle("lights_after")),
        setting("Horror effects", "How far the camp, the places in Reflection, the medic's shelf and the halls behind the kanji cards can unsettle you.", pickOne("horror_effects", [["full", "Full"], ["reduced", "Reduced"], ["off", "Off"]], s.horror_effects || "full")),
        setting("Quick mode", "Skip animations on tired days.", toggle("quick_mode")),
        setting("Reduce motion", "No embers, no sway.", toggle("reduce_motion")),
        setting("Portraits, names and reading", "Faces for Hoederer and the cast, your name, story text size and speed.", btn("Customize", "", "", "customize")),
      ]) +
      group("Sound", true, [
        '<div class="setting wide"><div class="vol-set">' + Volume.sliders() + '<p class="desc">Around you: the camp, what is heard behind the cards of the Siege and the watch, the place at the medic\'s shelf, the rooms in Reflection. ' + kbd(",") + " and " + kbd(".") + " turn it down and up from anywhere.</p></div></div>",
        setting("Play word audio", "When the answer is shown.", toggle("autoplay_word_audio")),
        setting("Play sentence audio", "After the word audio.", toggle("autoplay_sentence_audio")),
        setting("Right and wrong", "How your answers sound in the Siege and at the watch.", pickOne("answer_theme", [["lot", "A new theme each session"]].concat(window.Answers ? Answers.ORDER.map(function (t) { return [t, "Always: " + Answers.NAMES[t]]; }) : [], [["lamps", "Lamps, as it was"]]), s.answer_theme || "lot")),
        setting("Sound test", "Each press plays a different take. The first six belong to the medic's shelf, the rest to the Siege and the watch. The lamps are for when you choose them above; press Heal five times, or Lamp ten times, to hear their tunes.", '<div class="snd-test">' +
          [["reveal", "Page"], ["heal", "Heal"], ["heal_strong", "Fifth in a row"], ["fizzle", "Missed"], ["crate", "Crate"], ["close", "Shelf done"], ["charge", "Kanji crate"], ["hit", "Lamp"], ["heavy", "Fifth lamp"], ["rally", "Tenth lamp"], ["miss", "Lamp out"], ["guard", "Shield"], ["complete", "Session done"]].map(function (k) {
            return '<button class="ep-act" data-action="snd" data-k="' + k[0] + '">' + k[1] + "</button>";
          }).join("") + '<button class="ep-act" data-action="snd-folder">Your sounds…</button></div>'),
      ]) +
      group("Your save", false, [saveSection()]) +
      '<div class="row">' + btn("Done", "Esc", "primary", "close-overlay") + "</div></section>", function () {});
  }

  // Your save: what it holds, where it lives, and export / import.
  function saveSection() {
    var sv = (G.camp && G.camp.save) || {};
    var where = sv.episodes ? "Episodes played: <b>" + fmt(sv.episodes) + "</b> · latest: <b>" + esc(sv.latest) + "</b>" + (sv.latest_part ? " (" + esc(sv.latest_part) + ")" : "") : "No episodes played yet.";
    return '<p class="muted small">Saved after every answer and every story choice: supplies, your ledger, the Siege, every episode you\'ve opened and played, your choices, Hoederer\'s stage and the meters behind it, and your settings. ' +
      "Updates never touch it, ten daily backups are kept" + (sv.mirror ? ", and a copy lives in your Anki profile folder, so even removing and reinstalling the add-on loses nothing" : "") + ".</p>" +
      '<p class="small">' + where + "</p>" +
      '<div class="row">' + btn("Export save…", "", "ghost", "save-export") + btn("Import save…", "", "ghost", "save-import") + "</div>";
  }
  function saveExport() {
    Bridge.call("save.export").then(function (res) { if (res && res.path) toast("Saved a copy to " + esc(res.path), 4200); }, toastError);
  }
  function saveImportAsk() {
    openOverlay('<section class="panel dialog"><div class="eyebrow">Your save</div><h2>Import a save?</h2>' +
      "<p>The file you pick replaces your current progress: supplies, episodes, choices, everything. Your current save is copied to the backups folder first (save_backups, a file starting with before-import), so you can go back.</p>" +
      "<p class=\"muted small\">Your Anki cards are not touched either way.</p>" +
      '<div class="row">' + btn("Choose a file…", "", "primary", "save-import-go") + btn("Cancel", "Esc", "ghost", "close-overlay") + "</div></section>", function () {});
  }
  function saveImport() {
    Bridge.call("save.import").then(function (res) {
      if (!res || res.cancelled) return;
      closeOverlay(); applyCamp(res.camp); G.storyLoaded = false; Camp.forget(); atHome(); renderCamp(true);
      toast("Save imported.", 3000);
    }, toastError);
  }

  function saveSetting(key, value) {
    return Bridge.call("settings.set", { key: key, value: value }).then(function (res) {
      G.settings = res.settings;
      if (G.camp) G.camp.settings = res.settings;
      applySettings();
      if (key === "deck") Reflection.stale();
      if (key === "lamp_beside" && G.screen === "encounter" && G.card && G.mode !== "studies") { if (value) warmMind(); lampBeside(); }
      if (key === "deck" || key === "siege_daily_cap" || key === "studies_deck") {
        reloadCampQuiet().then(function () { if (key === "studies_deck" && $("#overlay .plan")) openStudiesPlan(); });
      }
      else if ((key === "horror_effects" || key === "reduce_motion" || key === "quick_mode") && G.screen === "camp") renderCamp(true);
      else if (key === "camp_home" && G.screen === "camp") { atHome(); renderCamp(true); }
      else if (key === "camp_power" && window.Camp) Camp.loud();
      if (key === "shelf_theme" && window.Study) { Study.again(); if (G.mode === "studies" && G.screen === "encounter" && G.card) renderEncounter(); }
    }, toastError);
  }

  function reloadCampQuiet() {
    return Bridge.call("camp").then(function (data) { applyCamp(data); if (G.screen === "camp") renderCamp(); }, toastError);
  }

  function onSettingChange(e) {
    if (e.target.dataset.cz === "backdrop") { czSetFrame({ backdrop: e.target.value }, true); return; }
    if (e.target.dataset.plan) {
      var raw = e.target.value.trim();
      if (raw === "") return;
      var n = Math.max(0, Math.min(e.target.dataset.plan === "goal" ? 1000 : 9999, Math.round(Number(raw))));
      if (!isNaN(n)) planSet(e.target.dataset.plan, n);
      return;
    }
    if (e.target.dataset.cz === "zoom") { czZoom(Number(e.target.value), true); return; }
    var key = e.target.dataset.setting;
    if (!key) return;
    var value = e.target.type === "range" ? Number(e.target.value) : e.target.value;
    saveSetting(key, value);
  }

  function openSiegeIntro() {
    if (storyReady()) {
      if (!storySeen("prologue")) { playScene("prologue").then(function (r) { if (r && !r.aborted) openSiegeIntroLines([]); }); return; }
      openSiegeIntroLines([]);
      return;
    }
    openSiegeIntroLines((G.camp.siege_intro || []).slice());
  }

  function openSiegeIntroLines(lines) {
    var i = 0;
    function draw() {
      var dots = lines.map(function (_, j) { return '<i class="' + (j <= i ? "on" : "") + '"></i>'; }).join("");
      openOverlay('<section class="panel scene"><div class="speaker">Hoederer</div><p class="scene-line">' + esc(lines[i]) + "</p>" +
        '<div class="scene-foot"><div class="dots">' + dots + "</div><span>" + kbd("Enter") + " continue</span></div></section>", function (e) {
        if (e.key === "Enter" || e.key === " ") { e.preventDefault(); advance(); }
      });
      $("#overlay .scene").addEventListener("click", advance);
    }
    function advance() { i += 1; if (i < lines.length) draw(); else orders(); }
    function orders() {
      var s = G.camp.siege;
      openOverlay('<section class="panel dialog"><div class="eyebrow">Orders</div><h2>How the Siege works</h2><ul>' +
        "<li><b>A full Anki backup is made first.</b> Nothing starts until it is done.</li>" +
        "<li>Read each word that slipped: type its reading. If you also know its meaning, it <b>holds</b>: graded Good in Anki, history intact.</li>" +
        "<li>If it is gone, it is <b>lost</b>: reset to new in Anki, tagged <b>siege::lost</b>, and taken back on the campaign in its original deck order. Words still in learning just get Again.</li>" +
        "<li>Up to <b>" + fmt(G.settings.siege_daily_cap) + "</b> a day (change it in Settings). No new cards until the siege is broken. Ctrl+Z undoes your last answer.</li>" +
        "</ul><p>" + fmt(s.remaining) + " words are unaccounted for.</p><div class=\"row\">" + btn("Not yet", "Esc", "ghost", "close-overlay") +
        btn("Make the backup and begin", "Enter", "primary", "siege-begin") + "</div></section>", function (e) {
        if (e.key === "Enter") { e.preventDefault(); beginSiege(); }
      });
    }
    if (lines.length) draw(); else orders();
  }

  function beginSiege() {
    if (G.busy) return;
    G.busy = true;
    toast("Making a backup…", 8000);
    Bridge.call("siege.begin").then(function (res) {
      G.busy = false;
      closeOverlay();
      G.camp.siege = res.status;
      toast("Backup made. The Siege begins.");
      startSession("siege");
    }, function (err) { G.busy = false; toastError(err); });
  }

  // ---------- story ----------
  function storyReady() { return !!(G.camp && G.camp.story && G.camp.story.available && window.Scene && window.inkjs); }
  function storyDue() { return storyReady() && (G.camp.story.due || []).length > 0; }
  function episodeOpen() { var m = storyReady() && G.camp.story.map; return !!(m && m.next && m.next.status === "open"); }
  function storySeen(id) { return storyReady() && (G.camp.story.journal || []).some(function (j) { return j.id === id; }); }

  function loadStory() {
    if (G.storyLoaded && Scene.loaded()) return Promise.resolve();
    return Bridge.call("story.load").then(function (res) {
      Scene.load(res.story, res.vars || []);
      G.sceneIndex = res.scenes || [];
      G.storyLoaded = true;
    });
  }

  function sceneTitle(id) {
    var sc = (G.sceneIndex || []).filter(function (x) { return x.id === id; })[0];
    return sc ? (sc.part ? sc.part + " · " : "") + sc.title : "";
  }

  function playScene(id, replay) {
    ambience(null); if (window.Camp) Camp.leave();
    G.storyPlaying = true;
    if (window.Unease) Unease.stop();
    return loadStory().then(function () { return Bridge.call("story.known"); }).then(function (k) {
      var siege = G.camp.siege || {};
      return Scene.play({
        id: id, replay: !!replay, title: sceneTitle(id), ground: ((G.sceneIndex || []).filter(function (x) { return x.id === id; })[0] || {}).ground, vars: G.camp.story.vars, known: k.known,
        portraits: G.camp.portraits, player: G.camp.player, settings: Object.assign({}, G.settings), stage: G.camp.stage || 1,
        kept: siege.kept, lost: siege.lost,
        onSetting: function (key, value) { saveSetting(key, value); },
      });
    }).then(function (res) {
      if (res.aborted) { G.storyPlaying = false; return res; }
      return Bridge.call("story.done", { id: id, vars: res.vars, met: res.met, replay: !!replay }).then(function (r) {
        G.camp.story = r.story; G.camp.stage = r.stage; G.storyPlaying = false;
        return res;
      });
    }).catch(function (err) { G.storyPlaying = false; toastError(err); return null; });
  }

  function maybeStory(force) {
    if (!storyDue() || G.storyPlaying || G.overlay || G.screen !== "camp") return false;
    if (G.storySnooze && !force) return false;
    var id = G.camp.story.due[0];
    playScene(id).then(function (r) {
      if (!r) { renderCamp(true); return; }
      if (r.aborted) { G.storySnooze = true; renderCamp(true); return; }
      return Bridge.call("camp").then(function (data) {
        applyCamp(data);
        if (id === "prologue" && data.phase === "siege" && !data.siege.started) { renderCamp(true); openSiegeIntroLines([]); }
        else renderCamp(); // plays the next due scene, if any
      });
    });
    return true;
  }

  function replayScene(id) {
    var fromMap = G.screen === "map";
    playScene(id, true).then(function () { if (fromMap) renderMap(); else renderCamp(true); });
  }

  // ---------- the campaign map ----------
  function mapNodes() {
    var all = [];
    ((G.camp.story && G.camp.story.map && G.camp.story.map.legs) || []).forEach(function (l) {
      (l.nodes || []).forEach(function (n) { all.push(Object.assign({ leg: l.leg }, n)); });
    });
    return all;
  }
  function currentLeg() {
    var m = G.camp.story.map || {}, nx = m.next, last = 0;
    mapNodes().forEach(function (n) { if (n.status === "seen" || n.status === "ready") last = n.leg; });
    if (nx && (m.legs[nx.leg] || {}).reached) return nx.leg;
    return last;
  }
  function openMap() {
    if (!storyReady()) { toast("The story files are missing. Reinstall the add-on."); return; }
    G.mapLeg = currentLeg();
    sfx("paper");
    renderMap(true);
  }
  // The map itself is map.js's; here is the paper it carries: the plaque below, the tokens, the card by a seal.
  function legLine(m, leg) {
    var own = leg.nodes || [], n = own.filter(function (x) { return x.status === "seen"; }).length, total = own.length;
    return total ? "<b>" + n + "</b> of " + total + " episode" + (total === 1 ? "" : "s") + " played" : "Fog. Nobody has walked this road yet.";
  }
  function nextLine(m) {
    var nx = m.next, sw = m.study || {};
    if (storyDue()) return "The next episode is open.";
    if (!nx) return "Nothing more is written yet. New episodes arrive with updates.";
    if (nx.status === "open") return "The next seal can be broken.";
    if (nx.status === "study") return "The next seal: after <b>" + fmt(sw.minutes) + "</b> of " + fmt(sw.needed) + " minutes today";
    return esc(nx.reason);
  }
  function mapAct(n, key) {
    if (n.status === "seen") return btn("Replay", key, "", "replay", ' data-id="' + esc(n.id) + '"');
    if (n.status === "ready") return btn("Play", key, "primary", "episode-play", ' data-id="' + esc(n.id) + '"');
    if (n.status === "open") return btn("Break the seal · " + n.cost, key, "primary", "episode-open");
    return "";
  }
  function mapCard(n, k) {
    return '<div class="t-eye">Episode ' + k + (n.reason ? "" : " · " + esc(CampaignMap.statusText(n.status))) + "</div><h3>" + esc(n.title || "Further along the road") + "</h3>" +
      (n.reason ? '<p class="t-line">' + esc(n.reason) + "</p>" : "") + '<div class="t-row">' + mapAct(n, "Enter") + "</div>";
  }
  function token(k, label, mt) {
    var SCALE = { trust: 40, respect: 15, bond: 30 }, v = mt[k] || 0, gate = mt.next && mt.next[k] ? mt.next[k] : 0, part = Math.min(1, v / (gate || SCALE[k])), c = 2 * Math.PI * 44;
    return '<div class="mv-token" title="' + (gate ? "Needed for his next stage, with the story's next turn: " + gate : "") + '"><img alt="" src="' + CampaignMap.url + "token_" + k + '.webp"><svg viewBox="-54 -54 108 108"><circle r="44"/><circle class="glow" r="44" stroke-dasharray="' +
      (part * c).toFixed(1) + " " + c.toFixed(1) + '"/></svg><b>' + label + "</b><em>" + fmt(v) + (gate ? " / " + fmt(gate) : "") + "</em></div>";
  }
  function renderMap(quietly) {
    if (G.screen !== "map") ambience("wind");
    G.screen = "map"; G.card = null;
    if (window.Unease) Unease.stop();
    setLocus("The campaign map");
    setProgress(null);
    var m = G.camp.story.map || { legs: [] }, mt = G.camp.meters || {};
    draw('<div class="map-screen"><div class="mv" data-keep="1"></div>' + mapPlaque(m) +
      '<section class="mv-tokens"><h3>Hoederer <span>' + esc(mt.stage_name || "") + "</span></h3>" + token("trust", "Trust", mt) + token("respect", "Respect", mt) + token("bond", "Bond", mt) + "</section>" +
      '<nav class="mv-tools"><button data-action="map-zoom" data-f="1.4" title="Closer (+)">+</button><button data-action="map-zoom" data-f="0.714" title="Further away (−)">−</button><button data-action="map-whole" title="The whole road (0)"><svg viewBox="0 0 24 24"><path d="M4 9V4h5M15 4h5v5M20 15v5h-5M9 20H4v-5"/></svg></button></nav></div>', "map");
    var had = m.shown || 0;
    CampaignMap.show($("#screen .mv"), m, { still: G.settings.reduce_motion || G.settings.quick_mode, shown: had, leg: G.mapLeg, card: mapCard, sound: function (k) { sfx(k); }, hour: G.mapHour,
      selected: function (n, leg) { if (leg !== G.mapLeg) { G.mapLeg = leg; mapRedraw(); } },
      walked: function (n) { m.shown = n; Bridge.call("story.map_shown", { count: n }).catch(function () {}); } }).catch(function (e) { reportError(e, "map"); });
    if (had !== m.seen && (G.settings.reduce_motion || G.settings.quick_mode)) { m.shown = m.seen; Bridge.call("story.map_shown", { count: m.seen }).catch(function () {}); }
    setHotkeys([["←→", "Along the road"], ["↑↓", "Legs"], ["0", "Whole road"], ["M", "Back to camp"]]);
  }
  function mapPlaque(m) {
    var leg = (m.legs || [])[G.mapLeg] || (m.legs || [])[0] || { nodes: [] }, nx = m.next, first = !reachedLeg(-1), last = !reachedLeg(1);
    var act = storyDue() ? btn("Play", "", "primary", "episode-play", ' data-id="' + esc(G.camp.story.due[0]) + '"') : nx && nx.status === "open" ? btn("Break the seal · " + nx.cost, "", "primary", "episode-open") : "";
    return '<section class="mv-plaque t-paper"><div class="mv-slip">' + Table.art("slip") + '</div><div class="t-in"><button class="mv-go" data-action="map-leg" data-d="-1"' + (first ? " disabled" : "") + ' title="The leg before (↑)">‹</button><div class="mv-where"><div class="t-eye">' +
      esc(leg.leg === 0 ? "Part One · the Siege" : leg.leg === CampaignMap.legCount ? "The end of the road" : "Leg " + leg.leg + " of the march") + "</div><h3>" + esc(leg.title || (leg.leg ? "Uncharted" : "Vell Toll")) + '</h3><p class="t-line">' + legLine(m, leg) + '</p></div><button class="mv-go" data-action="map-leg" data-d="1"' +
      (last ? " disabled" : "") + ' title="The next leg (↓)">›</button><div class="mv-next"><p class="t-line">' + nextLine(m) + "</p>" + act + "</div></div></section>";
  }
  function mapRedraw() { // only the paper: the map goes on by itself
    var el = $("#screen .mv-plaque"); if (!el) return;
    var t = document.createElement("template"); t.innerHTML = mapPlaque(G.camp.story.map); morph(el, t.content.firstChild);
  }
  function reachedLeg(d) { // the next leg on the map in that direction, if there is one
    var legs = (G.camp.story.map || {}).legs || [], i = G.mapLeg;
    do { i += d; } while (i >= 0 && i < legs.length && !(legs[i].reached && legs[i].nodes.length));
    return i >= 0 && i < legs.length ? { leg: i } : null;
  }
  function goLeg(d) { var to = reachedLeg(d); if (!to) return; G.mapLeg = to.leg; sfx("click"); mapRedraw(); CampaignMap.leg(to.leg); }
  function mapKey(e) {
    var k = e.key, n = CampaignMap.selected();
    if (k === "m" || k === "M") { e.preventDefault(); renderCamp(true); }
    else if (CampaignMap._look().walking && (k === "Enter" || k === " ")) { e.preventDefault(); CampaignMap.skip(); }
    else if (k === "Enter") {
      e.preventDefault();
      if (n && n.status === "seen") replayScene(n.id);
      else if (storyDue()) playFromMap(G.camp.story.due[0]);
      else if (episodeOpen()) openEpisode(G.camp.story.map.next.id);
    } else if (k === "ArrowLeft" || k === "ArrowRight") { e.preventDefault(); CampaignMap.step(k === "ArrowLeft" ? -1 : 1); }
    else if (k === "ArrowUp" || k === "ArrowDown") { e.preventDefault(); goLeg(k === "ArrowUp" ? -1 : 1); }
    else if (k === "+" || k === "=" || k === "-") { e.preventDefault(); CampaignMap.zoom(k === "-" ? 0.714 : 1.4); }
    else if (k === "0") { e.preventDefault(); CampaignMap.whole(); }
  }
  function openEpisode(id) {
    if (G.busy) return;
    G.busy = true;
    Bridge.call("story.unlock", { id: id }).then(function (res) {
      G.busy = false;
      G.camp.story = res.story; G.supplies = res.supplies; setSupplies();
      toast("Episode opened: −" + ((res.story.map || {}).cost || 30) + " supplies", 2200);
      sfx("seal");
      G.storySnooze = false;
      playFromMap(id);
    }, function (err) { G.busy = false; toastError(err); });
  }
  function playFromMap(id) {
    playScene(id).then(function (r) {
      return Bridge.call("camp").then(function (data) { applyCamp(data); if (G.screen === "map") renderMap(); else renderCamp(true); });
    });
  }

  function openJournal() {
    if (!storyReady()) { toast("The story files are missing. Reinstall the add-on."); return; }
    var j = G.camp.story.journal || [], parts = {}, order = [];
    j.forEach(function (e) { if (!parts[e.part]) { parts[e.part] = []; order.push(e.part); } parts[e.part].push(e); });
    var body = order.length ? order.map(function (part) {
      return '<div class="jr-part"><div class="eyebrow">' + esc(part) + "</div>" + parts[part].map(function (e) {
        return '<button class="jr-scene' + (e.revised ? " revised" : "") + '" data-action="replay" data-id="' + esc(e.id) + '"><span>' + esc(e.title) + "</span>" +
          (e.revised ? '<b class="jr-rev">Revised</b>' : "") + "<i>Replay</i></button>";
      }).join("") + "</div>";
    }).join("") : '<p class="muted">Nothing yet. The story starts when you wake.</p>';
    openOverlay('<section class="panel dialog journal"><div class="eyebrow">Journal</div><h2>What has happened</h2>' +
      '<p class="muted">Replays show the scene again. Your original choices stay as they were.' +
      (j.some(function (e) { return e.revised; }) ? " Scenes marked <b>Revised</b> were rewritten after you saw them; replaying one records your new choices." : "") +
      "</p>" + body +
      '<div class="row">' + btn("Done", "Esc", "primary", "close-overlay") + "</div></section>", function () {});
  }

  // ---------- the ledgers, brought close ----------
  function openLedgers() {
    sfx("book");
    openOverlay(Table.spread(G.camp, owns("wax")), function (e) {
      if (/^(l|L|Enter| )$/.test(e.key)) { e.preventDefault(); closeOverlay(); }
    });
  }

  // ---------- the medic's chest ----------
  // ---------- customize ----------
  var CZ = [
    { who: "Hoederer", role: "Commander", always: true, slots: [["hoederer", "Neutral"], ["hoederer_stern", "Stern"], ["hoederer_soft", "Soft"], ["hoederer_smile", "Smiling"], ["hoederer_troubled", "Troubled"]] },
    { who: "Luke", role: "You", always: true, slots: [["luke", "Portrait"]] },
    { who: "Ilse", role: "Medic", meet: "ilse", slots: [["ilse", "Portrait"]] },
    { who: "Hugo", role: "Recruit", meet: "hugo", slots: [["hugo", "Portrait"]] },
    { who: "Marthe", role: "Cook", meet: "marthe", slots: [["marthe", "Portrait"]] },
    { who: "Pim", role: "Cook's helper", meet: "pim", slots: [["pim", "Portrait"]] },
    { who: "Dagmar", role: "Quartermaster", meet: "dagmar", slots: [["dagmar", "Portrait"]] },
    { who: "Erich", role: "Blade", meet: "erich", slots: [["erich", "Portrait"]] },
    { who: "Wenzel", role: "The oldest", meet: "wenzel", slots: [["wenzel", "Portrait"]] },
    { who: "Mirka", role: "Scout", meet: "mirka", slots: [["mirka", "Portrait"]] },
    { who: "Rolf", role: "Sentry", meet: "rolf", slots: [["rolf", "Portrait"]] },
    { who: "Mercer", role: "Envoy", meet: "mercer", slots: [["mercer", "Portrait"]] },
    { who: "Halloran", role: "Enemy captain", meet: "halloran", slots: [["halloran", "Portrait"]] },
    { who: "Stoke", role: "Factor of Grauwacke", meet: "stoke", slots: [["stoke", "Portrait"]] },
    { who: "Jory", role: "Of the Row", meet: "jory", slots: [["jory", "Portrait"]] },
  ];
  var FRAME0 = { zoom: 1, x: 50, y: 15, backdrop: "dark" };

  function czName(c) { return c.who === "Luke" ? ((G.camp.player && G.camp.player.name) || "Luke") : c.who; }
  function czFrame(slot) {
    var e = (G.camp.portraits || {})[slot];
    return Object.assign({}, FRAME0, (e && e.frame) || {});
  }
  function czThumb(c) {
    var e = (G.camp.portraits || {})[c.slots[0][0]];
    return '<span class="cz-thumb">' + (e ? Portrait.frameHtml(e) : Portrait.silhouette(c.who)) + "</span>";
  }

  function openCustomize() {
    var met = (G.camp.story && G.camp.story.met) || [];
    var list = CZ.filter(function (c) { return c.always || met.indexOf(c.meet) >= 0; });
    var cur = list.filter(function (c) { return c.who === G.cz.who; })[0] || list[0];
    if (!cur.slots.some(function (x) { return x[0] === G.cz.slot; })) G.cz.slot = cur.slots[0][0];
    G.cz.who = cur.who;
    var ps = G.camp.portraits || {}, entry = ps[G.cz.slot], f = czFrame(G.cz.slot);
    var hiddenCount = CZ.length - list.length;
    var cast = list.map(function (c) {
      return '<button class="cz-person' + (c === cur ? " on" : "") + '" data-action="cz-who" data-who="' + c.who + '" data-slot="' + c.slots[0][0] + '">' +
        czThumb(c) + "<span><b>" + esc(czName(c)) + "</b><i>" + esc(c.role) + "</i></span></button>";
    }).join("") + (hiddenCount ? '<div class="cz-more">More people appear here as you meet them.</div>' : "");
    var slots = cur.slots.length > 1 ? '<div class="cz-slots">' + cur.slots.map(function (x) {
      return '<button class="cz-slot' + (x[0] === G.cz.slot ? " on" : "") + (ps[x[0]] ? " has" : "") + '" data-action="cz-slot" data-slot="' + x[0] + '">' + esc(x[1]) + "</button>";
    }).join("") + "</div>" : "";
    var exprNote = cur.slots.length > 1 ? '<p class="muted small">Expressions are optional. Any you leave empty use Neutral.</p>' : "";
    var preview = '<div class="cz-preview' + (entry ? " live" : "") + '" data-slot="' + G.cz.slot + '">' +
      (entry ? Portrait.frameHtml(entry) : Portrait.silhouette(cur.who)) + "</div>";
    var controls = '<div class="row">' + btn(entry ? "Replace image…" : "Choose image…", "", "primary", "cz-choose") +
      (entry ? btn("Remove", "", "ghost", "cz-remove") : "") + "</div>" +
      (entry ? setting("Zoom", "Scroll on the picture, or use this.", '<input type="range" min="1" max="4" step="0.02" value="' + f.zoom + '" data-cz="zoom">') +
        setting("Backdrop", "Parchment suits images with a white background; None for cut-outs.", '<select data-cz="backdrop">' +
          [["dark", "Dark"], ["parchment", "Parchment"], ["none", "None"]].map(function (o) { return '<option value="' + o[0] + '"' + (f.backdrop === o[0] ? " selected" : "") + ">" + o[1] + "</option>"; }).join("") + "</select>") +
        '<p class="muted small">Drag the picture to choose what stays in the frame.</p><div class="row">' + btn("Reset framing", "", "ghost", "cz-reset") + "</div>"
        : '<p class="muted small">Pick any image on your computer. The game copies it into its own folder; your original stays where it is.</p>');
    var p = G.camp.player || {}, s = G.settings;
    var sel = function (key, opts, cur2) {
      return '<select data-setting="' + key + '">' + opts.map(function (o) { return '<option value="' + o[0] + '"' + (cur2 === o[0] ? " selected" : "") + ">" + o[1] + "</option>"; }).join("") + "</select>";
    };
    openOverlay('<section class="panel dialog customize"><div class="eyebrow">Customize</div><h2>Faces, names and reading</h2>' +
      '<div class="cz"><nav class="cz-cast">' + cast + '</nav><div class="cz-main"><div class="cz-head"><b>' + esc(czName(cur)) + "</b> <i>" + esc(cur.role) + "</i></div>" + slots + exprNote +
      '<div class="cz-edit">' + preview + '<div class="cz-controls">' + controls + "</div></div></div></div>" +
      '<h3 class="cz-h">You</h3>' +
      setting("Your name", "What the camp calls you in the common tongue.", '<input class="text-in" id="czName" maxlength="24" value="' + esc(p.name || "Luke") + '">') +
      setting("Your name in the tongue", "In kana, for Japanese lines (ルーク for Luke).", '<input class="text-in jp" id="czNameJp" maxlength="12" value="' + esc(p.name_jp || "ルーク") + '">') +
      '<div class="row">' + btn("Save name", "", "", "cz-name") + "</div>" +
      '<h3 class="cz-h">Reading</h3>' +
      setting("Text size", "Story scenes and Hoederer's lines.", sel("text_size", [["s", "Small"], ["m", "Medium"], ["l", "Large"]], s.text_size || "m")) +
      setting("Text speed", "How quickly story lines appear.", sel("text_speed", [["slow", "Slow"], ["normal", "Normal"], ["fast", "Fast"], ["instant", "Instant"]], s.text_speed || "normal")) +
      setting("Furigana on woven words", "Known words woven into English lines.", sel("furigana_woven", [["hover", "On hover"], ["always", "Always"]], s.furigana_woven || "hover")) +
      '<div class="row">' + btn("Open portraits folder", "", "ghost", "open-portraits") + btn("Done", "Esc", "primary", "close-overlay") + "</div></section>", function () {});
  }

  function czLive(f) {
    var box = $(".cz-preview.live");
    if (!box) return;
    var z = $(".pzoom", box), img = $("img", box);
    z.style.transform = "scale(" + f.zoom + ")"; z.style.transformOrigin = f.x + "% " + f.y + "%";
    img.style.objectPosition = f.x + "% " + f.y + "%";
  }
  var czSaveTimer = null;
  function czSetFrame(patch, immediate) {
    var slot = G.cz.slot, f = Object.assign(czFrame(slot), patch);
    var e = (G.camp.portraits || {})[slot];
    if (!e) return;
    e.frame = f;
    czLive(f);
    clearTimeout(czSaveTimer);
    var save = function () {
      Bridge.call("portrait.frame", { slot: slot, frame: f }).then(function (res) { e.frame = res.frame; }, toastError);
    };
    if (immediate) save(); else czSaveTimer = setTimeout(save, 350);
  }
  function czZoom(v, immediate) { czSetFrame({ zoom: Math.max(1, Math.min(4, v)) }, immediate); }

  var czDrag = null;
  function czDragStart(e) {
    var box = e.target.closest && e.target.closest(".cz-preview.live");
    if (!box) return;
    e.preventDefault();
    var r = box.getBoundingClientRect(), f = czFrame(G.cz.slot);
    czDrag = { x0: e.clientX, y0: e.clientY, w: r.width, h: r.height, f: f };
    box.setPointerCapture && box.setPointerCapture(e.pointerId);
    box.classList.add("dragging");
    var move = function (ev) {
      if (!czDrag) return;
      var k = 120 / czDrag.f.zoom;
      var nx = Math.max(0, Math.min(100, czDrag.f.x - ((ev.clientX - czDrag.x0) / czDrag.w) * k));
      var ny = Math.max(0, Math.min(100, czDrag.f.y - ((ev.clientY - czDrag.y0) / czDrag.h) * k));
      czSetFrame({ x: Math.round(nx * 10) / 10, y: Math.round(ny * 10) / 10 });
    };
    var up = function () {
      box.removeEventListener("pointermove", move); box.removeEventListener("pointerup", up); box.removeEventListener("pointercancel", up);
      box.classList.remove("dragging");
      czDrag = null;
    };
    box.addEventListener("pointermove", move); box.addEventListener("pointerup", up); box.addEventListener("pointercancel", up);
  }
  function czWheel(e) {
    var box = e.target.closest && e.target.closest(".cz-preview.live");
    if (!box) return;
    e.preventDefault();
    var f = czFrame(G.cz.slot);
    var z = Math.round(Math.max(1, Math.min(4, f.zoom * (e.deltaY < 0 ? 1.06 : 1 / 1.06))) * 100) / 100;
    czZoom(z);
    var slider = $('#overlay [data-cz="zoom"]'); if (slider) slider.value = z;
  }
  function czChoose() {
    toast("Choose an image…", 1500);
    Bridge.call("portrait.choose", { slot: G.cz.slot }).then(function (res) {
      G.camp.portraits = res.portraits;
      if (!res.cancelled) toast("Portrait set. Drag it to frame it.");
      openCustomize();
      if (G.screen === "camp") renderCamp(true);
    }, toastError);
  }
  function czRemove() {
    Bridge.call("portrait.remove", { slot: G.cz.slot }).then(function (res) {
      G.camp.portraits = res.portraits;
      toast("Removed from the game. Your original file is untouched.");
      openCustomize();
      if (G.screen === "camp") renderCamp(true);
    }, toastError);
  }
  function czReset() {
    var e = (G.camp.portraits || {})[G.cz.slot];
    Bridge.call("portrait.frame", { slot: G.cz.slot, frame: null }).then(function (res) {
      if (e) e.frame = res.frame;
      openCustomize();
    }, toastError);
  }
  function czSaveName() {
    var name = ($("#czName") || {}).value, jp = ($("#czNameJp") || {}).value;
    Bridge.call("player.set", { name: name, name_jp: jp }).then(function (res) {
      G.camp.player = res.player;
      toast("Saved. The camp will call you " + esc(res.player.name) + ".");
      openCustomize();
    }, toastError);
  }

  // ---------- input ----------
  function onClick(e) {
    var el = e.target.closest("[data-action]");
    if (el) act(el.dataset.action, el, e);
  }
  function act(a, el, e) {
    e = e || { preventDefault: function () {} };
    var map = {
      "camp-study": campPrimary, "camp-table": function () { if (G.view === "table") { sfx("step"); Camp.to(Camp.spot()); return; } G.view = "table"; sfx("paper"); renderCamp(true); }, "camp-to": function () { sfx("step"); Camp.to(el.dataset.place); }, "camp-go": function () { Camp.go(Number(el.dataset.d)); },
      "siege-intro": openSiegeIntro, "siege-start": function () { startSession("siege"); }, "contract-start": function () { startSession("contract"); },
      "siege-begin": beginSiege, "close-overlay": closeOverlay, "open-settings": openSettings, "fall-back": fallBack,
      "quit": function () { Bridge.call("quit"); }, "open-portraits": function () { Bridge.call("open_portraits").catch(toastError); },
      "to-camp": reloadCamp, "submit": submit, "dont-know": dontKnow, "typo": acceptTypo, "not-typo": markWrong, "override": acceptOverride,
      "continue-wrong": function () { finish("again"); }, "meaning-yes": function () { finish("good"); }, "meaning-no": function () { sfx("honest"); finish("again"); },
      "continue-right": function () { finish("good"); }, "learn": function () { finish("again", { dossier: true }); },
      "test-now": function () { G.phase = "prompt"; renderEncounter(); },
      "play-word": function () { play(G.card && G.card.word_audio); }, "play-sentence": function () { play(G.card && G.card.sentence_audio); },
      "toggle": function () { var k = el.dataset.key; saveSetting(k, !G.settings[k]).then(function () { el.classList.toggle("on", !!G.settings[k]); }); },
      "shelf-on": function () { shelfOn(null); }, "studies-start": function () { startSession("studies"); },
      "s-submit": studySubmit, "s-dontknow": studyDontKnow, "s-typo": studyAcceptTypo, "s-nottypo": studyMarkWrong,
      "s-override": studyOverride, "s-reveal": studyReveal, "s-layout": openStudyLayout,
      "studies-plan": openStudiesPlan, "studies-rebuild": rebuildShelf, "studies-home": studiesHome, "s-plan": planInSession,
      "pick": function () { pick(el.dataset.k, el.dataset.v); }, "undo": undo, "read-on": function () { readOn(1); },
      "ledgers": openLedgers, "stores": function () { Stores.open(); },
      "hasty-show": function () { G.camp.hasty = 0; Bridge.call("hasty", { show: true }).catch(toastError); renderCamp(true); },
      "hasty-leave": function () { G.camp.hasty = 0; Bridge.call("hasty", { show: false }).catch(toastError); renderCamp(true); },
      "plan": function () { var v = el.dataset.v; planSet(el.dataset.k, v === "usual" ? "usual" : el.dataset.k === "commit" ? v : Number(v)); },
      "lay": function () { setLayout(el.dataset.field, el.dataset.role); },
      "s-good": function () { G.soundRun = (G.soundRun || 0) + 1; sfx("heal", G.soundRun); finish("good"); },
      "s-again": function () { G.soundRun = 0; sfx("fizzle"); finish("again"); },
      "play-prompt": function () { play(G.card && G.card.prompt_audio); }, "play-answer": function () { play(G.card && G.card.answer_audio); },
      "noop": function () {},
      "journal": guarded(openJournal), "customize": guarded(openCustomize), "story-now": function () { G.storySnooze = false; closeOverlay(); maybeStory(true); },
      "replay": function () { closeOverlay(); replayScene(el.dataset.id); },
      "map-open": function () { closeOverlay(); openMap(); },
      "save-export": saveExport, "save-import": saveImportAsk, "save-import-go": saveImport,
      "snd": function () {
        try { var k = el.dataset.k; if (k === "charge" || k === "charge_big") Sfx.charge(k === "charge_big"); else if (k === "crate") Sfx.crate(); else if (k === "hit") Sfx.hit(1); else if (k === "heal") Sfx.heal(G.testNote = ((G.testNote || 0) % 5) + 1); else Sfx.play(k); } catch (e) { /* audio is optional */ }
      },
      "snd-folder": function () { Bridge.call("open_sounds").catch(toastError); },
      "map-close": function () { renderCamp(true); }, "mind": openMind,
      "map-leg": function () { goLeg(Number(el.dataset.d)); }, "map-zoom": function () { CampaignMap.zoom(Number(el.dataset.f)); }, "map-whole": CampaignMap.whole,
      "episode-open": function () { var nx = G.camp.story.map.next; if (nx) openEpisode(nx.id); },
      "episode-play": function () { G.storySnooze = false; playFromMap(el.dataset.id); },
      "cz-who": function () { G.cz.who = el.dataset.who; G.cz.slot = el.dataset.slot; openCustomize(); },
      "cz-slot": function () { G.cz.slot = el.dataset.slot; openCustomize(); },
      "cz-choose": czChoose, "cz-remove": czRemove, "cz-reset": czReset, "cz-name": czSaveName,
    };
    if (!map[a]) { try { if (Stores.click(a, el)) e.preventDefault(); } catch (err) { reportError(err, "action"); } return; }
    if (map[a]) {
      e.preventDefault();
      try { map[a](); } catch (err) { reportError(err, "action"); }
    }
  }

  function onKey(e) {
    if (window.Scene && Scene.active()) { Scene.onKey(e); return; }
    if (G.storyPlaying) { e.preventDefault(); return; }
    if ((G.screen === "mind" || G.screen === "lights") && !G.overlay) {
      if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); } // or Anki's own web view would close the window
      Reflection.key(e); return;
    }
    if (G.screen === "shelf" && !G.overlay) { if (e.repeat || G.busy) e.preventDefault(); else shelfOn(e); return; }
    var tag = e.target && e.target.tagName;
    // A held key must never answer, grade or open anything: only typing and scrolling may repeat.
    if (e.repeat) {
      var typed = (tag === "INPUT" || tag === "TEXTAREA") && e.key !== "Enter";
      if (!typed && !(G.screen === "encounter" && !G.overlay && scrollKey(e))) e.preventDefault();
      return;
    }
    if (G.overlay && (tag === "INPUT" || tag === "TEXTAREA") && e.target.type !== "range" && e.key !== "Escape") return; // let text fields type
    if (e.key === "Escape") {
      e.preventDefault(); e.stopPropagation();
      if (G.overlay) closeOverlay();
      else if (G.screen === "camp" && G.view === "table" && G.settings.camp_home !== "table" && Camp.can()) act("camp-table"); // back from the table into the camp
      else openPause();
      return;
    }
    if (G.overlay) { if (G.overlay.onKey) G.overlay.onKey(e); return; }
    if (G.busy) return;
    if (e.key === "Tab" && ["camp", "encounter", "debrief", "stores"].indexOf(G.screen) >= 0) { e.preventDefault(); Stores.satchel(); return; }
    if (G.screen === "encounter" && scrollKey(e)) return;
    if (G.screen === "camp") {
      if (Camp.on) { if (Camp.key(e)) return; } else if (e.key === " " && Camp.can()) { e.preventDefault(); act("camp-table"); return; }
      if (e.key === "Enter") { e.preventDefault(); campPrimary(); }
      else if (e.key === "1") { e.preventDefault(); startLanguage(); }
      else if (/^[3-9]$/.test(e.key) && Camp.to(Number(e.key) - 3)) e.preventDefault();
      else if ((e.key === "c" || e.key === "C") && G.camp.stores) { e.preventDefault(); Stores.open(); }
      else if (e.key === "2" && studiesTotal()) { e.preventDefault(); startSession("studies"); }
      else if ((e.key === "p" || e.key === "P") && G.camp.studies && G.camp.studies.deck) { e.preventDefault(); openStudiesPlan(); }
      else if ((e.key === "j" || e.key === "J") && storyDue()) { e.preventDefault(); G.storySnooze = false; maybeStory(true); }
      else if ((e.key === "j" || e.key === "J") && episodeOpen()) { e.preventDefault(); openEpisode(G.camp.story.map.next.id); }
      else if ((e.key === "m" || e.key === "M") && storyReady()) { e.preventDefault(); openMap(); }
      else if (e.key === "r" || e.key === "R") { e.preventDefault(); openMind(); }
      else if (e.key === "l" || e.key === "L") { e.preventDefault(); openLedgers(); }
      else if ((e.key === "t" || e.key === "T") && G.camp.line_kind === "jp") { e.preventDefault(); document.body.classList.toggle("show-tr"); }
      return;
    }
    if (G.screen === "map") { mapKey(e); return; }
    if (G.screen === "stores") { Stores.key(e); return; }
    if (G.screen === "debrief") {
      if (e.key === "Enter") { e.preventDefault(); reloadCamp(); }
      else if ((e.key === "w" || e.key === "W") && $('[data-action="board"]')) { e.preventDefault(); Stores.board(); }
      else if ((e.key === "j" || e.key === "J") && storyDue()) { e.preventDefault(); G.storySnooze = false; maybeStory(true); }
      else if ((e.key === "j" || e.key === "J") && episodeOpen()) { e.preventDefault(); openEpisode(G.camp.story.map.next.id); }
      else if ((e.ctrlKey || e.metaKey) && (e.key === "z" || e.key === "Z")) { e.preventDefault(); undo(); }
      return;
    }
    if (G.screen === "encounter" || G.card) encounterKey(e);
  }

  function encounterKey(e) {
    G.screen = "encounter";
    if (G.mode === "studies") { studyKey(e); return; }
    var k = e.key, lower = k.length === 1 ? k.toLowerCase() : k;
    var input = $("#answer");
    var typing = G.phase === "prompt";
    if ((e.ctrlKey || e.metaKey) && lower === "z") {
      if (!typing || !input || !input.value) { e.preventDefault(); undo(); }
      return;
    }
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    if (typing) {
      if (k === "Enter") { e.preventDefault(); if (e.shiftKey) dontKnow(); else submit(); }
      return;
    }
    var handled = true;
    switch (G.phase) {
      case "dossier":
        if (k === "Enter") finish("again", { dossier: true });
        else if (lower === "t") { G.phase = "prompt"; renderEncounter(); }
        else handled = false;
        break;
      case "typo":
        if (lower === "t") acceptTypo();
        else if (k === "Enter") markWrong();
        else if (lower === "v") acceptOverride();
        else handled = false;
        break;
      case "wrong":
        if (k === "Enter") finish("again");
        else if (lower === "v") acceptOverride();
        else handled = false;
        break;
      case "reveal":
        if (k === "Enter" || k === " " || k === "2") finish("good");
        else if (k === "1") { sfx("honest"); finish("again"); }
        else handled = false;
        break;
      case "final":
        if (k === "Enter" || k === " ") finish("good");
        else handled = false;
        break;
      default:
        handled = false;
    }
    if (!handled) {
      handled = true;
      if (lower === "a") play(e.shiftKey ? G.card.sentence_audio : G.card.word_audio);
      else if (lower === "e") editCard();
      else if (lower === "b") cardTool("card.bury", "Buried until tomorrow.", true);
      else if (lower === "s") cardTool("card.suspend", "Suspended. Unsuspend it in Anki's browser.", true);
      else if (lower === "f") cardTool("card.flag", "", false);
      else if (lower === "n" && pinHint()) Stores.pinEdit();
      else handled = false;
    }
    if (handled) e.preventDefault();
  }

  // The save couldn't be written just now (bridge.js passes this on): nothing is lost, and the next answer writes it.
  function saveWarning() { toast("Your save couldn't be written just now. Nothing is lost: it's kept, and written with your next answer.", 5200); }

  window.Game = { boot: boot, saveWarning: saveWarning, _state: G, _tick: hallTick, _playScene: playScene, _reload: reloadCamp };
})();
