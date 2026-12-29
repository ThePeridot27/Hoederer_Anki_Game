/* What is heard round the medic's shelf (D120): a quiet bed that goes on, and now and then a single thing, from where it is; all of it well under
   the sound of an answer. It belongs to the surroundings: their volume, their switch, and quieter while a card is spoken (Sfx.bus().amb).
   The shelf's answers sound as they always did (sfx.js). Most takes are the camp's; sounds/shelf/ holds the few that are new (CREDITS.txt). */
window.ShelfSound = (function () {
  "use strict";
  var ctx = null, amb = null, all = null, bank = {}, beds = {}, base = "", on = false, vol = 0, timer = 0, S = { theme: null, p: 0, stage: 1, road: null, roll: false, stop: 0 }, due = {}, clock = 0, kettle = null;
  // several takes of one thing, and where they lie: never the same one twice running
  var TAKES = { step: 8, canvas: 4, creak: 2, crow: 2, drop: 2, talk: 3, birds: 3, sough: 3, paper: 3, click: 4 }, lastTake = {}, OWN = { bells: 1, birds: 1, drawer: 1, purr: 1, roll: 1, rooster: 1, sea: 1, sheep: 1, stream: 1 }, GAME = { sough: 1, paper: 1, click: 1 };
  function fileOf(n) {
    if (n === "roof") n = "step"; var k = TAKES[n], i; if (k) { do { i = 1 + Math.floor(Math.random() * k); } while (i === lastTake[n]); lastTake[n] = i; }
    return (GAME[n] ? "" : OWN[n] ? "shelf/" : "camp/") + n + (i ? (GAME[n] ? "_0" : "_") + i : "") + ".ogg";
  }
  function get(f) { if (bank[f]) return bank[f]; return bank[f] = fetch(base + f).then(function (r) { if (!r.ok) throw new Error(f); return r.arrayBuffer(); }).then(function (b) { return ctx.decodeAudioData(b); }).catch(function () { return null; }); }
  function chain(o) { var g = ctx.createGain(), f = ctx.createBiquadFilter(), p = ctx.createStereoPanner(); f.type = "lowpass"; f.frequency.value = o.lp || 16000; p.pan.value = o.pan || 0; g.gain.value = o.g || 0; f.connect(p); p.connect(g); g.connect(all); return { g: g, f: f, p: p, into: f }; }
  function play(n, o) {
    if (!on || !vol || ctx.state !== "running") return; o = o || {}; var asked = clock;
    get(fileOf(n)).then(function (b) { if (!b || !on || clock - asked > 3) return; var s = ctx.createBufferSource(), c = chain(o); s.buffer = b; s.playbackRate.value = (o.rate || 1) * (o.same ? 1 : .97 + Math.random() * .06); s.connect(c.into); s.start(); s.onended = function () { c.g.disconnect(); }; });
  }
  function bed(n, g, lp, pan) {
    var b = beds[n]; if (!b) { if (g < .002) return; b = beds[n] = { c: chain({ g: 0, lp: lp, pan: pan }), g: 0 }; (n === "kettle" ? kettle : get(fileOf(n))).then(function (buf) { if (!buf || beds[n] !== b) return; var s = b.s = ctx.createBufferSource(); s.buffer = buf; s.loop = true; s.connect(b.c.into); s.start(0, Math.random() * buf.duration); }); }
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
    var p = S.p, t = S.theme, W = {}, now = [], put = function (n, g, lp, pan) { W[n] = [g, lp, pan]; };
    if (t === "sky") { put("fire", .13 + .07 * p, 3000, .3); put("crackle", .20 + .12 * p, 7000, .34); put("trees", .055, 1100, -.35); put("wind", .035, 500, -.1); now = [["canvas", 35, 90, .15, 2200, -.4], ["creak", 60, 140, .08, 1400, -.3]]; }
    else if (t === "garden") { var e = 1 - ss(.1, .9, p); put("wind", .03 + .13 * e, 420 + 500 * e, .3); put("crackle", .09, 6000, -.2); if (S.stage > 3) put("trees", .05, 1500, .4); if (S.stage < 4) now.push(["drop", 4 + 5 * p, 13 + 20 * p, .70, 6500, .15]); else now.push(["drop", 20, 50, .40, 6500, .15]); if (S.stage === 4) now.push(["birds", 24, 55, .10, 7500, .5]); if (S.stage === 5) now.push(["birds", 5, 14, .13, 11000, .45]); if (S.stage === 1) now.push(["creak", 40, 90, .05, 1600, .4]); }
    else if (t === "wagon") { var R = S.road && ROAD[S.road.name]; put("crackle", .055, 5000, -.3); now = [["creak", 40, 95, .065, 1700, .2], ["canvas", 18, 55, .13, 2200, 0]]; if (R && !S.roll) { put("wind", R.wind[0], R.wind[1], 0); if (R.bed) put(R.bed[0], R.bed[1], R.bed[2], .05); now = now.concat(R.now.map(function (q) { return q.concat([(Math.random() - .5) * .5]); })); } else put("wind", .12, 700, 0); }
    else if (t === "records") { if (S.stage === 1) { put("wind", (.13 - .06 * p) * (1 - S.stop), 520, -.35); put("drip", .05 * (1 - S.stop), 2600, -.3); put("crackle", .05 + .05 * p, 5000, -.55); now = [["creak", 26, 70, .10, 1500, .3], ["creak", 34, 90, .10, 1100, -.5]]; } else { put("fire", .13, 2600, -.5); put("crackle", .24, 7000, -.5); put("purr", .085, 1200, -.45); now = [["paper", 60, 130, .30, 5000, .3]]; } }
    if (kettle && t && !S.stop) put("kettle", .34, 9000, { sky: .34, garden: -.25, wagon: -.35, records: -.5 }[t]); // from the medic's chest: it comes along
    return [W, now];
  }
  function tick(dt) {
    if (!on || ctx.state !== "running" || document.hidden) return; clock += dt; var w = want(); Object.keys(beds).forEach(function (k) { if (!w[0][k]) bed(k, 0); }); Object.keys(w[0]).forEach(function (k) { bed(k, w[0][k][0], w[0][k][1], w[0][k][2]); });
    w[1].forEach(function (q, i) { var k = S.theme + S.stage + (S.road ? S.road.name : "") + q[0] + i, gap = function () { return q[1] + Math.random() * (q[2] - q[1]); }; if (due[k] == null || due[k] < clock - 30) { due[k] = clock + gap() * .6; return; } if (clock >= due[k] && !S.stop) { due[k] = clock + gap(); play(q[0], { g: q[3] * (.75 + .5 * Math.random()), lp: q[4], pan: Math.max(-.8, Math.min(.8, (q[5] || 0) + (Math.random() - .5) * .3)) }); } });
  }
  /** The same loudness beside an answer as on the page he heard it on, with both volumes where they stand at first. */
  function level() { if (all && on) all.gain.setTargetAtTime(vol, ctx.currentTime, .15); }
  function start() {
    var bus = window.Sfx && Sfx.bus ? Sfx.bus() : null; if (!bus || !window.fetch) return false; if (ctx !== bus.ctx) { ctx = bus.ctx; bank = {}; } amb = bus.amb; if (on) return true; on = true;
    all = ctx.createGain(); all.gain.value = 0; all.connect(amb); beds = {}; level(); clearInterval(timer); timer = setInterval(function () { tick(.5); }, 500); return true;
  }
  function stop() {
    if (!on) return; on = false; clearInterval(timer); var a = all, l = beds; beds = {}; all = null; a.gain.cancelScheduledValues(ctx.currentTime); a.gain.setTargetAtTime(0, ctx.currentTime, .3);
    setTimeout(function () { Object.keys(l).forEach(function (n) { if (l[n].s) try { l[n].s.stop(); } catch (e) { /* never started */ } }); a.disconnect(); }, 1600);
  }
  return {
    use: function (url) { base = url; }, start: start, stop: stop, level: function (v) { vol = 2.2 * (window.Sfx && Sfx.loud ? Sfx.loud(v) : v * v); level(); }, state: function (o) { for (var k in o) S[k] = o[k]; }, play: play, want: want, S: S, road: ROAD, get on() { return on; },
    /** The kettle of the medic's chest, if he has it: a loop made by sfx.js. */
    kettle: function (has) { if (!has) kettle = null; else if (!kettle && window.Sfx && Sfx.kettle) kettle = Sfx.kettle(); },
    beds: function () { return Object.keys(beds).filter(function (k) { return beds[k].g > .002; }); }, _tick: tick, _file: fileOf, TAKES: TAKES,
    /** Nothing is heard for so long. */
    hush: function (s) { S.stop = 1; setTimeout(function () { S.stop = 0; }, s * 1000); }
  };
})();
