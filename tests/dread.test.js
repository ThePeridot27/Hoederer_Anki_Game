/* The halls behind the Siege and the watch (D108, D109): small things in nearly every sitting, strong ones seldom, none of them
 * ever hanging on an answer, more of them over the weeks, and always relief on a right answer. Plays many sittings through
 * js/dread.js, second by second. Run: node tests/dread.test.js */
"use strict";
const path = require("path"), assert = require("assert"); global.window = {}; require(path.join(__dirname, "..", "addon/web/js/dread.js")); const { make, MOMENTS, TRACES, BREATH } = window.Dread; let n = 0;
const ok = (v, m) => { n++; assert(v, m); }, mean = a => a.length ? a.reduce((x, y) => x + y, 0) / a.length : 0;
function rng(s) { return () => { s = (s * 1664525 + 1013904223) >>> 0; s ^= s >>> 13; return (s >>> 0) / 4294967296; }; }
/** One sitting: so many cards, so often right, seconds to think and to read, how dark it is around. */
function sit(o) {
  const R = o.R, seen = o.seen || {}, out = { all: [], moments: [], traces: [], fails: [], values: [], base: [], sinceMiss: [], misses: [] };
  const d = make({ horror: o.horror || "full", tier: o.tier || 0, depth: o.depth == null ? .4 : o.depth, day: o.day || 0, seen, door: o.door !== false, still: !!o.still, remember: id => { seen[id] = o.day || 0; }, random: R });
  let t = 1000, streak = 0, busy = 0; const t0 = t, dark = o.dark == null ? null : o.dark;
  const come = (e, asks) => { if (!e) return; d.began(e.id, t); busy = t + (e.kind === "moment" ? 14 : 7); const x = { id: e.id, kind: e.kind, t: t - t0, asks }; out.all.push(x); out[e.kind + "s"].push(x); };
  for (let i = 0; i < o.cards; i++) {
    const far = dark == null ? R() : dark, ctx = asks => ({ idle: o.idle || R() * 6, asks, dark: far, pane: R() < .7, own: R() < .5, typed: i > 0, note: streak > 0, voice: true, busy: t < busy });
    const nx = d.next(t); if (nx.moment) come({ kind: "moment", id: nx.moment }, true); if (nx.other) out.others = (out.others || 0) + 1;
    for (let s = Math.round((o.sec || 9) * (.5 + R())); s > 0; s--) { t++; come(d.tick(t, ctx(true)), true); }
    if (R() < o.right) { const v = d.value, r = d.right(++streak, t); ok(d.value <= v, "a right answer never adds dread"); ok(r.reach >= 1, "a right answer always lights something"); }
    else { streak = 0; const v = d.value, r = d.miss({ guess: R() < .5, card: i }, t); ok(d.value === v, "a miss moves nothing at once"); ok(!("moment" in r), "a miss brings nothing"); out.fails.push(r.how); out.misses.push(t - t0); }
    for (let s = Math.round((o.read || 4) * (.5 + R())); s > 0; s--) { t++; come(d.tick(t, ctx(false)), false); }
    out.values.push(d.value); out.base.push(d._base(t)); if (d.value > .88) ok(false, "there is a ceiling");
  }
  out.min = (t - t0) / 60; out.strong = out.moments.filter(m => MOMENTS[m.id].cost > 2).length; return out;
}

