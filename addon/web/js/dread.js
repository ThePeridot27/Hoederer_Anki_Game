/* What the empty halls do with a sitting of kanji (D108, D109): how much presses, how a lamp goes out this time, and when
 * something is there. Only decisions are made here; reflection.js shows them, halls.js sounds them.
 *
 * Player: what can happen is listed in here. Don't read it if you want to meet it yourself.
 *
 * The rules it keeps (tests/dread.test.js plays thousands of sittings through it):
 *   It is an ambience. Nothing begins because of an answer: everything comes by the clock, also while a card is being thought
 *   about, and never in the breath after a miss. A miss lets that word's own lamp go out, and that is all it does by itself.
 *   How much there is follows, loosely, where one stands (words never met, dark stretches), how long the sitting has lasted,
 *   how it has been going over the last dozen cards, how many evenings there have been, and how far the story is.
 *   Two layers. TRACES are small and deniable, a few in nearly every sitting. MOMENTS are strong and seldom.
 *   It grows over weeks: `from` is how deep one must be for a thing to come at all, so new ones go on turning up.
 *   A right answer makes it let go at once. It comes back by itself, slowly.
 *
 * What it is meant to be, all of it: somebody has moved in. He is somewhere in the halls (`far`), comes nearer as long as he
 * isn't disturbed, lives behind doors whose words are gone, and stops when one looks up.
 */
