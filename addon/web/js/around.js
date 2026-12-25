/* What is heard in the camp (D101): every sound comes from the thing that makes it, and moves when the eye turns.
 *
 * The fire is as loud as it burns (place.js), the wind is the wind that moves the canvas and the snow, the voices are behind
 * the canvas or a wall and never can be made out. When nobody came for days they stop. It plays through the game's own output
 * (sfx.js), so the volume, the limiter and the ambience setting hold here too. Sounds: tools/sounds/make_camp.py.
 */
window.Around = (function () {
  "use strict";
  var BASE = (function () { var s = document.currentScript && document.currentScript.src; return s ? s.replace(/js\/around\.js.*$/, "sounds/camp/") : "sounds/camp/"; })();
  var ctx = null, out = null, all = null, echo = null, loops = {}, bank = {}, timer = 0, on = false, vol = .5, wanted = false, wait = {}, last = 0, from = {}, busy = 0;
  var clamp = function (x, a, b) { return x < a ? a : x > b ? b : x; }, smooth = function (a, b, x) { x = clamp((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); };
  var LOOPS = ["fire", "crackle", "wind", "trees", "flag", "drip"], ONES = { canvas: 4, step: 8, talk: 3, cough: 2, laugh: 1, creak: 2, crow: 2, dog: 1, drop: 2, chop: 3 };
  function file(n) { return bank[n] || (bank[n] = fetch(BASE + n + ".ogg").then(function (r) { if (!r.ok) throw new Error(n); return r.arrayBuffer(); }).then(function (b) { return ctx.decodeAudioData(b); }).catch(function () { bank[n] = null; return null; })); }
  function name(kind) { var n = ONES[kind]; return n === 1 && kind !== "talk" ? kind : kind + "_" + (1 + Math.floor(Math.random() * n)); }
  /** Where something is heard: left or right, and duller the farther it is. at: metres from the eye. */
  function place(at) { var a = Math.atan2(at[0], Math.max(.1, at[1])), d = Math.hypot(at[0], at[1]); return { a: a, d: d }; }
  function channel(at, dull) { var p = place(at), c = { gain: ctx.createGain(), low: ctx.createBiquadFilter(), pan: ctx.createStereoPanner(), a: p.a }; c.gain.gain.value = 0; c.low.type = "lowpass"; c.low.frequency.value = dull || clamp(26000 / Math.pow(p.d, .55), 1200, 16000); c.low.Q.value = .4; c.low.connect(c.gain); c.gain.connect(c.pan); c.pan.connect(all); c.pan.pan.value = clamp(Math.sin(p.a) * 1.15, -1, 1); return c; }
  function loop(n, at, dull) { if (loops[n]) return; var c = loops[n] = channel(at, dull); file(n).then(function (b) { if (!b || loops[n] !== c || !on) return; var s = c.src = ctx.createBufferSource(); s.buffer = b; s.loop = true; s.connect(c.low); s.start(0, Math.random() * b.duration); }); }
  function level(n, v, slow) { var c = loops[n]; if (c) c.gain.gain.setTargetAtTime(v, ctx.currentTime, slow || .5); }
  /** One sound, once. */
  function once(n, at, v, o) { o = o || {}; busy++; return file(n).then(function (b) { busy--; if (!b || !on) return null; var c = channel(at, o.dull), s = ctx.createBufferSource(), t = ctx.currentTime + .02 + (o.in || 0); s.buffer = b; s.playbackRate.value = o.rate || .94 + Math.random() * .12; c.gain.gain.value = v; s.connect(c.low); s.start(t); s.onended = function () { c.pan.disconnect(); }; if (o.talk) { from.talk = { until: t + b.duration, key: o.talk }; } return b; }); }
  /** Somebody walks by: boots in the snow, from one side to the other, behind the eye or across the yard. */
  function walk(a, b, v) { var d = Math.hypot(a[0] - b[0], a[1] - b[1]), n = Math.round(d / .72), foot = Math.random() < .5 ? 0 : 4; for (var i = 0; i <= n; i++) { var k = i / n; once("step_" + (1 + foot + (i * 3 + (Math.random() < .3 ? 1 : 0)) % 4), [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k], v * (.75 + Math.random() * .5) * Math.min(1, 5 / Math.hypot(a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k)), { in: i * .56 + Math.random() * .05, rate: .9 + Math.random() * .16 }); } }
  function chance(key, every, dt) { wait[key] = wait[key] == null ? every * (.25 + Math.random() * .6) : wait[key] - dt; if (wait[key] > 0) return false; wait[key] = every * (.5 + Math.random()); return true; }

  function tick() {
    if (!on || !ctx || ctx.state !== "running") return; var t = ctx.currentTime, dt = Math.min(1, t - last); last = t; var P = window.Place, w = P && P.weather, b = P && P.burn, L = P && P.light; if (!w || !b || !L) return;
    var S = from.at, here = P.world.people !== false ? 1 - smooth(.2, .7, P.world.away) : 0, d = P.world.at || new Date(), h = d.getHours() + d.getMinutes() / 60, g = P.gust, fire = P.fire, snowed = w.name === "snow" ? .72 : 1; // snow swallows sound
    var night = h >= 22.5 || h < 5.5, evening = h >= 17 && h < 23, day = h >= 7 && h < 17;
    var yaw = P._look.eye.x * .21; Object.keys(loops).forEach(function (n) { loops[n].pan.pan.setTargetAtTime(clamp(Math.sin(loops[n].a - yaw) * 1.15, -1, 1), t, .12); });
    level("fire", .50 * Math.pow(fire, .8) + (b.fire > .02 ? .02 : 0), .2); level("crackle", .95 * smooth(.02, .9, fire), .2); level("wind", (.09 + .95 * g) * (w.name === "thaw" ? 1.1 : 1), .7); level("trees", .30 * smooth(.12, .8, g), 1.1); level("flag", .11 * smooth(.14, .7, g), .4); level("drip", w.wet ? .55 : 0, 1.5);
    var pow = function (x) { return x * snowed; };
    if (g > .16 && chance("canvas", 7 / (.3 + g * 2), dt)) once(name("canvas"), S.canvas, pow(.25 + .7 * g));
    if (g > .10 && chance("creak", 34 / (.4 + g), dt)) once(name("creak"), S.well, pow(.16 + .2 * g), { rate: .8 + Math.random() * .2 });
    if (here > .3) {
      var talking = from.talk && from.talk.until > t, many = evening ? 1 : day ? .55 : .12;
      if (!talking && b.tent > .2 && chance("tent", 16 / Math.max(.1, many), dt)) once(name("talk"), S.voices, pow(.50) * here, { talk: "tent", dull: 900, rate: .97 + Math.random() * .06 });
      else if (!talking && chance("hall", 26 / Math.max(.1, many), dt)) once(name("talk"), S.hall, pow(.26) * here, { talk: "hall", dull: 420, rate: .95 + Math.random() * .08 });
      if (evening && chance("laugh", 210, dt)) once("laugh", S.hall, pow(.20), { dull: 600 });
      if (chance("cough", night ? 75 : 130, dt)) once(name("cough"), Math.random() < .5 ? S.voices : S.hall, pow(.17), { dull: 1100 });
      if (chance("walk", day ? 45 : evening ? 60 : 110, dt)) { if (Math.random() < .55) walk([-7, 12.5], [6.4, 11], pow(.5)); else walk([Math.random() < .5 ? -5 : 5, -2], [0, -2.6], pow(.62)); }
      if (night || evening) if (chance("watch", 70, dt)) walk([3, 15], [10, 14.4], pow(.34)); // the sentry on the wall
      if (day && w.name !== "white" && chance("chop", 95, dt)) for (var i = 0, n = 2 + Math.floor(Math.random() * 4); i < n; i++) once(name("chop"), [-9, 15], pow(.30), { in: i * (1.7 + Math.random() * .5), dull: 2600 });
    }
    if (day && w.name !== "snow" && chance("crow", 80, dt)) once(name("crow"), [Math.random() * 60 - 30, 45], .24, { dull: 2800 });
    if (night && S.far && w.name !== "snow" && chance("dog", 260, dt)) once("dog", S.far, .12, { dull: 900 });
    if (chance("drop", 48, dt)) once(name("drop"), S.well, .16);
  }
  function start(sounds) {
    from.at = Object.assign({ far: [40, 120] }, sounds || { fire: [1.7, 7.5], canvas: [-4, 8], voices: [-5, 9], hall: [-8, 11], well: [6, 9], flag: [-1, 16], wall: [8, 14], trees: [9, 40] });
    if (!ctx) { var bus = window.Sfx && Sfx.bus ? Sfx.bus() : null; if (bus) { ctx = bus.ctx; out = bus.amb; } else { var C = window.AudioContext || window.webkitAudioContext; if (!C) return false; ctx = new C(); out = ctx.destination; } }
    if (ctx.state === "suspended") ctx.resume(); if (on) return true; on = true; last = ctx.currentTime; all = ctx.createGain(); all.gain.value = 0; all.gain.setTargetAtTime(vol * 1.7, ctx.currentTime, .9); all.connect(out);
    var S = from.at; loop("fire", S.fire); loop("crackle", S.fire); loop("wind", S.wall, 5000); loop("trees", S.trees, 4200); loop("flag", S.flag); loop("drip", [-3, 9]); wait = {}; from.talk = null; clearInterval(timer); timer = setInterval(tick, 200); return true;
  }
  function stop() { if (!on) return; on = false; clearInterval(timer); var a = all, l = loops, t = ctx.currentTime; loops = {}; a.gain.cancelScheduledValues(t); a.gain.setTargetAtTime(0, t, .3); setTimeout(function () { Object.keys(l).forEach(function (n) { if (l[n].src) try { l[n].src.stop(); } catch (e) { /* never started */ } }); a.disconnect(); }, 1600); }
  return {
    start: start, stop: stop, toggle: function (s) { if (on) stop(); else start(s); return on; }, set: function () { wait.tent = Math.min(wait.tent || 9, 5); wait.hall = Math.min(wait.hall || 9, 9); },
    level: function (v) { vol = v; if (on) all.gain.setTargetAtTime(v * 1.7, ctx.currentTime, .1); }, get on() { return on; }, _tick: tick, _loops: function () { return loops; }, _once: once, _walk: walk
  };
})();
