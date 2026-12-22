/* The game's sounds. Most kinds are recorded takes from web/sounds (D70, D71); the recipes below make the rest in
 * code, and stand in for any recording that can't load.
 *
 * Every recipe is rendered offline (OfflineAudioContext) into several variants when the game starts. Playing one picks a variant (never the same twice in a row) and nudges
 * its pitch, level and stereo position, so a long session never hears the same clash twice.
 *   hit      right answer: a blade swing into steel, flesh or a shield
 *   heavy    right answer on a streak of 5+: the same, harder, with a drum under it
 *   rally    every 10 in a row: a horn and a distant cheer
 *   miss     wrong answer: a blow taken, a grunt, gear rattling
 *   fall     a word lost in the Siege: struck down, hitting the ground
 *   complete a session done: war drums and a horn call
 *   reveal   the medic's shelf shows the answer: a blade drawn
 *   click    story choices and buttons: a wooden tick
 * Ambience: "battle" (distant fighting, wind) for the Siege and the watch, "tent" (a fire, wind)
 * for the medic's shelf. Files in user_files/sounds named <kind>.ogg, <kind>_2.wav ... replace
 * a kind's built-in variants.
 */
(function () {
  "use strict";
  var SR = 44100;
  var ctx = null, volume = 0.5, ambienceOn = true;
  var bank = {}; // kind -> [AudioBuffer]
  var melody = null; // the medic's shelf: where the tune is
  var last = {}; // kind -> index played last
  var overrides = {}; // kind -> [url]
  var ready = null;
  var amb = { kind: null, src: null, gain: null };
  var kit = {}; // things in the medic's chest that make a sound: bell, kettle
  var GAIN = { hit: 0.5, heavy: 0.6, rally: 0.55, miss: 0.55, fall: 0.6, complete: 0.7, reveal: 0.5, click: 0.6, bell: 0.5,
    charge: 0.45, charge_big: 0.5, heal: 0.55, heal_strong: 0.55, fizzle: 0.5, crate: 0.55 };
  // recorded-only kinds; if their files can't load, the nearest code-made sound plays instead
  var FALLBACK = { charge: "rally", charge_big: "rally", heal: "reveal", heal_strong: "reveal", fizzle: "miss", crate: "complete" };

  function rnd(a, b) { return a + Math.random() * (b - a); }
  function pick(arr) { return arr[Math.floor(Math.random() * arr.length)]; }

  function ac() {
    if (!ctx) {
      var AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) return null;
      ctx = new AC();
    }
    if (ctx.state === "suspended") ctx.resume();
    return ctx;
  }

  // ---------- building blocks (all on an OfflineAudioContext) ----------
  function noiseBuffer(c, seconds) {
    var b = c.createBuffer(1, Math.max(1, Math.floor(c.sampleRate * seconds)), c.sampleRate), d = b.getChannelData(0);
    for (var i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
    return b;
  }
  function impulse(c, seconds, decay) {
    var n = Math.floor(c.sampleRate * seconds), b = c.createBuffer(2, n, c.sampleRate);
    for (var ch = 0; ch < 2; ch++) {
      var d = b.getChannelData(ch);
      for (var i = 0; i < n; i++) d[i] = (Math.random() * 2 - 1) * Math.pow(1 - i / n, decay);
    }
    return b;
  }
  // a bus with a touch of open-air reverb
  function bus(c, wet) {
    var dry = c.createGain(), rev = c.createConvolver(), wg = c.createGain(), out = c.createGain();
    rev.buffer = impulse(c, 1.6, 3.2);
    wg.gain.value = wet; dry.connect(out); dry.connect(rev); rev.connect(wg); wg.connect(out);
    var comp = c.createDynamicsCompressor();
    comp.threshold.value = -14; comp.ratio.value = 4; comp.attack.value = 0.003; comp.release.value = 0.12;
    var trim = c.createGain(); trim.gain.value = 0.72;
    out.connect(comp); comp.connect(trim); trim.connect(c.destination);
    return dry;
  }
  function env(g, t, attack, peak, decay) {
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(peak, t + attack);
    g.gain.exponentialRampToValueAtTime(0.0001, t + attack + decay);
  }
  function noise(c, out, t, dur, type, f0, f1, q, peak, attack) {
    var s = c.createBufferSource(), f = c.createBiquadFilter(), g = c.createGain();
    s.buffer = noiseBuffer(c, dur + 0.05);
    f.type = type; f.Q.value = q;
    f.frequency.setValueAtTime(f0, t);
    if (f1) f.frequency.exponentialRampToValueAtTime(f1, t + dur);
    var a = Math.min(attack || 0.004, dur * 0.8);
    env(g, t, a, peak, Math.max(0.005, dur - a));
    s.connect(f); f.connect(g); g.connect(out);
    s.start(t); s.stop(t + dur + 0.05);
  }
  function sine(c, out, t, f0, f1, dur, peak, type) {
    var o = c.createOscillator(), g = c.createGain();
    o.type = type || "sine";
    o.frequency.setValueAtTime(f0, t);
    if (f1) o.frequency.exponentialRampToValueAtTime(f1, t + dur);
    env(g, t, 0.003, peak, dur);
    o.connect(g); g.connect(out);
    o.start(t); o.stop(t + dur + 0.05);
  }

  // ---------- recipes ----------
  function whoosh(c, out, t) {
    var up = Math.random() < 0.6, dur = rnd(0.11, 0.2);
    noise(c, out, t, dur, "bandpass", up ? rnd(500, 800) : rnd(2600, 3600), up ? rnd(2600, 4200) : rnd(600, 900), rnd(0.9, 1.6), rnd(0.35, 0.5), dur * 0.6);
    return t + dur * 0.85;
  }
  function clash(c, out, t, power) {
    var base = rnd(430, 820), ratios = [1, 2.76, 5.4, 8.93, 13.34], p = power || 1;
    ratios.forEach(function (r, i) {
      var f = base * r * rnd(0.985, 1.015), d = rnd(0.35, 0.9) / (1 + i * 0.6), a = 0.16 * p / (1 + i * 0.5);
      sine(c, out, t, f, null, d, a);
      sine(c, out, t, f * rnd(1.003, 1.008), null, d * 0.8, a * 0.5); // a near twin: the ring beats
    });
    noise(c, out, t, 0.02, "highpass", 2400, null, 0.7, 0.6 * p, 0.001);
    noise(c, out, t + 0.004, rnd(0.06, 0.12), "bandpass", rnd(3500, 6000), rnd(2500, 4000), 2.5, 0.22 * p, 0.002);
  }
  function flesh(c, out, t, power) {
    var p = power || 1;
    sine(c, out, t, rnd(95, 130), rnd(40, 55), rnd(0.12, 0.2), 0.9 * p);
    noise(c, out, t, rnd(0.04, 0.07), "lowpass", rnd(700, 1100), 300, 0.8, 0.7 * p, 0.001);
    noise(c, out, t, 0.025, "bandpass", rnd(1000, 1600), null, 1.5, 0.35 * p, 0.001);
  }
  function shield(c, out, t, power) {
    var p = power || 1;
    noise(c, out, t, rnd(0.12, 0.18), "bandpass", rnd(280, 480), rnd(180, 260), 3.5, 0.9 * p, 0.002);
    sine(c, out, t, rnd(120, 160), 70, 0.16, 0.6 * p);
  }
  function drum(c, out, t, power) {
    var p = power || 1;
    sine(c, out, t, rnd(68, 80), rnd(46, 52), rnd(0.35, 0.5), 0.95 * p);
    noise(c, out, t, 0.09, "lowpass", 600, 200, 0.7, 0.5 * p, 0.001);
  }
  function rattle(c, out, t) {
    var n = 6 + Math.floor(Math.random() * 8);
    for (var i = 0; i < n; i++) noise(c, out, t + rnd(0, 0.16), 0.012, "bandpass", rnd(4500, 8000), null, 4, rnd(0.08, 0.18), 0.001);
  }
  // a short voiced grunt: a buzzy source through three vowel formants, pitch falling
  function grunt(c, out, t, length, vowel) {
    var dur = length || rnd(0.18, 0.3);
    var F = vowel === "oo" ? [rnd(380, 450), rnd(820, 950), rnd(2300, 2500)] : [rnd(620, 760), rnd(1080, 1260), rnd(2400, 2650)];
    var src = c.createOscillator(), shape = c.createGain(), mix = c.createGain(), lp = c.createBiquadFilter();
    src.type = "sawtooth";
    var f0 = rnd(125, 170);
    src.frequency.setValueAtTime(f0 * 1.12, t);
    src.frequency.linearRampToValueAtTime(f0, t + 0.04);
    src.frequency.exponentialRampToValueAtTime(f0 * rnd(0.62, 0.75), t + dur);
    var jit = c.createOscillator(), jg = c.createGain();
    jit.frequency.value = rnd(18, 28); jg.gain.value = f0 * 0.03; jit.connect(jg); jg.connect(src.frequency);
    env(shape, t, 0.018, 1, dur);
    src.connect(shape);
    [[F[0], 7, 1], [F[1], 9, 0.55], [F[2], 11, 0.2]].forEach(function (f) {
      var bp = c.createBiquadFilter(), g = c.createGain();
      bp.type = "bandpass"; bp.frequency.value = f[0]; bp.Q.value = f[1]; g.gain.value = f[2];
      shape.connect(bp); bp.connect(g); g.connect(mix);
    });
    lp.type = "lowpass"; lp.frequency.value = 3200;
    mix.gain.value = 0.55;
    mix.connect(lp); lp.connect(out);
    noise(c, out, t, dur * 0.9, "bandpass", F[1], F[0], 1.2, 0.08, 0.02); // breath
    src.start(t); src.stop(t + dur + 0.05); jit.start(t); jit.stop(t + dur + 0.05);
  }
  function horn(c, out, t, note, dur, peak) {
    [1, 1.5].forEach(function (ratio, i) {
      var o = c.createOscillator(), g = c.createGain(), lp = c.createBiquadFilter(), vib = c.createOscillator(), vg = c.createGain();
      o.type = "sawtooth"; o.frequency.value = note * ratio;
      vib.frequency.value = 5.2; vg.gain.value = note * ratio * 0.006; vib.connect(vg); vg.connect(o.frequency);
      lp.type = "lowpass"; lp.Q.value = 2;
      lp.frequency.setValueAtTime(300, t); lp.frequency.linearRampToValueAtTime(1300, t + 0.18); lp.frequency.linearRampToValueAtTime(900, t + dur);
      g.gain.setValueAtTime(0.0001, t); g.gain.linearRampToValueAtTime(peak * (i ? 0.55 : 1), t + 0.09);
      g.gain.setValueAtTime(peak * (i ? 0.55 : 1), t + dur * 0.7); g.gain.linearRampToValueAtTime(0.0001, t + dur);
      o.connect(lp); lp.connect(g); g.connect(out);
      o.start(t); o.stop(t + dur + 0.05); vib.start(t); vib.stop(t + dur + 0.05);
    });
  }
  function cheer(c, out, t, dur, peak) {
    for (var i = 0; i < 4; i++) {
      var s = c.createBufferSource(), f = c.createBiquadFilter(), g = c.createGain(), lfo = c.createOscillator(), lg = c.createGain();
      s.buffer = noiseBuffer(c, dur + 0.1);
      f.type = "bandpass"; f.frequency.value = rnd(450, 1300); f.Q.value = rnd(2, 4);
      lfo.frequency.value = rnd(4, 9); lg.gain.value = rnd(80, 200); lfo.connect(lg); lg.connect(f.frequency);
      g.gain.setValueAtTime(0.0001, t); g.gain.linearRampToValueAtTime(peak, t + dur * 0.35); g.gain.linearRampToValueAtTime(0.0001, t + dur);
      s.connect(f); f.connect(g); g.connect(out);
      s.start(t); s.stop(t + dur + 0.1); lfo.start(t); lfo.stop(t + dur + 0.1);
    }
  }

  var RECIPES = {
    hit: { n: 8, dur: 1.4, wet: 0.16, make: function (c, out) {
      var t = whoosh(c, out, 0.02), r = Math.random();
      if (r < 0.5) clash(c, out, t, 1); else if (r < 0.85) flesh(c, out, t, 1); else shield(c, out, t, 1);
    } },
    heavy: { n: 5, dur: 1.6, wet: 0.2, make: function (c, out) {
      var t = whoosh(c, out, 0.02);
      clash(c, out, t, 1.15); flesh(c, out, t + 0.01, 0.9); drum(c, out, t + 0.02, 0.7);
    } },
    rally: { n: 3, dur: 2.2, wet: 0.35, make: function (c, out) {
      var note = pick([110, 116.5, 98]);
      drum(c, out, 0.02, 0.8); horn(c, out, 0.08, note, rnd(1.1, 1.4), 0.22); cheer(c, out, 0.25, 1.6, 0.05);
    } },
    miss: { n: 8, dur: 1.2, wet: 0.14, make: function (c, out) {
      var t = 0.02;
      if (Math.random() < 0.7) { flesh(c, out, t, 1.1); grunt(c, out, t + rnd(0.02, 0.05), null, Math.random() < 0.5 ? "uh" : "oo"); }
      else { shield(c, out, t, 1.1); grunt(c, out, t + 0.05, rnd(0.14, 0.2), "uh"); }
      rattle(c, out, t + 0.03);
    } },
    fall: { n: 4, dur: 1.8, wet: 0.2, make: function (c, out) {
      var t = 0.02;
      flesh(c, out, t, 1.2); grunt(c, out, t + 0.03, rnd(0.35, 0.5), "uh"); rattle(c, out, t + 0.05);
      var g2 = t + rnd(0.42, 0.55);
      sine(c, out, g2, 70, 34, 0.32, 1.0); noise(c, out, g2, 0.25, "lowpass", 420, 160, 0.7, 0.8, 0.002); rattle(c, out, g2 + 0.01);
    } },
    complete: { n: 2, dur: 3.2, wet: 0.35, make: function (c, out) {
      [0.02, 0.32, 0.5, 0.8].forEach(function (t, i) { drum(c, out, t, i === 3 ? 1 : 0.75); });
      horn(c, out, 0.95, 146.83, 1.5, 0.2); cheer(c, out, 1.0, 2.0, 0.04);
    } },
    reveal: { n: 3, dur: 0.9, wet: 0.2, make: function (c, out) {
      noise(c, out, 0.02, rnd(0.28, 0.38), "bandpass", rnd(1800, 2400), rnd(4200, 5600), 3, 0.25, 0.08);
      sine(c, out, 0.3, rnd(1900, 2300), null, 0.5, 0.04); sine(c, out, 0.3, rnd(5100, 5600), null, 0.3, 0.02);
    } },
    // the brass bell from the medic's chest: small, struck once, on the fifth of the old crate sound's key
    bell: { n: 2, dur: 2.4, wet: 0.22, make: function (c, out) {
      var f0 = 1174.7 * rnd(0.998, 1.002);
      [[1, 1.5, 0.16], [2.01, 0.9, 0.07], [2.98, 0.55, 0.045], [4.2, 0.3, 0.025]].forEach(function (p) { sine(c, out, 0.01, f0 * p[0], null, p[1], p[2]); });
      noise(c, out, 0.008, 0.012, "highpass", 5200, null, 0.7, 0.08, 0.001);
    } },
    click: { n: 3, dur: 0.2, wet: 0.05, make: function (c, out) {
      noise(c, out, 0.005, 0.03, "bandpass", rnd(1600, 2200), null, 6, 0.6, 0.001);
      sine(c, out, 0.005, rnd(700, 900), 500, 0.04, 0.2);
    } },
  };

  function render(kind) {
    var r = RECIPES[kind], c = new OfflineAudioContext(2, Math.floor(SR * r.dur), SR);
    var out = bus(c, r.wet);
    r.make(c, out);
    return c.startRendering();
  }

  function renderAmbience(kind, withKettle) {
    var dur = 16, c = new OfflineAudioContext(2, SR * dur, SR), out = bus(c, 0.5);
    // wind: low noise breathing slowly
    var s = c.createBufferSource(), f = c.createBiquadFilter(), g = c.createGain(), lfo = c.createOscillator(), lg = c.createGain();
    s.buffer = noiseBuffer(c, dur); f.type = "lowpass"; f.frequency.value = kind === "tent" ? 380 : 520; f.Q.value = 0.6;
    lfo.frequency.value = 0.09; lg.gain.value = 0.05; lfo.connect(lg); lg.connect(g.gain); g.gain.value = 0.11;
    s.connect(f); f.connect(g); g.connect(out); s.start(0); lfo.start(0);
    if (kind === "battle") {
      // far away: muffled clashes, shouts, a drum now and then
      var far = c.createBiquadFilter(); far.type = "lowpass"; far.frequency.value = 1100; var fg = c.createGain(); fg.gain.value = 0.22;
      far.connect(fg); fg.connect(out);
      for (var t = rnd(0.3, 1.2); t < dur - 1.5; t += rnd(0.5, 1.8)) {
        var r = Math.random();
        if (r < 0.55) clash(c, far, t, rnd(0.4, 0.8)); else if (r < 0.8) flesh(c, far, t, 0.5); else cheer(c, far, t, rnd(0.8, 1.4), 0.06);
      }
      for (var d = rnd(1, 3); d < dur - 2; d += rnd(4, 7)) drum(c, far, d, 0.5);
    } else {
      // a fire: crackles and a low rumble
      sine(c, out, 0, 55, null, dur, 0.02);
      for (var k = 0.1; k < dur - 0.2; k += rnd(0.04, 0.35)) noise(c, out, k, rnd(0.004, 0.015), "bandpass", rnd(1800, 5200), null, 3, rnd(0.05, 0.2), 0.001);
      if (withKettle) {
        // a kettle at the simmer: small bubbles low down, and the lid ticking now and then
        for (var b = 0.2; b < dur - 0.3; b += rnd(0.05, 0.16)) sine(c, out, b, rnd(210, 420), rnd(480, 760), rnd(0.02, 0.05), rnd(0.006, 0.02));
        for (var l = rnd(1, 2.5); l < dur - 0.5; l += rnd(1.6, 4)) for (var n = 0; n < 2 + Math.floor(rnd(0, 3)); n++) noise(c, out, l + n * rnd(0.05, 0.09), 0.014, "bandpass", rnd(2600, 3400), null, 9, rnd(0.03, 0.07), 0.001);
      }
    }
    return c.startRendering();
  }

  var decoded = 0; // recorded takes that loaded (for checks)
  function decodeUrl(url) {
    return fetch(url).then(function (r) { if (!r.ok) throw new Error(url); return r.arrayBuffer(); }).then(function (data) {
      return new Promise(function (resolve, reject) { new OfflineAudioContext(2, SR, SR).decodeAudioData(data, resolve, reject); });
    }).then(function (b) { decoded += 1; return b; });
  }

  function prepare() {
    if (ready) return ready;
    if (!window.OfflineAudioContext) { ready = Promise.resolve(); return ready; }
    var jobs = [];
    var kinds = Object.keys(RECIPES).concat(Object.keys(FALLBACK));
    kinds.forEach(function (kind) {
      bank[kind] = [];
      var urls = overrides[kind] || [];
      function synth() {
        if (!RECIPES[kind]) return Promise.resolve();
        var made = [];
        for (var i = 0; i < RECIPES[kind].n; i++) made.push(render(kind).then(function (b) { bank[kind].push(b); }));
        return Promise.all(made);
      }
      if (!urls.length) { jobs.push(synth()); return; }
      // recorded takes, kept in file order (the heal notes run low to high); if none decodes, the code-made ones
      var slots = new Array(urls.length);
      jobs.push(Promise.all(urls.map(function (u, n) { return decodeUrl(u).then(function (b) { slots[n] = b; }, function () {}); }))
        .then(function () { bank[kind] = slots.filter(Boolean); if (!bank[kind].length) return synth(); }));
    });
    ["battle", "tent"].forEach(function (k) {
      var urls = overrides["ambience_" + k] || [];
      jobs.push((urls.length ? decodeUrl(urls[0]) : renderAmbience(k, kit.kettle)).then(function (b) { bank["ambience_" + k] = [b]; }, function () {}));
    });
    ready = Promise.all(jobs);
    return ready;
  }

  function play(kind, opts) {
    var c = ac();
    if (!c || !volume) return;
    var list = bank[kind];
    if (ready && list && !list.length && FALLBACK[kind]) return play(FALLBACK[kind], opts);
    if (!list || !list.length) { prepare().then(function () { if (bank[kind] && (bank[kind].length || FALLBACK[kind])) play(kind, opts); }); return; }
    var i = opts && opts.take != null ? Math.max(0, Math.min(list.length - 1, opts.take)) : Math.floor(Math.random() * list.length);
    if (!(opts && opts.take != null) && list.length > 1 && i === last[kind]) i = (i + 1) % list.length;
    last[kind] = i;
    var src = c.createBufferSource(), g = c.createGain(), pan = c.createStereoPanner ? c.createStereoPanner() : null;
    src.buffer = list[i];
    src.playbackRate.value = opts && opts.steady ? 1 : rnd(0.94, 1.06); // notes stay in tune
    g.gain.value = (GAIN[kind] || 0.7) * volume * rnd(0.82, 1.0) * ((opts && opts.gain) || 1);
    src.connect(g);
    if (pan) { pan.pan.value = rnd(-0.28, 0.28); g.connect(pan); pan.connect(c.destination); } else g.connect(c.destination);
    src.start(c.currentTime + ((opts && opts.delay) || 0));
  }

  function setAmbience(kind) {
    var c = ac();
    if (amb.kind === kind && amb.src) return;
    if (amb.src) {
      var old = amb;
      try { old.gain.gain.setTargetAtTime(0.0001, c.currentTime, 0.5); old.src.stop(c.currentTime + 2); } catch (e) { /* stopped */ }
      amb = { kind: null, src: null, gain: null };
    }
    if (!kind || !c || !volume || !ambienceOn) return;
    prepare().then(function () {
      var b = bank["ambience_" + kind];
      if (!b || !b.length || amb.src) return;
      var src = c.createBufferSource(), g = c.createGain();
      src.buffer = b[0]; src.loop = true;
      g.gain.setValueAtTime(0.0001, c.currentTime);
      g.gain.setTargetAtTime(0.32 * volume, c.currentTime, 1.2);
      src.connect(g); g.connect(c.destination);
      src.start(c.currentTime, rnd(0, b[0].duration - 1));
      amb = { kind: kind, src: src, gain: g };
    });
  }

  var Sfx = {
    KINDS: Object.keys(RECIPES),
    setVolume: function (v) {
      volume = Math.max(0, Math.min(1, Number(v) || 0));
      if (amb.gain && ctx) amb.gain.gain.setTargetAtTime(0.32 * volume, ctx.currentTime, 0.3);
    },
    setAmbienceOn: function (on) { ambienceOn = !!on; if (!ambienceOn) setAmbience(null); },
    /** What the medic's chest holds. The kettle joins the fire the next time it is heard. */
    setKit: function (owned) {
      var kettle = !!(owned && owned.kettle), changed = kettle !== !!kit.kettle;
      kit = { bell: !!(owned && owned.bell), kettle: kettle };
      if (changed && ready && !(overrides.ambience_tent || []).length) {
        ready.then(function () { return renderAmbience("tent", kettle); }).then(function (b) {
          bank.ambience_tent = [b];
          if (amb.kind === "tent") { setAmbience(null); setAmbience("tent"); }
        }, function () {});
      }
    },
    setOverrides: function (map) { overrides = map || {}; ready = null; bank = {}; },
    prepare: prepare,
    play: play,
    ambience: setAmbience,
    // the game's events
    hit: function (level) {
      level = Number(level) || 0;
      // a plain cut most of the time; a heavier blow every fifth in a row, and the line joins in every tenth
      if (level > 0 && level % 10 === 0) { play("heavy"); play("rally", { delay: 0.22 }); }
      else play(level >= 5 && level % 5 === 0 ? "heavy" : "hit", { gain: 1 + Math.min(level, 20) * 0.01 });
    },
    miss: function () { play("miss"); },
    // a bundle of kanji: the cavalry charge, landing on the old bundle sound; the big one when the Siege breaks
    charge: function (big) { play(big ? "charge_big" : "charge"); play("complete", { delay: big ? 2.6 : 2.0 }); },
    // the medic's shelf: each right answer is a note, walking up and down the scale, so a streak is a tune
    heal: function (run) {
      run = Number(run) || 0;
      if (run > 0 && run % 5 === 0) { play("heal_strong"); return; }
      var n = (bank.heal || []).length || 10, steps = [-2, -1, -1, 1, 1, 2];
      if (melody == null || run <= 1) melody = Math.floor(n / 2) - 1 + Math.floor(Math.random() * 3);
      else melody += steps[Math.floor(Math.random() * steps.length)];
      if (melody < 1) melody = 2; else if (melody > n - 2) melody = n - 3; // bounce off the ends
      play("heal", { take: melody, steady: true });
    },
    fizzle: function () { play("fizzle"); },
    crate: function () { if (kit.bell) play("bell", { steady: true, gain: 0.8 }); play("crate", { delay: kit.bell ? 0.28 : 0 }); play("complete", { delay: kit.bell ? 0.83 : 0.55 }); },
    bell: function () { play("bell", { steady: true }); },
    fall: function () { play("fall"); },
    reveal: function () { play("reveal"); },
    click: function () { play("click"); },
    complete: function () { play("complete"); },
    _count: function () { var n = 0; for (var k in bank) n += bank[k].length; return n; },
    _decoded: function () { return decoded; },
    // for checks: render every kind offline and return the buffers
    _renderAll: function () {
      var out = {};
      return Promise.all(Object.keys(RECIPES).map(function (k) { return render(k).then(function (b) { out[k] = b; }); }))
        .then(function () { return Promise.all(["battle", "tent"].map(function (k) { return renderAmbience(k).then(function (b) { out["ambience_" + k] = b; }); })); })
        .then(function () { return out; });
    },
  };
  window.Sfx = Sfx;
})();
