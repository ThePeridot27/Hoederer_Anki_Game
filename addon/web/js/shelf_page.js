/* Between the shelf's cards and the place one studies in (D120): which place today, how far the day has come, what lies on the card, what is heard.
 *
 *   enter(place)   after every card Python hands out: place = { day, p, topics } (engine.studies_place). Opens the place of the day, or moves it on.
 *   look(card)     what the place puts round a card: its paper, its mark for three stars, how wide it is. Without a place (the setting, or a computer
 *                  without WebGL 2) the card is the page it always was, and three stars are marked there too.
 *   leave()        the pictures go, nothing draws or sounds any more.
 *
 * A card never waits for a picture: it lies on a dark ground of the place's colour until the place is there. The place takes no clicks and no keys.
 */
window.Study = (function () {
  "use strict";
  var BASE = (function () { var s = document.currentScript && document.currentScript.src; return s ? s.replace(/js\/shelf_page\.js.*$/, "") : ""; })();
  var NAMES = { sky: "The sky over the camp", garden: "The winter garden", wagon: "The book wagon", records: "The records room" };
  var U = null, root = null, canvas = null, over = null, started = null, broken = false, up = null, day = null, place = null, ready = false, sounds = false, tries = 0, again_ = 0;

  // ---------- which place ----------
  function settings() { return (U && U.G.settings) || {}; }
  function able() { if (broken) return false; if (able.is == null) { try { var c = document.createElement("canvas"); able.is = !!c.getContext("webgl2"); } catch (e) { able.is = false; } } return able.is; }
  /** Today's, by the setting: one a day by lot, always the same one, or none (null). The day is Anki's own, so it turns when Anki's day does. */
  function theme(d) { var t = settings().shelf_theme || "lot"; if (t === "plain" || !able() || !window.Shelf) return null; return NAMES[t] ? t : Shelf.themeFor(d || 0); }

  // ---------- opening, moving on, leaving ----------
  function build() {
    if (!root) {
      root = document.createElement("div"); root.className = "sh"; root.hidden = true; root.setAttribute("aria-hidden", "true"); root.innerHTML = '<div class="sh-in"></div><div class="sh-shade"></div>';
      var app = document.getElementById("app"); app.insertBefore(root, app.firstChild); if (window.ResizeObserver) new ResizeObserver(fit).observe(app); else window.addEventListener("resize", fit);
      window.addEventListener("pointermove", point, { passive: true }); window.addEventListener("keydown", function () { if (up) Shelf.touch(); }, { capture: true, passive: true });
      Shelf.on(event); Shelf.held(function () { return !!U.G.overlay || !!(window.Stage && Stage.resting && !Stage.resting()); });
    }
    var box = root.firstChild; box.innerHTML = '<canvas class="sh-view"></canvas><svg class="sh-over" viewBox="0 0 1280 680"></svg>'; canvas = box.firstChild; over = box.lastChild; fit();
    started = Shelf.start(canvas, over, BASE + "img/shelf/"); options(); return started;
  }
  /** The picture is 1280 x 680 and lies under the top bar; --pu is one unit of it on the page. The card is measured in --u, the same unless the window
      is so high that the picture runs out of it at the sides. */
  function fit() {
    if (!root) return; var app = document.getElementById("app"), W = app.clientWidth, H = app.clientHeight; if (!W || !H) return; var u = Math.max(W / 1280, (H - 40) / 680), x, s = document.body.style;
    x = (W - 1280 * u) / 2; s.setProperty("--pu", u.toFixed(4) + "px"); s.setProperty("--u", Math.min(u, W / 1230).toFixed(4) + "px"); s.setProperty("--sx", x.toFixed(1) + "px"); Shelf.sees(-x / u, (W - x) / u); s.setProperty("--sh", H + "px"); s.setProperty("--st", Math.max(0, H - 680 * u).toFixed(1) + "px");
  }
  function options() {
    if (!window.Shelf || !root) return; var s = settings(), odd = { off: 0, reduced: 1, full: 2 }[s.horror_effects || "full"];
    Shelf.calm(!!(s.reduce_motion || s.quick_mode)); Shelf.spare(s.camp_power === "low"); Shelf.finished(s.shelf_lines || "stay"); Shelf.strange(odd == null ? 2 : odd);
  }
  function enter(at, right) {
    var t = at && theme(at.day); if (!t) { leave(); place = at; return; } var topics = at.topics && at.topics.length ? at.topics : [{ name: "", all: 1, have: 0, today: 0 }];
    if (up === t && day === at.day) { place = at; if (ready) Shelf.go(at.p, topics, right); if (window.ShelfSound) ShelfSound.state({ p: at.p }); if (ready) Shelf.turn(); return; }
    up = t; day = at.day; place = at; ready = false; dress(); if (!started) build(); options(); fit(); var mine = up + day;
    root.hidden = false; root.classList.remove("on"); Shelf.play(); if (window.ShelfSound) ShelfSound.state({ theme: null, p: at.p, roll: false, stop: 0 });
    started.then(function () { if (up + day !== mine) return null; return Shelf.show(t, place.p, { day: at.day, seed: 1 + at.day * 7 % 1000003, topics: topics }); }).then(function () {
      if (up + day !== mine) return; ready = true; tries = 0; Shelf.go(place.p, place.topics && place.topics.length ? place.topics : topics); root.classList.add("on");
    }).catch(function (e) { if (up + day !== mine) return; if (tries++ < 1) { started = null; up = null; enter(place); return; } fail(e); });
  }
  /** Something about it doesn't work here: the shelf is the plain page from now on, and studying goes on. */
  function fail(e) { broken = true; leave(); if (U.report) U.report(e || new Error("shelf")); if (U.redraw) U.redraw(); }
  function dress() { var c = document.body.classList; Object.keys(NAMES).forEach(function (n) { c.toggle("sh-" + n, up === n); }); c.toggle("on-shelf", !!up); }
  function leave() { if (!up) return; up = null; clearTimeout(again_); ready = false; sound(false); dress(); if (root) { root.hidden = true; root.classList.remove("on"); } if (window.Shelf) Shelf.leave(); }
  /** What the place says of itself: a graphics card that was taken away (sleep, a driver), and everything that can be heard. */
  function event(k, v) {
    if (k === "lost") { started = null; ready = false; root.classList.remove("on"); if (!up) return; if (tries++ < 3) again_ = setTimeout(function () { if (up) { up = null; enter(place); } }, 1200); else fail(new Error("the graphics card was lost")); return; }
    if (!window.ShelfSound) return;
    if (k === "show") ShelfSound.state({ theme: v, stage: Shelf.state.stage, road: v === "wagon" ? Shelf.road().at : null, roll: false }); else if (k === "stage") ShelfSound.state({ stage: v }); else if (k === "road") ShelfSound.state({ road: v });
    else if (k === "roll") { ShelfSound.state({ roll: true }); if (!Shelf.state.calm) ShelfSound.play("roll", { g: .55, same: 1 }); setTimeout(function () { ShelfSound.state({ roll: false }); }, 6200); }
    else if (k === "snd") { if (v[1] === "hush") ShelfSound.hush(v[2]); else ShelfSound.play(v[1], v[2]); }
  }
  /** The surroundings of the shelf, instead of the fire: on while a card is up. Says whether it took them. */
  function sound(on) {
    if (!window.ShelfSound) return false; on = !!(on && up && settings().ambience !== false && window.Volume && Volume.around() > 0); if (window.Volume) ShelfSound.level(Volume.around());
    if (on) { ShelfSound.use(BASE + "sounds/"); ShelfSound.kettle(!!(U.G.kit && U.G.kit.kettle)); on = ShelfSound.start(); } else ShelfSound.stop(); sounds = on; return on;
  }
  function point(e) {
    if (!up) return; Shelf.touch(); if (up !== "sky" || !ready) return; var t = e.target; if (U.G.overlay || (t && t.closest && t.closest(".sh-card, .actions, .topbar, .enc-head button, .overlay"))) { Shelf.hover(null); return; }
    var r = canvas.getBoundingClientRect(); Shelf.hover(Shelf.at((e.clientX - r.left) / r.width * 1280, (e.clientY - r.top) / r.height * 680));
  }

  // ---------- the card ----------
  // three stars carry something red at the upper right corner, whatever the place: stars out of an old atlas, a label on a sprig, a ribbon, a flag in the folder
  var ST = "M0-5.200L1.500-1.700L5.200-1.500L2.400.900L3.300 4.600L0 2.600L-3.300 4.600L-2.400.900L-5.200-1.500L-1.500-1.700Z";
  function three(x, y, dx, k) { return [-1, 0, 1].map(function (i) { return '<path transform="translate(' + (x + i * dx) + " " + y + ") scale(" + k + ')" d="' + ST + '"/>'; }).join(""); }
  var MARK = {
    sky: (function () { // eight points, one side of each ray in the light
      var ray = function (R, r, a, A, B) { var p = function (q, b) { return (q * Math.sin(b)).toFixed(2) + " " + (-q * Math.cos(b)).toFixed(2); }, w = Math.PI / 4; return '<path d="M0 0L' + p(r, a - w) + "L" + p(R, a) + 'Z" fill="' + A + '"/><path d="M0 0L' + p(r, a + w) + "L" + p(R, a) + 'Z" fill="' + B + '"/>'; };
      var star = function (x, y, R) { var h = "", i; for (i = 0; i < 4; i++) h += ray(R * .66, R * .24, Math.PI / 4 + i * Math.PI / 2, "#f3c766", "#b67c24"); for (i = 0; i < 4; i++) h += ray(R, R * .27, i * Math.PI / 2, "#dc4a30", "#8c1a10"); return '<g transform="translate(' + x + " " + y + ')"><circle r="' + R * .80 + '" fill="url(#shg)"/>' + '<g stroke="#4a0d07" stroke-width=".7" stroke-linejoin="round">' + h + '</g><circle r="' + R * .13 + '" fill="#ffe9b0" stroke="#7a1a0e" stroke-width=".8"/></g>'; };
      return '<svg class="sh-mark" aria-hidden="true" viewBox="0 0 168 92"><defs><radialGradient id="shg"><stop offset="0" stop-color="#ffe2a0" stop-opacity=".85"/><stop offset=".55" stop-color="#ffcf7a" stop-opacity=".28"/><stop offset="1" stop-color="#ffcf7a" stop-opacity="0"/></radialGradient></defs>' + star(29, 56, 27) + star(84, 43, 40) + star(139, 56, 27) + "</svg>";
    })(),
    garden: '<svg class="sh-mark tag" aria-hidden="true" viewBox="0 0 74 40"><path d="M12 5L69 5Q72 5 72 8L72 32Q72 35 69 35L12 35L2 20Z" fill="#a8281a"/><path d="M12 5L69 5Q72 5 72 8L72 9L12 9L4 20L2 20Z" fill="#d45a40" fill-opacity=".55"/><circle cx="11.500" cy="20" r="2.600" fill="#2c0906"/><g fill="#ffdf9a">' + three(43, 20, 16, 1.35) + "</g></svg>",
    wagon: '<svg class="sh-mark" aria-hidden="true" viewBox="0 0 44 128"><defs><linearGradient id="shw" x1="0" x2="1"><stop offset="0" stop-color="#7d120c"/><stop offset=".45" stop-color="#b92b1d"/><stop offset="1" stop-color="#83150e"/></linearGradient></defs><path d="M3 0L41 0L41 124L22 109L3 124Z" fill="url(#shw)"/><path d="M6.500 0L6.500 116M37.500 0L37.500 116" stroke="#e9b765" stroke-opacity=".75" stroke-width="1.100" stroke-dasharray="4 2.400"/><g fill="#ffd98a">' + [30, 55, 80].map(function (y) { return '<path transform="translate(22 ' + y + ') scale(1.75)" d="' + ST + '"/>'; }).join("") + "</g></svg>",
    records: '<svg class="sh-mark" aria-hidden="true" viewBox="0 0 104 52"><defs><linearGradient id="shf" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#cb3a28"/><stop offset="1" stop-color="#94190f"/></linearGradient></defs><path d="M6 52L6 8Q6 2 12 2L92 2Q98 2 98 8L98 52Z" fill="url(#shf)"/><path d="M8 8Q8 4 12 4L92 4Q96 4 96 8" fill="none" stroke="#ff9d84" stroke-opacity=".6" stroke-width="1.400"/><g fill="#ffdf9a">' + three(52, 25, 24, 1.85) + "</g></svg>"
  };
  function plainLen(html) { return String(html || "").replace(/<[^>]+>/g, "").replace(/&[a-z]+;/g, " ").length; }
  /** Long answers, tables with several columns and pictures get a wider card from the start, so that it doesn't jump when it opens. */
  function wide(c, beside) { var a = String(c.answer || ""), row = (a.match(/<tr[\s>][\s\S]*?<\/tr>/i) || [""])[0], cols = (row.match(/<t[dh][\s>]/gi) || []).length, lines = (a.match(/<(tr|li|p|br|div)[\s>/]/gi) || []).length; return !!beside || cols > 2 || /<img/i.test(a) || plainLen(a) + lines * 45 + (c.extra_parts || []).reduce(function (n, p) { return n + 40 + plainLen(p.html); }, 0) > 780; }
  /** What a card looks like where it lies now. most: the most stars a card of this deck has. */
  function look(c, most, beside) {
    var n = c.stars || 0, top = n > 0 && n >= Math.max(3, most || 0), outOf = Math.max(3, most || 0, n);
    var stars = n && !top ? '<span class="sh-stars" role="img" aria-label="' + n + " of " + outOf + ' stars">' + Array.apply(null, { length: outOf }).map(function (_, i) { return "<i" + (i < n ? ' class="on"' : "") + "></i>"; }).join("") + "</span>" : "";
    var mark = top ? (up === "garden" ? '<img class="sh-slip" src="' + BASE + 'img/shelf/sprig.webp" alt="" width="420" height="600">' : "") + MARK[up || "sky"] : "";
    return { name: up, three: top, stars: stars, hide: n ? c.stars_field || "" : "", mark: mark, said: top ? '<span class="sh-said">Three stars</span>' : "", cls: (up ? " themed t-" + up : "") + (top ? " three" : "") + (up && wide(c, beside) ? " wide" : "") };
  }

  return {
    use: function (u) { U = u; }, NAMES: NAMES, enter: enter, leave: leave, options: options, theme: theme, able: able, look: look, sound: sound,
    /** A place is up (its pictures may still be on their way). */
    on: function () { return !!up; }, get ready() { return ready; }, get name() { return up; }, get place() { return place; }, get sounding() { return sounds; },
    /** A card was missed: whatever else goes on here keeps still for a while. */
    missed: function () { if (up && ready) Shelf.missed(); },
    /** The setting changed under a card. */
    again: function () { var at = place; if (at && U.G.mode === "studies" && U.G.screen === "encounter") { var t = theme(at.day); if (t !== up) { leave(); enter(at); } } },
    /** The day ended here: the place alone, as it is now, for as long as one likes to look. */
    finish: function (at) { if (at) enter(at, true); return !!up && ready; }
  };
})();
