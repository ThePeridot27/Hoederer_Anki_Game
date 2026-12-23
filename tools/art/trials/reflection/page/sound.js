/* Everything heard in the Reflection, made in code: the room, the hum of the lamps, a lamp catching, drops, the plunge. */
var Hush = (function () {
  "use strict";
  var ctx = null, out, verb, hum, humG, buzzG, roomG, on = true, want = { hum: 0, room: 0 };
  function noise(sec, brown) {
    var n = Math.floor(ctx.sampleRate * sec), b = ctx.createBuffer(1, n, ctx.sampleRate), d = b.getChannelData(0), last = 0;
    for (var i = 0; i < n; i++) { var w = Math.random() * 2 - 1; if (brown) { last = (last + .02 * w) / 1.02; d[i] = last * 3.2; } else d[i] = w; }
    if (brown) { var f = Math.floor(ctx.sampleRate * .5); for (i = 0; i < f; i++) { var k = i / f; d[i] = d[i] * k + d[n - f + i] * (1 - k); } }
    return b;
  }
  function start() {
    if (ctx) { if (ctx.state === "suspended") ctx.resume(); return; }
    try { ctx = new (window.AudioContext || window.webkitAudioContext)(); } catch (e) { return; }
    out = ctx.createGain(); out.gain.value = on ? .7 : 0;
    var lim = ctx.createDynamicsCompressor(); lim.threshold.value = -14; lim.ratio.value = 6; out.connect(lim); lim.connect(ctx.destination);
    // a long empty room
    var len = Math.floor(ctx.sampleRate * 3.4), ir = ctx.createBuffer(2, len, ctx.sampleRate);
    for (var c = 0; c < 2; c++) { var d = ir.getChannelData(c), lp = 0; for (var i = 0; i < len; i++) { var t = i / len; lp += ((Math.random() * 2 - 1) - lp) * (.55 - .45 * t); d[i] = lp * Math.pow(1 - t, 2.6); } }
    verb = ctx.createConvolver(); verb.buffer = ir; var vg = ctx.createGain(); vg.gain.value = .5; verb.connect(vg); vg.connect(out);
    var room = ctx.createBufferSource(); room.buffer = noise(7, true); room.loop = true; room.loopEnd = 6.5;
    var rf = ctx.createBiquadFilter(); rf.type = "lowpass"; rf.frequency.value = 210; roomG = ctx.createGain(); roomG.gain.value = 0; room.connect(rf); rf.connect(roomG); roomG.connect(out); room.start();
    humG = ctx.createGain(); humG.gain.value = 0; humG.connect(out); humG.connect(verb);
    [[100, .5], [200, .28], [300, .06], [400, .05]].forEach(function (h) { var o = ctx.createOscillator(), g = ctx.createGain(); o.frequency.value = h[0]; g.gain.value = h[1]; o.connect(g); g.connect(humG); o.start(); });
    var bz = ctx.createBufferSource(); bz.buffer = noise(3); bz.loop = true; var bf = ctx.createBiquadFilter(); bf.type = "bandpass"; bf.frequency.value = 5200; bf.Q.value = 1.2; buzzG = ctx.createGain(); buzzG.gain.value = 0; bz.connect(bf); bf.connect(buzzG); buzzG.connect(out); bz.start();
    set(want.hum, want.room);
  }
  function env(g, t, a, peak, d) { g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(peak, t + a); g.gain.exponentialRampToValueAtTime(.0001, t + a + d); }
  function set(h, r) {
    want.hum = h; want.room = r; if (!ctx) return; var t = ctx.currentTime;
    humG.gain.setTargetAtTime(h * .030, t, .12); buzzG.gain.setTargetAtTime(h * .0035, t, .08); roomG.gain.setTargetAtTime(r * .5, t, .8);
  }
  function tick(t, vol, freq) { var s = ctx.createBufferSource(), f = ctx.createBiquadFilter(), g = ctx.createGain(); s.buffer = noise(.06); f.type = "bandpass"; f.frequency.value = freq; f.Q.value = 2.5; env(g, t, .001, vol, .045); s.connect(f); f.connect(g); g.connect(out); g.connect(verb); s.start(t); }
  function ping(t, f0, f1, vol, d) { var o = ctx.createOscillator(), g = ctx.createGain(); o.frequency.setValueAtTime(f0, t); o.frequency.exponentialRampToValueAtTime(f1, t + .05); env(g, t, .002, vol, d); o.connect(g); g.connect(out); g.connect(verb); o.start(t); o.stop(t + d + .1); }
  return {
    start: start, set: set,
    mute: function (m) { on = !m; if (ctx) out.gain.setTargetAtTime(on ? .7 : 0, ctx.currentTime, .05); },
    lamp: function (vol) { if (!ctx) return; var t = ctx.currentTime + .01; vol = vol || 1; tick(t, .5 * vol, 1500); tick(t + .11, .3 * vol, 2300); tick(t + .27, .42 * vol, 1700); ping(t + .28, 2350, 2300, .035 * vol, .9); },
    out: function (vol) { if (!ctx) return; var t = ctx.currentTime + .01; tick(t, .5 * vol, 620); ping(t, 170, 90, .16 * vol, .35); },
    drop: function (vol) { if (!ctx) return; var t = ctx.currentTime + .01, f = 620 + Math.random() * 700; ping(t, f, f * 1.7, .10 * (vol || 1), .12); ping(t + .07, f * 1.3, f * 2, .04 * (vol || 1), .10); },
    note: function (k) { if (!ctx) return; var t = ctx.currentTime + .01, s = [0, 3, 5, 7, 10, 12, 15, 17, 19, 22], f = 196 * Math.pow(2, s[k % 10] / 12); ping(t, f, f, .13, 2.4); ping(t, f * 2.005, f * 2.005, .035, 1.5); },
    plunge: function (up) { if (!ctx) return; var t = ctx.currentTime, s = ctx.createBufferSource(), f = ctx.createBiquadFilter(), g = ctx.createGain(); s.buffer = noise(2.4, true); f.type = "lowpass"; f.frequency.setValueAtTime(up ? 160 : 1400, t); f.frequency.exponentialRampToValueAtTime(up ? 1200 : 110, t + 1.7); g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(.8, t + .5); g.gain.linearRampToValueAtTime(0, t + 2.2); s.connect(f); f.connect(g); g.connect(out); g.connect(verb); s.start(t); }
  };
})();
