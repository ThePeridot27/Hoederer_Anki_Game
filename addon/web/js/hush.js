/* What is heard in Reflection, made in code: the room, the hum of the lamps, a lamp catching, drops, the plunge.
 * It plays through the game's own output (sfx.js), so the volume, the limiter and the ambience setting hold here too.
 * The room and the hum run only while they are wanted; everything else rings out. */
window.Hush = (function () {
  "use strict";
  var bus = null, ctx = null, hits, verb, room = null, vol = .5, amb = true, air_ = .35; // air_: the volume of the surroundings
  function roomy() { return 3.4 * (window.Sfx && Sfx.loud ? Sfx.loud(air_) : air_ * air_); }
  function noise(sec, brown) {
    var n = Math.floor(ctx.sampleRate * sec), b = ctx.createBuffer(1, n, ctx.sampleRate), d = b.getChannelData(0), last = 0;
    for (var i = 0; i < n; i++) { var w = Math.random() * 2 - 1; if (brown) { last = (last + .02 * w) / 1.02; d[i] = last * 3.2; } else d[i] = w; }
    if (brown) { var f = Math.floor(ctx.sampleRate * .5); for (i = 0; i < f; i++) { var k = i / f; d[i] = d[i] * k + d[n - f + i] * (1 - k); } }
    return b;
  }
  function start() {
    if (!vol && !air_) return false; if (ctx) { if (ctx.state === "suspended") ctx.resume(); return true; }
    bus = window.Sfx && Sfx.bus ? Sfx.bus() : null; if (!bus) return false; ctx = bus.ctx;
    hits = ctx.createGain(); hits.gain.value = vol * 1.4; hits.connect(bus.out);
    // a long empty room
    var len = Math.floor(ctx.sampleRate * 3.4), ir = ctx.createBuffer(2, len, ctx.sampleRate);
    for (var c = 0; c < 2; c++) { var d = ir.getChannelData(c), lp = 0; for (var i = 0; i < len; i++) { var t = i / len; lp += ((Math.random() * 2 - 1) - lp) * (.55 - .45 * t); d[i] = lp * Math.pow(1 - t, 2.6); } }
    verb = ctx.createConvolver(); verb.buffer = ir; var vg = ctx.createGain(); vg.gain.value = .5; verb.connect(vg); vg.connect(hits);
    return true;
  }
  function open() {
    var r = room = { src: [], all: ctx.createGain() }; r.all.gain.value = roomy(); r.all.connect(bus.amb);
    var air = ctx.createBufferSource(); air.buffer = noise(7, true); air.loop = true; air.loopEnd = 6.5;
    var rf = ctx.createBiquadFilter(); rf.type = "lowpass"; rf.frequency.value = 210; r.air = ctx.createGain(); r.air.gain.value = 0; air.connect(rf); rf.connect(r.air); r.air.connect(r.all); air.start(); r.src.push(air);
    r.hum = ctx.createGain(); r.hum.gain.value = 0; r.hum.connect(r.all); r.hum.connect(verb);
    [[100, .5], [200, .28], [300, .06], [400, .05]].forEach(function (h) { var o = ctx.createOscillator(), g = ctx.createGain(); o.frequency.value = h[0]; g.gain.value = h[1]; o.connect(g); g.connect(r.hum); o.start(); r.src.push(o); });
    var bz = ctx.createBufferSource(); bz.buffer = noise(3); bz.loop = true; var bf = ctx.createBiquadFilter(); bf.type = "bandpass"; bf.frequency.value = 5200; bf.Q.value = 1.2; r.buzz = ctx.createGain(); r.buzz.gain.value = 0; bz.connect(bf); bf.connect(r.buzz); r.buzz.connect(r.all); bz.start(); r.src.push(bz);
  }
  function set(h, r) { // how loud the lamps hum, and the room
    var want = amb && air_ > 0; if (!want) { h = r = 0; }
    if (!h && !r) { if (room) { var old = room, t0 = ctx.currentTime; room = null; old.all.gain.setTargetAtTime(0, t0, .35); old.src.forEach(function (s) { s.stop(t0 + 2.5); }); setTimeout(function () { old.all.disconnect(); old.hum.disconnect(); }, 2800); } return; }
    if (!start()) return; if (!room) open(); var t = ctx.currentTime;
    room.hum.gain.setTargetAtTime(h * .030, t, .12); room.buzz.gain.setTargetAtTime(h * .0035, t, .08); room.air.gain.setTargetAtTime(r * .5, t, .8);
  }
  function env(g, t, a, peak, d) { g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(peak, t + a); g.gain.exponentialRampToValueAtTime(.0001, t + a + d); }
  function tick(t, v, freq) { var s = ctx.createBufferSource(), f = ctx.createBiquadFilter(), g = ctx.createGain(); s.buffer = noise(.06); f.type = "bandpass"; f.frequency.value = freq; f.Q.value = 2.5; env(g, t, .001, v, .045); s.connect(f); f.connect(g); g.connect(hits); g.connect(verb); s.start(t); }
  function ping(t, f0, f1, v, d) { var o = ctx.createOscillator(), g = ctx.createGain(); o.frequency.setValueAtTime(f0, t); o.frequency.exponentialRampToValueAtTime(f1, t + .05); env(g, t, .002, v, d); o.connect(g); g.connect(hits); g.connect(verb); o.start(t); o.stop(t + d + .1); }
  function when() { return ctx.currentTime + .03; }
  return {
    set: set,
    level: function (v, ambience, surround) { vol = v; amb = ambience; if (surround != null) air_ = surround; if (!ctx) return; hits.gain.setTargetAtTime(vol * 1.4, ctx.currentTime, .05); if (room) { if (amb && air_) room.all.gain.setTargetAtTime(roomy(), ctx.currentTime, .05); else set(0, 0); } },
    lamp: function (v) { if (!start()) return; var t = when(); v = v || 1; tick(t, .5 * v, 1500); tick(t + .11, .3 * v, 2300); tick(t + .27, .42 * v, 1700); ping(t + .28, 2350, 2300, .035 * v, .9); },
    out: function (v) { if (!start()) return; var t = when(); tick(t, .5 * v, 620); ping(t, 170, 90, .16 * v, .35); },
    drop: function (v) { if (!start()) return; var t = when(), f = 620 + Math.random() * 700; ping(t, f, f * 1.7, .10 * (v || 1), .12); ping(t + .07, f * 1.3, f * 2, .04 * (v || 1), .10); },
    note: function (k) { if (!start()) return; var t = when(), s = [0, 3, 5, 7, 10, 12, 15, 17, 19, 22], f = 196 * Math.pow(2, s[k % 10] / 12); ping(t, f, f, .13, 2.4); ping(t, f * 2.005, f * 2.005, .035, 1.5); },
    /** One's own step in Reflection. back: it isn't one's own. */
    tread: function (v, back) {
      if (!start() || !window.Sfx || !Sfx.take) return; Sfx.take("tread", Math.floor(Math.random() * 4)).then(function (b) {
        if (!b) return; var s = ctx.createBufferSource(), g = ctx.createGain(), f = ctx.createBiquadFilter(), p = ctx.createStereoPanner(); s.buffer = b; s.playbackRate.value = .93 + Math.random() * .1; g.gain.value = v; f.type = "lowpass"; f.frequency.value = back ? 1100 : 2600; p.pan.value = back ? (Math.random() < .5 ? -.55 : .55) : Math.random() * .2 - .1;
        s.connect(f); f.connect(g); g.connect(p); p.connect(hits); p.connect(verb); s.start(); });
    },
    plunge: function (up) { if (!start()) return; var t = when(), s = ctx.createBufferSource(), f = ctx.createBiquadFilter(), g = ctx.createGain(); s.buffer = noise(2.4, true); f.type = "lowpass"; f.frequency.setValueAtTime(up ? 160 : 1400, t); f.frequency.exponentialRampToValueAtTime(up ? 1200 : 110, t + 1.7); g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(.8, t + .5); g.gain.linearRampToValueAtTime(0, t + 2.2); s.connect(f); f.connect(g); g.connect(hits); g.connect(verb); s.start(t); }
  };
})();
