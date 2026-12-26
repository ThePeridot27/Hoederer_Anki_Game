/* The dread behind the Siege and the watch (D108): it must stay rare, never punish an honest button, always give way to right
 * answers, and leave the richer moments to them. Plays many sittings through js/dread.js. Run: node tests/dread.test.js */
"use strict";
const path = require("path"), assert = require("assert"); global.window = {}; require(path.join(__dirname, "..", "addon/web/js/dread.js")); const { make, MOMENTS } = window.Dread; let n = 0;
const ok = (v, m) => { n++; assert(v, m); };
function rng(s) { return () => { s = (s * 1664525 + 1013904223) >>> 0; s ^= s >>> 13; return (s >>> 0) / 4294967296; }; }
/** One sitting: so many cards, so often right, seconds for each. */
function sit(o) {
  const R = o.R, out = { moments: [], fails: [], top: 0, values: [] }, d = make({ horror: o.horror || "full", tier: o.tier || 0, day: o.day || 0, seen: o.seen || {}, door: o.door !== false, remember: id => { (o.seen = o.seen || {})[id] = o.day || 0; }, random: R }); let t = 0, streak = 0;
  for (let i = 0; i < o.cards; i++) {
    const see = m => { if (m) { d.began(m, t); out.moments.push([m, i, t]); } }; see(d.next(t)); t += o.sec || 9;
    if (R() < o.right) { const v = d.value; const r = d.right(++streak, t); ok(d.value <= v, "a right answer never adds dread"); ok(r.reach >= 1, "a right answer always lights something"); }
    else { streak = 0; const r = d.miss({ guess: R() < .5, card: i }, t); out.fails.push(r.how); if (r.moment) see(r.moment); }
    out.top = Math.max(out.top, d.value); out.values.push(d.value);
  }
  out.end = d.value; return out;
}
const mean = a => a.reduce((x, y) => x + y, 0) / a.length;
// two weeks of the Siege, a sitting of 60 cards a day, most of them missed: again and again
const perDay = [], strong = [], kinds = new Set(), gaps = [], tops = []; let twice = 0;
for (let run = 0; run < 200; run++) {
  const R = rng(run * 7919 + 3), seen = {};
  const strongDays = []; for (let day = 0; day < 14; day++) {
    const s = sit({ R, day, seen, cards: 60, right: .35 }); perDay.push(s.moments.length); tops.push(s.top); s.moments.forEach(m => kinds.add(m[0])); const names = s.moments.map(m => m[0]); if (new Set(names).size < names.length) twice++;
    const big = names.filter(k => MOMENTS[k].cost > 2).length; ok(big <= 1, "never two strong ones in a sitting"); strong.push(big); for (let i = 1; i < s.moments.length; i++) gaps.push(s.moments[i][1] - s.moments[i - 1][1]);
    for (let i = 3; i < s.fails.length; i++) ok(!s.fails.slice(i - 3, i).includes(s.fails[i]), "a lamp never goes the same way twice within four misses"); ok(s.top <= .88, "there is a ceiling");
  }
}
ok(twice === 0, "nothing comes twice in a sitting"); ok(mean(perDay) > .6 && mean(perDay) < 3.2, "a few in a sitting at most: " + mean(perDay)); ok(Math.max(...perDay) <= 6, "never many: " + Math.max(...perDay)); ok(mean(strong) < .35 && mean(strong) > .03, "the strong ones are seldom: " + mean(strong)); ok(Math.min(...gaps) >= 8, "far apart"); ok(kinds.size === Object.keys(MOMENTS).length, "all of them can happen: " + kinds.size);
// how it feels to know the words, and not to
const good = [], bad = []; for (let r = 0; r < 200; r++) { good.push(sit({ R: rng(r + 1), cards: 50, right: .92 })); bad.push(sit({ R: rng(r + 1), cards: 50, right: .25 })); }
ok(mean(good.map(s => mean(s.values))) < .08, "who knows the words has the hall to himself"); ok(mean(good.map(s => s.moments.length)) < .25, "and hardly meets anything"); const b = mean(bad.map(s => mean(s.values.slice(15)))); ok(b > .33 && b < .8, "a bad day is dark, not black: " + b);
const at = (i, j) => mean(bad.map(s => mean(s.values.slice(i, j)))); ok(at(0, 8) < .7 * at(40, 50) && at(0, 8) < .25, "it gathers slowly: " + at(0, 8) + " " + at(40, 50));
ok(mean(bad.map(s => s.moments.length)) <= 3.5, "a bad day doesn't bring more and more: " + mean(bad.map(s => s.moments.length)));
// honesty: not knowing weighs less than guessing, and lifts nothing
const a1 = make({ horror: "full", day: 0, door: true, random: rng(5) }), a2 = make({ horror: "full", day: 0, door: true, random: rng(5) }); for (let i = 0; i < 6; i++) { a1.miss({ guess: false, card: i }, i * 9); a2.miss({ guess: true, card: i }, i * 9); } ok(a1.value < a2.value * .8, "Don't know weighs less than a wrong guess");
const u = make({ horror: "full", day: 0, door: true, random: rng(9) }); u.miss({ guess: true, card: 1 }, 1); const v0 = u.value; u.miss({ guess: true, card: 2 }, 9); u.undo(); ok(u.value === v0, "an answer taken back takes its dread back");
for (let i = 3; i < 30; i++) u.miss({ guess: true, card: i }, i * 9); const dark = u.value; for (let i = 0; i < 4; i++) u.right(i + 1, 400 + i); ok(dark > .7 && u.value < dark * .2, "four right answers clear the hall");
// the setting
for (let r = 0; r < 40; r++) { const s = sit({ R: rng(r), horror: "reduced", cards: 80, right: .2 }); ok(!s.moments.length && s.top <= .35, "reduced: nothing happens, and it stays light"); const z = sit({ R: rng(r), horror: "off", cards: 80, right: .2 }); ok(!z.moments.length && z.top === 0 && z.fails.every(f => f === "snap"), "off: a lamp goes out, and that is all"); const w = sit({ R: rng(r), door: false, cards: 80, right: .2 }); ok(!w.moments.length, "no hall, nothing in it"); }
// the light runs farther with every right answer in a row, and all the way at every tenth
const L = make({ horror: "off", day: 0, random: rng(1) }), reach = []; for (let i = 1; i <= 20; i++) { const r = L.right(i, i); reach.push(r.reach); ok(r.run === (i % 10 === 0), "every tenth the whole hall"); } ok(reach[0] === 2 && reach[8] > reach[2], "farther each time");
console.log(n + " checks of the dread passed · moments in a sitting: " + mean(perDay).toFixed(2) + " · strong ones: one in " + (1 / mean(strong)).toFixed(0) + " sittings");
