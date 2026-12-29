/* The game's sounds. Most kinds are recorded takes from web/sounds (D70, D71, D83); the recipes below make the rest in
 * code, and stand in for any recording that can't load.
 *
 * The Siege and the watch (D108) have one set, all of it made by tools/sounds/make_halls.py: empty halls, not a battle.
 * How right and wrong sound is answers.js now: six themes, one a session. hit to guard are the lamps of before; they are played
 * when that is chosen in the settings, and when a theme isn't unpacked in time.
 *   hit, heavy, rally      right answers: a lamp catches (in order, the ten make a tune), a chord every fifth, every tenth
 *                          the breakers of the whole hall
 *   miss, fall             a lamp goes; a word lost in the Siege
 *   guard                  the shield takes a miss: the light falters and holds
 *   charge                 the crate of every tenth kanji: down on chains, dragged up to you, or set down hard (D117)
 *   charge_big             the Siege broken
 *   complete               a session done: out into the open air
 *   far, deep              now and then, seldom (halls.js)
 * What answers a card there is held down while the word is spoken (hold, duck): what comes before the word says it all.
 *   heal, heal_strong      right answers on the medic's shelf: one written tune, a note at a time, a chord every fifth
 *   fizzle, shield         a card missed on the shelf: two low plucked notes; the shield takes it
 *   reveal, book, close    a page turned, the shelf opened, the shelf closed
 *   crate                  a crate of supplies
 *   paper, seal, chest, click   the things on the war table, and the story's choices
 *   stamp, step            the campaign map: a seal pressed, the company walking on through the snow
 * Ambience: "halls" (the air of the place; halls.js lays more over it) for the Siege and the watch, "tent" (a fire, wind)
 * for the medic's shelf without scenery (its four places have their own: shelf_sounds.js), "wind" (nothing but wind) for the campaign map.
 * Files in user_files/sounds named <kind>.ogg, <kind>_2.wav ... replace a kind's built-in takes.
 *
 * Nothing here may cut a sound short (D83): the output is kept awake by a noise far below hearing, because an output
 * that has gone to sleep swallows the start of the next sound; the buffer is long enough for a busy small laptop; a
 * limiter holds overlapping sounds together; the ambience loops without a seam; and a sound that couldn't be ready in
 * time is dropped, not played late.
 */