// five weeks of evenings, sixty cards each, two thirds of them missed (the Siege): again and again, deeper every day
const weeks = [[], [], [], [], []], kinds = new Set(), first = {}, gaps = []; let near = 0, all = 0, soon = 0, awake = 0;
for (let run = 0; run < 120; run++) {
  const R = rng(run * 7919 + 3), seen = {};
  for (let day = 0; day < 35; day++) {
    const s = sit({ R, day, seen, depth: .3 + .6 * day / 35, cards: 60, right: .35 }); weeks[Math.floor(day / 7)].push(s); s.all.forEach(e => { kinds.add(e.id); (first[e.id] = first[e.id] || []).push(day); });
    ok(s.strong <= 1, "never two strong ones in a sitting"); for (let i = 1; i < s.all.length; i++) gaps.push(s.all[i].t - s.all[i - 1].t);
    const ids = s.all.map(e => e.id).filter(id => MOMENTS[id] || TRACES[id].days); ok(new Set(ids).size === ids.length, "nothing but the commonest comes twice in a sitting");
    for (let i = 3; i < s.fails.length; i++) ok(!s.fails.slice(i - 3, i).includes(s.fails[i]), "a lamp never goes the same way twice within four misses");
    // does anything follow a miss more than it follows nothing? The seconds after misses are a share of the evening; so must be what begins in them
    s.all.forEach(e => { all++; const m = s.misses.filter(x => x < e.t).pop(); if (m != null && e.t - m < BREATH) near++; if (m != null && e.t - m >= BREATH && e.t - m < 9) soon++; });
    for (let x = 0; x < s.min * 60; x++) { awake++; } s.misses.forEach(() => {}); s._share = s.misses.length * 6.5 / (s.min * 60);
  }
}
const flat = weeks.flat(), per = (k, w) => mean((w == null ? flat : weeks[w]).map(s => k === "strong" ? s.strong : s[k].length));
ok(near === 0, "nothing begins in the breath after a miss: " + near);
const shareSoon = soon / all, shareTime = mean(flat.map(s => s._share)); ok(shareSoon < shareTime * 1.25, "and no more after it than at any other time: " + shareSoon.toFixed(2) + " against " + shareTime.toFixed(2));
ok(per("traces") > 4 && per("traces") < 14, "small things: a few in a sitting: " + per("traces")); ok(mean(flat.map(s => s.traces.length > 0 ? 1 : 0)) > .97, "in nearly every one"); ok(per("traces", 4) > per("traces", 0) * 1.1, "more of them in the fifth week than in the first: " + per("traces", 0).toFixed(1) + " → " + per("traces", 4).toFixed(1));
ok(per("moments") > .5 && per("moments") < 2.2, "larger ones: about one: " + per("moments")); ok(per("strong") > .07 && per("strong") < .22, "the strong ones on one evening in ten or so: " + per("strong"));
ok(Math.min(...gaps) >= 8, "never at once: " + Math.min(...gaps)); ok(kinds.size === Object.keys(MOMENTS).length + Object.keys(TRACES).length, "all of them can happen: " + kinds.size);
const late = Object.keys(first).filter(k => Math.min(...first[k]) >= 7); ok(late.length >= 4, "some are first met after a week or later: " + late.length);
const asks = flat.flatMap(s => s.traces); ok(mean(asks.map(e => e.asks ? 1 : 0)) > .5, "most of the small ones come while a card is being thought about");

