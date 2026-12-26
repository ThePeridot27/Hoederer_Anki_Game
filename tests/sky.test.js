/* One sky for the whole game (D101): the sun, the moon and the stars stand where they really stand, and every sign that
 * Dagmar reads for the road has a weather. Run: node tests/sky.test.js */
"use strict";
const fs = require("fs"), path = require("path"), assert = require("assert");
global.window = {}; const root = path.join(__dirname, "..");
require(path.join(root, "addon/web/js/sky.js")); const Sky = window.Sky; let n = 0;
const near = (a, b, t, m) => { n++; assert(Math.abs(a - b) <= t, `${m}: ${a} is not ${b} ± ${t}`); }, ok = (v, m) => { n++; assert(v, m); };
const at = (...a) => new Date(Date.UTC(...a));
// Celje, 25 December 2026 (almanac): up at 7:42, highest at about 12:00, down at 16:14 (UTC + 1)
const rise = (d, dir) => { let p = Sky.sun(d).alt; for (let i = 1; i < 1440; i++) { const t = new Date(d.getTime() + i * 60000), a = Sky.sun(t).alt; if (dir > 0 ? p < -.83 && a >= -.83 : p > -.83 && a <= -.83) return (t - d) / 60000; p = a; } };
near(rise(at(2026, 11, 25), 1), 6 * 60 + 42, 6, "sunrise"); near(rise(at(2026, 11, 25), -1), 15 * 60 + 15, 6, "sunset");
near(Sky.sun(at(2026, 11, 25, 11, 0)).alt, 20.3, .6, "the sun at noon in winter"); near(Sky.sun(at(2026, 5, 21, 11, 0)).alt, 67.1, .6, "the sun at noon in summer"); near(Sky.sun(at(2026, 11, 25, 11, 0)).az, 180, 3, "the sun stands in the south");
// full moon 24 December 2026 1:28 UTC, new moon 9 December 0:52 UTC
ok(Sky.moon(at(2026, 11, 24, 1, 28)).lit > .995, "full moon"); ok(Sky.moon(at(2026, 11, 9, 0, 52)).lit < .005, "new moon"); near(Sky.moon(at(2026, 11, 17, 6)).age, .27, .03, "the moon grows");
// Orion's belt stands in the south late on a winter evening
const stars = Sky.stars(at(2026, 11, 25, 22, 10)), belt = stars.filter(s => s.az > 172 && s.az < 188 && s.alt > 40 && s.alt < 46); ok(belt.length >= 3, "Orion in the south");
// the light: never black, never burnt out, never broken, at any hour in any weather
const src = fs.readFileSync(path.join(root, "addon/hoederer/stores.py"), "utf8"), block = src.slice(src.indexOf("\nSIGNS"), src.indexOf("\n}", src.indexOf("\nSIGNS"))), signs = [...block.matchAll(/^    "(\w+)":/gm)].map(m => m[1]);
ok(new Set(signs).size >= 5, "the road's signs are found in stores.py"); for (const s of new Set(signs)) ok(Sky.SIGNS[s], "no weather for the sign " + s);
for (const s of Object.keys(Sky.NAMES)) for (let h = 0; h < 24; h += .5) {
  const d = at(2026, 11, 25, 0, h * 60), w = Sky.weather(s, d), L = Sky.light(d, w); for (const k of ["sky", "zenith", "horizon", "side"]) for (const v of L[k]) ok(Number.isFinite(v) && v > .001 && v < 1.6, `${s} at ${h}: ${k} is ${v}`);
  for (const k of ["glow", "sunl", "moonl"]) for (const v of L[k]) ok(Number.isFinite(v) && v >= 0 && v < 2, `${s} at ${h}: ${k} is ${v}`); ok(L.exposure > .5 && L.exposure < 2 && L.flame > .1, "exposure");
}
// no jumps: a minute never changes the light by more than a little
for (const s of ["frost", "cloud", "snow", "mist", "thaw"]) { let p = null; for (let m = 0; m < 1440; m++) { const d = at(2026, 11, 25, 0, m), L = Sky.light(d, Sky.weather(s, at(2026, 11, 25))), v = L.sky.concat(L.glow, L.sunl, L.zenith, L.horizon); if (p) v.forEach((x, i) => { if (Math.abs(x - p[i]) > .05) throw new Error(`${s}: the light jumps at minute ${m} (${i}: ${p[i]} to ${x})`); }); p = v; } n++; }
// the day (D107): every weather has a side the light comes from, and morning, noon and afternoon are not the same picture
const lum = c => c[0] * .2126 + c[1] * .7152 + c[2] * .0722, five = ["frost", "cloud", "snow", "mist", "thaw"], day = h => at(2026, 11, 25, Math.floor(h - 1), Math.round(h % 1 * 60));
for (const s of five) {
  const [a, b, c] = [8.5, 12.1, 15.2].map(h => Sky.light(day(h), Sky.weather(s, day(h), true))); for (const L of [a, b, c]) ok((lum(L.glow) + lum(L.sunl)) / lum(L.sky) > .8, s + " by day comes from everywhere");
  ok(a.west < .05 && c.west > .95 && b.west > .2 && b.west < .8, "the bright side goes from east to west"); ok(a.glow[2] / a.glow[0] < b.glow[2] / b.glow[0] - .05 && c.glow[2] / c.glow[0] < b.glow[2] / b.glow[0] - .05, s + ": a low sun is warmer than noon"); ok(Math.abs(a.near[2] / a.near[0] - c.near[2] / c.near[0]) > .01, s + ": rose in the morning, amber in the afternoon");
}
for (const s of ["cloud", "mist", "thaw"]) { const opens = []; for (let d = 1; d < 29; d++) for (let h = 8; h < 16; h += .25) opens.push(Sky.weather(s, at(2026, 11, d, 0, h * 60)).open); ok(Math.max(...opens) > .9 && Math.min(...opens) < .1, "the " + s + " opens and closes"); ok(Sky.weather(s, day(10), true).open === Sky.weather(s, day(14), true).open, "in a scene the sky stays as it is"); }
// the night knows nothing of all that: the numbers are those of before (v0.23.0)
const PINS = {
  frost: [[0.02562, 0.03528, 0.07896, 0.02051, 0.03817, 0.10642, 0.09673, 0.11282, 0.18573, 0.40562, 0.1951, 0.15801, 0.95611, 1.25908], [0.01582, 0.02318, 0.04344, 0.00507, 0.0098, 0.02281, 0.00911, 0.01595, 0.03156, 0.00965, 0.01648, 0.0316, 1, 1.45], [0.01427, 0.01992, 0.04455, 0.0105, 0.01931, 0.05351, 0.04068, 0.05197, 0.09571, 0.15308, 0.08722, 0.09093, 0.98997, 1.38323]],
  cloud: [[0.05487, 0.07316, 0.11306, 0.0464, 0.06287, 0.10478, 0.08692, 0.10865, 0.15452, 0.14551, 0.12799, 0.15079, 0.95611, 1.25908], [0.01657, 0.02253, 0.03542, 0.00632, 0.00857, 0.01428, 0.01184, 0.01481, 0.02106, 0.01321, 0.01598, 0.02201, 1, 1.45], [0.02757, 0.03682, 0.05699, 0.02134, 0.02891, 0.04818, 0.03997, 0.04996, 0.07105, 0.06206, 0.05849, 0.07199, 0.98997, 1.38323]],
  snow: [[0.05487, 0.07316, 0.11306, 0.0464, 0.06287, 0.10478, 0.08692, 0.10865, 0.15452, 0.14551, 0.12799, 0.15079, 0.95611, 1.25908], [0.01657, 0.02253, 0.03542, 0.00632, 0.00857, 0.01428, 0.01184, 0.01481, 0.02106, 0.01321, 0.01598, 0.02201, 1, 1.45], [0.02757, 0.03682, 0.05699, 0.02134, 0.02891, 0.04818, 0.03997, 0.04996, 0.07105, 0.06206, 0.05849, 0.07199, 0.98997, 1.38323]],
  mist: [[0.04634, 0.06211, 0.10312, 0.03885, 0.05567, 0.10526, 0.08978, 0.10986, 0.16362, 0.22138, 0.14757, 0.1529, 0.95611, 1.25908], [0.01635, 0.02272, 0.03776, 0.00596, 0.00893, 0.01677, 0.01105, 0.01514, 0.02412, 0.01217, 0.01612, 0.02481, 1, 1.45], [0.02369, 0.03189, 0.05336, 0.01818, 0.02611, 0.04974, 0.04018, 0.05054, 0.07824, 0.08861, 0.06687, 0.07751, 0.98997, 1.38323]],
  thaw: [[0.05304, 0.07079, 0.11093, 0.03672, 0.05029, 0.08601, 0.07528, 0.09366, 0.13457, 0.16177, 0.13219, 0.15125, 0.95611, 1.25908], [0.01652, 0.02257, 0.03592, 0.00514, 0.00712, 0.01221, 0.01004, 0.01279, 0.01867, 0.01299, 0.01601, 0.02261, 1, 1.45], [0.02674, 0.03576, 0.05621, 0.01694, 0.02322, 0.03979, 0.03441, 0.04307, 0.06243, 0.06775, 0.06029, 0.07317, 0.98997, 1.38323]],
  white: [[0.05487, 0.07316, 0.11306, 0.0464, 0.06287, 0.10478, 0.08692, 0.10865, 0.15452, 0.14551, 0.12799, 0.15079, 0.95611, 1.25908], [0.01657, 0.02253, 0.03542, 0.00632, 0.00857, 0.01428, 0.01184, 0.01481, 0.02106, 0.01321, 0.01598, 0.02201, 1, 1.45], [0.02757, 0.03682, 0.05699, 0.02134, 0.02891, 0.04818, 0.03997, 0.04996, 0.07105, 0.06206, 0.05849, 0.07199, 0.98997, 1.38323]]
};
for (const s of [...five, "white"]) PINS[s].forEach((p, i) => { const [d, h] = [[25, 16], [25, 22.4], [5, 5.4]][i], t = at(2026, 11, d, Math.floor(h), Math.round(h % 1 * 60)), L = Sky.light(t, Sky.weather(s, t)), v = [...L.sky, ...L.zenith, ...L.horizon, ...L.side, L.flame, L.exposure]; ok(L.sun.alt < -5, "night"); v.forEach((x, k) => near(x, p[k], 2e-5, `${s} at night (${i}, ${k})`)); ok(L.haze === 1 && L.lamps === 0 && L.patch === 0 && L.rooms === 1 && L.near === L.horizon && L.bulk[0] === .7 && L.bulk[1] === .6, "nothing of the day is left at night"); });
ok(Sky.winter(new Date(2027, 0, 20)) === 1 && Sky.winter(new Date(2027, 5, 20)) === 0, "winter lies from December to February");
console.log(n + " checks of the sky passed");
