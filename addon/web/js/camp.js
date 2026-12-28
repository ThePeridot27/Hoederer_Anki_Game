/* The camp one lives in (D101): the places, the way from one to the next, and what each thing in them opens.
 *
 * place.js draws a place and around.js makes it heard; here is everything between them and the game. Which places there are,
 * what lies next to what, what can be gone up to and which backdrop a scene plays in front of is data (tools/art/camp/
 * places.py, packed into camp_art.js). Where the camp stands and how it is today comes from the save (hoederer/camp.py). So a
 * new chapter changes nothing here.
 *
 * The war table is where everything can be done from: it has all of it at hand, and the way to every place (to(), keys 3 to 9).
 * In the places every thing is opened in one spot only (D105). By the fire, or at the table if the player prefers (camp_home),
 * the game opens and a session ends; Enter starts to study from anywhere.
 */
window.Camp = (function () {
  "use strict";
  var ART = window.CAMP_ART || { places: {}, grounds: {}, stages: {} }, U = {}, here = null, shown = { study: null, away: null, things: null }, on = false, stage = null, quiet = 0, hint = 0, going = false, grow = null, spots = [], busy = 0, mouse = null, unfit = {};
  function grounds() { return ART.grounds || {}; }
  function today() { return (U.G && U.G.camp && U.G.camp.place) || {}; }
  function ground() { var g = today().ground; return grounds()[g] ? g : ART.fallback; }
  /** The places of this ground that there are pictures for, from left to right. */
  function row(g) { return ((grounds()[g || ground()] || {}).row || []).filter(function (k) { return window.Place && Place.has(k) && !unfit[k]; }); }
  function home() { var g = grounds()[ground()] || {}, r = row(); return r.indexOf(g.home) >= 0 ? g.home : r[0] || null; }
  function can() { return !!(window.Place && !Place.dead && home()); }
  function calm() { var s = U.G.settings; return !!(s.reduce_motion || s.quick_mode); }

  // ---------- the world as the save has it ----------
  function world() {
    var p = today(), kit = {}; ((U.G.camp.stores || {}).yours || []).forEach(function (i) { if (i.on) kit[i.id] = 1; });
    return { at: null, sign: p.sign || "lantern", study: p.study == null ? .4 : p.study, away: p.away || 0, things: p.things || 0, out: !!p.out, kit: Object.keys(kit).sort(), people: true, calm: calm(), cold: 0, dim: 0, horror: U.G.settings.horror_effects || "full", tier: (U.G.camp.clarity || {}).tier || 0, deep: (U.G.camp.halls || {}).deep || 0, steady: false };
  }

  // ---------- what lies in a place ----------
  function dues() { // today's work, in words: the deck in front first
    var c = U.G.camp, s = c.siege || {}, k = c.counts || {}, st = c.studies || {}, sk = st.counts || {}, n = (k.new || 0) + (k.learning || 0) + (k.review || 0), m = (sk.new || 0) + (sk.learning || 0) + (sk.review || 0), past = !!c.past_siege, done = s.started && s.today >= s.cap;
    var lang = c.phase === "siege" ? { name: past ? "The unfinished count" : "The Siege", line: "<b>" + U.fmt(s.remaining) + "</b> words" + (s.started ? " · today " + U.fmt(s.today) + " / " + U.fmt(s.cap) : " unaccounted for"), go: done ? "" : !s.started ? "Begin the Siege" : past ? "Count" : "Hold the line", act: s.started ? "siege-start" : "siege-intro", rest: "Done for today" }
      : { name: "Your watch", line: "<b>" + U.fmt(n) + "</b> words" + (k.new ? " · " + U.fmt(k.new) + " new" : ""), go: n ? "Take the watch" : "", act: "contract-start", rest: "Nothing due" };
    var shelf = st.deck ? { name: "The medic's shelf", line: "<b>" + U.fmt(m) + "</b> cards" + (U.picked() ? " · " + U.esc(U.picked()) : "") + ((st.today || {}).answered ? " · today " + U.fmt(st.today.answered) : ""), go: m ? ((st.today || {}).answered ? "Back to the books" : "Open the books") : "", act: "studies-start", rest: "The shelf is clear" } : null;
    lang.key = "1"; if (shelf) shelf.key = "2"; return U.lead() === "studies" && shelf ? [shelf, lang] : [lang, shelf];
  }
  function work() {
    var d = dues(), a = d[0], b = d[1], st = U.letter(), out = '<div class="cp-first"><h3>' + U.esc(a.name) + "</h3><p>" + a.line + "</p>" + (a.go ? U.btn(a.go, "Enter", "primary", a.act) : '<span class="cp-done">' + a.rest + "</span>") + "</div>";
    if (b) out += b.go ? '<button class="cp-line" data-action="' + b.act + '">' + U.kbd(b.key) + "<span>" + U.esc(b.name) + "</span><i>" + b.line + "</i></button>" : '<div class="cp-line rest"><span>' + U.esc(b.name) + "</span><i>" + b.rest + "</i></div>";
    if (st && st.state === "due") out += '<button class="cp-line hot" data-action="story-now">' + U.kbd("J") + "<span>Your episode</span><i>" + U.esc(st.title) + "</i></button>";
    else if (st && st.state === "open") out += '<button class="cp-line hot" data-action="episode-open">' + U.kbd("J") + "<span>A sealed letter</span><i>" + st.cost + " to open</i></button>";
    if (U.G.camp.hasty) out += '<button class="cp-line" data-action="camp-table">' + U.kbd("Space") + "<span>A note on the war table</span></button>";
    return out;
  }
  function shelf() { var k = (U.G.camp.studies || {}).counts || {}; return (k.new || 0) + (k.learning || 0) + (k.review || 0); }
  /** What a spot does now; null if there is nothing there yet, "rest" if there is nothing left to do. */
  function doing(s) {
    var c = U.G.camp, st = c.studies || {}, acts = {
      study: "camp-study", table: "camp-table", stores: c.stores ? "stores" : null, mind: c.mind && c.mind.met ? "mind" : null, map: U.story() ? "map-open" : null, journal: U.story() ? "journal" : null,
      ledgers: "ledgers", studies: !st.deck ? "open-settings" : shelf() ? "studies-start" : "rest", plan: st.deck ? "studies-plan" : null };
    return acts[s.do] || null;
  }
  function news(s) { // what makes one look up
    var c = U.G.camp, t = c.stores; if (s.do === "stores" && t) return t.road.news ? "The pair is back" : (c.chest || {}).unread ? "A page to read" : t.road.out ? "The pair is out" : "";
    if (s.do === "study") return dues()[0].go || dues()[0].rest; if (s.do === "mind" && c.mind) return U.fmt(c.mind.lit) + " of " + U.fmt(c.mind.met) + " lit"; if (s.do === "studies" && (c.studies || {}).deck) return shelf() ? U.fmt(shelf()) + " cards" : "clear for today"; return "";
  }
  var WHAT = { study: "the fire", stores: "the stall", mind: "Reflection", journal: "the journal", studies: "the shelf", plan: "your plan", ledgers: "the ledgers", map: "the map" };
  /** Where one goes out to from the table: where one was last. */
  function spot() { return here && row().indexOf(here) >= 0 ? here : home(); }
  /** For the war table: every place one can go to from it, drawn in ink, and what is to be found there. */
  function places() {
    if (!can()) return [];
    return row().map(function (k) {
      var a = ART.places[k], w = (a.spots || []).filter(function (s) { return s.do !== "table" && doing(s); }).map(function (s) { return WHAT[s.do] || s.name; });
      return { key: k, name: a.name, there: w.slice(0, 3).join(", "), sketch: Place.url(k, "sketch"), next: k === spot() };
    });
  }
  function spotHtml(s, i) {
    var n = news(s), hot = /back|read/.test(n); return '<button class="cp-spot' + (hot ? " hot" : "") + (s.up ? " up" : "") + (doing(s) === "rest" ? " rest" : "") + '" data-spot="' + i + '"><i class="cp-dot"></i><span class="cp-name">' + U.esc(s.name) + (s.key ? " " + U.kbd(s.key) : "") + (s.sub || n ? "<em>" + U.esc(n || s.sub) + "</em>" : "") + "</span></button>";
  }
  function wayHtml(dir, k) { return k ? '<button class="cp-way ' + (dir < 0 ? "l" : "r") + '" data-action="camp-go" data-d="' + dir + '"><span>' + (dir < 0 ? U.kbd("←") : "") + U.esc(ART.places[k].name) + (dir > 0 ? U.kbd("→") : "") + "</span></button>" : ""; }
  function beside(dir) { var r = row(), i = r.indexOf(here); return i < 0 ? null : r[i + dir] || null; }
  function html(o) {
    var a = ART.places[here] || {}; spots = (a.spots || []).filter(function (s) { return doing(s); });
    var hm = here === home(); // his line and the day's work are at home; anywhere else there is only the place, and Enter
    return '<div class="cp"><div class="cp-view" data-keep="1"></div><div class="cp-low' + (hm ? " l r" : "") + '"></div><div class="cp-ui"><div class="cp-spots">' + spots.map(spotHtml).join("") + "</div>" + wayHtml(-1, beside(-1)) + wayHtml(1, beside(1)) +
      (hm ? '<section class="commander cp-man">' + o.portrait + o.speech + '</section><div class="cp-work">' + work() + "</div>" : "") + "</div></div>";
  }

  // ---------- coming, going ----------
  function begin() { // once: how the place talks back
    if (begin.done) return; begin.done = true;
    Place.init({ report: U.report, sparing: function () { return U.G.settings.camp_power === "low"; }, moved: function () { move(); }, lost: function () { if (on) U.go(here, 0); else if (stage && stage.again) stage.again(); } });
    window.addEventListener("pointermove", function (e) { if (!on) return; var was = mouse; mouse = [e.clientX, e.clientY]; if (was && Math.abs(was[0] - mouse[0]) + Math.abs(was[1] - mouse[1]) < 3) return; Place.look(e.clientX / innerWidth * 2 - 1, e.clientY / innerHeight * 2 - 1); wake(); if (U.refresh) U.refresh(); });
    window.addEventListener("resize", function () { if (on) setTimeout(function () { names = null; move(true); }, 60); });
    document.addEventListener("click", function (e) { var b = on && e.target.closest && e.target.closest("[data-spot]"); if (b) { e.preventDefault(); up(spots[+b.dataset.spot]); } });
  }
  /** Puts the camp on the screen. how: {at: a place, side: -1 or 1} */
  function open(o, how) {
    how = how || {}; begin(); var r = row(); if (how.at && r.indexOf(how.at) >= 0) here = how.at; if (r.indexOf(here) < 0) here = home();
    U.draw(html(o), "place"); document.body.classList.add("on-place"); on = true; names = null; document.querySelectorAll(".cp-spot").forEach(function (b) { b._x = b._w = b._h = b._d = b._out = b._u = b._m = null; }); stage = null; U.locus(ART.places[here].name); U.keys((U.G.camp.line_kind === "jp" && here === home() ? [["T", "What he said"]] : []).concat([["←", ""], ["→", "Walk"], ["Space", "War table"]]).concat(here !== home() && dues()[0].go ? [["Enter", dues()[0].go]] : []).filter(function (k) { return (k[0] !== "←" && k[0] !== "→") || beside(-1) || beside(1); }));
    var w = world(), host = document.querySelector(".cp-view"), from = shown.study == null || shown.things == null ? null : shown, first = Object.assign({}, w); clearTimeout(grow);
    if (from && from.ground === ground()) { if (from.study < w.study - .02) first.study = from.study; if (from.away > w.away) first.away = from.away; }
    var mine = ++busy; Place.show(host, here, { side: how.side || 0, world: first }).then(function (ok) {
      if (mine !== busy) return; going = false; if (!ok) { unfit[here] = 1; if (on) U.table(); return; } move(true); wake(true); sound(); setTimeout(function () { if (on && mine === busy) Place.near([beside(1), beside(-1)].filter(Boolean)); }, 1200);
      if (first.study !== w.study || first.away !== w.away) grow = setTimeout(function () { rise(first, w); }, 900); // what was studied shows now: wood on the fire, the snow cleared
    }).catch(function (e) { going = false; U.report(e); if (mine !== busy) return; unfit[here] = 1; if (on) U.table(); }); // its picture can't be read: the table, and from there the places that can
    shown = { ground: ground(), study: w.study, away: w.away, things: w.things };
  }
  function rise(a, b) {
    var t = 0, n = calm() ? 1 : 40; if (a.away !== b.away) Place.set({ away: b.away }); if (b.study > a.study) { Place.flare(); if (window.Around && Around.wood) Around.wood(); }
    (function more() { if (!on) return; t++; var k = t / n; k = k * k * (3 - 2 * k); Place.set({ study: a.study + (b.study - a.study) * k }); if (t < n) grow = setTimeout(more, 90); })();
  }
  function sound() { var a = ART.places[here || home()], v = window.Volume ? Volume.around() : .35; if (!window.Around || !a) return; if (v > 0) { Around.level(v); Around.start(a.sounds, !!a.indoors); } else Around.stop(); }
  /** The volume was changed. */
  function loud() { var v = window.Volume ? Volume.around() : .35; if (!window.Around) return; if (stage) { Around.level(v * .8); if (!v) Around.stop(); } else if (on || Around.on || (U.G.screen === "camp" && can())) sound(); }
  /** Something else is on the screen now. */
  function leave(keepSound) { if (!keepSound && window.Around) Around.stop(); if (!on && !stage) return; on = false; stage = null; busy++; going = false; clearTimeout(grow); clearTimeout(quiet); document.body.classList.remove("on-place", "cp-still", "cp-seen"); if (window.Place) Place.stop(); }
  function go(dir) { var k = beside(dir); if (!k || going) return false; going = true; if (window.Around && Around.walked) Around.walked(dir, !!ART.places[k].indoors, world()); U.go(k, dir); return true; }
  /** Straight to a place, from the war table or from another place. k: which one, by its name or its number in the row. */
  function to(k) {
    var r = row(), i, w; if (typeof k === "number") k = r[k]; i = r.indexOf(k); if (i < 0 || going || !can()) return false; if (on) { if (k === here) return true; going = true; w = i < r.indexOf(here) ? -1 : 1; if (window.Around && Around.walked) Around.walked(w, !!ART.places[k].indoors, world()); U.go(k, w); return true; }
    going = true; var t = document.querySelector('[data-place="' + k + '"]'), mine = ++busy, late = new Promise(function (ok) { setTimeout(ok, 2600); }); if (t) t.classList.add("on"); if (window.Around && Around.walked) Around.walked(1, !!ART.places[k].indoors, world());
    Promise.race([Place.prepare(k, world()), late]).catch(function () {}).then(function () { if (mine !== busy) return; going = false; if (t) t.classList.remove("on"); if (U.G.screen === "camp" && !on && !menu()) U.visit(k); }); return true;
  }
  /** At the table, with nothing else to do: what it takes to go out without waiting. */
  function warm() { begin(); if (can()) Place.warm(row()); }
  function menu() { return !!document.querySelector("#overlay:not([hidden])"); }
  /** Up to a thing, and into what it opens. */
  function up(s) { var a = s && doing(s); if (!a || a === "rest" || going) return; Place.lean([s.at[0], s.at[1]], 1.55); going = true; setTimeout(function () { going = false; if (!on || menu()) { if (on) Place.lean(null); return; } U.act(a); if (on) Place.lean(null); }, calm() ? 0 : 330); } // whoever began to study meanwhile is left alone

  // ---------- what lies over the picture ----------
  var names = null;
  function taken() { // where something is written already, in the page's own points
    var h = document.querySelector(".cp-spots"), o = h && h.getBoundingClientRect(), k = o && o.width ? h.clientWidth / o.width : 1; if (!o) return [];
    return [].slice.call(document.querySelectorAll(".cp-first,.cp-line,.cp-man .portrait,.cp-man .speech,.topbar,.cp-way span")).map(function (e) { var r = e.getBoundingClientRect(); return [(r.left - o.left) * k, (r.top - o.top) * k, (r.right - o.left) * k, (r.bottom - o.top) * k]; }).filter(function (r) { return r[2] > r[0]; });
  }
  function free(x0, y0, x1, y1) { return !names.taken.some(function (r) { return x0 < r[2] + 6 && r[0] - 6 < x1 && y0 < r[3] + 4 && r[1] - 4 < y1; }); }
  function move(now) { // the names stay on their things while the eye moves
    if (!on) return; if (!names) names = { h: document.querySelector(".cp-spots"), v: [].slice.call(document.querySelectorAll(".cp-spot")), hot: !!document.querySelector(".cp-spot.hot"), taken: taken() };
    if (!names.h || !names.v.length || !(now || names.hot || document.body.classList.contains("cp-seen"))) return; var v = names.v, h = names.h, W = h.clientWidth, H = h.clientHeight;
    for (var i = 0; i < v.length; i++) {
      var b = v[i], s = spots[+b.dataset.spot]; if (!s) continue; var p = Place.where(s.at), x = Math.round(p[0] * W * 2) / 2, y = Math.round(p[1] * H * 2) / 2; if (b._x === x && b._y === y) continue;
      b._x = x; b._y = y; b.style.transform = "translate(" + x + "px," + y + "px)"; var n = b.lastElementChild, half = (b._w = b._w || n.offsetWidth) / 2 + 14, out = x < 8 || x > W - 8 || y < 60 || y > H - 8; // the name stays in the window; what is out of sight has none
      if (b._out !== out) { b._out = out; b.classList.toggle("away", out); } var d = Math.round(Math.max(half, Math.min(W - half, x)) - x); if (b._d !== d) { b._d = d; n.style.marginLeft = d + "px"; }
      if (out) continue; var high = b._h = b._h || n.offsetHeight, x0 = x + d - half + 14, x1 = x + d + half - 14, under = free(x0, y + 13, x1, y + 13 + high) && y + 13 + high < H, over = free(x0, y - 13 - high, x1, y - 13), up_ = s.up ? over || !under : !under && over, mute = !under && !over; // over or under its thing, wherever nothing is written; else only the light on it
      if (b._u !== up_) { b._u = up_; b.classList.toggle("up", up_); } if (b._m !== mute) { b._m = mute; b.classList.toggle("mute", mute); }
    }
  }
  /** Names show while one looks around; left alone, everything but the camp goes away. */
  function wake(arrived) {
    var b = document.body.classList; if (window.Around) Around.nudge(); b.remove("cp-still"); if (!b.contains("cp-seen")) { b.add("cp-seen"); move(true); } clearTimeout(hint); clearTimeout(quiet);
    hint = setTimeout(function () { b.remove("cp-seen"); }, arrived ? 4200 : 2600); quiet = setTimeout(function () { if (on && !menu()) b.add("cp-still"); }, 24000);
  }
  function key(e) { // only what the places add; every other key is the camp's as before
    wake(); if (e.key === "ArrowLeft" || e.key === "ArrowRight") { e.preventDefault(); go(e.key === "ArrowLeft" ? -1 : 1); return true; }
    if (e.key === " " || e.key === "Spacebar") { e.preventDefault(); U.act("camp-table"); return true; } return false;
  }

  // ---------- behind a scene ----------
  /** The backdrop of a scene. ground: where the episode plays; say: {bg, hour, sky, fire}. False: there is no picture for it, or no graphics. */
  function backdrop(host, g, say) {
    var s = ((ART.stages || {})[g] || {})[say.bg] || ((ART.stages || {})["*"] || {})[say.bg]; if (!s || !s.place || !window.Place || Place.dead || !Place.has(s.place)) { still(); return Promise.resolve(false); }
    begin(); on = false; var mine = ++busy, w = world(), fresh = !stage, a = Place.art(s.place); stage = { place: s.place, w: w, again: function () { stage = null; backdrop(host, g, say); } };
    Object.assign(w, { at: Sky.when(say.hour || "evening"), sign: say.sky || "cloud", study: say.fire == null ? .7 : say.fire, away: 0, out: false, tier: 0, steady: true });
    return Place.show(host, s.place, { cut: true, fresh: fresh, world: w, lean: s.near ? [s.lean, s.near] : null }).then(function (ok) { if (mine !== busy) return false; var v = window.Volume ? Volume.around() : .35; if (ok && window.Around && v > 0) { Around.level(v * .8); Around.start(a.sounds, !!a.indoors, true); } return ok; }).catch(function (e) { U.report(e); return false; });
  }
  function mood(w) { if (stage) { Object.assign(stage.w, w); Place.set(w); } } // also when the place itself is still on its way
  function still() { if (stage) { stage = null; busy++; if (window.Place) Place.stop(); if (window.Around) Around.stop(); } }

  return { use: function (u) { U = u; }, can: can, open: open, leave: leave, loud: loud, go: go, to: to, warm: warm, spot: spot, places: places, key: key, html: html, wake: wake, sound: sound, backdrop: backdrop, mood: mood, unstage: still, forget: function () { shown = { study: null, away: null, things: null }; here = null; unfit = {}; }, home: function () { here = home(); return here; },
    get on() { return on; }, get here() { return here; }, _spots: function () { return spots; }, _world: world, _row: row };
})();