(function () {
  "use strict";
  var SR = 44100;
  var ctx = null, volume = 0.5, around = 0.35, ambienceOn = true; // around: the surroundings have a volume of their own
  var bank = {}; // kind -> [AudioBuffer]
  var melody = null; // the medic's shelf: where the tune is
  var note = -1; // the halls: where theirs is
  var crateKind = null; // which of the three crates came last
  var last = {}; // kind -> index played last
  var overrides = {}; // kind -> [url]
  var ready = null;
  var amb = { kind: null, src: null, gain: null };
  var out = null, ambOut = null, ambReady = {}; // the sounds' own bus (limited), the ambience's (ducked under a spoken word)
  var kit = {}; // things in the medic's chest that make a sound: bell, kettle
  var hold = null, speaking = 0; // the bus of the Siege and the watch, held down while a word is spoken
  var HALLS = { hit: 1, heavy: 1, rally: 1, miss: 1, fall: 1, guard: 1, charge: 1, charge_big: 1, complete: 1 };
  var GAIN = { hit: 0.62, heavy: 0.66, rally: 0.8, miss: 0.62, fall: 0.66, guard: 0.62, complete: 0.7, reveal: 0.75, click: 0.7, bell: 0.5,
    charge: 0.62, charge_big: 0.8, heal: 0.62, heal_strong: 0.62, fizzle: 0.62, crate: 0.6, book: 0.7, close: 0.62, paper: 0.75, seal: 0.6, chest: 0.6, stamp: 0.7, step: 0.4,
    coin: 0.62, satchel: 0.7, shield: 0.55, match: 0.65, snuff: 0.62, boots: 0.7, pour: 0.7 };
  // recorded-only kinds; if their files can't load, the nearest code-made sound plays instead
  var FALLBACK = { heavy: "hit", rally: "hit", fall: "miss", guard: "hit", charge: "bell", charge_big: "bell", complete: "bell", heal: "bell", heal_strong: "bell", fizzle: "click", crate: "bell",
    book: "reveal", close: "bell", paper: "reveal", seal: "click", chest: "click", stamp: "click", step: "click",
    coin: "click", satchel: "click", shield: "click", match: "click", snuff: "bell", boots: "click", pour: "click" };
  // anything with a melody in it stays in tune; the rest is nudged so no two blows are the same
  var IN_TUNE = { hit: 1, heavy: 1, guard: 1, charge: 1, charge_big: 1, deep: 1, heal: 1, heal_strong: 1, fizzle: 1, close: 1, crate: 1, complete: 1, rally: 1, bell: 1, coin: 1, match: 1, snuff: 1 };
  // the shelf's tune: ten notes of the scale (0 = low D, 9 = high B), four to a phrase, and the chord on every fifth card
  var TUNE = [[3, 4, 6, 5], [5, 4, 3, 2], [2, 3, 5, 6], [6, 5, 4, 3], [3, 5, 7, 6], [5, 6, 4, 3], [2, 4, 5, 7], [6, 7, 5, 4]];

  /** From the place of a slider to loudness: an ear hears steps like these as even. */
  function loud(v) { return Math.pow(Math.max(0, Math.min(1, v)), 1.7); }
  function rnd(a, b) { return a + Math.random() * (b - a); }
  function pick(arr) { return arr[Math.floor(Math.random() * arr.length)]; }

  function ac() {
    if (!ctx) {
      var AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) return null;
      try { ctx = new AC({ latencyHint: 0.045 }); } catch (e) { ctx = new AC(); }
      var lim = ctx.createDynamicsCompressor();
      lim.threshold.value = -7; lim.knee.value = 6; lim.ratio.value = 12; lim.attack.value = 0.002; lim.release.value = 0.16;
      out = ctx.createGain(); out.connect(lim); lim.connect(ctx.destination);
      ambOut = ctx.createGain(); ambOut.connect(ctx.destination); hold = ctx.createGain(); hold.connect(out);
      var n = ctx.createBuffer(1, ctx.sampleRate * 2, ctx.sampleRate), d = n.getChannelData(0), awake = ctx.createBufferSource();
      for (var i = 0; i < d.length; i++) d[i] = (Math.random() * 2 - 1) * 4e-5; // about -90 dB: silence to an ear, not to a sound card
      awake.buffer = n; awake.loop = true; awake.connect(ctx.destination); awake.start();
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
  function hum(c, out, t, dur, from, to, peak) { // mains in a lamp
    [1, 2, 3, 5].forEach(function (k) { sine(c, out, t, from * k, to * k, dur, peak / (k * 1.3)); });
  }
  var TUNE_HZ = [349.2, 293.7, 392, 349.2, 466.2, 392, 523.3, 466.2, 587.3, 466.2]; // the halls' tune, if its takes can't load
  var RECIPES = {
    hit: { n: 10, dur: 1.8, wet: 0.3, make: function (c, out, i) { // a lamp catches
      noise(c, out, 0.02, 0.012, "bandpass", 1500, null, 4, 0.5, 0.001); noise(c, out, 0.07, 0.01, "bandpass", 2300, null, 4, 0.3, 0.001);
      hum(c, out, 0.1, 0.4, 100, 100, 0.12); sine(c, out, 0.17, TUNE_HZ[i % 10], null, 1.1, 0.22); sine(c, out, 0.17, TUNE_HZ[i % 10] / 2, null, 1.3, 0.16);
    } },
    miss: { n: 4, dur: 0.9, wet: 0.2, make: function (c, out) { // and goes
      noise(c, out, 0.02, 0.014, "bandpass", rnd(560, 720), null, 3, 0.6, 0.001); hum(c, out, 0.024, 0.26, 100, rnd(50, 60), 0.3); sine(c, out, 0.022, rnd(160, 176), 90, 0.18, 0.25);
    } },
    reveal: { n: 3, dur: 0.8, wet: 0.08, make: function (c, out) { // a page turned
      noise(c, out, 0.03, rnd(0.2, 0.28), "bandpass", rnd(1500, 2100), rnd(2800, 3600), 0.8, 0.16, 0.09);
      noise(c, out, rnd(0.27, 0.32), 0.05, "lowpass", 1400, 500, 0.8, 0.14, 0.004);
    } },
    // the brass bell from the medic's chest: small, struck once, on the fifth of the old crate sound's key
    bell: { n: 2, dur: 2.4, wet: 0.22, make: function (c, out) {
      var f0 = 1174.7 * rnd(0.998, 1.002);
      [[1, 1.5, 0.38], [2.01, 0.9, 0.16], [2.98, 0.55, 0.1], [4.2, 0.3, 0.05]].forEach(function (p) { sine(c, out, 0.01, f0 * p[0], null, p[1], p[2]); });
      noise(c, out, 0.008, 0.012, "highpass", 5200, null, 0.7, 0.08, 0.001);
    } },
    click: { n: 3, dur: 0.2, wet: 0.05, make: function (c, out) {
      noise(c, out, 0.005, 0.03, "bandpass", rnd(1600, 2200), null, 6, 0.6, 0.001);
      sine(c, out, 0.005, rnd(700, 900), 500, 0.04, 0.2);
    } },
  };

  function render(kind, i) {
    var r = RECIPES[kind], c = new OfflineAudioContext(2, Math.floor(SR * r.dur), SR);
    var out = bus(c, r.wet);
    r.make(c, out, i || 0);
    return c.startRendering();
  }

  function renderAmbience(kind, withKettle) {
    var dur = 18.5, c = new OfflineAudioContext(2, SR * dur, SR), out = bus(c, 0.5);
    // wind: low noise breathing slowly
    var s = c.createBufferSource(), f = c.createBiquadFilter(), g = c.createGain(), lfo = c.createOscillator(), lg = c.createGain();
    s.buffer = noiseBuffer(c, dur); f.type = "lowpass"; f.frequency.value = kind === "tent" ? 380 : 520; f.Q.value = 0.6;
    lfo.frequency.value = 0.09; lg.gain.value = 0.05; lfo.connect(lg); lg.connect(g.gain); g.gain.value = 0.11;
    s.connect(f); f.connect(g); g.connect(out); s.start(0); lfo.start(0);
    if (kind === "halls") { // the air of an empty building, and the mains in the walls
      noise(c, out, 0, dur, "bandpass", 420, 360, 0.5, 0.05, 2); hum(c, out, 0, dur, 58.3, 58.3, 0.02);
    } else if (kind === "wind") {
      // open country: two gusts chasing each other, and a thin whistle over a ridge now and then
      [[700, 0.055, 0.16, 0.5], [1500, 0.035, 0.05, 1.1]].forEach(function (q) {
        var a = c.createBufferSource(), bp = c.createBiquadFilter(), ag = c.createGain(), lf = c.createOscillator(), lq = c.createGain();
        a.buffer = noiseBuffer(c, dur); bp.type = "bandpass"; bp.frequency.value = q[0]; bp.Q.value = q[3]; lf.frequency.value = q[1] * 2; lq.gain.value = q[2] * 0.7; ag.gain.value = q[2];
        lf.connect(lq); lq.connect(ag.gain); a.connect(bp); bp.connect(ag); ag.connect(out); a.start(0); lf.start(q[0] / 900);
      });
      for (var w = rnd(1, 4); w < dur - 4; w += rnd(4, 8)) noise(c, out, w, rnd(1.8, 3.2), "bandpass", rnd(900, 1200), rnd(1200, 1700), 22, 0.10, 1.2);
    } else {
      // a fire: crackles and a low rumble
      sine(c, out, 0, 55, null, dur, 0.02);
      for (var k = 0.1; k < dur - 0.2; k += rnd(0.04, 0.35)) noise(c, out, k, rnd(0.004, 0.015), "bandpass", rnd(1800, 5200), null, 3, rnd(0.05, 0.2), 0.001);
      if (withKettle) simmer(c, out, dur);
    }
    return c.startRendering().then(function (b) { return seamless(b, 2.5); });
  }
  /** A kettle at the simmer: small bubbles low down, and the lid ticking now and then. */
  function simmer(c, out, dur) {
    for (var b = 0.2; b < dur - 0.3; b += rnd(0.05, 0.16)) sine(c, out, b, rnd(210, 420), rnd(480, 760), rnd(0.02, 0.05), rnd(0.02, 0.06));
    for (var l = rnd(1, 2.5); l < dur - 0.5; l += rnd(1.6, 4)) for (var n = 0; n < 2 + Math.floor(rnd(0, 3)); n++) noise(c, out, l + n * rnd(0.05, 0.09), 0.014, "bandpass", rnd(2600, 3400), null, 9, rnd(0.12, 0.26), 0.001);
  }
  /** Lay the last seconds over the first, so the loop has no seam (it used to jump every sixteen seconds). */
  function seamless(b, over) {
    var x = Math.floor(b.sampleRate * over), n = b.length - x, loop = new AudioBuffer({ numberOfChannels: b.numberOfChannels, length: n, sampleRate: b.sampleRate });
    for (var ch = 0; ch < b.numberOfChannels; ch++) {
      var from = b.getChannelData(ch), to = loop.getChannelData(ch);
      to.set(from.subarray(0, n));
      for (var i = 0; i < x; i++) { var a = (i / x) * Math.PI / 2; to[i] = from[i] * Math.sin(a) + from[n + i] * Math.cos(a); }
    }
    return loop;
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
        for (var i = 0; i < RECIPES[kind].n; i++) (function (i) { made.push(render(kind, i).then(function (b) { bank[kind][i] = b; })); })(i);
        return Promise.all(made);
      }
      if (!urls.length) { jobs.push(synth()); return; }
      // recorded takes, kept in file order (the heal notes run low to high); if none decodes, the code-made ones
      var slots = new Array(urls.length);
      jobs.push(Promise.all(urls.map(function (u, n) { return decodeUrl(u).then(function (b) { slots[n] = b; }, function () {}); }))
        .then(function () { bank[kind] = slots.filter(Boolean); if (!bank[kind].length) return synth(); }));
    });
    ready = Promise.all(jobs);
    return ready;
  }

  /** A recorded take or loop that somebody else plays (halls.js): fetched when it is wanted, and not kept. */
  function take(name, i) {
    if (name === "answers") return Promise.resolve(window.Answers ? Answers.sound(i) : null); var u = (overrides[name] || [])[i || 0]; return u ? decodeUrl(u).catch(function () { return null; }) : Promise.resolve(null);
  }

  // made only when first heard: rendering it takes a slow laptop a moment
  function prepareAmbience(k) {
    if (!ambReady[k]) {
      var urls = overrides["ambience_" + k] || [];
      ambReady[k] = (urls.length ? decodeUrl(urls[0]) : renderAmbience(k, kit.kettle)).then(function (b) { bank["ambience_" + k] = [b]; }, function () {});
    }
    return ambReady[k];
  }

  function play(kind, opts) {
    var c = ac();
    if (!c || !volume) return;
    var list = bank[kind];
    if (ready && list && !list.length && FALLBACK[kind]) return play(FALLBACK[kind], opts);
    if (!list || !list.length) {
      var asked = performance.now();
      prepare().then(function () { if (performance.now() - asked < 200 && bank[kind] && (bank[kind].length || FALLBACK[kind])) play(kind, opts); });
      return;
    }
    var i = opts && opts.take != null ? Math.max(0, Math.min(list.length - 1, opts.take)) : Math.floor(Math.random() * list.length);
    if (!(opts && opts.take != null) && list.length > 1 && i === last[kind]) i = (i + 1) % list.length;
    last[kind] = i;
    var src = c.createBufferSource(), g = c.createGain(), pan = c.createStereoPanner ? c.createStereoPanner() : null;
    src.buffer = list[i];
    src.playbackRate.value = IN_TUNE[kind] ? 1 : rnd(0.95, 1.05);
    g.gain.value = (GAIN[kind] || 0.7) * volume * rnd(0.88, 1.0) * ((opts && opts.gain) || 1);
    src.connect(g);
    var to = HALLS[kind] ? hold : out;
    if (pan) { pan.pan.value = opts && opts.pan != null ? opts.pan : IN_TUNE[kind] ? 0 : rnd(-0.22, 0.22); g.connect(pan); pan.connect(to); } else g.connect(to);
    src.start(c.currentTime + ((opts && opts.delay) || 0));
    return { stop: function (over) { var t = c.currentTime; g.gain.cancelScheduledValues(t); g.gain.setTargetAtTime(0, t, over || 0.08); try { src.stop(t + (over || 0.08) * 6); } catch (e) { /* over already */ } } };
  }

  function setAmbience(kind) {
    var c = ac();
    if (amb.kind === kind && amb.src) return;
    amb.wanted = null;
    if (amb.src) {
      var old = amb;
      try { old.gain.gain.setTargetAtTime(0.0001, c.currentTime, 0.5); old.src.stop(c.currentTime + 2); } catch (e) { /* stopped */ }
      amb = { kind: null, src: null, gain: null };
    }
    if (!kind || !c || !around || !ambienceOn) return;
    amb.wanted = kind;
    prepareAmbience(kind).then(function () {
      if (amb.wanted !== kind) return; // left again before it was ready
      var b = bank["ambience_" + kind];
      if (!b || !b.length || amb.src) return;
      var src = c.createBufferSource(), g = c.createGain();
      src.buffer = b[0]; src.loop = true;
      g.gain.setValueAtTime(0.0001, c.currentTime);
      g.gain.setTargetAtTime(0.75 * loud(around), c.currentTime, 1.2);
      src.connect(g); g.connect(ambOut);
      src.start(c.currentTime, rnd(0, b[0].duration - 1));
      amb = { kind: kind, src: src, gain: g, wanted: kind };
    });
  }

  var Sfx = {
    KINDS: Object.keys(RECIPES),
    setVolume: function (v) {
      volume = Math.max(0, Math.min(1, Number(v) || 0));
    },
    /** How loud the surroundings are, 0 to 1: the camp, the fire or the halls behind the cards, the rooms in Reflection. */
    setAround: function (v) {
      var was = around; around = Math.max(0, Math.min(1, Number(v) || 0));
      if (amb.gain && ctx) amb.gain.gain.setTargetAtTime(0.75 * loud(around), ctx.currentTime, 0.15);
      if (!around && was) setAmbience(null);
    },
    loud: loud,
    /** The air stops for so long (halls.js). */
    hushAir: function (sec) { if (!amb.gain || !ctx) return; var t = ctx.currentTime, g = amb.gain.gain; g.cancelScheduledValues(t); g.setTargetAtTime(0.0001, t, 0.03); g.setTargetAtTime(0.75 * loud(around), t + sec, 1.4); },
    setAmbienceOn: function (on) { ambienceOn = !!on; if (!ambienceOn) setAmbience(null); },
    /** What the medic's chest holds. The kettle joins the fire the next time it is heard. */
    setKit: function (owned) {
      var kettle = !!(owned && owned.kettle), changed = kettle !== !!kit.kettle;
      kit = { bell: !!(owned && owned.bell), kettle: kettle };
      if (changed && ready && !(overrides.ambience_tent || []).length) {
        delete ambReady.tent;
        if (amb.kind === "tent") { setAmbience(null); setAmbience("tent"); }
      }
    },
    setOverrides: function (map) { overrides = map || {}; ready = null; bank = {}; ambReady = {}; },
    /** A word is about to be spoken by Anki's own player, so many seconds from now (at): step back from it for a moment. */
    duck: function (seconds, at) {
      at = at || 0.32;
      if (!ctx || !ambOut) return;
      var t = ctx.currentTime, g = ambOut.gain;
      g.cancelScheduledValues(t); g.setTargetAtTime(0.35, t, 0.08); g.setTargetAtTime(1, t + (seconds || 2.2), 0.5);
      // what answered the card has said it by the time the word begins: what still rings steps far back
      var h = hold.gain; h.cancelScheduledValues(t); h.setValueAtTime(1, t); h.setTargetAtTime(0.12, t + at - 0.12, 0.035); h.setTargetAtTime(1, t + (seconds || 2.2), 0.4); speaking = t + (seconds || 2.2);
    },
    /** The word has been spoken: everything may come back. */
    unduck: function () {
      if (!ctx || !ambOut || speaking <= ctx.currentTime) return; var t = ctx.currentTime; speaking = t;
      [[ambOut.gain, 0.5], [hold.gain, 0.3]].forEach(function (q) { q[0].cancelScheduledValues(t); q[0].setTargetAtTime(1, t, q[1]); });
    },
    /** Whether a word is being spoken now. */
    get speaking() { return !!ctx && speaking > ctx.currentTime; },
    /** What the last right answer sounded like: [kind, take]. */
    lastHit: function () { if (window.Answers && Answers.last) return ["answers", Answers.last]; return last.hit == null ? null : ["hit", last.hit]; },
    decode: decodeUrl, take: take, takes: function (name) { return (overrides[name] || []).length; }, get volume() { return volume; }, get wanted() { return ambienceOn && around > 0; },
    /** The game's own outputs, for sounds made elsewhere (hush.js): out is limited, amb is ducked under a spoken word. */
    bus: function () { var c = ac(); return c ? { ctx: c, out: out, amb: ambOut, hold: hold } : null; },
    prepare: prepare,
    /** The kettle alone, as a loop: it comes along to the places of the medic's shelf (shelf_sounds.js). */
    kettle: function () { var dur = 18.5, c = new OfflineAudioContext(2, SR * dur, SR); simmer(c, bus(c, 0.5), dur); return c.startRendering().then(function (b) { return seamless(b, 2.5); }, function () { return null; }); },
    play: play,
    ambience: setAmbience,
    // the game's events
    hit: function (level) {
      level = Number(level) || 0;
      // the tune goes on where it stopped, also after a miss; a chord every fifth in a row, the whole hall every tenth
      if (level > 0 && level % 10 === 0) play("rally"); else if (level >= 5 && level % 5 === 0) play("heavy");
      else { note = (note + 1) % Math.max(1, (bank.hit || []).length || 10); play("hit", { take: note, gain: 1 + Math.min(level, 20) * 0.012 }); }
    },
    miss: function () { play("miss"); },
    guard: function () { play("guard"); },
    /** "I didn't know what it means" is an honest answer: a page, nothing more. */
    honest: function () { play("click", { gain: 0.6 }); },
    // a crate for ten kanji: three kinds take turns, in three takes each; the big one when the Siege breaks
    charge: function (big) {
      var n = (bank.charge || []).length; if (big || n !== 9) { play(big ? "charge_big" : "charge"); return; }
      crateKind = crateKind == null ? Math.floor(Math.random() * 3) : (crateKind + 1 + Math.floor(Math.random() * 2)) % 3; play("charge", { take: crateKind * 3 + Math.floor(Math.random() * 3) });
    },
    // the medic's shelf: a tune, one note to a card. Every fifth in a row closes the phrase with a chord. A miss ends the
    // phrase early; the next card begins the next one, so a bad patch never plays the same opening over and over.
    heal: function (run) {
      run = Number(run) || 0;
      var at = run > 0 ? (run - 1) % 5 : 0;
      if (at === 0) melody = melody == null ? 0 : (melody + 1) % TUNE.length;
      if (melody == null) melody = 0;
      if (at === 4) { play("heal_strong", { take: melody % Math.max(1, (bank.heal_strong || []).length) }); return; }
      var n = (bank.heal || []).length || 10;
      play("heal", { take: Math.round((TUNE[melody][at] * (n - 1)) / 9) });
    },
    fizzle: function () { play("fizzle"); },
    book: function () { play("book"); },
    close: function () { play("close"); },
    paper: function () { play("paper"); },
    seal: function () { play("seal"); },
    chest: function () { play("chest"); },
    stamp: function () { play("stamp"); },
    step: function () { play("step"); },
    crate: function () { if (kit.bell) play("bell", { gain: 0.8 }); play("crate", { delay: kit.bell ? 0.3 : 0 }); },
    bell: function () { play("bell"); },
    // Dagmar's stall and the satchel (D86)
    coin: function () { play("coin"); },
    satchel: function () { play("satchel"); },
    shield: function () { play("shield"); },
    match: function () { play("match"); },
    snuff: function () { play("snuff"); },
    boots: function () { play("boots"); },
    pour: function () { play("pour"); },
    deny: function () { play("click", { gain: 0.5 }); },
    fall: function () { play("fall"); },
    reveal: function () { play("reveal"); },
    click: function () { play("click"); },
    complete: function () { play("complete"); },
    _output: function () { return { state: ctx && ctx.state, latency: ctx && ctx.baseLatency, busy: !!(ctx && out) }; },
    _count: function () { var n = 0; for (var k in bank) n += bank[k].length; return n; },
    _decoded: function () { return decoded; }, _crate: function () { return crateKind; },
    // for checks: render every kind offline and return the buffers
    _renderAll: function () {
      var out = {};
      return Promise.all(Object.keys(RECIPES).map(function (k) { return render(k).then(function (b) { out[k] = b; }); }))
        .then(function () { return Promise.all(["halls", "tent"].map(function (k) { return renderAmbience(k).then(function (b) { out["ambience_" + k] = b; }); })); })
        .then(function () { return out; });
    },
  };
  window.Sfx = Sfx;
})();
