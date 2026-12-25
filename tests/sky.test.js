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
for (const s of ["frost", "cloud"]) { let p = null; for (let m = 0; m < 1440; m++) { const d = at(2026, 11, 25, 0, m), L = Sky.light(d, Sky.weather(s, at(2026, 11, 25))), v = L.sky.concat(L.glow, L.sunl, L.zenith, L.horizon); if (p) v.forEach((x, i) => { if (Math.abs(x - p[i]) > .035) throw new Error(`${s}: the light jumps at minute ${m} (${i}: ${p[i]} to ${x})`); }); p = v; } n++; }
ok(Sky.winter(new Date(2027, 0, 20)) === 1 && Sky.winter(new Date(2027, 5, 20)) === 0, "winter lies from December to February");
console.log(n + " checks of the sky passed");
