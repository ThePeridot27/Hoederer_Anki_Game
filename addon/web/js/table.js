/* The war table (D82, D105): the place everything can be done from, seen from above.
 *
 * The table is the one that stands in the hall, photographed in the same workshop as the camp's places (tools/art/camp/
 * wartable.py -> web/img/table/w_*.webp, js/wartable_art.js): a door laid across two barrels, with today's orders, the
 * other deck on a slip, the next episode as a letter, the map, three things to open and, along the bottom, the camp in ink:
 * every place of the ground it stands on, each one a way there. The sketches are drawn by pack.py from the places
 * themselves, so a new ground needs nothing here. Text is always live.
 *
 * Everything was taken by day and by night; one lies over the other and shows as much as the real hour wants. Nothing here
 * runs by itself except the two small flames, a few times a second (alive()).
 * 1280 x 620, never scrolls; stage.js scales it to the window. Pure string builders: app.js owns state and keys.
 */
(function () {
  "use strict";
  var U = {}; // G, esc, fmt, mins, btn, kbd, metric, chart: lent by app.js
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
  /** The table itself. base: which picture; bits: what lies on it now. Everything twice, for the day and for the night. */
  function wood(base, bits) {
    var A = window.WARTABLE || {};
    function one(hour) {
      return [base].concat(bits).map(function (n) { var a = A[n]; return a ? '<img src="' + URL + n + "_" + hour + '.webp" alt="" draggable="false" style="left:' + a[0] + "px;top:" + a[1] + "px;width:" + a[2] + "px;height:" + a[3] + 'px">' : ""; }).join("");
    }
    var d = daylight(); // whichever can't be seen isn't there at all
    return '<div class="t-back">' + (d < .995 ? '<div class="t-hour">' + one("night") + "</div>" : "") + (d > .005 ? '<div class="t-hour t-day" style="opacity:' + d.toFixed(3) + '">' + one("day") + "</div>" : "") + '<span class="t-dark"></span></div>';
  }
  /** How much of the day is on the table, 0 to 1: the same clock and weather as everywhere (sky.js). */
  function daylight() {
    if (!window.Sky || !Sky.light) return 0;
    var p = (U.G && U.G.camp && U.G.camp.place) || {}, now = new Date(), w = Sky.weather(p.sign || "lantern", now), l = Sky.light(now, w).day * (1 - .35 * w.cover);
    return l < .02 ? 0 : Math.min(1, l * 1.1);
  }
  function flame(x, y, k) { return '<span class="t-flame t-wick" style="left:' + x + "px;top:" + y + 'px"' + (k ? ' data-k="' + k + '"' : "") + "></span>"; }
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
    return '<p class="t-line">Today <b>' + U.fmt(t.cards || 0) + "</b> " + word + (t.bundles ? " · " + plural(t.bundles, "crate") : "") + " · next crate in <b>" + (t.to_next_bundle || 10) + "</b>" +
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
  function watch(c) {
    var k = c.counts || { new: 0, learning: 0, review: 0 }, total = k.new + k.learning + k.review;
    return head("Phase 2 · the campaign", "Your watch", total, "words on your watch") + tallies(k) + supplies(c, "words") +
      '<div class="t-row">' + (total ? U.btn("Take the watch", "Enter", "primary", "contract-start") : '<span class="t-done">Nothing due</span>') + "</div>";
  }
  function books(c) {
    var st = c.studies || {};
    if (!st.deck) {
      return '<div class="t-eye">Studies</div><h2 class="t-h">The medic\'s shelf</h2><p class="t-text">The medic keeps books on how minds work, and how they come apart. Choose a deck for your studies: psychology, or any other subject.</p>' +
        '<div class="t-row">' + U.btn("Choose a deck", "", "primary", "open-settings") + "</div>";
    }
    var k = st.counts || { new: 0, learning: 0, review: 0 }, total = k.new + k.learning + k.review;
    var t = st.today || { answered: 0, crates: 0, to_next_crate: 10, goal: 0 };
    var part = t.goal ? (100 * t.answered) / t.goal : t.answered + total ? (100 * t.answered) / (t.answered + total) : 0;
    return head("Studies · " + st.deck, "The medic's shelf", total, U.picked() ? "cards · " + U.picked() : "cards on the shelf") + tallies(k) + rule([["kept", part]]) +
      '<p class="t-line">Today <b>' + U.fmt(t.answered) + "</b> answered" + (t.crates ? " · " + plural(t.crates, "crate") : "") + (t.completed ? ' · <b class="good">goal reached</b>' : " · next crate in <b>" + t.to_next_crate + "</b>") + "</p>" +
      '<p class="t-line">' + (t.worked ? '<b class="good">A day\'s work done</b>' : "<b>" + U.fmt(t.minutes || 0) + "</b> of " + (t.needed || 30) + " minutes") + " · goal: " + (t.goal ? U.fmt(t.goal) + " cards" : "clear the shelf") + "</p>" +
      '<div class="t-row">' + (total ? U.btn(t.answered ? "Back to the books" : "Open the books", "Enter", "primary", "studies-start") : '<span class="t-done">The shelf is clear</span>') + U.btn("Plan today", "P", "ghost", "studies-plan") + "</div>";
  }

  // ---------- the other deck, on a slip ----------
  function slip(title, line, action) {
    return thing("t-slip t-paper", 848, 164, 420, 80, '<div class="t-in"><div><h3>' + U.esc(title) + '</h3><p class="t-line">' + line + "</p></div>" + action + "</div>");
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
    if (story.state === "due") return thing("t-letter due t-paper", x, y, 202, 140, '<div class="t-in"><div class="t-eye">Your episode</div><h3>' + U.esc(story.title) + "</h3>" + U.btn("Read on", "J", "primary", "story-now") + "</div>");
    var open = story.state === "open";
    return thing("t-letter" + (open ? " open" : ""), x, y, 202, 140, '<div class="t-cap">' + (open ? "<b>" + U.esc(story.title || "A new episode") + "</b>Break the seal for " + story.cost + " " + U.kbd("J") : U.esc(story.why)) + "</div>",
      open ? ' data-action="episode-open" role="button" title="Open the next episode"' : "");
  }
  function mapScrap() {
    return thing("t-map", 1066, 8, 202, 140, '<div class="t-cap">The map ' + U.kbd("M") + "</div>", ' data-action="map-open" role="button" title="The campaign map"');
  }

  // ---------- three things to open ----------
  function small(cls, x, name, key, line, hot, action, title, on) {
    return thing("t-small " + cls, x - 70, 250, 140, 152, '<span class="t-lit"></span>' + (on || "") + "<h3>" + name + " " + U.kbd(key) + "</h3><p" + (hot ? ' class="hot"' : "") + ">" + line + "</p>", ' data-action="' + action + '" role="button" title="' + title + '"');
  }
  function shelfThings(c) {
    var g = figures((c.history || {}).kanji || {}), t = g.t.answers || 0, h = c.history || {}, t2 = ((h.studies || {}).today || {}).answers || 0, st = (h.kanji || {}).streak || 0;
    var out = small("t-book ledger", 918, "The ledgers", "L", t + t2 ? U.fmt(t + t2) + " answered today" : st > 1 ? "day " + st + " in a row" : "your days, in ink", false, "ledgers", "Open the ledgers");
    var s = c.stores, ch = c.chest || {};
    if (s) {
      var left = s.goods.filter(function (q) { return !q.sold; }), low = left.filter(function (q) { return q.price < q.full && q.afford; })[0], back = !!s.road.news, read = !back && ch.unread;
      out += small("t-chest", 1058, "The stall", "C", back ? "The pair is back" : read ? plural(ch.unread, "new page") : low ? U.esc(low.name.toLowerCase()) + ", " + low.price : s.road.out ? "the pair is out" : plural(left.length, "thing") + " to trade", back || !!read, "stores", "See what Dagmar has");
    }
    if (c.mind && c.mind.met) out += small("t-bowl", 1198, "Reflection", "R", U.fmt(c.mind.lit) + " of " + U.fmt(c.mind.met) + " lit", false, "mind", "Look into the water: every word you know, as a light", lights(c.mind));
    return out;
  }
  /** In the black water, as many lights as of the player's words are burning. */
  function lights(m) {
    var N = 40, on = m.lit ? Math.max(1, Math.round((N * m.lit) / m.met)) : 0, dots = "", i;
    for (i = 0; i < N; i++) {
      var k = (i * 23) % N, r = 5.1 * Math.sqrt(k + 0.8), a = k * 2.39996 + 0.5, x = (45 + r * Math.cos(a)).toFixed(1), y = (45 + r * Math.sin(a) * 0.98).toFixed(1); // the ones that burn lie scattered
      dots += i < on ? '<g class="on"><circle cx="' + x + '" cy="' + y + '" r="3.8" fill="url(#t-lamp)"/><circle cx="' + x + '" cy="' + y + '" r="' + (.8 + (i % 3) * 0.2) + '" fill="#ffe0ad"/></g>' : '<circle cx="' + x + '" cy="' + y + '" r=".6" fill="#2b3a44"/>';
    }
    return '<svg class="t-lights" viewBox="0 0 90 90" aria-hidden="true"><defs><radialGradient id="t-lamp"><stop offset="0" stop-color="#ffb45e" stop-opacity=".6"/><stop offset="1" stop-color="#ff9a40" stop-opacity="0"/></radialGradient></defs>' + dots + "</svg>";
  }

  // ---------- the camp, in ink: every place, and the way there ----------
  function ways(places) {
    if (!places || !places.length) return thing("t-ways t-paper", 484, 424, 784, 188, '<p class="t-line faint">Nobody has drawn this camp yet.</p>');
    var n = places.length, w = Math.min(238, Math.floor(748 / n)), p = Math.min(184, w - 14), h = Math.round(p * 236 / 420);
    return thing("t-ways t-paper", 484, 424, 784, 188, places.map(function (q, i) {
      return '<button class="t-way" data-action="camp-to" data-place="' + U.esc(q.key) + '" style="width:' + w + 'px" title="Go there"><img src="' + q.sketch + '" alt="" draggable="false" style="width:' + p + "px;height:" + h + 'px"><b>' + U.esc(q.name) + (i < 7 ? " " + U.kbd(String(i + 3)) : "") + (q.next ? " " + U.kbd("Space") : "") + "</b>" + (q.there ? "<i>" + U.esc(q.there) + "</i>" : "") + "</button>";
    }).join(""));
  }

  // ---------- the ledgers ----------
  function figures(st) {
    var t = st.today || {}, tested = (t.answers || 0) - (t.intro || 0); // a word met for the first time is neither held nor lost
    return { t: t, w: st.week || {}, tested: tested, held: tested && t.lost != null ? Math.round((100 * (tested - t.lost)) / tested) + "%" : "—" };
  }
  function pages(c) {
    var h = c.history || {}, shelf = (c.studies || {}).deck || (h.studies && h.studies.total);
    var K = ["The ledger", h.kanji, "words", c.deck, "icK"], S = shelf ? ["The casebook", h.studies, "cards", (c.studies || {}).deck, "icS"] : null;
    return [K, S];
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

  // ---------- Hoederer, across the table ----------
  function man(portrait, speech) {
    return '<section class="commander t-man">' + portrait + speech + "</section>";
  }
  function note(n) { // before v0.14 a held key could grade card after card: asked about once, never acted on alone
    if (!n) return "";
    var one = n === 1;
    return thing("t-note t-paper", 812, 24, 460, 190, '<div class="t-in"><h3>' + U.fmt(n) + " card" + (one ? "" : "s") + ' to look at</h3><p class="t-line">Holding Space or Enter used to grade cards you never read. That\'s fixed, but ' + (one ? "this one was" : "these were") +
      ' marked Good within half a second of appearing. You may want to see ' + (one ? "it" : "them") + ' again.</p><div class="t-row">' + U.btn("Show in Anki", "", "", "hasty-show") + U.btn("Leave them", "", "ghost", "hasty-leave") + "</div></div>");
  }

  /** The table. o: {camp, studies (is the shelf in front?), portrait, speech, story, places: [{key, name, there, sketch, next: is it where Space goes?}]} */
  function camp(o) {
    var c = o.camp, st = o.story, bits = ["w_book"].concat(c.stores ? ["w_purse"] : [], c.mind && c.mind.met ? ["w_water"] : [], st ? [st.state === "due" ? "w_open" : "w_letter", "w_map"] : []);
    return '<div class="table">' + wood("w_table", bits) + flame(825, 257) + '<span class="t-flame t-halo" style="left:424px;top:548px"></span>' + man(o.portrait, o.speech) +
      thing("t-order t-paper" + (o.studies ? " medic" : ""), 384, 8, 408, 400, '<div class="t-in">' + (o.studies ? books(c) : c.phase === "siege" ? siege(c) : watch(c)) + "</div>") +
      letter(st, 848, 8) + (st ? mapScrap() : "") + other(c, o.studies) + shelfThings(c) + ways(o.places) + note(c.hasty) + "</div>";
  }
  /** The end of a session, on the same table. o: {portrait, speech, story, eyebrow, title, grid, facts, row} */
  function report(o) {
    var st = o.story;
    return '<div class="table">' + wood("w_report", st ? [st.state === "due" ? "wr_open" : "wr_letter"] : []) + flame(1124, 267) + '<span class="t-flame t-halo" style="left:424px;top:548px"></span>' + man(o.portrait, o.speech) +
      thing("t-report t-paper debrief-stats", 384, 14, 652, 484, '<div class="t-in"><div class="t-eye">' + U.esc(o.eyebrow) + '</div><h2 class="t-h">' + U.esc(o.title) + '</h2><div class="t-grid">' + o.grid + "</div>" + o.facts + '<div class="t-row">' + o.row + "</div></div>") +
      letter(st, 1058, 14) + "</div>";
  }

  // ---------- the flames ----------
  var clock = 0, beat = 0;
  /** Once a picture with a flame is up: it burns, eight times a second, for as long as somebody could see it. */
  function alive() {
    if (clock || !document.querySelector(".t-flame")) return;
    clock = setInterval(function () {
      var f = document.querySelectorAll(".t-flame"), b = document.body.classList; if (!f.length) { clearInterval(clock); clock = 0; return; }
      if (document.hidden || !document.hasFocus() || b.contains("reduce")) return; beat++;
      for (var i = 0; i < f.length; i++) { var t = beat * .125 + i * 7.3, v = .86 + .07 * Math.sin(t * 2.1) * Math.sin(t * .73 + 1) + .05 * Math.sin(t * 5.7 + i) - (Math.sin(t * .31 + i * 2) > .985 ? .22 : 0); f[i].style.opacity = (v * (f[i].dataset.k || 1)).toFixed(2); }
      if (beat % 480 === 0) { var d = document.querySelector(".t-day"); if (d) d.style.opacity = daylight().toFixed(3); } // the day goes on while one sits there
    }, 125);
  }

  window.Table = { use: function (u) { U = u; }, camp: camp, report: report, spread: spread, art: art, alive: alive, daylight: daylight };
})();
