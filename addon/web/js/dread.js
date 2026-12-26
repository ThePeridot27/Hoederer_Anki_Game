/* What the empty halls do with a sitting of kanji (D108): how the dread rises and falls, how a lamp goes out this time,
 * and when, seldom, something more happens. Only decisions are made here; reflection.js shows them, halls.js sounds them.
 *
 * Player: what can happen is listed in here. Don't read it if you want to meet it yourself.
 *
 * The rules it keeps (tests/dread.test.js plays thousands of sittings through it):
 *   A miss is small. In the Siege most cards may be missed, and that is honest work: what a miss adds is slow, and less
 *   each time; what a right answer takes away is quick. It has a ceiling, and starts afresh with every sitting.
 *   Nothing ever hangs on a button that says what one didn't know: "Don't know" weighs less than a wrong guess and "Didn't
 *   know the meaning" nothing at all.
 *   What is strong is rare by the clock, not by the count of misses: so many in a sitting, so far apart, not the same one
 *   again for days, and it may as well come with the next card as with the miss. No miss is ever sure to bring something.
 *   The better answer is the richer one: light runs down the hall, farther with every one in a row.
 */
(function (root) {
  "use strict";
  // cost: of the sitting's allowance · from: how much dread it needs · days: before it may come again · at: with a miss, the
  // next card, or both · moves: the picture itself moves, so not with "Reduce motion"
  var MOMENTS = {
    doors: { cost: 1, from: .20, days: 2, at: "miss" }, ink: { cost: 1, from: .15, days: 1, at: "miss" }, turn: { cost: 1, from: .25, days: 1, at: "both", moves: 1 }, gutter: { cost: 1, from: .30, days: 2, at: "both" }, silence: { cost: 1, from: .35, days: 2, at: "next" }, pass: { cost: 1, from: .35, days: 2, at: "both", moves: 1 },
    shade: { cost: 2, from: .40, days: 4, at: "miss" }, long: { cost: 2, from: .40, days: 3, at: "both", moves: 1 }, breath: { cost: 2, from: .45, days: 4, at: "both", moves: 1 }, hum: { cost: 2, from: .45, days: 6, at: "next" },
    figure: { cost: 3, from: .36, days: 5, at: "next" }, knock: { cost: 3, from: .40, days: 7, at: "miss" }, name: { cost: 3, from: .38, days: 9, at: "miss" }
  };
  // how a lamp goes. The last ones only once there is some dread about
  var FAILS = [["snap", 0], ["gutter", 0], ["brown", 0], ["try", 0], ["late", .12], ["pair", .2], ["far", .35]];
  var CEILING = .88, FAR_CARDS = 8, FAR_SECONDS = 110;

  function make(o) { // o: {horror, tier, day, seen: {id: day}, door(): is there a hall to show it in, still: nothing that moves the eye, remember(id), random}
    var R = o.random || Math.random, D = { value: 0, streak: 0 }, seen = {}, start = null, spent = 0, last = null, cards = 0, lastCard = -99, fails = [], missed = {}, before = null, wait = FAR_CARDS, arc = null, strong = false, quiet = R() < .22, night = R() < .15; // some sittings nothing comes at all; and only in few may the strong ones
    Object.keys(o.seen || {}).forEach(function (k) { seen[k] = o.seen[k]; });
    var most = o.horror === "full" ? CEILING : o.horror === "reduced" ? .35 : 0; D.value = Math.min(most, (o.tier || 0) * .05);
    function keep() { before = { value: D.value, streak: D.streak, arc: arc && Object.assign({}, arc) }; }
    function allowance(t) { var m = (t - start) / 60; return (quiet ? 0 : night ? 4 : 2) + Math.min(4, Math.max(0, m - 6) / 6); }
    function moment(at, weight, t) {
      if (o.horror !== "full" || arc || !(typeof o.door === "function" ? o.door() : o.door)) return null; if (cards - lastCard < wait || (last != null && t - last < FAR_SECONDS)) return null;
      if (R() > weight * (.10 + .55 * Math.max(0, D.value - .15))) return null;
      var left = allowance(t) - spent, can = Object.keys(MOMENTS).filter(function (k) { var m = MOMENTS[k]; return !(o.still && m.moves) && (m.at === at || m.at === "both") && m.cost <= left - (night && !strong && m.cost < 3 ? 3 : 0) && D.value >= m.from && (m.cost < 3 || (night && !strong)) && (seen[k] == null || o.day - seen[k] >= m.days); });
      if (!can.length) return null;
      var weights = can.map(function (k) { return (MOMENTS[k].cost > 2 ? 4 : 1) * (seen[k] == null ? 1 : Math.min(1, (o.day - seen[k]) / (MOMENTS[k].days * 3))); }), sum = weights.reduce(function (a, b) { return a + b; }, 0), x = R() * sum, i = 0;
      while (i < can.length - 1 && (x -= weights[i]) > 0) i++;
      return can[i];
    }
    function begin(t) { if (start == null) start = t; cards++; }

    /** A reading was right. streak: how many in a row now. */
    D.right = function (streak, t) {
      begin(t); keep(); var was = D.value; D.streak = streak; D.value *= .66 - .02 * Math.min(8, streak); if (D.value < .02) D.value = 0;
      var out = { relief: was, reach: streak % 10 === 0 ? 99 : Math.min(7, 1 + Math.floor((streak + 1) / 2)), run: streak > 0 && streak % 10 === 0, eased: was > .35 };
      if (arc) { arc.far += 2; arc.cards++; if (arc.far > 6) { arc = null; out.eased = true; } else if (was > .2) out.eased = true; } return out;
    };
    /** It was wrong, or not known. o: {guess: something was typed, card}. */
    D.miss = function (q, t) {
      begin(t); keep(); D.streak = 0; var again = q.card != null && missed[q.card]; missed[q.card] = 1;
      D.value = Math.min(most, D.value + (q.guess ? .15 : .10) * (.5 + .5 * Math.min(1, (t - start) / 600)) * (again ? .5 : 1) * (1 - D.value / (most || 1))); // it gathers over a sitting: the first misses hardly weigh
      var can = FAILS.filter(function (f) { return D.value >= f[1] && fails.indexOf(f[0]) < 0; }), how = o.horror === "off" ? "snap" : can[Math.floor(R() * can.length)][0]; fails.push(how); if (fails.length > 3) fails.shift();
      if (arc) { arc.far -= 1; arc.cards++; if (arc.far < 1) arc.far = 1; if (arc.cards > 12) arc = null; }
      return { how: how, moment: moment("miss", q.guess ? 1 : .6, t) };
    };
    /** The next card is there. */
    D.next = function (t) { if (start == null) start = t; return moment("next", .45, t); };
    /** It really began to be seen (one that a quick Enter cut off before that costs nothing). */
    D.began = function (id, t) {
      var m = MOMENTS[id]; if (!m) return; spent += m.cost; last = t; lastCard = cards; wait = FAR_CARDS + Math.floor(R() * 7) + (m.cost - 1) * 3; seen[id] = o.day; if (m.cost > 2) strong = true; if (id === "figure") arc = { far: 5, cards: 0 }; if (o.remember) o.remember(id);
    };
    D.undo = function () { if (before) { D.value = before.value; D.streak = before.streak; arc = before.arc; before = null; } };
    Object.defineProperty(D, "arc", { get: function () { return arc ? arc.far : 0; } }); D._spent = function () { return spent; };
    return D;
  }
  root.Dread = { make: make, MOMENTS: MOMENTS, FAILS: FAILS, CEILING: CEILING };
})(typeof window !== "undefined" ? window : globalThis);
