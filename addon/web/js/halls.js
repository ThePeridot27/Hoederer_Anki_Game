/* What is heard behind the cards of the Siege and the watch (D108), over the air that sfx.js plays: music from a room one
 * never finds, which comes nearer the better it goes; something that presses, which grows with the dread; and things a long
 * way off, now and then. All of it belongs to the surroundings: their volume, their switch, and the hush while a word is
 * spoken. The seldom things (deep) wait until the word has been said.
 *
 * Player: some of what is heard down there is written in here. */
window.Halls = (function () {
  "use strict";
  var bus = null, ctx = null, all = null, on = false, opt = { horror: "full" }, now = { warm: 0, dread: 0 }, L = {}, asked = 0, farAt = 0, clock = 0, held = [], still = 0, lastFar = -1;
  var smooth = function (a, b, x) { x = Math.max(0, Math.min(1, (x - a) / (b - a))); return x * x * (3 - 2 * x); };
  function loud() { return 0.75 * (window.Sfx && Sfx.loud ? Sfx.loud(window.Volume ? Volume.around() : .35) : .1); }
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
    if (!on) return; on = false; asked++; clearInterval(clock); var t = ctx.currentTime, old = all, l = L; L = {}; quiet(); old.gain.cancelScheduledValues(t); old.gain.setTargetAtTime(0, t, .4); Object.keys(l).forEach(function (k) { l[k].s.stop(t + 3); }); setTimeout(function () { old.disconnect(); }, 3300);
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
  return { start: start, stop: stop, level: level, mood: mood, ease: ease, silence: silence, deep: deep, quiet: quiet, release: release, get on() { return on; }, _now: function () { return { on: on, warm: now.warm, dread: now.dread, layers: Object.keys(L), held: held.length }; } };
})();
