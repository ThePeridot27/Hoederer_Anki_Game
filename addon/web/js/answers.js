/* How right and wrong sound in the Siege and the watch (D115 to D117): six themes, one for every session, drawn by lot.
 *   door     a door that opens, or doesn't          tape     somebody's piano, on a tape that plays on
 *   pool     up for air, or down                    signal   a station on no map, that plays on
 *   clock    clocks that go, or break               siren    sirens far off that catch, or sink
 * The files are web/sounds/answers/<theme>/<name>.ogg, made by tools/sounds/make_six.py:
 *   right_<n><v>   the n-th right answer in a row (1 to 9), in versions a, b; or right_<n> alone: pieces of one thing that plays
 *                  on, a piece further with every right answer of the session, whatever came in between (tape, signal)
 *   tenth_<v>      the tenth in a row, and every tenth after it
 *   wrong_<k>      five ways of being wrong; wrong_<k><v>: in versions, of which a session keeps to one (the tape's songs)
 * They go through the bus that is held down while the word is spoken (Sfx.duck). Only the theme of the session is unpacked, one
 * sound after another, the ones wanted first; what isn't ready in time is stood in for by the lamps of before (sfx.js).
 */
(function () {
  "use strict";
  var ORDER = ["door", "pool", "clock", "tape", "signal", "siren"];
  var NAMES = { door: "The right door", pool: "The flooded hall", clock: "The clock starts again", tape: "Found tape", signal: "A station on no map", siren: "The sirens" };
  var CALM = { tape: .6, signal: .6, siren: .6 }; // these are quiet, so what comes by itself in the halls is quieter with them
  var GAIN = .64;
  var files = {}, own = {}, id = null, bank = {}, asked = 0, place = 0, voice = "", took = {}, now = null, last = null, saidAt = -1e9, saidFor = 0;

  function pick(a) { return a[Math.floor(Math.random() * a.length)]; }
  function there(re) { return Object.keys(files[id] || {}).filter(function (n) { return re.test(n); }).sort(); }
  function goesOn() { return !!(files[id] || {}).right_1; }
  function pieces() { return there(/^right_\d+$/).length; }

  /** Which theme: the one that is set, or by lot, never one of the last two. */
  function draw(want, before) {
    var all = ORDER.filter(function (t) { return files[t] && Object.keys(files[t]).length; }); if (want === "lamps" || !all.length) return null; if (all.indexOf(want) >= 0) return want;
    var fresh = all.filter(function (t) { return (before || []).slice(-2).indexOf(t) < 0; }); return pick(fresh.length ? fresh : all);
  }
  /** The names of what may be wanted next, soonest first. */
  function wanted() {
    var out = [], n, songs = there(/^wrong_\d[a-z]$/).length > 0, wrong = there(songs ? new RegExp("^wrong_\\d" + voice + "$") : /^wrong_\d$/), tenth = there(/^tenth_/);
    if (goesOn()) for (n = 1; n <= pieces(); n++) out.push("right_" + ((place + n - 1) % pieces() + 1)); else for (n = 1; n <= 9; n++) out = out.concat(there(new RegExp("^right_" + n + "[a-z]$")));
    return out.slice(0, 2).concat(wrong.slice(0, 2), out.slice(2, 8), wrong.slice(2), tenth.slice(0, 1), out.slice(8), tenth.slice(1));
  }
  function begin(opts) {
    end(); opts = opts || {}; id = draw(opts.want, opts.before); place = 0; took = {}; last = null; if (!id || !window.Sfx || !Sfx.decode) { id = null; return null; }
    voice = pick((there(/^tenth_/).map(function (n) { return n.slice(-1); })).concat(there(/^tenth_/).length ? [] : ["a"]));
    var mine = ++asked, queue = wanted(), theme = id; bank = {};
    (function next() { // one at a time: unpacking them all at once would hold a small laptop up
      if (mine !== asked || !queue.length) return; var n = queue.shift(); Sfx.decode(files[theme][n]).then(function (b) { if (mine === asked) bank[n] = b; }, function () { /* that one is stood in for */ }).then(function () { setTimeout(next, 15); });
    })();
    return id;
  }
  function end() { asked++; fade(.35); id = null; bank = {}; last = null; }

  function fade(over, to) {
    if (!now) return; var t = now.ctx.currentTime, g = now.g.gain; g.cancelScheduledValues(t); g.setTargetAtTime(to || 0, t, over);
    if (!to) { try { now.src.stop(t + over * 7); } catch (e) { /* over already */ } now = null; }
  }
  function say(name, kind, gain, wait) {
    var bus = Sfx.bus(), b = bank[name]; if (!bus || !b) return false; fade(kind === "wrong" ? .02 : .07);
    var c = bus.ctx, src = c.createBufferSource(), g = c.createGain(), v = GAIN * Sfx.volume * (gain || 1); src.buffer = b; g.gain.value = v; src.connect(g); g.connect(bus.hold); src.start(c.currentTime + .004);
    now = { ctx: c, src: src, g: g, v: v, kind: kind, name: name }; saidAt = performance.now(); saidFor = wait; if (kind !== "wrong") last = name; return true;
  }
  /** One of these that is ready, and not the one that was heard last from this place. */
  function ready(names, key) {
    var a = names.filter(function (n) { return bank[n]; }); if (!a.length) return null; var b = a.filter(function (n) { return n !== took[key]; }); took[key] = pick(b.length ? b : a); return took[key];
  }

  var Answers = {
    ORDER: ORDER, NAMES: NAMES, draw: draw,
    /** files: {theme: {name: url}}; sounds: every kind's takes, to see what the player has put in place of ours. */
    init: function (map, sounds) { files = map || {}; own = {}; ["hit", "miss", "fall"].forEach(function (k) { own[k] = /user_files\/sounds/.test(((sounds || {})[k] || [""])[0]); }); },
    begin: begin, end: end,
    get theme() { return id; },
    get calm() { return id && CALM[id] || 1; },
    /** A right answer, the n-th in a row. False: nothing was ready (or the player has a sound of his own), somebody else has to say it. */
    right: function (n) {
      if (!id || own.hit) return false; if (!Sfx.volume) return true; n = Math.max(1, Number(n) || 1);
      if (n % 10 === 0) { var t = ready(there(/^tenth_/), "tenth"); return t ? say(t, "tenth", 1, 1200) : false; }
      if (goesOn()) { var k = place % pieces() + 1; if (!bank["right_" + k]) return false; place = k; return say("right_" + k, "right", 1, 600); }
      var step = n % 10, r = null; for (; step >= 1 && !r; step--) r = ready(there(new RegExp("^right_" + step + "[a-z]$")), "right" + step); return r ? say(r, "right", 1, 600) : false; // not unpacked yet: the step before it
    },
    /** A wrong one. held: the shield takes it, so it is heard from behind the shield. */
    wrong: function (held, siege) {
      if (!id || own[siege ? "fall" : "miss"]) return false; if (!Sfx.volume) return true; var songs = there(/^wrong_\d[a-z]$/).length > 0, w = ready(there(songs ? new RegExp("^wrong_\\d" + voice + "$") : /^wrong_\d$/), "wrong"); if (!w) return false;
      if (held) Sfx.play("shield", { delay: .12 }); return say(w, "wrong", held ? .5 : 1, 600);
    },
    /** The next card is up: what still rings lets go, so that nobody has to think against it. A tenth may ring on, softly. */
    settle: function () { if (now) { if (now.kind === "tenth") fade(.7, now.v * .4); else fade(.4); } },
    /** How long the word should wait for the answer just heard, in seconds (0: nothing was said). */
    wait: function () { return performance.now() - saidAt < 250 ? saidFor / 1000 : 0; },
    /** The last right answer, for the halls to give back: its name, and the sound. */
    get last() { return last; }, sound: function (name) { return bank[name] || null; },
    _state: function () { return { theme: id, ready: Object.keys(bank).length, of: Object.keys(files[id] || {}).length, now: now && now.name, kind: now && now.kind, place: place, voice: voice }; },
  };
  window.Answers = Answers;
})();
