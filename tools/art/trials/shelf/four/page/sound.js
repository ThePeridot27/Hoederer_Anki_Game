/* What is heard round the shelf: a bed that goes on, and now and then a single thing, from where it is. All of it lies well under the sound of an answer.
   Nothing sounds before the first key or click (browsers want it so), nothing while the page is hidden. */
(function () {
  "use strict";
  var ctx = null, out = null, amb = null, bank = {}, beds = {}, base = "snd/", vol = .5, on = true, S = { theme: null, p: 0, stage: 1, road: null, roll: false, stop: 0 }, due = {}, clock = 0;
  // several takes of one thing: never the same one twice running
  var TAKES = { step: 8, canvas: 4, creak: 2, crow: 2, drop: 2, talk: 3, birds: 3, sough: 3, paper: 3, tune: 6, click: 4, heal: 10, reveal: 6 }, lastTake = {};
  function fileOf(n) { var k = TAKES[n]; if (n === "roof") return fileOf("step"); if (!k) return n; var i; do { i = 1 + Math.floor(Math.random() * k); } while (k > 1 && i === lastTake[n]); lastTake[n] = i; return n + "_" + i; }
  function get(f) { if (bank[f]) return bank[f]; return bank[f] = fetch(base + f + ".ogg").then(function (r) { if (!r.ok) throw new Error(f); return r.arrayBuffer(); }).then(function (b) { return ctx.decodeAudioData(b); }).catch(function () { return null; }); }
  function chain(o) { var g = ctx.createGain(), f = ctx.createBiquadFilter(), p = ctx.createStereoPanner(); f.type = "lowpass"; f.frequency.value = o.lp || 16000; p.pan.value = o.pan || 0; g.gain.value = o.g || 0; f.connect(p); p.connect(g); g.connect(o.loud ? out : amb); return { g: g, f: f, p: p, into: f }; }
  function play(n, o) { if (!ctx || !on || ctx.state !== "running") return; o = o || {}; var f = o.take ? n + "_" + o.take : fileOf(n), late = o.late || 0; get(f).then(function (b) { if (!b) return; var s = ctx.createBufferSource(), c = chain(o); s.buffer = b; s.playbackRate.value = (o.rate || 1) * (o.same ? 1 : .97 + Math.random() * .06); s.connect(c.into); s.start(ctx.currentTime + late); s.onended = function () { c.g.disconnect(); }; }); }
  function bed(n, g, lp, pan, rate) {
    var b = beds[n]; if (!b) { if (g < .002) return; b = beds[n] = { c: chain({ g: 0, lp: lp, pan: pan }), g: 0 }; get(n).then(function (buf) { if (!buf) return; var s = b.s = ctx.createBufferSource(); s.buffer = buf; s.loop = true; s.playbackRate.value = rate || 1; s.connect(b.c.into); s.start(0, Math.random() * buf.duration); }); }
    b.c.g.gain.setTargetAtTime(g, ctx.currentTime, g > b.g ? 1.4 : 1.0); b.g = g; if (lp) b.c.f.frequency.setTargetAtTime(lp, ctx.currentTime, 1.2); if (pan != null) b.c.p.pan.setTargetAtTime(pan, ctx.currentTime, .8);
  }
  // the road: what each place gives of itself. wind: how much and how dull; bed: something that goes on; now: [what, from, to (seconds), how loud, dullness, side]
  var ROAD = {
    burnt: { wind: [.13, 420], bed: ["crackle", .07, 1500], now: [["crow", 30, 70, .07, 1500], ["creak", 25, 60, .05, 900]] }, field: { wind: [.17, 380], now: [["crow", 9, 24, .10, 2000]] }, wood: { wind: [.05, 300], bed: ["trees", .10, 700], now: [["creak", 16, 40, .05, 700], ["step", 40, 80, .10, 700]] }, graves: { wind: [.10, 330], now: [["crow", 45, 90, .10, 1300], ["drop", 14, 40, .55, 4000]] },
    farm: { wind: [.13, 600], now: [["hinge", 18, 45, .14, 1700]] }, bridge: { wind: [.14, 640], now: [["creak", 14, 34, .07, 1200]] }, marsh: { wind: [.09, 500], now: [["drop", 7, 20, .60, 5000], ["crow", 60, 120, .10, 1300]] }, tower: { wind: [.15, 760], now: [["crow", 18, 45, .07, 1600]] },
    forest: { wind: [.03, 700], bed: ["trees", .11, 2000], now: [["birds", 40, 90, .09, 5500]] }, lake: { wind: [.12, 900], now: [] }, pass: { wind: [.13, 1100], bed: ["flag", .035, 1600], now: [] }, mill: { wind: [.04, 800], bed: ["stream", .10, 2400], now: [["creak", 9, 20, .06, 1200], ["birds", 40, 80, .09, 5500]] },
    village: { wind: [.06, 900], now: [["rooster", 28, 70, .10, 3000], ["bells", 45, 100, .11, 2600], ["dog", 50, 110, .05, 1800], ["birds", 14, 34, .08, 6000]] }, meadow: { wind: [.03, 1200], bed: ["stream", .08, 2600], now: [["birds", 6, 18, .12, 9000], ["sheep", 40, 90, .09, 3000]] }, sea: { wind: [.03, 1200], bed: ["sea", .16, 3600], now: [["bells", 70, 140, .06, 2000]] }, feast: { wind: [.045, 900], bed: ["crackle", .17, 3600], now: [["talk", 7, 18, .10, 900], ["laugh", 20, 48, .08, 1000], ["bells", 60, 120, .07, 2200]] }
  };
  function ss(a, b, x) { x = Math.min(1, Math.max(0, (x - a) / (b - a))); return x * x * (3 - 2 * x); }
  function want() {
    var p = S.p, t = S.theme, W = {}, now = [], put = function (n, g, lp, pan, rate) { W[n] = [g, lp, pan, rate]; };
    if (t === "sky") { put("fire", .13 + .07 * p, 3000, .3); put("crackle", .20 + .12 * p, 7000, .34); put("trees", .055, 1100, -.35); put("wind", .035, 500, -.1); now = [["canvas", 35, 90, .15, 2200, -.4], ["creak", 60, 140, .08, 1400, -.3]]; }
    else if (t === "garden") { var e = 1 - ss(.1, .9, p); put("wind", .03 + .13 * e, 420 + 500 * e, .3); put("crackle", .09, 6000, -.2); if (S.stage > 3) put("trees", .05, 1500, .4); if (S.stage < 4) now.push(["drop", 4 + 5 * p, 13 + 20 * p, .70, 6500, .15]); else now.push(["drop", 20, 50, .40, 6500, .15]); if (S.stage === 4) now.push(["birds", 24, 55, .10, 7500, .5]); if (S.stage === 5) now.push(["birds", 5, 14, .13, 11000, .45]); if (S.stage === 1) now.push(["creak", 40, 90, .05, 1600, .4]); }
    else if (t === "wagon") { var R = S.road && ROAD[S.road.name]; put("crackle", .055, 5000, -.3); now = [["creak", 40, 95, .065, 1700, .2], ["canvas", 18, 55, .13, 2200, 0]]; if (R && !S.roll) { put("wind", R.wind[0], R.wind[1], 0); if (R.bed) put(R.bed[0], R.bed[1], R.bed[2], .05); now = now.concat(R.now.map(function (q) { return q.concat([(Math.random() - .5) * .5]); })); } else put("wind", .12, 700, 0); }
    else if (t === "records") { if (S.stage === 1) { put("wind", (.13 - .06 * p) * (1 - S.stop), 520, -.35); put("drip", .05 * (1 - S.stop), 2600, -.3); put("crackle", .05 + .05 * p, 5000, -.55); now = [["creak", 26, 70, .10, 1500, .3], ["creak", 34, 90, .10, 1100, -.5]]; } else { put("fire", .13, 2600, -.5); put("crackle", .24, 7000, -.5); put("purr", .085, 1200, -.45); now = [["paper", 60, 130, .30, 5000, .3]]; } }
    return [W, now];
  }
  function tick(dt) {
    if (!ctx || ctx.state !== "running") return; clock += dt; var w = want(); Object.keys(beds).forEach(function (k) { if (!w[0][k]) bed(k, 0); }); Object.keys(w[0]).forEach(function (k) { bed(k, w[0][k][0], w[0][k][1], w[0][k][2], w[0][k][3]); });
    w[1].forEach(function (q, i) { var k = S.theme + S.stage + (S.road ? S.road.name : "") + q[0] + i, gap = function () { return q[1] + Math.random() * (q[2] - q[1]); }; if (due[k] == null || due[k] < clock - 30) { due[k] = clock + gap() * .6; return; } if (clock >= due[k] && !S.stop) { due[k] = clock + gap(); play(q[0], { g: q[3] * (.75 + .5 * Math.random()), lp: q[4], pan: Math.max(-.8, Math.min(.8, (q[5] || 0) + (Math.random() - .5) * .3)) }); } });
  }
  function level() { if (out) out.gain.setTargetAtTime(on ? vol * 1.9 : 0, ctx.currentTime, .15); }
  var tune = 0;
  window.Sound = {
    start: function () { if (ctx) { if (ctx.state === "suspended" && !document.hidden) ctx.resume(); return; } var A = window.AudioContext || window.webkitAudioContext; if (!A) return; try { ctx = new A(); } catch (e) { return; } out = ctx.createGain(); out.gain.value = 0; out.connect(ctx.destination); amb = ctx.createGain(); amb.gain.value = .70; amb.connect(out); level(); if (ctx.state === "suspended") ctx.resume(); setInterval(function () { tick(.5); }, 500); document.addEventListener("visibilitychange", function () { if (document.hidden) ctx.suspend(); else ctx.resume(); }); },
    set: function (v, o) { vol = v; if (o != null) on = o; level(); }, state: function (o) { for (var k in o) S[k] = o[k]; }, play: play, want: want, S: S, road: ROAD, running: function () { return !!ctx && ctx.state === "running"; }, beds: function () { return Object.keys(beds).filter(function (k) { return beds[k].g > .002; }); },
    hush: function (s) { S.stop = 1; setTimeout(function () { S.stop = 0; }, s * 1000); },
    // the shelf's own: a page turned, a note to every card, two low ones for a card missed
    reveal: function () { play("reveal", { g: .34, same: 1, loud: 1 }); }, right: function () { tune = tune % 10 + 1; play("heal", { take: tune, g: .52, same: 1, loud: 1 }); }, wrong: function () { tune = 0; play("fizzle_1", { g: .44, same: 1, loud: 1 }); }
  };
})();
