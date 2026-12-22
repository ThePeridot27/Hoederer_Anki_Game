/* A Spared Life — game screens and flow: camp, Siege, watch, shelf, summaries, settings, map, Customize.
 * Keys: a held key never answers (onKey ignores repeats), and long cards scroll from the keyboard (D73). */
(function () {
  "use strict";

  // ---------- helpers ----------
  var APP_VERSION = "0.15.0"; // must match VERSION in hoederer/window.py (a test checks this)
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
  function btn(label, key, cls, action) {
    return '<button class="btn ' + (cls || "") + '" data-action="' + action + '">' + (key ? kbd(key) : "") + "<span>" + esc(label) + "</span></button>";
  }

  // ---------- state ----------
  var G = {
    camp: null, settings: {}, screen: "boot", mode: null, card: null, phase: null, check: null,
    momentum: 0, session: null, status: null, counts: null, overlay: null, busy: false,
    supplies: 0, history: [], shownAt: 0, pendingRefresh: false, audio: null,
    storyLoaded: false, storyPlaying: false, storySnooze: false, cz: { who: "Hoederer", slot: "hoederer" },
  };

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
    if (window.Sfx) { Sfx.setVolume(s.sfx_volume == null ? 0.5 : s.sfx_volume); Sfx.setAmbienceOn(s.ambience !== false); }
    if (window.Embers) Embers.setReduced(!!s.reduce_motion);
  }

  function sfx(name, arg) { try { if (window.Sfx) Sfx[name](arg); } catch (e) { /* audio is optional */ } }
  function ambience(kind) { try { if (window.Sfx) Sfx.ambience(kind); } catch (e) { /* audio is optional */ } }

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
    var p = s.autoplay_word_audio ? play(c.word_audio) : Promise.resolve();
    if (s.autoplay_sentence_audio) p.then(function () { if (G.card === c) play(c.sentence_audio); });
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
    G.loadedVersion = String(data.version || "");
    G.restart = G.loadedVersion.split(" ")[0] !== APP_VERSION;
    applyCamp(data);
    try { if (window.Sfx) { Sfx.setOverrides(data.sounds || {}); Sfx.prepare(); } } catch (e) { /* audio is optional */ }
    if (window.Embers) Embers.start($("#embers"));
    applySettings();
    $("#btnSettings").addEventListener("click", function () { openSettings(); });
    $("#btnPause").addEventListener("click", function () { if (G.overlay) closeOverlay(); else openPause(); });
    $("#btnJournal").addEventListener("click", guarded(function () { if (!G.storyPlaying && G.screen !== "encounter") openJournal(); }));
    $("#btnMap").addEventListener("click", guarded(function () { if (!G.storyPlaying && G.screen !== "encounter") { closeOverlay(); openMap(); } }));
    $("#btnCustomize").addEventListener("click", guarded(function () { if (!G.storyPlaying && G.screen !== "encounter") openCustomize(); }));
    document.addEventListener("keydown", onKey, true);
    document.addEventListener("click", onClick);
    window.addEventListener("focus", function () { if (G.pendingRefresh) refreshCard(); });
    window.addEventListener("resize", showMore);
    $("#overlay").addEventListener("change", onSettingChange);
    $("#overlay").addEventListener("input", function (e) {
      var key = e.target.dataset.setting;
      if (key === "siege_daily_cap") $("#capVal").textContent = e.target.value;
      if (e.target.dataset.cz === "zoom") czZoom(Number(e.target.value), false);
    });
    $("#screen").addEventListener("scroll", showMore, { passive: true });
    $("#overlay").addEventListener("pointerdown", czDragStart);
    $("#overlay").addEventListener("wheel", czWheel, { passive: false });
    renderCamp(G.restart);
    if (G.restart) showRestartNotice();
  }

  function applyCamp(data) {
    G.camp = data;
    G.settings = data.settings || {};
    G.supplies = data.supplies || 0;
    setSupplies();
    applyKit();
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

  function reloadCamp() {
    return Bridge.call("camp").then(function (data) { applyCamp(data); renderCamp(); }, toastError);
  }

  function portraitHtml() {
    var entry = G.camp && G.camp.portraits && G.camp.portraits.hoederer;
    var inner = entry ? Portrait.frameHtml(entry, "portrait-frame") : '<svg class="placeholder"><use href="#i-sigil"/></svg>';
    return '<div class="portrait">' + inner +
      '<div class="nameplate"><div class="role">Commander</div><div class="who">Hoederer</div></div></div>';
  }

  function commanderPanel(line, quiet, noCall, jp) {
    var body = jp ? jpLine(line, jp) : esc(line);
    return '<section class="panel commander">' + portraitHtml() +
      '<div class="speech' + (quiet ? " quiet" : "") + (jp ? " jp-line" : "") + '">' + body + "</div>" + (noCall ? "" : storyCall()) + "</section>";
  }
  // A camp line in the tongue: furigana from 漢字《かな》, the translation underneath, hidden until hover or T.
  function jpLine(text, tr) {
    var html = esc(text).replace(/([\u4e00-\u9fff\u3005]+)《([^》]+)》/g, "<ruby>$1<rt>$2</rt></ruby>");
    return '<span class="jp">' + html + '</span><span class="tr">' + esc(tr) + "</span>";
  }

  // The story's call to action under Hoederer's line: a ready episode, one to open, or what the next one waits for.
  function storyCall() {
    if (!storyReady()) return "";
    var st = G.camp.story, m = st.map || {}, nx = m.next;
    if (storyDue()) {
      return '<div class="story-call">' + btn("Continue: " + sceneTitleShort(st.due[0]), "J", "primary", "story-now") +
        btn("Map", "M", "ghost", "map-open") + "</div>";
    }
    if (nx && nx.status === "open") {
      return '<div class="story-call"><div class="story-next"><b>New episode</b> · <span class="t">' + esc(nx.title || "") + "</span> · " + nx.cost + " supplies</div>" +
        btn("Open it", "J", "primary", "episode-open") + btn("Map", "M", "ghost", "map-open") + "</div>";
    }
    var why = nx ? nx.reason : "The road ahead isn't written yet.";
    return '<div class="story-call quiet">' + '<div class="story-next"><b>Next episode</b> · ' + esc(why) + "</div>" + btn("Map", "M", "ghost", "map-open") + "</div>";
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

  // The ledger (kanji) and the casebook (medic's shelf) share one layout. Figures are frozen when you answer (D72).
  function trackPanel(cls, eyebrow, title, deck, st, id, what) {
    if (!st) return "";
    var t = st.today || {}, w = st.week || {}, best = st.best;
    var tested = (t.answers || 0) - (t.intro || 0); // a word met for the first time is neither held nor lost
    var held = tested && t.lost != null ? Math.round(100 * (tested - t.lost) / tested) + "%" : "—";
    return '<section class="panel ledger ' + cls + '"><div class="panel-h"><div><div class="eyebrow">' + esc(eyebrow) + '</div><h2 class="panel-title">' + esc(title) + "</h2></div>" +
      '<div class="eyebrow">' + esc(deck || "") + "</div></div>" +
      '<div class="body"><div class="ledger-grid">' +
      metric("Today", fmt(t.answers || 0), fmt(t.answers || 0) === "1" ? what.replace(/s$/, "") : what, (t.new ? fmt(t.new) + " new · " : "") + mins((t.minutes || 0) * 60000)) +
      metric("Held today", held, "", tested && t.lost != null ? fmt(tested - t.lost) + " held · " + fmt(t.lost) + " lost" : "nothing yet") +
      metric("This week", fmt(w.answers || 0), what, w.days + " of 7 days · " + mins((w.minutes || 0) * 60000)) +
      metric("Streak", st.streak + (st.streak === 1 ? " day" : " days"), "", best ? "best: " + fmt(best.answers) + ", " + best.label : "no days yet") +
      "</div>" + inkChart(st.series, id, what) +
      '<div class="spark-caption"><span><span class="ic-key"></span> held <span class="ic-key lost"></span> lost' + (owns("wax") ? ' <span class="ic-key seal"></span> a day\'s work' : "") + ' · last 30 days, hover a day</span>' +
      "<span>" + fmt(st.total || 0) + " " + what + " in the camp so far" + (w.held_pct != null ? " · this week " + w.held_pct + "% held" : "") + "</span></div></div></section>";
  }
  function ledgerPanel() {
    var c = G.camp, h = c.history || {};
    return trackPanel("", "Your post", "The ledger", c.deck, h.kanji, "icK", "words");
  }
  function casebookPanel() {
    var c = G.camp, h = c.history || {}, st = c.studies || {};
    if (!st.deck && !(h.studies && h.studies.total)) return "";
    return trackPanel("casebook", "The medic's shelf", "The casebook", st.deck, h.studies, "icS", "cards");
  }

  function metric(k, v, unit, sub) {
    return '<div class="metric"><div class="k">' + esc(k) + '</div><div class="v">' + v + (unit ? '<span class="u">' + esc(unit) + "</span>" : "") + "</div>" +
      (sub ? '<div class="s">' + esc(sub) + "</div>" : "") + "</div>";
  }

  function bundleLine(word) {
    var t = G.camp.lang_today || {};
    return '<div class="medic-today"><div class="mt-line"><span>Today <b>' + fmt(t.cards || 0) + "</b> " + word +
      (t.bundles ? " · " + t.bundles + " bundle" + (t.bundles === 1 ? "" : "s") : "") + " · next bundle in <b>" + (t.to_next_bundle || 10) + "</b></span><span>" +
      (t.watch_done ? '<b class="good">done for today</b>' : "Finishing pays <b>+" + (t.watch_bonus || 10) + "</b>") + "</span></div></div>";
  }

  function siegePanel() {
    var s = G.camp.siege;
    var total = s.initial || s.remaining || 1;
    var kept = (100 * s.kept) / total, lost = (100 * s.lost) / total;
    var split = '<div class="bar bar-split"><i class="kept" style="width:' + kept + '%"></i><i class="lost" style="width:' + lost + '%"></i></div>' +
      '<div class="legend"><span><i style="background:var(--good)"></i>Held ' + fmt(s.kept) + '</span><span><i style="background:var(--bad)"></i>Lost ' + fmt(s.lost) +
      "</span><span>Unaccounted for " + fmt(s.remaining) + "</span></div>";
    var action, note = "", past = !!G.camp.past_siege, go = past ? "Count" : "Hold the line";
    if (!s.started) {
      action = btn("Begin the Siege", "Enter", "primary", "siege-intro");
    } else if (s.today >= s.cap) {
      action = btn(go, "", "primary", "noop").replace("<button", "<button disabled");
      note = '<div class="facts">Your share is done for today. The rest waits for tomorrow.</div>';
    } else {
      action = btn(go, "Enter", "primary", "siege-start");
    }
    if (past) note += '<div class="facts">The company is on the march. These are the words you still have to account for from Vell Toll: your book balances when the last of them is counted.</div>';
    return '<section class="panel order"><div class="panel-h"><div><div class="eyebrow">' + (past ? "Luke's ledger" : "Phase 1") + '</div><h2 class="panel-title">' + (past ? "The unfinished count" : "The Siege") + "</h2></div>" +
      '<div class="eyebrow">' + (s.started ? "Day share " + fmt(s.today) + " / " + fmt(s.cap) : "Not begun") + "</div></div>" +
      '<div class="body"><div class="big-number">' + fmt(s.remaining) + "<small>words unaccounted for</small></div>" +
      (s.started ? split : '<div class="facts">While you lay sick, words slipped. Read each one: what you still hold stays yours, and what you lost you take back on the march.</div>') +
      (s.started && s.remaining ? '<div class="facts"><span>About <b>' + fmt(s.days_left) + "</b> more day" + (s.days_left === 1 ? "" : "s") + " at <b>" + fmt(s.cap) + "</b> a day</span></div>" : "") +
      (s.started ? bundleLine("counted") : "") + note + '<div class="row">' + action + "</div></div></section>";
  }

  function contractPanel() {
    var k = G.camp.counts || { new: 0, learning: 0, review: 0 };
    var total = k.new + k.learning + k.review;
    return '<section class="panel order"><div class="panel-h"><div><div class="eyebrow">Phase 2 · The campaign</div><h2 class="panel-title">Your watch</h2></div></div>' +
      '<div class="body"><div class="big-number">' + fmt(total) + "<small>words on your watch</small></div>" +
      '<div class="chips"><span class="chip new"><b>' + fmt(k.new) + '</b>New</span><span class="chip learn"><b>' + fmt(k.learning) +
      '</b>Unsteady</span><span class="chip review"><b>' + fmt(k.review) + "</b>Held</span></div>" + bundleLine("words") +
      '<div class="row">' + (total ? btn("Take the watch", "Enter", "primary", "contract-start") : btn("Nothing due", "", "ghost", "noop")) + "</div></div></section>";
  }

  // The deck that isn't in front today: one line and its button, so both fit on a small screen.
  function slimSiege() {
    var s = G.camp.siege, past = !!G.camp.past_siege, open = !s.started || s.today < s.cap;
    return slim(past ? "Luke's ledger" : "Phase 1", past ? "The unfinished count" : "The Siege",
      "<b>" + fmt(s.remaining) + "</b> words unaccounted for" + (s.started ? " · today " + fmt(s.today) + " / " + fmt(s.cap) : ""),
      open ? btn(!s.started ? "Begin" : past ? "Count" : "Hold the line", "1", "", s.started ? "siege-start" : "siege-intro") : '<span class="slim-done">Done for today</span>');
  }
  function slimContract() {
    var k = G.camp.counts || {}, total = (k.new || 0) + (k.learning || 0) + (k.review || 0);
    return slim("The campaign", "Your watch", "<b>" + fmt(total) + "</b> words · " + fmt(k.new || 0) + " new",
      total ? btn("Take the watch", "1", "", "contract-start") : '<span class="slim-done">Nothing due</span>');
  }
  function slimStudies() {
    var st = G.camp.studies || {}, t = st.today || {}, total = studiesTotal();
    if (!st.deck) return slim("Studies", "The medic's shelf", "Choose a deck for your studies: psychology, or any other subject.", btn("Choose a deck", "", "", "open-settings"));
    return slim("Studies · " + st.deck, "The medic's shelf", "<b>" + fmt(total) + "</b> cards on the shelf · today " + fmt(t.answered || 0),
      total ? btn(t.answered ? "Back to the books" : "Open the books", "2", "", "studies-start") : '<span class="slim-done">Shelf clear</span>');
  }
  function slim(eyebrow, title, line, action) {
    return '<section class="panel slim"><div><div class="eyebrow">' + esc(eyebrow) + '</div><h2 class="panel-title">' + esc(title) + '</h2><div class="slim-line">' + line + "</div></div><div>" + action + "</div></section>";
  }

  // Which deck is in front: the one studied last, unless there is nothing left to do there today.
  function lead() {
    var c = G.camp, siege = c.phase === "siege", k = c.counts || {}, st = c.studies || {};
    var langOpen = siege ? !c.siege.started || c.siege.today < c.siege.cap : (k.new || 0) + (k.learning || 0) + (k.review || 0) > 0;
    if (!st.deck) return "language";
    if (c.first === "studies") return studiesTotal() || !langOpen ? "studies" : "language";
    return langOpen || !studiesTotal() ? "language" : "studies";
  }

  // Before v0.14 a held key could grade card after card. Asked about once, never acted on without the player.
  function hastyNotice() {
    var n = G.camp.hasty || 0;
    if (!n) return "";
    return '<section class="panel notice"><h2 class="panel-title">' + fmt(n) + " card" + (n === 1 ? "" : "s") + " to look at</h2>" +
      "<p>Until now, holding Space or Enter could grade cards you never read. That's fixed. " + (n === 1 ? "This one was" : "These were") +
      " graded Good less than half a second after appearing, so you may want to set " + (n === 1 ? "it" : "them") + " to be shown again.</p>" +
      '<div class="row">' + btn("Show in Anki", "", "", "hasty-show") + btn("Leave them", "", "ghost", "hasty-leave") + "</div></section>";
  }

  function studiesPanel() {
    var st = G.camp.studies || {};
    if (!st.deck) {
      return '<section class="panel order"><div class="panel-h"><div><div class="eyebrow">Studies</div><h2 class="panel-title">The medic\'s shelf</h2></div></div>' +
        '<div class="body"><div class="facts">The medic keeps books on how minds work, and how they come apart. Choose a deck for your studies in Settings: psychology, or any other subject.</div>' +
        '<div class="row">' + btn("Choose a deck", "", "", "open-settings") + "</div></div></section>";
    }
    var k = st.counts || { new: 0, learning: 0, review: 0 };
    var total = k.new + k.learning + k.review;
    var t = st.today || { answered: 0, crates: 0, to_next_crate: 10, goal: 0, completed: false };
    var lim = st.limits || {};
    var goalText = t.goal ? t.answered + " / " + t.goal + " cards" : "clear the shelf";
    var pct = t.goal ? Math.min(100, Math.round((t.answered / t.goal) * 100)) : (t.answered + total ? Math.round((t.answered / (t.answered + total)) * 100) : 0);
    var limitsText = lim.filtered ? "Filtered deck: shows what its search gathered" : (lim.new_today != null ? "<b>" + fmt(lim.new_today) + "</b> new today" : fmt(lim.new_usual) + " new a day") + " · " +
      (lim.review_today != null ? "<b>" + fmt(lim.review_today) + "</b> reviews today" : fmt(lim.review_usual) + " reviews a day");
    var day = t.worked ? '<b class="good">a day\'s work done</b>' : "<b>" + fmt(t.minutes || 0) + "</b> of " + (t.needed || 30) + " min today";
    var styles = { think: "Reveal, no typing", short: "Type short answers", type: "Write everything" };
    return '<section class="panel order medic">' + (owns("herbs") ? Chest.garland() : "") + '<div class="panel-h"><div><div class="eyebrow">Studies</div><h2 class="panel-title">The medic\'s shelf</h2></div>' +
      '<div class="eyebrow">' + esc(st.deck) + "</div></div>" +
      '<div class="body"><div class="big-number">' + fmt(total) + "<small>cards on the shelf</small></div>" +
      '<div class="chips"><span class="chip new"><b>' + fmt(k.new) + '</b>New</span><span class="chip learn"><b>' + fmt(k.learning) +
      '</b>Unsteady</span><span class="chip review"><b>' + fmt(k.review) + "</b>Held</span></div>" +
      '<div class="medic-today"><div class="mt-bar"><span style="width:' + pct + '%"></span></div>' +
      '<div class="mt-line"><span>Today <b>' + fmt(t.answered) + "</b> answered" + (t.crates ? " · " + t.crates + " crate" + (t.crates === 1 ? "" : "s") : "") +
      (t.completed ? ' · <b class="good">goal reached</b>' : " · next crate in <b>" + t.to_next_crate + "</b>") + "</span><span>" + day + "</span></div>" +
      '<div class="mt-line muted"><span>Goal: ' + esc(goalText) + " · " + limitsText + "</span><span>" + esc(styles[st.commit] || styles.think) + "</span></div></div>" +
      '<div class="row">' + (total ? btn(t.answered ? "Back to the books" : "Open the books", "Enter", "primary", "studies-start") : btn("Nothing on the shelf today", "", "ghost", "noop")) +
      btn("Plan today", "P", "ghost", "studies-plan") + "</div></div></section>";
  }

  // The medic's shelf planner: Anki's today-only limits, today's goal, answer style.
  function openStudiesPlan() {
    var st = G.camp.studies || {};
    if (!st.deck) { openSettings(); return; }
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

  function renderCamp(skipStory) {
    ambience(null);
    G.screen = "camp"; G.mode = null; G.card = null; G.session = null; G.history = []; G.momentum = 0; setMomentum();
    setLocus("The war table");
    setProgress(null);
    var c = G.camp;
    var jb = $("#btnJournal");
    if (jb) jb.classList.toggle("has-revised", !!(c.story && (c.story.journal || []).some(function (e) { return e.revised; })));
    var siege = c.phase === "siege";
    var line = c.line || (siege && !c.siege.started ? "He has not looked up from the map yet." : "");
    var quiet = !c.line || c.line_kind === "narr";
    var studies = lead() === "studies", chest = c.chest && (c.studies || {}).deck ? Chest.strip(c.chest, btn("Open", "C", "", "chest-open")) : "";
    var lang = siege ? siegePanel : contractPanel, langSlim = siege ? slimSiege : slimContract;
    $("#screen").innerHTML = '<div class="camp">' + commanderPanel(line, quiet, false, c.line_kind === "jp" ? (c.line_tr || " ") : null) +
      '<div class="camp-side">' + hastyNotice() + (studies ? studiesPanel() + chest + langSlim() + casebookPanel() + ledgerPanel() : lang() + slimStudies() + chest + ledgerPanel() + casebookPanel()) + "</div></div>";
    $("#screen").scrollTop = 0;
    var keys = [["Enter", studies ? "Open the books" : siege ? (c.siege.started ? "Hold the line" : "Begin") : "Take the watch"]];
    if (studies) keys.push(["1", siege ? "The Siege" : "The watch"]);
    else if (studiesTotal()) keys.push(["2", "Open the books"]);
    if (studies) keys.push(["P", "Plan today"]);
    if (chest) keys.push(["C", "Chest"]);
    if (storyDue()) keys.push(["J", "Story"]);
    else if (episodeOpen()) keys.push(["J", "New episode"]);
    if (storyReady()) keys.push(["M", "Map"]);
    keys.push(["Esc", "Menu"]);
    setHotkeys(keys);
    if (window.Unease) Unease.start(c.clarity ? c.clarity.tier : 0, G.settings.horror_effects || "full");
    if (!skipStory) maybeStory();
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
    G.session = { answered: 0, right: 0, checked: 0, again: 0, good: 0, met: 0, kept: 0, lost: 0, typos: 0, overrides: 0, timeMs: 0, bestMomentum: 0 };
    G.history = [];
    G.momentum = 0; setMomentum();
    nextCard();
  }

  function nextCard() {
    G.busy = true;
    return Bridge.call(G.mode + ".next").then(function (res) {
      G.busy = false;
      if (res.done) { renderDebrief(res); return; }
      G.card = res.card;
      G.status = res.status || null;
      G.counts = res.counts || null;
      G.check = null;
      G.commitText = "";
      if (G.mode === "studies") G.phase = G.card.check === "typed" && (G.settings.studies_commit || "think") !== "think" ? "sprompt" : "scommit";
      if (G.mode === "studies" && res.today) G.studiesToday = res.today;
      else G.phase = G.mode === "contract" && G.card.kind === "new" ? "dossier" : "prompt";
      G.shownAt = performance.now();
      $("#screen").scrollTop = 0; // a long card before this one may have been read to its end
      renderEncounter();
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
    if (ph === "wrong") verdict = '<div class="verdict bad">' + typed + "Lost. " + 'The reading is <span class="jp">' + esc(c.readings.join("・")) + "</span></div>";
    if (ph === "reveal" || ph === "final") {
      var note = ck.typo ? "Held · a slip of the tongue" : ck.override ? "Held · another valid reading" : "Held" + (G.momentum >= 3 ? " · " + G.momentum + " in a row" : "");
      verdict = '<div class="verdict ' + (ck.typo || ck.override ? "warn" : "good") + '">' + typed + esc(note) + "</div>";
    }
    var reveal = ph === "dossier" || answered ? revealHtml(c) : "";
    return head + input + verdict + reveal;
  }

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
    ambience(G.mode === "studies" ? "tent" : "battle");
    if (window.Unease) Unease.stop();
    if (G.mode === "studies") { renderStudy(); return; }
    var c = G.card, b = badgeFor(c);
    setLocus(G.mode === "siege" ? (G.camp.past_siege ? "The unfinished count" : "The Siege") : "The watch");
    updateProgress();
    var meta = [];
    if (c.lapses) meta.push("slipped " + c.lapses + "×");
    if (c.kana_only) meta.push("kana word");
    var right = G.mode === "siege" && G.status
      ? fmt(G.status.remaining) + " unaccounted for"
      : G.counts ? "New " + G.counts.new + " · Unsteady " + G.counts.learning + " · Held " + G.counts.review : "";
    $("#screen").innerHTML = '<div class="encounter">' +
      '<div class="enc-head"><span class="badge ' + b[0] + '">' + b[1] + "</span><span>" + esc(meta.join(" · ")) + "</span>" +
      (c.flag === 1 ? '<span class="flagged">● flagged</span>' : "") + '<span class="spacer"></span><span>' + esc(right) + "</span></div>" +
      '<section class="panel plate' + (c.leech ? " elite" : "") + '" id="plate">' + plateHtml() + "</section>" +
      '<div class="actions">' + actionsHtml() + "</div>" +
      '<div class="enc-foot"><span>' + (G.mode === "siege" ? "Held " + G.session.kept + " · Lost " + G.session.lost : "Held " + G.session.good + " · Lost " + G.session.again) +
      "</span><span>" + (G.history.length ? "Ctrl+Z undo · " : "") + "E edit · B bury · S suspend · F flag</span></div></div>";
    setHotkeys([["Esc", "Pause"]]);
    var input = $("#answer");
    if (input && G.phase === "prompt") {
      if (window.wanakana) wanakana.bind(input, { IMEMode: true });
      input.focus();
    }
  }

  function flash(cls) {
    var p = $("#plate");
    if (!p) return;
    p.classList.remove("hit", "miss");
    void p.offsetWidth;
    p.classList.add(cls);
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
      renderEncounter(); flash("hit"); sfx("hit", G.momentum); autoplay();
    } else if (res.verdict === "typo") {
      G.phase = "typo"; renderEncounter(); sfx("click");
    } else {
      markWrong();
    }
  }

  function markWrong() {
    G.momentum = 0; setMomentum();
    G.phase = "wrong"; renderEncounter(); flash("miss"); sfx(G.mode === "siege" ? "fall" : "miss"); autoplay();
  }

  function dontKnow() { G.check = { verdict: "wrong", typed: "" }; markWrong(); }

  function acceptTypo() {
    G.check.typo = true;
    G.phase = G.card.kana_only ? "final" : "reveal";
    renderEncounter(); flash("hit"); sfx("hit", G.momentum); autoplay();
  }

  function acceptOverride() {
    if (!G.check || !G.check.typed) { toast("There is nothing typed to accept."); return; }
    G.check.override = true;
    G.phase = G.card.kana_only ? "final" : "reveal";
    renderEncounter(); sfx("click");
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
    };
    var studies = G.mode === "studies";
    if (studies) { meta.nid = G.card.cid; meta.checked = G.card.check === "typed"; }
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
      if (ck.typo) s.typos += 1;
      if (ck.override) s.overrides += 1;
      s.bestMomentum = Math.max(s.bestMomentum, G.momentum);
      if (studies && meta.checked) s.checked += 1;
      G.history.push({ rating: rating, reading_right: meta.reading_right, typo: !!ck.typo, override: !!ck.override, time: meta.time_ms, studies: studies, checked: !!meta.checked, dossier: !!opts.dossier });
      if (!studies && res) {
        if (res.lang_today) G.langToday = res.lang_today;
        if (res.paid) {
          G.supplies += res.paid; setSupplies();
          s.paid = (s.paid || 0) + res.paid;
          toast("A bundle of supplies: +" + res.paid, 1800);
          sfx("charge");
        }
      }
      if (studies && res) {
        if (res.today) G.studiesToday = res.today;
        if (res.paid) {
          G.supplies += res.paid; setSupplies();
          s.paid = (s.paid || 0) + res.paid;
          G.history[G.history.length - 1].paid = res.paid;
          toast(res.goal ? "Today's goal reached: +" + res.paid + " supplies" : "A crate of supplies: +" + res.paid, 2600);
          sfx("crate");
        }
      }
      if (res && res.line) toastLine(res.line);
      nextCard();
    }, function (err) {
      // whatever went wrong, never leave the player on a card that can't be answered: show what Anki has next
      G.busy = false; toastError(err); nextCard();
    });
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
      var refund = res && res.refund != null ? res.refund : (h.studies ? 0 : 1);
      if (refund) { G.supplies = Math.max(0, G.supplies - refund); setSupplies(); }
      if (refund) G.session.paid = Math.max(0, (G.session.paid || 0) - refund);
      if (res && res.today) G.studiesToday = res.today;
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
    var speech = lines.map(esc).join("<br><br>") || "…";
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
      (dl.bundles ? " · " + fmt(dl.bundles) + " bundle" + (dl.bundles === 1 ? "" : "s") : "") +
      (wb ? " · <b>+" + wb + "</b> for finishing the " + (siege ? "day's share" : "watch") : "") +
      (res.siege_bonus ? " · <b>+" + res.siege_bonus + "</b> for " + (G.camp.past_siege ? "finishing the count" : "breaking the Siege") : "") + "</div>";
    if (res.siege_bonus) { G.supplies += res.siege_bonus; setSupplies(); }
    $("#screen").innerHTML = '<div class="debrief">' + commanderPanel(speech, false) +
      '<section class="panel debrief-stats"><div class="eyebrow">' + (siege ? (G.camp.past_siege ? "The unfinished count" : "The Siege") : "The watch") + '</div><h2 class="panel-title">' +
      (res.fell ? "Enough for now" : siege ? (G.camp.past_siege ? (res.broken ? "The book balances" : "Counted for today") : (res.broken ? "The siege is broken" : "The wall holds")) : "Watch done") + "</h2>" +
      '<div class="ledger-grid">' + grid + "</div>" + extra +
      debriefRow() + "</section></div>";
    G.card = null;
  }
  // The last answer can still be taken back from the summary, like any other.
  function debriefRow() {
    var can = G.history.length > 0;
    setHotkeys([["Enter", "Back to camp"]].concat(can ? [["Ctrl+Z", "Take back the last answer"]] : [], [["Esc", "Menu"]]));
    return '<div class="row">' + btn("Back to camp", "Enter", "primary", "to-camp") + (can ? btn("Undo the last answer", "Ctrl+Z", "ghost", "undo") : "") + "</div>";
  }

  function fallBack() {
    closeOverlay();
    if (G.screen !== "encounter") return;
    Bridge.call("fell_back").then(function (res) {
      renderDebrief({ line: res.line, status: res.status || G.status, later: 0, today: res.today, day_ledger: res.day_ledger, fell: true });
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

  function studyFront(c) {
    var parts = c.prompt_parts && c.prompt_parts.length ? c.prompt_parts : [{ role: "question", html: c.prompt, field: "" }];
    var labels = parts.filter(function (p) { return p.role === "label"; });
    var badges = parts.filter(function (p) { return p.role === "badge"; });
    var qs = parts.filter(function (p) { return p.role === "question"; });
    if (!qs.length) qs = [{ html: c.prompt }];
    var meta = labels.length || badges.length
      ? '<div class="sq-meta">' + labels.map(function (p) { return '<span class="sq-label" title="' + esc(p.field) + '">' + p.html + "</span>"; }).join('<span class="sq-sep">/</span>') +
        '<span class="spacer"></span>' + badges.map(function (p) { return '<span class="sq-badge" title="' + esc(p.field) + '">' + p.html + "</span>"; }).join("") + "</div>"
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
    var t = G.studiesToday;
    var today = t ? "Today " + t.answered + (t.completed ? " · goal reached" : " · crate in " + t.to_next_crate) + (t.worked ? " · a day's work done" : " · " + (t.minutes || 0) + " of " + (t.needed || 30) + " min") : "";
    var body = studyFront(c);
    if (ph === "sprompt" || ph === "stypo") {
      body += '<div class="answer-wrap wide"><input id="answer" class="answer study-input" autocomplete="off" spellcheck="false" ' +
        (ph === "sprompt" ? "" : "disabled ") + 'value="' + esc(ph === "sprompt" ? "" : ck.typed || "") + '" placeholder="type the answer"></div>' +
        '<div class="hint" id="hint">' + (ph === "sprompt" ? "Enter to answer · Shift+Enter if you don't know it" : "") + "</div>";
    }
    var writing = style === "type" && c.check !== "typed";
    if (ph === "scommit") {
      body += writing
        ? '<textarea id="commit" class="commit" placeholder="Write your answer roughly, in your own words"></textarea><div class="hint">Ctrl+Enter to reveal</div>'
        : '<div class="hint sq-hint">Answer it in your head, then reveal</div>';
    }
    var typed = ck.typed ? '<span class="typed ' + (ph === "swrong" ? "bad" : "good") + '">' + esc(ck.typed) + "</span>" : "";
    if (ph === "stypo") body += '<div class="verdict warn">One slip from <b>' + esc(ck.closest) + "</b>. A typo?</div>";
    if (ph === "swrong") body += '<div class="verdict bad">' + typed + "Lost.</div>";
    if (ph === "sright") body += '<div class="verdict ' + (ck.typo || ck.override ? "warn" : "good") + '">' + typed +
      (ck.typo ? "Held · a typo" : ck.override ? "Held · another valid answer" : "Held" + (G.momentum >= 3 ? " · " + G.momentum + " in a row" : "")) + "</div>";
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
    $("#screen").innerHTML = '<div class="encounter study">' +
      '<div class="enc-head"><span class="badge ' + b[0] + '">' + b[1] + "</span><span>" + esc(meta.join(" · ")) + "</span>" +
      (c.flag === 1 ? '<span class="flagged">● flagged</span>' : "") + '<span class="spacer"></span><span>' + esc(today) + "</span>" + (t && owns("glass") ? Chest.glass(t.minutes || 0, t.needed || 30, t.worked) : "") +
      '<button class="link-btn" data-action="s-layout" title="Choose which field is the question">Layout</button></div>' +
      '<section class="panel plate study-plate page' + (c.leech ? " elite" : "") + '" id="plate">' + (t && owns("ribbon") ? Chest.ribbon((t.crate_size || 10) - t.to_next_crate, t.crate_size || 10) : "") + body + "</section>" +
      '<div class="actions study-actions">' + actions + '<button class="more-below" data-action="read-on" hidden>' + kbd("Space") + " read on</button></div>" +
      '<div class="enc-foot"><span>This sitting: held ' + G.session.good + " · lost " + G.session.again + "</span><span>" +
      (G.history.length ? "Ctrl+Z undo · " : "") + "L layout · E edit · B bury · S suspend · F flag · Esc pause</span></div></div>";
    setHotkeys([]);
    var scr = $("#screen"), bar = $(".study-actions");
    if (scr && bar) bar.classList.toggle("stuck", scr.scrollHeight > scr.clientHeight + 4);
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
  function studyMarkWrong() { G.momentum = 0; setMomentum(); G.phase = "swrong"; renderEncounter(); flash("miss"); sfx("fizzle"); }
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
    G.phase = "scompare"; renderEncounter();
  }

  // ---------- reading long cards from the keyboard ----------
  // How much of the card is still hidden below (behind the grade buttons counts as hidden).
  function below() {
    var scr = $("#screen"), end = $("#plate .sa-wrap") || $("#plate .compare"), bar = $(".actions");
    if (!scr || !end || !bar) return 0;
    return end.getBoundingClientRect().bottom - Math.min(bar.getBoundingClientRect().top + (bar.classList.contains("stuck") ? 14 : 0), scr.getBoundingClientRect().bottom);
  }
  function showMore() { var m = $(".more-below"); if (m) m.hidden = !(G.phase === "scompare" || G.phase === "sright" || G.phase === "swrong") || below() < 10; }
  function readOn(dir, small) {
    var scr = $("#screen"), step = small ? 70 : Math.max(120, scr.clientHeight * 0.62);
    scr.scrollBy({ top: dir * step, behavior: small || document.body.classList.contains("reduce") || document.body.classList.contains("quick") ? "auto" : "smooth" });
  }
  // Arrows, Page Up/Down, Home and End move the page; typing in a box keeps its own arrows and Home/End.
  function scrollKey(e) {
    var k = e.key, tag = e.target && e.target.tagName, typing = tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT";
    if (e.ctrlKey || e.metaKey || e.altKey) return false;
    if (k === "PageDown" || k === "PageUp") readOn(k === "PageDown" ? 1 : -1);
    else if (typing) return false;
    else if (k === "ArrowDown" || k === "ArrowUp") readOn(k === "ArrowDown" ? 1 : -1, true);
    else if (k === "Home") $("#screen").scrollTop = 0;
    else if (k === "End") $("#screen").scrollTop = $("#screen").scrollHeight;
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
      else if (lower === "e") editCard();
      else if (lower === "b") cardTool("card.bury", "Buried until tomorrow.", true);
      else if (lower === "s") cardTool("card.suspend", "Suspended. Unsuspend it in Anki's browser.", true);
      else if (lower === "f") cardTool("card.flag", "", false);
      else handled = false;
    }
    if (handled) e.preventDefault();
  }

  function renderStudyDebrief(res) {
    var s = G.session || { answered: 0 };
    var bonus = res.bonus || 0, t = res.today || G.studiesToday || {};
    if (bonus) { G.supplies += bonus; setSupplies(); s.paid = (s.paid || 0) + bonus; }
    if (s.answered && (bonus || s.paid)) sfx("complete");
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
    $("#screen").innerHTML = '<div class="debrief">' + commanderPanel(res.line || "…", false) +
      '<section class="panel debrief-stats"><div class="eyebrow">Studies</div><h2 class="panel-title">' + (bonus ? "The shelf is clear" : "The books are closed") + "</h2>" +
      '<div class="ledger-grid">' + grid + "</div>" + extra + debriefRow() + "</section></div>";
    G.card = null;
  }

  // ---------- overlays ----------
  function openOverlay(html, onKey) {
    var o = $("#overlay");
    o.innerHTML = html;
    o.hidden = false;
    G.overlay = { onKey: onKey };
  }
  function closeOverlay() {
    var o = $("#overlay");
    var wasCustomize = !!o.querySelector(".customize, .plan, .ch-page");
    o.hidden = true; o.innerHTML = "";
    G.overlay = null;
    if (wasCustomize && G.screen === "camp") renderCamp(true);
    if (wasCustomize && G.screen === "chest") renderChest();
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
    var vol = '<input type="range" min="0" max="1" step="0.05" value="' + s.sfx_volume + '" data-setting="sfx_volume">';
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
        setting("Horror effects", "How far the camp can unsettle you when Luke's mind is slipping.", pickOne("horror_effects", [["full", "Full"], ["reduced", "Reduced"], ["off", "Off"]], s.horror_effects || "full")),
        setting("Quick mode", "Skip animations on tired days.", toggle("quick_mode")),
        setting("Reduce motion", "No embers, no sway.", toggle("reduce_motion")),
        setting("Portraits, names and reading", "Faces for Hoederer and the cast, your name, story text size and speed.", btn("Customize", "", "", "customize")),
      ]) +
      group("Sound", false, [
        setting("Sound effects", "Volume.", vol),
        setting("Ambience", "Distant fighting under the Siege and the watch; a fire at the medic's shelf.", toggle("ambience")),
        setting("Play word audio", "When the answer is shown.", toggle("autoplay_word_audio")),
        setting("Play sentence audio", "After the word audio.", toggle("autoplay_sentence_audio")),
        setting("Sound test", "Each press plays a different take.", '<div class="snd-test">' +
          [["hit", "Hit"], ["heavy", "Streak"], ["miss", "Wrong"], ["charge", "Bundle"], ["heal", "Heal"], ["fizzle", "Fizzle"], ["crate", "Crate"], ["complete", "Victory"]].map(function (k) {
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
      closeOverlay(); applyCamp(res.camp); G.storyLoaded = false; renderCamp(true);
      toast("Save imported.", 3000);
    }, toastError);
  }

  function saveSetting(key, value) {
    return Bridge.call("settings.set", { key: key, value: value }).then(function (res) {
      G.settings = res.settings;
      if (G.camp) G.camp.settings = res.settings;
      applySettings();
      if (key === "deck" || key === "siege_daily_cap" || key === "studies_deck") {
        reloadCampQuiet().then(function () { if (key === "studies_deck" && $("#overlay .plan")) openStudiesPlan(); });
      }
      else if (key === "horror_effects" && G.screen === "camp") renderCamp(true);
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
    ambience(null);
    G.storyPlaying = true;
    if (window.Unease) Unease.stop();
    return loadStory().then(function () { return Bridge.call("story.known"); }).then(function (k) {
      var siege = G.camp.siege || {};
      return Scene.play({
        id: id, replay: !!replay, title: sceneTitle(id), vars: G.camp.story.vars, known: k.known,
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
    renderMap();
  }
  function renderMap() {
    ambience(null);
    G.screen = "map"; G.card = null;
    if (window.Unease) Unease.stop();
    setLocus("The campaign map");
    setProgress(null);
    var st = G.camp.story, m = st.map || { legs: [] }, nx = m.next;
    var leg = (m.legs || [])[G.mapLeg] || m.legs[0] || { nodes: [] };
    var rows = (leg.nodes || []).map(function (n, i) {
      var isNext = nx && nx.id === n.id;
      var title = n.title || (n.status === "hidden" ? "Not yet" : "—");
      var action = "";
      if (n.status === "seen") action = '<button class="ep-act" data-action="replay" data-id="' + esc(n.id) + '">Replay</button>';
      else if (n.status === "ready") action = '<button class="ep-act hot" data-action="episode-play" data-id="' + esc(n.id) + '">Play</button>';
      else if (isNext && n.status === "open") action = '<button class="ep-act hot" data-action="episode-open">Open · ' + n.cost + "</button>";
      return '<div class="ep-row st-' + n.status + (isNext ? " is-next" : "") + '"><span class="ep-n">' + (i + 1) + '</span><span class="ep-dot"></span>' +
        '<span class="ep-t">' + esc(title) + (isNext && n.reason ? '<small>' + esc(n.reason) + "</small>" : n.status !== "hidden" ? "<small>" + esc(CampaignMap.statusText(n.status)) + "</small>" : "") +
        "</span>" + action + "</div>";
    }).join("");
    var legName = leg.leg === 0 ? (leg.title || "Vell Toll") : (leg.title || "Uncharted");
    var legEyebrow = leg.leg === 0 ? "Part One · the Siege" : leg.leg === CampaignMap.legCount ? "The end of the road" : "Leg " + leg.leg + " of the march";
    var nextCard = "";
    if (nx && nx.leg !== leg.leg) {
      nextCard = '<div class="ep-next"><div class="eyebrow">Next episode</div><div>' + esc(nx.title || "Further along the road") + "</div><small>" +
        esc(nx.status === "open" ? "Ready to open for " + nx.cost + " supplies" : nx.reason) + "</small>" +
        (nx.status === "open" ? '<div class="row">' + btn("Open · " + nx.cost, "Enter", "primary", "episode-open") + "</div>" : "") + "</div>";
    } else if (!nx && !storyDue()) {
      nextCard = '<div class="ep-next"><div class="eyebrow">The road ahead</div><small>Nothing more is written yet. New episodes arrive with updates.</small></div>';
    }
    var mt = G.camp.meters || {};
    var SCALE = { trust: 40, respect: 15, bond: 30 };
    var meter = function (k, label) {
      var v = mt[k] || 0, gate = mt.next && mt.next[k] ? mt.next[k] : 0, goal = gate || SCALE[k];
      var pctv = Math.min(100, Math.round((100 * v) / goal));
      return '<div class="mtr" title="' + (gate ? "Needed for his next stage, with the story's next turn: " + gate : "") + '"><span>' + label + '</span><i><b style="width:' + pctv + '%"></b></i><em>' + fmt(v) + (gate ? " / " + fmt(gate) : "") + "</em></div>";
    };
    var sw = m.study || { minutes: 0, needed: 30, done: false };
    var progress = '<div class="mtr study' + (sw.done ? " done" : "") + '"><span>Today</span><i><b style="width:' + Math.min(100, Math.round((100 * sw.minutes) / (sw.needed || 30))) + '%"></b></i><em>' +
      (sw.done ? "done" : fmt(sw.minutes) + " / " + fmt(sw.needed) + " min") + "</em></div>";
    var side = '<aside class="panel map-side"><div class="eyebrow">' + esc(legEyebrow) + '</div><h2 class="panel-title">' + esc(legName) + "</h2>" +
      '<div class="ep-list">' + (rows || '<p class="muted">Fog. Nobody has walked this road yet.</p>') + "</div>" + nextCard +
      '<div class="mp-foot"><div class="eyebrow">Hoederer · ' + esc(mt.stage_name || "") + "</div>" + meter("trust", "Trust") + meter("respect", "Respect") + meter("bond", "Bond") +
      progress + '<p class="muted small">An episode opens after ' + fmt(sw.needed) + " minutes of study in a day, on any deck (or a finished watch or Siege share), and costs " + (m.cost || 30) + " supplies. One a day." +
      (m.opened_today ? " <b>Today's episode is opened.</b>" : "") + "</p></div></aside>";
    $("#screen").innerHTML = '<div class="map-screen"><section class="panel map-panel"><div class="panel-h"><div><div class="eyebrow">The campaign</div>' +
      '<h2 class="panel-title">The road north</h2></div><div class="mp-legend"><span class="lg seen"></span>Played<span class="lg ready"></span>Opened<span class="lg open"></span>Next<span class="lg hidden"></span>Ahead</div></div>' +
      '<div class="map-wrap">' + CampaignMap.svg(m, G.mapLeg) + "</div></section>" + side + "</div>";
    var keys = [];
    if (storyDue()) keys.push(["Enter", "Play"]); else if (episodeOpen()) keys.push(["Enter", "Open the next episode"]);
    keys.push(["←→", "Legs"], ["M", "Back to camp"], ["Esc", "Menu"]);
    setHotkeys(keys);
  }
  function mapKey(e) {
    var k = e.key;
    if (k === "m" || k === "M") { e.preventDefault(); renderCamp(true); }
    else if (k === "Enter") {
      e.preventDefault();
      if (storyDue()) playFromMap(G.camp.story.due[0]);
      else if (episodeOpen()) openEpisode(G.camp.story.map.next.id);
    } else if (k === "ArrowLeft" || k === "ArrowRight") {
      e.preventDefault();
      var legs = (G.camp.story.map || {}).legs || [], d = k === "ArrowLeft" ? -1 : 1, i = G.mapLeg;
      do { i += d; } while (i >= 0 && i < legs.length && !legs[i].reached);
      if (i >= 0 && i < legs.length) { G.mapLeg = i; renderMap(); }
    }
  }
  function mapNode(id) {
    var n = mapNodes().filter(function (x) { return x.id === id; })[0];
    if (!n) return;
    if (G.mapLeg !== n.leg) { G.mapLeg = n.leg; renderMap(); return; }
    if (n.status === "seen") replayScene(id);
    else if (n.status === "ready") playFromMap(id);
    else if (n.status === "open") openEpisode(id);
  }
  function openEpisode(id) {
    if (G.busy) return;
    G.busy = true;
    Bridge.call("story.unlock", { id: id }).then(function (res) {
      G.busy = false;
      G.camp.story = res.story; G.supplies = res.supplies; setSupplies();
      toast("Episode opened: −" + ((res.story.map || {}).cost || 30) + " supplies", 2200);
      sfx("complete");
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

  // ---------- the medic's chest ----------
  function openChest() {
    if (!G.camp.chest) return;
    var ch = G.camp.chest;
    G.chest = { tab: ch.unread ? "margins" : "stores", sel: ((ch.items.filter(function (i) { return !i.owned; })[0] || ch.items[0]) || {}).id };
    renderChest();
  }
  function renderChest() {
    if (window.Unease) Unease.stop();
    ambience("tent");
    G.screen = "chest"; G.card = null; G.mode = null; setMomentum();
    setLocus("The medic's chest");
    setProgress(null);
    $("#screen").innerHTML = Chest.screen(G.camp.chest, { tab: G.chest.tab, selected: G.chest.sel, supplies: fmt(G.supplies), button: btn });
    $("#screen").scrollTop = 0;
    setHotkeys([["↑↓", "Choose"], ["←→", "Stores or margins"], ["Enter", G.chest.tab === "stores" ? "Trade" : "Read"], ["C", "Back to camp"]]);
  }
  function chestSel() { return G.camp.chest.items.filter(function (i) { return i.id === G.chest.sel; })[0]; }
  function chestTrade() {
    var it = chestSel();
    if (G.busy || !it || it.owned) return;
    G.busy = true;
    Bridge.call("chest.trade", { item: it.id }).then(function (res) {
      G.busy = false;
      G.camp.chest = res.chest; G.supplies = res.supplies; G.camp.supplies = res.supplies; setSupplies();
      applyKit();
      sfx(it.id === "bell" ? "bell" : "crate");
      renderChest();
      var piece = $(".chest-svg .pc-" + it.id);
      if (piece) piece.classList.add("fresh");
      toast("Traded: " + esc(it.name.toLowerCase()) + ". −" + it.price + " supplies", 2600);
    }, function (err) { G.busy = false; toastError(err); });
  }
  function chestRead(id) {
    var ch = G.camp.chest, n = ch.notes.filter(function (x) { return x.id === id; })[0];
    if (!n) return;
    G.chest = G.chest || {}; G.chest.note = id; G.chest.tab = "margins";
    openOverlay(Chest.page(n) + '<div class="row chp-row">' + btn("Close the book", "Enter", "primary", "close-overlay") + "</div>", function (e) { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); closeOverlay(); } });
    if (!n.read) Bridge.call("chest.read", { id: id }).then(function (res) { G.camp.chest = res.chest; }, toastError);
  }
  function chestKey(e) {
    var k = e.key, ch = G.camp.chest, stores = G.chest.tab === "stores";
    if (k === "c" || k === "C") { e.preventDefault(); renderCamp(true); return; }
    if (k === "ArrowLeft" || k === "ArrowRight") { e.preventDefault(); G.chest.tab = stores ? "margins" : "stores"; renderChest(); return; }
    var list = stores ? ch.items : ch.notes, key = stores ? "sel" : "note", ids = list.map(function (i) { return i.id; }), at = ids.indexOf(G.chest[key]);
    if (k === "ArrowDown" || k === "ArrowUp") {
      e.preventDefault();
      if (!ids.length) return;
      G.chest[key] = ids[Math.max(0, Math.min(ids.length - 1, at < 0 ? 0 : at + (k === "ArrowDown" ? 1 : -1)))];
      renderChest();
      if (!stores) { var row = $('.ch-row[data-id="' + G.chest.note + '"]'); if (row) row.classList.add("on"); }
    } else if (k === "Enter") {
      e.preventDefault();
      if (stores) chestTrade();
      else { var fresh = ch.notes.filter(function (n) { return !n.read; })[0]; if (ids.length) chestRead(at >= 0 ? G.chest.note : fresh ? fresh.id : ids[0]); }
    }
  }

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
    if (!el) return;
    var a = el.dataset.action;
    var map = {
      "siege-intro": openSiegeIntro, "siege-start": function () { startSession("siege"); }, "contract-start": function () { startSession("contract"); },
      "siege-begin": beginSiege, "close-overlay": closeOverlay, "open-settings": openSettings, "fall-back": fallBack,
      "quit": function () { Bridge.call("quit"); }, "open-portraits": function () { Bridge.call("open_portraits").catch(toastError); },
      "to-camp": reloadCamp, "submit": submit, "dont-know": dontKnow, "typo": acceptTypo, "not-typo": markWrong, "override": acceptOverride,
      "continue-wrong": function () { finish("again"); }, "meaning-yes": function () { finish("good"); }, "meaning-no": function () { sfx(G.mode === "siege" ? "fall" : "miss"); finish("again"); },
      "continue-right": function () { finish("good"); }, "learn": function () { finish("again", { dossier: true }); },
      "test-now": function () { G.phase = "prompt"; renderEncounter(); },
      "play-word": function () { play(G.card && G.card.word_audio); }, "play-sentence": function () { play(G.card && G.card.sentence_audio); },
      "toggle": function () { var k = el.dataset.key; saveSetting(k, !G.settings[k]).then(function () { el.classList.toggle("on", !!G.settings[k]); }); },
      "studies-start": function () { startSession("studies"); },
      "s-submit": studySubmit, "s-dontknow": studyDontKnow, "s-typo": studyAcceptTypo, "s-nottypo": studyMarkWrong,
      "s-override": studyOverride, "s-reveal": studyReveal, "s-layout": openStudyLayout,
      "studies-plan": openStudiesPlan, "studies-rebuild": rebuildShelf, "undo": undo, "read-on": function () { readOn(1); },
      "chest-open": openChest, "chest-pick": function () { G.chest.tab = "stores"; G.chest.sel = el.dataset.id; renderChest(); },
      "chest-tab": function () { G.chest.tab = el.dataset.tab; renderChest(); }, "chest-trade": chestTrade, "chest-read": function () { chestRead(el.dataset.id); },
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
        try { var k = el.dataset.k; if (k === "charge" || k === "charge_big") Sfx.charge(k === "charge_big"); else if (k === "crate") Sfx.crate(); else Sfx.play(k); } catch (e) { /* audio is optional */ }
      },
      "snd-folder": function () { Bridge.call("open_sounds").catch(toastError); },
      "map-close": function () { renderCamp(true); },
      "map-leg": function () { G.mapLeg = Number(el.dataset.leg); renderMap(); },
      "map-node": function () { mapNode(el.dataset.id); },
      "episode-open": function () { var nx = G.camp.story.map.next; if (nx) openEpisode(nx.id); },
      "episode-play": function () { G.storySnooze = false; playFromMap(el.dataset.id); },
      "cz-who": function () { G.cz.who = el.dataset.who; G.cz.slot = el.dataset.slot; openCustomize(); },
      "cz-slot": function () { G.cz.slot = el.dataset.slot; openCustomize(); },
      "cz-choose": czChoose, "cz-remove": czRemove, "cz-reset": czReset, "cz-name": czSaveName,
    };
    if (map[a]) {
      e.preventDefault();
      try { map[a](); } catch (err) { reportError(err, "action"); }
    }
  }

  function onKey(e) {
    if (window.Scene && Scene.active()) { Scene.onKey(e); return; }
    if (G.storyPlaying) { e.preventDefault(); return; }
    var tag = e.target && e.target.tagName;
    // A held key must never answer, grade or open anything: only typing and scrolling may repeat.
    if (e.repeat) {
      var typed = (tag === "INPUT" || tag === "TEXTAREA") && e.key !== "Enter";
      if (!typed && !((G.screen === "encounter" || G.screen === "camp" || G.screen === "debrief") && !G.overlay && scrollKey(e))) e.preventDefault();
      return;
    }
    if (G.overlay && (tag === "INPUT" || tag === "TEXTAREA") && e.target.type !== "range" && e.key !== "Escape") return; // let text fields type
    if (e.key === "Escape") {
      e.preventDefault(); e.stopPropagation();
      if (G.overlay) closeOverlay(); else openPause();
      return;
    }
    if (G.overlay) { if (G.overlay.onKey) G.overlay.onKey(e); return; }
    if (G.busy) return;
    if (G.screen !== "map" && G.screen !== "chest" && scrollKey(e)) return;
    if (G.screen === "camp") {
      if (e.key === "Enter") { e.preventDefault(); campPrimary(); }
      else if (e.key === "1") { e.preventDefault(); startLanguage(); }
      else if ((e.key === "c" || e.key === "C") && G.camp.chest && (G.camp.studies || {}).deck) { e.preventDefault(); openChest(); }
      else if (e.key === "2" && studiesTotal()) { e.preventDefault(); startSession("studies"); }
      else if ((e.key === "p" || e.key === "P") && G.camp.studies && G.camp.studies.deck) { e.preventDefault(); openStudiesPlan(); }
      else if ((e.key === "j" || e.key === "J") && storyDue()) { e.preventDefault(); G.storySnooze = false; maybeStory(true); }
      else if ((e.key === "j" || e.key === "J") && episodeOpen()) { e.preventDefault(); openEpisode(G.camp.story.map.next.id); }
      else if ((e.key === "m" || e.key === "M") && storyReady()) { e.preventDefault(); openMap(); }
      else if ((e.key === "t" || e.key === "T") && G.camp.line_kind === "jp") { e.preventDefault(); document.body.classList.toggle("show-tr"); }
      return;
    }
    if (G.screen === "map") { mapKey(e); return; }
    if (G.screen === "chest") { chestKey(e); return; }
    if (G.screen === "debrief") {
      if (e.key === "Enter") { e.preventDefault(); reloadCamp(); }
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
        else if (k === "1") { sfx(G.mode === "siege" ? "fall" : "miss"); finish("again"); }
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
      else handled = false;
    }
    if (handled) e.preventDefault();
  }

  // The save couldn't be written just now (bridge.js passes this on): nothing is lost, and the next answer writes it.
  function saveWarning() { toast("Your save couldn't be written just now. Nothing is lost: it's kept, and written with your next answer.", 5200); }

  window.Game = { boot: boot, saveWarning: saveWarning, _state: G, _playScene: playScene, _reload: reloadCamp };
})();