(function (root) {
  "use strict";
  // from: how deep (0 to 1) · days: before it may come again · needs: hall (a door beside the card), dark or lit (the lamps
  // around it), pane (a door with a pane near by), read (the card has been answered), think (it hasn't), typed (something was
  // typed before) · shy: a key ends it, so it waits until the hands rest · moves: the picture itself moves · calm: also with "Reduced" · w: how often, among the others
  var TRACES = {
    come: { from: 0, days: 0, hall: 1, dark: 1, calm: 1, w: 10 }, by: { from: .22, days: 1, hall: 1, dark: 1, w: 5 }, away: { from: .12, days: 1, hall: 1, dark: 1, calm: 1, w: 3 }, stay: { from: .30, days: 1, hall: 1, dark: 1, w: 5 },
    two: { from: 0, days: 1, hall: 1, lit: 1, calm: 1, w: 2 }, dusk: { from: .08, days: 1, hall: 1, lit: 1, calm: 1, w: 2 }, sway: { from: .10, days: 1, hall: 1, moves: 1, calm: 1, w: 2 }, blank: { from: .16, days: 2, hall: 1, pane: 1, calm: 1, w: 1.5 },
    lit: { from: .05, days: 1, hall: 1, pane: 1, calm: 1, shy: 1, w: 3 }, crosses: { from: .20, days: 1, hall: 1, pane: 1, shy: 1, w: 3 }, frost: { from: .34, days: 3, hall: 1, own: 1, w: 2 }, glimpse: { from: .28, days: 4, hall: 1, dark: 1, shy: 1, w: 2.5 }, mirror: { from: .42, days: 3, hall: 1, dark: 1, shy: 1, w: 2 },
    prints: { from: .26, days: 3, hall: 1, w: 2 }, coat: { from: .48, days: 4, hall: 1, dark: 1, w: 2 }, crossing: { from: .14, days: 2, hall: 1, w: 2 },
    behind: { from: 0, days: 0, think: 1, shy: 1, w: 4 }, latch: { from: 0, days: 0, calm: 1, w: 2.5 }, home: { from: .10, days: 0, w: 3 }, tune: { from: .15, days: 1, w: 2.5 }, mutter: { from: .32, days: 1, think: 1, shy: 1, w: 2.5 }, echo: { from: .06, days: 1, note: 1, w: 2 }, taps: { from: .24, days: 2, typed: 1, w: 2 }, sough: { from: .52, days: 4, w: 1.5 }, mute: { from: 0, days: 1, calm: 1, w: 1.5 }
  };
  // cost: of the sitting's allowance (3: only on some evenings, and only one) · u: how much must press already
  var MOMENTS = {
    ink: { cost: 1, from: 0, u: .15, days: 2 }, turn: { cost: 1, from: 0, u: .20, days: 2, moves: 1 }, gutter: { cost: 1, from: 0, u: .22, days: 2 }, silence: { cost: 1, from: 0, u: .22, days: 3 }, pass: { cost: 1, from: .10, u: .25, days: 3, moves: 1 }, doors: { cost: 1, from: .10, u: .20, days: 3, read: 1 },
    shade: { cost: 2, from: .10, u: .28, days: 5 }, long: { cost: 2, from: .10, u: .28, days: 4, moves: 1 }, breath: { cost: 2, from: .15, u: .30, days: 5, moves: 1 }, hum: { cost: 2, from: .20, u: .28, days: 7 }, repeats: { cost: 2, from: .36, u: .28, days: 8, read: 1, voice: 1 }, rooms: { cost: 2, from: .55, u: .32, days: 7 },
    figure: { cost: 3, from: .20, u: .28, days: 6, next: 1 }, knock: { cost: 3, from: .20, u: .28, days: 8, pane: 1 }, name: { cost: 3, from: .30, u: .28, days: 11, read: 1 }, walkup: { cost: 3, from: .45, u: .30, days: 9 }
  };
  // how a lamp goes: its own word's, and no other
  var FAILS = [["snap", 0], ["gutter", 0], ["brown", 0], ["try", 0], ["late", .12]];
  var CEILING = .88, BREATH = 2.5, THERE = 75, APART = 22; // seconds: after a miss, in which nothing begins; after which nobody seems to be at the desk; between two things at least

  function make(o) { // o: {horror, tier, depth, day, seen: {id: day}, door(), still, remember(id), random}
    var R = o.random || Math.random, D = { value: 0, streak: 0, far: 0 }, seen = Object.assign({}, o.seen), depth = Math.max(0, Math.min(1, o.depth || 0)), going = .6, start = null, last = null, missedAt = -99, before = null, fails = [], arc = null, done = {}, kin = null, awake = 0, others = 0, latest = -99, waits = null;
    var full = o.horror === "full", half = o.horror === "reduced", most = full ? CEILING : half ? .35 : 0, dark = .3;
    var night = R() < .10 + .08 * depth, still = !night && R() < .10, spent = 0, strong = false; // on few evenings a strong one may come; on some almost nothing does
    var nextTrace = 25 + R() * 60, nextMoment = 150 + R() * 260; D.far = 10 - 3 * depth;
    D.value = Math.min(most, base(0) * .5);

    /** How much there is to feel here and now, before any relief. */
    function base(t) { var m = start == null ? 0 : (t - start) / 60; return Math.min(most, .07 + .16 * depth + .15 * dark + .16 * Math.min(1, m / 25) + .05 * (o.tier || 0) + .36 * (1 - going) * Math.min(1, (m + 2) / 12)); }
    function keep() { before = { value: D.value, streak: D.streak, going: going, arc: arc && Object.assign({}, arc) }; }
    function begin(t) { if (start == null) { start = last = t; nextTrace += t; nextMoment += t; } }
    function pick(list, of) {
      var w = list.map(function (k) { var d = seen[k] == null ? 9 : o.day - seen[k]; return (of[k].w || (of[k].cost > 2 ? 4 : 1)) * (seen[k] == null ? 1.8 : Math.min(1, .35 + d / 6)); }), sum = w.reduce(function (a, b) { return a + b; }, 0), x = R() * sum, i = 0;
      while (i < list.length - 1 && (x -= w[i]) > 0) i++; return list[i];
    }
    function may(m, k, c, of) { return depth >= m.from && !(done[k] > last) && !(o.still && m.moves) && (seen[k] == null || o.day - seen[k] >= m.days) && !(m.pane && !c.pane) && !(m.own && !c.own) && !(m.dark && !(c.dark > .55)) && !(m.lit && !(c.dark < .6)) && !(m.read && c.asks) && !(m.think && !c.asks) && !(m.typed && !c.typed) && !(m.note && !c.note) && !(m.voice && !c.voice) && !(m.shy && c.idle < 1.2) && !(c.mute && of === TRACES && !m.hall); }

    /** Once a second. c: {idle: seconds since a key or the mouse, asks: the card waits for its answer, dark: 0 to 1, pane, own,
     *  typed, note, voice: what there is to work with, mute: nothing can be heard, busy: something is going on already}. Says what begins now. */
    D.tick = function (t, c) {
      begin(t); var dt = Math.min(5, Math.max(0, t - last)); last = t; if (c.dark != null) dark = c.dark;
      var to = base(t); D.value += (to - D.value) * (1 - Math.exp(-dt / (to > D.value ? 42 : 9))); if (!most) D.value = 0;
      if (c.idle > THERE) { nextTrace += dt; nextMoment += dt; return null; } // nobody there: it waits
      awake += dt; D.far = Math.max(1.5, D.far - dt / 60 * (.30 + .8 * to));
      if (!most || c.busy || t - latest < APART) return null;
      var hall = typeof o.door === "function" ? o.door() : o.door !== false;
      if (t - missedAt < BREATH && (t >= nextTrace || t >= nextMoment)) { var wait = BREATH + 1 + R() * 9; if (t >= nextTrace) nextTrace = t + wait; if (t >= nextMoment) nextMoment = t + wait; return null; } // never as if it were the answer's doing
      if (full && t >= nextMoment) {
        var left = (still ? 0 : 1 + (depth > .5 ? 1 : 0)) + Math.min(3, Math.floor(awake / 600)) + (night ? 2 : 0) - spent;
        var can = hall && !arc ? Object.keys(MOMENTS).filter(function (k) { var m = MOMENTS[k]; return may(m, k, c) && to >= m.u && m.cost <= left - (night && !strong && m.cost < 3 ? 3 : 0) && (m.cost < 3 || (night && !strong)); }) : [];
        nextMoment = t + (can.length ? 230 + R() * 420 : 40 + R() * 60); var got = can.length && pick(can, MOMENTS); if (got && MOMENTS[got].next) { waits = got; return null; } if (got) return { kind: "moment", id: got };
      }
      if (t >= nextTrace) {
        var can2 = Object.keys(TRACES).filter(function (k) { var m = TRACES[k]; return (full || m.calm) && (hall || !m.hall) && may(m, k, c, TRACES) && k !== kin; });
        nextTrace = t + (can2.length ? gap(to) : 8 + R() * 14); if (can2.length) { var id = pick(can2, TRACES); return { kind: "trace", id: id, far: D.far, side: R() < .5 ? -1 : 1, depth: depth, n: R() }; }
      }
      return null;
    };
    function gap(u) { return Math.max(26, (225 - 105 * Math.min(1, u * 1.35) - 70 * depth) * (still ? 1.7 : 1) * (half ? 1.9 : 1) * (.45 - .62 * Math.log(1 - .92 * R()))); }

    /** A reading was right. streak: how many in a row now. */
    D.right = function (streak, t) {
      begin(t); keep(); var was = D.value; D.streak = streak; going += (1 - going) * .12; D.value *= .66 - .02 * Math.min(8, streak); if (D.value < .02) D.value = 0;
      if (streak % 10 === 0) D.far = Math.min(10, D.far + 4);
      var out = { relief: was, reach: streak % 10 === 0 ? 99 : Math.min(7, 1 + Math.floor((streak + 1) / 2)), run: streak > 0 && streak % 10 === 0, eased: was > .35 };
      if (arc) { arc.far += 1; if (arc.far > 6) { arc = null; out.eased = true; } } return out;
    };
    /** It was wrong, or not known: how its lamp goes. o: {guess: something was typed, card}. Nothing else hangs on it: over a
     *  dozen cards it weighs a little, and not knowing weighs less than a wrong guess. */
    D.miss = function (q, t) {
      begin(t); keep(); D.streak = 0; missedAt = t; going += ((q.guess ? 0 : .35) - going) * .12;
      var can = FAILS.filter(function (f) { return D.value >= f[1] && fails.indexOf(f[0]) < 0; }), how = o.horror === "off" ? "snap" : can[Math.floor(R() * can.length)][0]; fails.push(how); if (fails.length > 3) fails.shift();
      return { how: how };
    };
    /** The next card is on its way. Says whether its place is another one than usual, and whether somebody stands in it now. */
    D.next = function (t) {
      begin(t); var out = {};
      if (arc) { arc.cards++; if (R() < .55) arc.far--; if (arc.far < 1) arc.far = 1; if (arc.cards > 10) arc = null; }
      else if (waits && t - missedAt > BREATH && t - latest > APART && (typeof o.door === "function" ? o.door() : o.door !== false)) { out.moment = waits; waits = null; } // seen first when another card comes
      if (full && depth >= .15 && others < 2 && awake > 90 && R() < .014 + .022 * depth) { others++; out.other = true; }
      return out;
    };
    /** It really began to be noticed (what a quick Enter cut off before that costs nothing). */
    D.began = function (id, t) {
      var m = MOMENTS[id]; latest = t; done[id] = 1e9; seen[id] = o.day; if (o.remember) o.remember(id);
      if (m) { spent += m.cost; if (m.cost > 2) strong = true; D.far = Math.min(10, D.far + 4); nextTrace = Math.max(nextTrace, t + 70 + R() * 60); if (id === "figure") arc = { far: 5, cards: 0 }; }
      else { kin = id; done[id] = TRACES[id] && !TRACES[id].days ? t + 420 : 1e9; } // the commonest may come again in a long sitting, never soon
    };
    D.undo = function () { if (before) { D.value = before.value; D.streak = before.streak; going = before.going; arc = before.arc; before = null; missedAt = -99; } };
    Object.defineProperty(D, "arc", { get: function () { return arc ? arc.far : 0; } }); D._spent = function () { return spent; }; D._base = base; D._soon = function () { nextTrace = nextMoment = 0; };
    return D;
  }
  root.Dread = { make: make, TRACES: TRACES, MOMENTS: MOMENTS, FAILS: FAILS, CEILING: CEILING, BREATH: BREATH };
})(typeof window !== "undefined" ? window : globalThis);