// how it depends on where one is, how long it has been, how it goes, how far the story is: loosely
const play = (o, k) => Array.from({ length: 150 }, (_, r) => sit(Object.assign({ R: rng(r * 31 + 5) }, o))).map(k), T = s => s.all.length;
const goes = play({ cards: 50, right: .92 }, s => s), bad = play({ cards: 50, right: .25 }, s => s), pace = l => mean(l.map(T)) / mean(l.map(s => s.min));
ok(mean(goes.map(T)) > 2, "also on a good evening something is there: " + mean(goes.map(T))); ok(pace(bad) > pace(goes) && pace(bad) < pace(goes) * 1.8, "a bad one has somewhat more, not much: " + (pace(bad) / pace(goes)).toFixed(2));
ok(mean(goes.map(s => mean(s.values))) < .12, "right answers keep the hall one's own: " + mean(goes.map(s => mean(s.values)))); const b = mean(bad.map(s => mean(s.values.slice(15)))); ok(b > .2 && b < .7, "a bad day is dark, not black: " + b);
ok(mean(play({ cards: 50, right: .6, dark: 1 }, T)) > mean(play({ cards: 50, right: .6, dark: 0 }, T)), "a dark stretch has more of it than a lit one"); ok(mean(play({ cards: 50, right: .6, depth: .9 }, T)) > mean(play({ cards: 50, right: .6, depth: .1 }, T)), "and a late evening in the story more than an early one");
const long = play({ cards: 160, right: .6 }, s => s), half = mean(long.map(s => s.all.filter(e => e.t < s.min * 30).length)), rest = mean(long.map(T)) - half; ok(rest > half, "the longer the sitting, the more: " + half.toFixed(1) + " then " + rest.toFixed(1));
// thinking for long: it comes back by itself, and nobody at the desk stops it
const th = make({ horror: "full", depth: .5, day: 0, door: true, random: rng(4) }); th.right(1, 0); for (let i = 1; i < 5; i++) th.right(i + 1, i); const low = th.value; for (let i = 5; i < 90; i++) th.tick(i, { idle: 5, asks: true, dark: .8, busy: true }); ok(th.value > low + .1, "it comes back while one thinks: " + low + " " + th.value);
let away = 0; const gone = make({ horror: "full", depth: 1, day: 0, door: true, random: rng(8) }); for (let i = 0; i < 4000; i++) if (gone.tick(i, { idle: 300, asks: true, dark: 1, pane: true })) away++; ok(away === 0, "and to an empty chair nothing comes");
// it lets go
const u = make({ horror: "full", depth: .8, day: 0, door: true, random: rng(9) }); for (let i = 0; i < 1500; i += 5) { u.tick(i, { idle: 1, asks: true, dark: 1, busy: true }); if (i % 25 === 0) u.miss({ guess: true, card: i }, i); } const deep = u.value; for (let i = 0; i < 4; i++) u.right(i + 1, 1500 + i); ok(deep > .6 && u.value < deep * .25, "four right answers clear the hall: " + deep + " " + u.value);
// honesty: over a dozen cards, not knowing weighs less than guessing
const a1 = make({ horror: "full", depth: .4, day: 0, door: true, random: rng(5) }), a2 = make({ horror: "full", depth: .4, day: 0, door: true, random: rng(5) }); for (let i = 0; i < 12; i++) for (const [d, g] of [[a1, false], [a2, true]]) { d.miss({ guess: g, card: i }, i * 60); for (let s = 0; s < 60; s++) d.tick(i * 60 + s, { idle: 1, asks: true, dark: .5, busy: true }); } ok(a1.value < a2.value * .92, "Don't know weighs less than a wrong guess");
const v0 = a1._base(800); a1.miss({ guess: true, card: 99 }, 800); a1.undo(); ok(Math.abs(a1._base(800) - v0) < 1e-12, "an answer taken back takes its weight back");
// the settings
for (let r = 0; r < 60; r++) {
  const s = sit({ R: rng(r), horror: "reduced", cards: 80, right: .2, depth: .9 }); ok(!s.moments.length && Math.max(...s.values) <= .35 && s.traces.every(e => TRACES[e.id].calm) && !s.others, "reduced: only the quietest");
  const z = sit({ R: rng(r), horror: "off", cards: 80, right: .2, depth: .9, tier: 3 }); ok(!z.all.length && !z.others && Math.max(...z.values) === 0 && z.fails.every(f => f === "snap"), "off: a lamp goes out, and that is all");
  const q = make({ horror: "full", depth: .9, day: 0, door: false, random: rng(r) }); for (let i = 0; i < 900; i++) ok(!q.tick(i, { idle: 2, asks: true, dark: 1, mute: true }), "no door and no sound: nothing is spent");
  const w = sit({ R: rng(r), door: false, cards: 80, right: .2, depth: .9 }); ok(!w.moments.length && w.traces.every(e => !TRACES[e.id].hall), "no hall, nothing seen in it"); const c = sit({ R: rng(r), still: true, cards: 60, right: .2, depth: .9 }); ok(c.all.every(e => !(MOMENTS[e.id] || TRACES[e.id]).moves), "reduce motion: nothing that moves the eye");
}
ok(mean(play({ cards: 60, right: .4, horror: "reduced" }, T)) < .6 * mean(play({ cards: 60, right: .4 }, T)), "reduced is clearly less");
// the light runs farther with every right answer in a row, and all the way at every tenth
const L = make({ horror: "off", day: 0, random: rng(1) }), reach = []; for (let i = 1; i <= 20; i++) { const r = L.right(i, i); reach.push(r.reach); ok(r.run === (i % 10 === 0), "every tenth the whole hall"); } ok(reach[0] === 2 && reach[8] > reach[2], "farther each time");
console.log(n + " checks of the halls passed · small ones in a sitting: " + per("traces", 0).toFixed(1) + " in the first week, " + per("traces", 4).toFixed(1) + " in the fifth · larger ones: " + per("moments").toFixed(2) + " · strong ones: one in " + (1 / per("strong")).toFixed(0) + " sittings · of " + mean(flat.map(s => s.min)).toFixed(0) + " minutes");
