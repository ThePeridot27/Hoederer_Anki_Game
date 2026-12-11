/* Small synthesized sound effects (Web Audio). No sound files needed. */
(function () {
  "use strict";
  var ctx = null;
  var volume = 0.5;
  var noiseBuffer = null;

  function ac() {
    if (!ctx) {
      var AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) return null;
      ctx = new AC();
    }
    if (ctx.state === "suspended") ctx.resume();
    return ctx;
  }

  function master(c, gain) {
    var g = c.createGain();
    g.gain.value = gain * volume;
    g.connect(c.destination);
    return g;
  }

  function noise(c) {
    if (!noiseBuffer) {
      noiseBuffer = c.createBuffer(1, c.sampleRate * 0.5, c.sampleRate);
      var d = noiseBuffer.getChannelData(0);
      for (var i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
    }
    var s = c.createBufferSource();
    s.buffer = noiseBuffer;
    return s;
  }

  function tone(c, out, type, f0, f1, start, dur, peak) {
    var o = c.createOscillator();
    var g = c.createGain();
    o.type = type;
    o.frequency.setValueAtTime(f0, start);
    if (f1) o.frequency.exponentialRampToValueAtTime(f1, start + dur);
    g.gain.setValueAtTime(0.0001, start);
    g.gain.exponentialRampToValueAtTime(peak, start + 0.012);
    g.gain.exponentialRampToValueAtTime(0.0001, start + dur);
    o.connect(g).connect(out);
    o.start(start);
    o.stop(start + dur + 0.02);
  }

  var Sfx = {
    setVolume: function (v) { volume = Math.max(0, Math.min(1, Number(v) || 0)); },
    hit: function (level) {
      var c = ac(); if (!c || !volume) return;
      var t = c.currentTime, out = master(c, 0.9);
      var n = noise(c), bp = c.createBiquadFilter(), g = c.createGain();
      bp.type = "bandpass"; bp.frequency.value = 1800 + Math.min(level || 0, 20) * 60; bp.Q.value = 1.4;
      g.gain.setValueAtTime(0.5, t); g.gain.exponentialRampToValueAtTime(0.0001, t + 0.09);
      n.connect(bp).connect(g).connect(out); n.start(t); n.stop(t + 0.1);
      tone(c, out, "sine", 150, 55, t, 0.18, 0.7);
    },
    miss: function () {
      var c = ac(); if (!c || !volume) return;
      var t = c.currentTime, out = master(c, 0.6);
      var lp = c.createBiquadFilter(); lp.type = "lowpass"; lp.frequency.value = 700; lp.connect(out);
      tone(c, lp, "sawtooth", 180, 70, t, 0.35, 0.5);
    },
    reveal: function () {
      var c = ac(); if (!c || !volume) return;
      var t = c.currentTime, out = master(c, 0.35);
      tone(c, out, "triangle", 523.25, null, t, 0.5, 0.35);
      tone(c, out, "triangle", 783.99, null, t + 0.06, 0.55, 0.25);
    },
    click: function () {
      var c = ac(); if (!c || !volume) return;
      var t = c.currentTime, out = master(c, 0.25);
      tone(c, out, "square", 900, 600, t, 0.03, 0.2);
    },
    complete: function () {
      var c = ac(); if (!c || !volume) return;
      var t = c.currentTime, out = master(c, 0.4);
      var lp = c.createBiquadFilter(); lp.type = "lowpass"; lp.frequency.value = 1200; lp.connect(out);
      [146.83, 220.0, 293.66].forEach(function (f, i) {
        var o = c.createOscillator(), g = c.createGain();
        o.type = "sawtooth"; o.frequency.value = f;
        g.gain.setValueAtTime(0.0001, t + i * 0.08);
        g.gain.exponentialRampToValueAtTime(0.25, t + i * 0.08 + 0.15);
        g.gain.exponentialRampToValueAtTime(0.0001, t + 1.6);
        o.connect(g).connect(lp); o.start(t + i * 0.08); o.stop(t + 1.7);
      });
    },
  };
  window.Sfx = Sfx;
})();
