/* What is heard behind the cards of the Siege and the watch (D108, D109), over the air that sfx.js plays: music from a room
 * one never finds, which comes nearer the better it goes; something that presses, which grows with the dread; things a long
 * way off, now and then; and small things, each from where it is, which may be behind one (HEARD). All of it belongs to the
 * surroundings: their volume, their switch, and the hush while a word is spoken. The seldom things (deep) wait until the
 * word has been said.
 *
 * Player: some of what is heard down there is written in here. */
window.Halls = (function () {
  "use strict";
  var bus = null, ctx = null, all = null, on = false, opt = { horror: "full" }, now = { warm: 0, dread: 0 }, L = {}, asked = 0, farAt = 0, clock = 0, held = [], still = 0, lastFar = -1;
  var smooth = function (a, b, x) { x = Math.max(0, Math.min(1, (x - a) / (b - a))); return x * x * (3 - 2 * x); };
  function loud() { return 0.75 * (window.Answers ? Answers.calm : 1) * (window.Sfx && Sfx.loud ? Sfx.loud(window.Volume ? Volume.around() : .35) : .1); }
  function layer(name, make) { // a loop with its own gain, playing from somewhere in the middle
    var mine = asked; return Sfx.take(name).then(function (b) {
      if (!b || mine !== asked || !on) return; var s = ctx.createBufferSource(), g = ctx.createGain(); s.buffer = b; s.loop = true; g.gain.value = 0; make(s, g); s.start(ctx.currentTime, Math.random() * b.duration); L[name] = { s: s, g: g, f: make.filter }; mood();
    });
  }
  function start(o) {
    opt = Object.assign({ horror: "full" }, o); if (on) { level(); return; } if (!window.Sfx || !Sfx.wanted) return; bus = Sfx.bus(); if (!bus) return; ctx = bus.ctx; on = true; asked++; now = { warm: 0, dread: 0 };
    all = ctx.createGain(); all.gain.value = 0; all.connect(bus.amb); level(); L = {};
    var far = ctx.createBiquadFilter(); far.type = "lowpass"; far.frequency.value = 300; far.Q.value = .4; var pan = ctx.createStereoPanner ? ctx.createStereoPanner() : ctx.createGain(); if (pan.pan) pan.pan.value = -.25;
    var music = function (s, g) { s.connect(far); far.connect(g); g.connect(pan); pan.connect(all); }; music.filter = far; layer("halls_music", music);
    if (opt.horror !== "off") layer("halls_weight", function (s, g) { s.connect(g); g.connect(all); });
    farAt = 18 + Math.random() * 30; clearInterval(clock); clock = setInterval(tick, 1000);
  }
  function stop() {
    if (!on) return; on = false; asked++; seq = stopper = null; echo_ = null; clearInterval(clock); var t = ctx.currentTime, old = all, l = L; L = {}; quiet(); old.gain.cancelScheduledValues(t); old.gain.setTargetAtTime(0, t, .4); Object.keys(l).forEach(function (k) { l[k].s.stop(t + 3); }); setTimeout(function () { old.disconnect(); }, 3300);
  }
  function level() { if (on) all.gain.setTargetAtTime(loud(), ctx.currentTime, .3); }
  /** warm: how well it goes, 0 to 1. dread: how much presses, 0 to 1. */
  function mood(m, fast) {
    if (m) now = { warm: m.warm, dread: opt.horror === "off" ? 0 : m.dread }; if (!on) return; var t = Math.max(ctx.currentTime, still), d = now.dread, w = now.warm, q = L.halls_music, x = L.halls_weight, k = fast || 1.6;
    if (q) { q.g.gain.setTargetAtTime((.10 + .62 * w) * (1 - .75 * smooth(.3, .8, d)), t, k); q.f.frequency.setTargetAtTime(260 + 1900 * w * w + 120 * w, t, k); q.s.playbackRate.setTargetAtTime(1 - .055 * smooth(.25, .85, d), t, 3); } // the machine that plays it runs down
    if (x) x.g.gain.setTargetAtTime(.85 * Math.pow(smooth(.12, .88, d), 1.2), t, k * 1.4);
  }
  /** A right answer: what presses lets go at once, and only comes back slowly, and less. */
  function ease(m) {
    if (!on) { if (m) now = m; return; } var x = L.halls_weight, t = ctx.currentTime; if (x) { x.g.gain.cancelScheduledValues(t); x.g.gain.setTargetAtTime(0, t, .07); } now = { warm: m.warm, dread: m.dread }; still = t + 1.8; mood(); still = 0;
  }
  /** Not a sound, for so long. */
  function silence(sec) { if (!on) return; var t = ctx.currentTime, g = all.gain; g.cancelScheduledValues(t); g.setTargetAtTime(0, t, .03); g.setTargetAtTime(loud(), t + sec, 1.4); if (Sfx.hushAir) Sfx.hushAir(sec); }
  function sound(kind, i, o) { // through the halls' own bus, or the surroundings'
    if (!bus && window.Sfx && Sfx.bus) { bus = Sfx.bus(); ctx = bus && bus.ctx; } if (!bus) return Promise.resolve(null); o = o || {}; var mine = o.mine;
    return Sfx.take(kind, i).then(function (b) {
      if (!b || (mine && mine.off)) return null; var s = ctx.createBufferSource(), g = ctx.createGain(); s.buffer = b; g.gain.value = o.gain; s.connect(g); g.connect(o.to); s.start(); var h = { stop: function (over) { var t = ctx.currentTime; g.gain.cancelScheduledValues(t); g.gain.setTargetAtTime(0, t, over || .12); try { s.stop(t + 1.2); } catch (e) { /* over */ } } }; if (mine) mine.h = h; return h;
    });
  }
  function tick() {
    if (!on || document.visibilityState !== "visible") return; if ((farAt -= 1) > 0 || Sfx.speaking) return; farAt = 26 + Math.random() * 65 * (1 - .4 * now.dread); if (opt.horror === "off" && Math.random() < .6) return;
    var n = Sfx.takes("far"); if (!n) return; var i = Math.floor(Math.random() * (opt.horror === "off" ? Math.min(2, n) : n)); if (i === lastFar) i = (i + 1) % n; lastFar = i; sound("far", i, { gain: .8, to: all });
  }
  /** One of the seldom things: n from 1. It waits for the word to be over; done() is told when it begins. */
  function deep(n, o) {
    o = o || {}; var m = { off: false, h: null }; held.push(m); if (!window.Sfx || !Sfx.volume) { if (o.begins) o.begins(); return m; }
    (function look() { if (m.off) return; if (Sfx.speaking && !o.now) { setTimeout(look, 90); return; } if (o.begins) o.begins(); bus = bus || Sfx.bus(); if (!bus) return; sound("deep", n - 1, { gain: .85 * Sfx.volume * (o.gain || 1), to: bus.hold, mine: m }); })(); return m;
  }
  function quiet(over) { held.splice(0).forEach(function (m) { m.off = true; if (m.h) m.h.stop(over); }); }
  /** It lets go: whatever was there is gone. */
  function release() { quiet(.05); deep(6, { now: true, gain: .8 }); }
  // ---------- small things, each from where it is (dread.js chooses them) ----------
  // at: metres to the right, metres ahead; behind is negative. Headphones put it there; loudspeakers at least left or right
  var echo_ = null, seq = null;
  function room() { // a long hall, for what has none of its own
    if (echo_) return echo_; var n = Math.floor(ctx.sampleRate * 2.6), b = ctx.createBuffer(2, n, ctx.sampleRate); for (var c = 0; c < 2; c++) { var d = b.getChannelData(c), lp = 0; for (var i = 0; i < n; i++) { var u = i / n; lp += ((Math.random() * 2 - 1) - lp) * (.34 - .28 * u); d[i] = lp * Math.pow(1 - u, 3) * (i < 900 ? i / 900 : 1); } }
    echo_ = ctx.createConvolver(); echo_.buffer = b; echo_.connect(all); return echo_;
  }
  function spot(at, dull) {
    var d = Math.hypot(at[0], at[1]), g = ctx.createGain(), f = ctx.createBiquadFilter(), p; f.type = "lowpass"; f.Q.value = .3; f.frequency.value = Math.min(dull || 9000, 9000 / (1 + d * .16)) * (at[1] < 0 ? .72 : 1); g.gain.value = 1 / (1 + d * .13);
    try { p = ctx.createPanner(); p.panningModel = "HRTF"; p.distanceModel = "linear"; p.rolloffFactor = 0; if (p.positionX) { p.positionX.value = at[0]; p.positionY.value = .1; p.positionZ.value = -at[1]; } else p.setPosition(at[0], .1, -at[1]); } catch (e) { p = ctx.createGain(); }
    f.connect(g); g.connect(p); p.connect(all); return { into: f, end: p };
  }
  function put(b, at, gain, o) {
    o = o || {}; var s = ctx.createBufferSource(), g = ctx.createGain(), c = spot(at, o.dull); s.buffer = b; s.playbackRate.value = o.rate || 1; g.gain.value = gain; s.connect(g); g.connect(c.into); if (o.wet) { var w = ctx.createGain(); w.gain.value = o.wet; c.end.connect(w); w.connect(room()); }
    s.start(ctx.currentTime + .02 + (o.in || 0)); s.onended = function () { setTimeout(function () { c.end.disconnect(); }, 3000); };
    return function (over) { var t = ctx.currentTime; g.gain.cancelScheduledValues(t); g.gain.setTargetAtTime(0, t, over || .1); try { s.stop(t + (over || .1) * 6); } catch (e) { /* over */ } };
  }
  /** One small sound, from somewhere. */
  function one(kind, i, at, gain, o) { if (!on || Sfx.speaking) return Promise.resolve(null); var mine = asked; return Sfx.take(kind, i).then(function (b) { return b && on && mine === asked ? put(b, at, gain, o) : null; }); }
  /** Steps: one after the other, so that they can stop. next(i): where the next one falls, or nothing. */
  function steps(next, pace, gain) {
    var q = seq = { i: 0, left: null, off: false }, foot = Math.floor(Math.random() * 4);
    (function go() {
      if (seq !== q || !on || q.off) return; if (q.left != null && q.left-- <= 0) { seq = null; return; } var at = next(q.i); if (!at) { seq = null; return; }
      if (!Sfx.speaking) one("tread", (foot + q.i * 3) % 4, at, gain * (.82 + Math.random() * .3), { rate: .93 + Math.random() * .1 }); q.i++; q.timer = setTimeout(go, pace(q.i) * (.94 + Math.random() * .12) * 1000);
    })(); return q;
  }
  var stopper = null; // what a look ends
  // Each says how it is heard. o: {far: how far off he is, 1 to 10, side: -1 or 1, n: 0 to 1, depth, rhythm, voice}
  var HEARD = {
    behind: function (o) { var z = -(1.8 + o.far * .75), x = o.side * (.5 + o.n), many = 4 + Math.floor(o.n * 5); steps(function (i) { return i < many ? [x, Math.min(-1.3, z + i * .55)] : null; }, function () { return .68; }, .95); stopper = function () { if (seq) seq.left = 1; }; },
    latch: function (o) { one("latch", Math.floor(o.n * 3), [o.side * 2.4, (o.n * 7 % 1 < .6 ? -1 : 1) * (1.5 + o.far * 1.1)], 1.1); },
    home: function (o) { var i = Math.floor(o.n * (o.depth > .4 ? 6 : 4)); one("home", i, [o.side * 1.9, (o.n * 9 % 1 < .4 ? -1 : 1) * (.8 + o.far * .5)], .95, { dull: 1500 }).then(function (s) { stopper = s; }); },
    tune: function (o) { var m = o.depth > .8 ? 5 : o.depth > .6 ? 4 : o.depth > .4 ? 3 : 2, i = o.n > .84 ? 5 : Math.floor(o.n / .84 * m); one("tune", i, [o.side * 2.2, (o.n * 11 % 1 < .5 ? -1 : 1) * (3 + o.far * 1.2)], 1.15).then(function (s) { stopper = s && function () { s(.35); }; }); },
    mutter: function (o) { one("mutter", Math.floor(o.n * 3), [o.side * 2.6, -1.4 - o.far * .3], 1.2).then(function (s) { stopper = s && function () { s(.05); }; }); },
    echo: function (o) { var k = Sfx.lastHit && Sfx.lastHit(); if (k) one(k[0], k[1], [o.side * 2, 9 + o.far], 1.5, { rate: .966, dull: 1100, wet: .9 }); },
    taps: function (o) { var r = (o.rhythm || []).slice(0, 11), at = [o.side * 2.1, 1.2 + o.far * .35], t = 0; r.forEach(function (ms, i) { t += Math.max(.07, Math.min(.65, ms / 1000)); one("tap", i % 3, at, .8 * (.75 + Math.random() * .4), { in: t, rate: .95 + Math.random() * .1 }); }); },
    sough: function (o) { one("sough", Math.floor(o.n * 2), [o.side * .45, -.35], .8); },
    mute: function (o) { silence(2 + 2.4 * o.n); }
  };
  function trace(id, o) { if (!on || !HEARD[id] || Sfx.speaking) return false; stopper = null; HEARD[id](o); return true; }
  /** Somebody looked up, or pressed a key: what only goes on unwatched stops. */
  function flinch() { var s = stopper; stopper = null; if (s) s(); }
  /** They come, from behind, and don't stop. begins(): when the last one has been set down. */
  function walkup(side, done) { var n = 13; steps(function (i) { if (i === n) { one("sough", 0, [side * .3, -.3], .95); if (done) done(); silence(5); } return i < n ? [side * .5, -(10.5 - i * .78)] : null; }, function (i) { return .74 - .006 * i; }, 1.15); }
  /** What the word's own recording just said, once more, from somewhere down the hall. */
  function repeats(url, side) { if (!on || !url) return; fetch(url).then(function (r) { return r.arrayBuffer(); }).then(function (b) { return new Promise(function (ok, no) { new OfflineAudioContext(1, 44100, 44100).decodeAudioData(b, ok, no); }); }).then(function (b) { if (on && b.duration < 4) put(b, [side * 1.4, -7], 1.7, { rate: .93, dull: 1300, wet: 1.2 }); }).catch(function () { /* then nobody does */ }); }
  function spark(k, v) { one("spark", Math.floor(Math.random() * 3), [.3, k * 3.4 + .8], v); }
  return { start: start, stop: stop, level: level, mood: mood, ease: ease, silence: silence, deep: deep, quiet: quiet, release: release, trace: trace, flinch: flinch, walkup: walkup, repeats: repeats, spark: spark, one: one, HEARD: HEARD, get on() { return on; }, _now: function () { return { on: on, warm: now.warm, dread: now.dread, layers: Object.keys(L), held: held.length }; } };
})();
