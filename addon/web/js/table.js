/* The war table (D82): the camp screen, laid out as things lying on a real table instead of boxes on a page.
 *
 * Every thing is a picture rendered for its place (tools/art/table.py, packed into web/img/table) with live text on
 * top: today's orders on a sheet held down by a dagger, the other deck on a slip, the next episode as a sealed letter,
 * the map under a compass, the ledgers as an open book, the medic's chest and whatever was traded for. The table is
 * 1280 x 620 and never scrolls; stage.js scales it to the window. Pure string builders: app.js owns state and keys.
 */
(function () {
  "use strict";
  var U = {}; // esc, fmt, mins, btn, kbd, metric, chart: lent by app.js
  var URL = (function () { var s = document.currentScript && document.currentScript.src; return s ? s.replace(/js\/table\.js.*$/, "img/table/") : "img/table/"; })();

  /** The picture of a thing, placed so that its own corner is at the holder's corner. */
  function art(name, cls) {
    var a = (window.TABLE_ART || {})[name];
    if (!a) return "";
    return '<img class="t-art' + (cls ? " " + cls : "") + '" src="' + URL + name + '.webp" alt="" draggable="false" style="left:' + a[0] + "px;top:" + a[1] + "px;width:" + a[2] + "px;height:" + a[3] + 'px">';
  }
  function thing(cls, x, y, w, h, inner, attrs) {
    return '<div class="t-thing ' + cls + '" style="left:' + x + "px;top:" + y + "px;width:" + w + "px;height:" + h + 'px"' + (attrs || "") + ">" + inner + "</div>";
  }
  function prop(name, x, y, s, cls) {
    return '<div class="t-prop ' + (cls || "") + '" style="left:' + x + "px;top:" + y + "px" + (s ? ";transform:scale(" + s + ")" : "") + '">' + art(name) + "</div>";
  }
  function plural(n, one) { return U.fmt(n) + " " + one + (n === 1 ? "" : "s"); }

  // ---------- today's orders ----------
  function tallies(k) {
    return '<div class="t-tally"><span class="new"><b>' + U.fmt(k.new) + "</b>New</span><span><b>" + U.fmt(k.learning) + "</b>Unsteady</span><span><b>" + U.fmt(k.review) + "</b>Held</span></div>";
  }
  function head(eyebrow, title, n, what) {
    return '<div class="t-eye">' + U.esc(eyebrow) + '</div><h2 class="t-h">' + U.esc(title) + '</h2><div class="t-big"><b>' + U.fmt(n) + "</b><span>" + what + "</span></div>";
  }
  function rule(parts) { // a quill line that fills as the day goes
    return '<div class="t-rule">' + parts.map(function (p) { return '<i class="' + p[0] + '" style="width:' + Math.max(0, Math.min(100, p[1])).toFixed(1) + '%"></i>'; }).join("") + "</div>";
  }
  function supplies(c, word) {
    var t = c.lang_today || {};
    return '<p class="t-line">Today <b>' + U.fmt(t.cards || 0) + "</b> " + word + (t.bundles ? " · " + plural(t.bundles, "bundle") : "") + " · next bundle in <b>" + (t.to_next_bundle || 10) + "</b>" +
      (t.watch_done ? ' · <b class="good">done for today</b>' : " · finishing pays <b>+" + (t.watch_bonus || 10) + "</b>") + "</p>";
  }
  function siege(c) {
    var s = c.siege, total = s.initial || s.remaining || 1, past = !!c.past_siege, done = s.started && s.today >= s.cap;
    var body = head(past ? "Luke's ledger" : "Phase 1 · " + (s.started ? "today " + U.fmt(s.today) + " / " + U.fmt(s.cap) : "not begun"), past ? "The unfinished count" : "The Siege", s.remaining, "words unaccounted for");
    if (!s.started) body += '<p class="t-text">While you lay sick, words slipped. Read each one: what you still hold stays yours, and what you lost you take back on the march.</p>';
    else {
      body += rule([["kept", (100 * s.kept) / total], ["lost", (100 * s.lost) / total]]) +
        '<p class="t-line"><i class="key kept"></i>Held <b>' + U.fmt(s.kept) + '</b> <i class="key lost"></i>Lost <b>' + U.fmt(s.lost) + "</b>" + (past ? " · today <b>" + U.fmt(s.today) + " / " + U.fmt(s.cap) + "</b>" : "") + "</p>" + supplies(c, "counted") +
        (s.remaining ? '<p class="t-line faint">About ' + plural(s.days_left, "more day").replace("more days", "more days") + " at " + U.fmt(s.cap) + " a day" + (past ? ". The book balances when the last word is counted." : "") + "</p>" : "") +
        (done ? '<p class="t-line"><b class="good">Your share is done for today.</b> The rest waits for tomorrow.</p>' : "");
    }
    return body + '<div class="t-row">' + (done ? "" : U.btn(!s.started ? "Begin the Siege" : past ? "Count" : "Hold the line", "Enter", "primary", s.started ? "siege-start" : "siege-intro")) + "</div>";
  }
  /** A pen sketch of the camp, where the sheet would be empty. */
  function field() {
    function pine(x, y, h) { var o = "M" + x + " " + y + "v-" + h, i; for (i = 1; i < 6; i++) { var w = i * h * 0.075, t = y - h + i * h * 0.155; o += "M" + x + " " + (t - h * 0.09).toFixed(1) + "l-" + w.toFixed(1) + " " + (h * 0.1).toFixed(1) + "M" + x + " " + (t - h * 0.09).toFixed(1) + "l" + w.toFixed(1) + " " + (h * 0.1).toFixed(1); } return o; }
    function tent(x, y, w, h) { return "M" + x + " " + y + "l" + w * 0.5 + " -" + h + "l" + w * 0.5 + " " + h + "M" + (x + w * 0.5) + " " + (y - h) + "l" + w * 0.62 + " " + h * 0.12 + "l" + w * 0.36 + " " + h * 0.86 + "M" + (x + w * 0.36) + " " + y + "l" + w * 0.14 + " -" + h * 0.62 + "l" + w * 0.12 + " " + h * 0.62; }
    function hatch(x, y, w, n, dx, dy) { var o = "", i; for (i = 0; i < n; i++) o += "M" + (x + (i * w) / n).toFixed(1) + " " + (y + (i % 3)) + "l" + dx + " " + dy; return o; }
    return '<svg class="t-field" viewBox="0 0 352 120" aria-hidden="true"><path class="f" d="M0 58q30 -26 52 -20t44 -18t46 14t40 -22t52 26t46 -12t72 26"/><path class="f" d="' + hatch(96, 22, 40, 9, -5, 14) + hatch(186, 16, 44, 10, 6, 16) + '"/>' +
      '<path d="' + pine(20, 98, 46) + pine(38, 102, 34) + pine(326, 100, 52) + pine(306, 104, 36) + pine(342, 104, 30) + '"/><path d="' + tent(78, 104, 46, 38) + tent(168, 108, 56, 46) + '"/><path class="f" d="' + hatch(104, 72, 26, 7, 8, 26) + hatch(200, 68, 32, 8, 9, 32) +
      '"/><path d="M262 106v-62"/><path class="r" d="M262 45q12 -5 22 1t20 0l-5 9l5 9q-10 5 -20 -1t-22 1z"/><path d="M146 108l10 -7M156 108l-10 -7M151 103q-7 -9 0 -18q8 9 0 18"/><path class="f" d="M4 108q80 -6 160 2t180 -2' + hatch(20, 111, 300, 34, 7, 2) + '"/></svg>';
  }
  function watch(c) {
    var k = c.counts || { new: 0, learning: 0, review: 0 }, total = k.new + k.learning + k.review;
    return head("Phase 2 · the campaign", "Your watch", total, "words on your watch") + tallies(k) + supplies(c, "words") + field() +
      '<div class="t-row">' + (total ? U.btn("Take the watch", "Enter", "primary", "contract-start") : '<span class="t-done">Nothing due</span>') + "</div>";
  }
  function books(c) {
    var st = c.studies || {};
    if (!st.deck) {
      return '<div class="t-eye">Studies</div><h2 class="t-h">The medic\'s shelf</h2><p class="t-text">The medic keeps books on how minds work, and how they come apart. Choose a deck for your studies: psychology, or any other subject.</p>' +
        '<div class="t-row">' + U.btn("Choose a deck", "", "primary", "open-settings") + "</div>";
    }
    var k = st.counts || { new: 0, learning: 0, review: 0 }, total = k.new + k.learning + k.review;
    var t = st.today || { answered: 0, crates: 0, to_next_crate: 10, goal: 0 }, lim = st.limits || {};
    var part = t.goal ? (100 * t.answered) / t.goal : t.answered + total ? (100 * t.answered) / (t.answered + total) : 0;
    var free = lim.new_today == null && lim.review_today == null && lim.new_usual >= 9999 && lim.review_usual >= 9999;
    var limits = lim.filtered ? "filtered deck" : free ? "no daily limits" : (lim.new_today != null ? "<b>" + U.fmt(lim.new_today) + "</b> new today" : U.fmt(lim.new_usual) + " new a day") + " · " +
      (lim.review_today != null ? "<b>" + U.fmt(lim.review_today) + "</b> reviews today" : U.fmt(lim.review_usual) + " reviews a day");
    return head("Studies · " + st.deck, "The medic's shelf", total, "cards on the shelf") + tallies(k) + rule([["kept", part]]) +
      '<p class="t-line">Today <b>' + U.fmt(t.answered) + "</b> answered" + (t.crates ? " · " + plural(t.crates, "crate") : "") + (t.completed ? ' · <b class="good">goal reached</b>' : " · next crate in <b>" + t.to_next_crate + "</b>") + "</p>" +
      '<p class="t-line">' + (t.worked ? '<b class="good">A day\'s work done</b>' : "<b>" + U.fmt(t.minutes || 0) + "</b> of " + (t.needed || 30) + " minutes today") + " · goal: " + (t.goal ? U.fmt(t.goal) + " cards" : "clear the shelf") + "</p>" +
      '<p class="t-line faint">' + limits + "</p>" +
      '<div class="t-row">' + (total ? U.btn(t.answered ? "Back to the books" : "Open the books", "Enter", "primary", "studies-start") : '<span class="t-done">The shelf is clear</span>') + U.btn("Plan today", "P", "ghost", "studies-plan") + "</div>";
  }

  // ---------- the other deck, on a slip ----------
  function slip(title, line, action) {
    return thing("t-slip t-paper", 820, 226, 450, 94, art("slip") + '<div class="t-in"><div><h3>' + U.esc(title) + '</h3><p class="t-line">' + line + "</p></div>" + action + "</div>");
  }
  function other(c, studies) {
    var st = c.studies || {}, k, n;
    if (studies) {
      if (c.phase === "siege") {
        var s = c.siege, past = !!c.past_siege, open = !s.started || s.today < s.cap;
        return slip(past ? "The unfinished count" : "The Siege", "<b>" + U.fmt(s.remaining) + "</b> words" + (s.started ? " · today " + U.fmt(s.today) + " / " + U.fmt(s.cap) : " unaccounted for"),
          open ? U.btn(!s.started ? "Begin" : past ? "Count" : "Hold the line", "1", "", s.started ? "siege-start" : "siege-intro") : '<span class="t-done">Done for today</span>');
      }
      k = c.counts || {}; n = (k.new || 0) + (k.learning || 0) + (k.review || 0);
      return slip("Your watch", "<b>" + U.fmt(n) + "</b> words · " + U.fmt(k.new || 0) + " new", n ? U.btn("Take the watch", "1", "", "contract-start") : '<span class="t-done">Nothing due</span>');
    }
    if (!st.deck) return slip("The medic's shelf", "Choose a deck for your studies.", U.btn("Choose", "", "", "open-settings"));
    k = st.counts || {}; n = (k.new || 0) + (k.learning || 0) + (k.review || 0);
    return slip("The medic's shelf", "<b>" + U.fmt(n) + "</b> cards · today " + U.fmt((st.today || {}).answered || 0), n ? U.btn((st.today || {}).answered ? "Back to the books" : "Open the books", "2", "", "studies-start") : '<span class="t-done">Shelf clear</span>');
  }

  // ---------- the story: a letter, sealed until it can be opened ----------
  /** story: {state: "due" | "open" | "wait", title, cost, why} or null */
  function letter(story, x, y) {
    if (!story) return "";
    if (story.state === "due") {
      return thing("t-letter due t-paper", x, y, 250, 186, art("letter_open") + '<div class="t-in"><div class="t-eye">Your episode</div><h3>' + U.esc(story.title) + "</h3>" + U.btn("Read on", "J", "primary", "story-now") + "</div>");
    }
    var open = story.state === "open";
    return thing("t-letter" + (open ? " open" : ""), x, y, 250, 186, art("letter") + (open ? '<span class="t-ember"></span>' : "") +
      '<div class="t-cap">' + (open ? "<b>" + U.esc(story.title || "A new episode") + "</b>Break the seal for " + story.cost + " " + U.kbd("J") : U.esc(story.why)) + "</div>",
      open ? ' data-action="episode-open" role="button" title="Open the next episode"' : "");
  }

  function mapScrap() {
    var sketch = '<svg viewBox="0 0 205 186" class="t-sketch" aria-hidden="true"><path d="M22 142 q18 -26 40 -18 t36 -22 t34 -16 q18 -4 30 -28"/><path class="w" d="M14 96 q30 -14 52 6 t48 14 t40 22 t38 8"/>' +
      '<path d="M34 72 l12 -22 l12 22 M50 66 l11 -19 l13 25 M84 58 l10 -18 l12 18 M104 52 l9 -15 l10 17 M128 118 l8 -13 l9 13 M146 112 l8 -12 l8 14"/><path class="h" d="M46 50 l4 22 M61 47 l5 24 M94 40 l5 18"/>' +
      '<path class="x" d="M156 50 l12 14 M168 50 l-12 14"/><circle class="d" cx="22" cy="142" r="3.4"/><circle class="d" cx="98" cy="102" r="2.6"/></svg>';
    return thing("t-map", 1068, 16, 205, 186, art("map") + sketch + '<div class="t-cap">The map ' + U.kbd("M") + "</div>" + prop("compass", 104, 104, 0, "t-compass"), ' data-action="map-open" role="button" title="The campaign map"');
  }

  // ---------- the ledgers: an open book ----------
  function bars(days) { // the last fourteen days, as quick pen strokes
    var last = (days || []).slice(-14), top = Math.max.apply(null, [1].concat(last.map(function (d) { return d.answers; }))), out = "";
    last.forEach(function (d, i) {
      var h = d.answers ? Math.max(3, (38 * d.answers) / top) : 0, x = 5 + i * 12.6;
      out += h ? '<path class="' + (d.ago === 0 ? "now" : "") + '" d="M' + x.toFixed(1) + " 42 v-" + h.toFixed(1) + '"/>' : '<path class="none" d="M' + (x - 2).toFixed(1) + ' 41 h4"/>';
    });
    return '<svg class="t-bars" viewBox="0 0 176 46" aria-hidden="true">' + out + '<path class="base" d="M0 43.2 q90 -1.4 176 .2"/></svg>';
  }
  function figures(st) {
    var t = st.today || {}, tested = (t.answers || 0) - (t.intro || 0); // a word met for the first time is neither held nor lost
    return { t: t, w: st.week || {}, tested: tested, held: tested && t.lost != null ? Math.round((100 * (tested - t.lost)) / tested) + "%" : "—" };
  }
  function bookPage(title, st, what) {
    if (!st) return '<h3>' + title + '</h3><p class="t-line faint">Nothing here yet.</p>';
    var g = figures(st);
    return "<h3>" + title + '</h3><div class="t-figs"><div class="metric"><div class="v">' + U.fmt(g.t.answers || 0) + '</div><div class="k">today</div></div><div class="metric"><div class="v">' + g.held +
      '</div><div class="k">held</div></div><div class="metric"><div class="v">' + st.streak + '</div><div class="k">day' + (st.streak === 1 ? "" : "s") + "</div></div></div>" + bars(st.series) +
      '<p class="t-line faint">' + "This week " + U.fmt(g.w.answers || 0) + " " + what + "<br>" + U.mins((g.w.minutes || 0) * 60000) + "</p>";
  }
  function pages(c) {
    var h = c.history || {}, shelf = (c.studies || {}).deck || (h.studies && h.studies.total);
    var K = ["The ledger", h.kanji, "words", c.deck, "icK"], S = shelf ? ["The casebook", h.studies, "cards", (c.studies || {}).deck, "icS"] : null;
    return [K, S];
  }
  function book(c) {
    var p = pages(c);
    return thing("t-book ledger", 812, 320, 468, 292, art("book") + '<div class="t-page l">' + bookPage(p[0][0], p[0][1], p[0][2]) + '</div><div class="t-page r">' +
      (p[1] ? bookPage(p[1][0], p[1][1], p[1][2]) : "") + '<div class="t-open">Open ' + U.kbd("L") + "</div></div>", ' data-action="ledgers" role="button" title="Open the ledgers"');
  }
  /** The book, brought close: both ledgers in full, side by side. */
  function spread(c, wax) {
    function side(q) {
      if (!q || !q[1]) return '<h2>' + (q ? q[0] : "The casebook") + '</h2><p class="t-text">' + (q ? "Nothing here yet." : "Choose a deck for the medic's shelf, and its days are written here.") + "</p>";
      var st = q[1], g = figures(st), best = st.best, w = g.w;
      return "<h2>" + q[0] + '</h2><div class="t-eye">' + U.esc(q[3] || "") + '</div><div class="sp-figs">' +
        U.metric("Today", U.fmt(g.t.answers || 0), g.t.answers === 1 ? q[2].replace(/s$/, "") : q[2], (g.t.new ? U.fmt(g.t.new) + " new · " : "") + U.mins((g.t.minutes || 0) * 60000)) +
        U.metric("Held today", g.held, "", g.tested && g.t.lost != null ? U.fmt(g.tested - g.t.lost) + " held · " + U.fmt(g.t.lost) + " lost" : "nothing yet") +
        U.metric("This week", U.fmt(w.answers || 0), q[2], w.days + " of 7 days · " + U.mins((w.minutes || 0) * 60000)) +
        U.metric("Streak", st.streak + (st.streak === 1 ? " day" : " days"), "", best ? "best: " + U.fmt(best.answers) + ", " + best.label : "no days yet") + "</div>" + U.chart(st.series, q[4], q[2]) +
        '<div class="spark-caption"><span><span class="ic-key"></span> held <span class="ic-key lost"></span> lost' + (wax ? ' <span class="ic-key seal"></span> a day\'s work' : "") + " · hover a day</span><span>" +
        U.fmt(st.total || 0) + " " + q[2] + " in the camp so far" + (w.held_pct != null ? " · " + w.held_pct + "% held this week" : "") + "</span></div>";
    }
    var p = pages(c);
    return '<section class="spread">' + art("spread") + '<div class="sp-page l">' + side(p[0]) + '</div><div class="sp-page r">' + side(p[1]) + '</div><button class="sp-close" data-action="close-overlay" title="Close (Esc)">' + U.kbd("Esc") + "</button></section>";
  }

  // ---------- the medic's chest, and what came out of it ----------
  function chest(c, kit) {
    if (!c.chest || !(c.studies || {}).deck) return prop("candle", 424, 496) + prop("coins", 560, 528) + '<span class="t-flame" style="left:494px;top:566px"></span>';
    var ch = c.chest, items = ch.items || [], owned = items.filter(function (i) { return i.owned; }).length, notes = (ch.notes || []).length;
    var can = !ch.traded_today && items.some(function (i) { return !i.owned && i.afford; });
    var news = ch.unread ? '<b class="hot">' + plural(ch.unread, "new page") + " to read</b>" : can ? '<b class="hot">Something you can afford</b>' :
      owned + " of " + items.length + " things<br>" + notes + " of " + ch.total + " pages";
    var out = thing("t-chest", 436, 470, 366, 140, prop("chest", 0, 0) + '<div class="t-tag"><h3>The medic\'s chest</h3><p>' + news + " " + U.kbd("C") + "</p></div>", ' data-action="chest-open" role="button" title="Open the medic\'s chest"');
    if (kit.kettle) out += prop("kettle", 334, 452, 0.52);
    // the light by the page: a candle, until there is a lamp
    out += prop(kit.lamp ? "lamp" : "candle", kit.lamp ? 350 : 346, kit.lamp ? 492 : 486, kit.lamp ? 0.92 : 0) + '<span class="t-flame" style="left:' + (kit.lamp ? 420 : 416) + "px;top:" + (kit.lamp ? 556 : 556) + 'px"></span>';
    [["bell", 632, 544, 0.62], ["glass", 676, 536, 0.6], ["wax", 730, 558, 0.55]].forEach(function (p) { if (kit[p[0]]) out += prop(p[0], p[1], p[2], p[3]); });
    if (kit.herbs) out += prop("herbs", 336, -16, 0.74, "t-herbs");
    return out;
  }

  // ---------- Hoederer, across the table ----------
  function man(portrait, speech) {
    return '<section class="commander t-man">' + portrait + speech + "</section>";
  }
  function back(extra) {
    return '<div class="t-back">' + art("table", "t-wood") + '<span class="t-dark"></span></div>' + prop("quill", 1296, 210) + (extra || "") ;
  }
  function note(n) { // before v0.14 a held key could grade card after card: asked about once, never acted on alone
    if (!n) return "";
    var one = n === 1;
    return thing("t-note t-paper", 812, 24, 460, 190, art("note") + '<div class="t-in"><h3>' + U.fmt(n) + " card" + (one ? "" : "s") + ' to look at</h3><p class="t-line">Holding Space or Enter used to grade cards you never read. That\'s fixed, but ' + (one ? "this one was" : "these were") +
      ' marked Good within half a second of appearing. You may want to see ' + (one ? "it" : "them") + ' again.</p><div class="t-row">' + U.btn("Show in Anki", "", "", "hasty-show") + U.btn("Leave them", "", "ghost", "hasty-leave") + "</div></div>");
  }

  /** The camp. o: {camp, kit, studies (is the shelf in front?), portrait, speech, story} */
  function camp(o) {
    var c = o.camp;
    return '<div class="table">' + back(prop("coins", 1300, 60)) + man(o.portrait, o.speech) +
      thing("t-order t-paper" + (o.studies ? " medic" : ""), 370, 20, 430, 446, art("sheet") + '<div class="t-in">' + (o.studies ? books(c) : c.phase === "siege" ? siege(c) : watch(c)) + "</div>") +
      letter(o.story, 812, 14) + (o.story ? mapScrap() : "") + other(c, o.studies) + book(c) + chest(c, o.kit) + note(c.hasty) + "</div>";
  }
  /** The end of a session, on the same table. o: {kit, portrait, speech, story, eyebrow, title, grid, facts, row} */
  function report(o) {
    return '<div class="table">' + back() + man(o.portrait, o.speech) +
      thing("t-report t-paper debrief-stats", 366, 40, 660, 490, art("report") + '<div class="t-in"><div class="t-eye">' + U.esc(o.eyebrow) + '</div><h2 class="t-h">' + U.esc(o.title) + '</h2><div class="t-grid">' + o.grid + "</div>" + o.facts + '<div class="t-row">' + o.row + "</div></div>") +
      letter(o.story, 1020, 40) + (o.kit.lamp ? prop("lamp", 1080, 350) + '<span class="t-flame" style="left:1155px;top:420px"></span>' : prop("candle", 1080, 350) + '<span class="t-flame" style="left:1150px;top:420px"></span>') + prop("coins", 1046, 512) + "</div>";
  }

  window.Table = { use: function (u) { U = u; }, camp: camp, report: report, spread: spread, art: art };
})();
