/* One sky for the whole game (D101): where the sun, the moon and the stars stand now, what weather it is, and what light
 * that makes. Everything that shows a place asks here, so no two of them can disagree.
 *
 * The clock is the player's own. The weather is the sign Dagmar reads for the road (stores.py, sign_of): one for each day.
 * Story scenes ask for their own hour and weather instead.
 */
(function () {
  "use strict";
  var RAD = Math.PI / 180, LAT = 46.3, LON = 15.5; // Slovenia: only the sun's hours depend on it
  var clamp = function (x, a, b) { return x < a ? a : x > b ? b : x; };
  var mix = function (a, b, t) { return a + (b - a) * t; };
  var smooth = function (a, b, x) { x = clamp((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); };
  var mod = function (a, n) { return ((a % n) + n) % n; };
  function hash(i) { var x = Math.sin(i * 127.1 + 11.7) * 43758.5453; return x - Math.floor(x); }
  function wander(t, s) { var i = Math.floor(t), f = t - i; f = f * f * (3 - 2 * f); return mix(hash(i + s * 57), hash(i + 1 + s * 57), f); } // 0..1, smooth in time

  // ---------- where things stand (low precision is plenty: a third of a degree) ----------
  function days(date) { return date.getTime() / 86400000 - 10957.5; } // since noon, 1 January 2000
  function horizontal(ra, dec, d) { // degrees in; bearing (180 is south) and altitude out
    var sid = 280.46061837 + 360.98564736629 * d + LON, H = (sid - ra) * RAD, D = dec * RAD, L = LAT * RAD;
    var alt = Math.asin(Math.sin(L) * Math.sin(D) + Math.cos(L) * Math.cos(D) * Math.cos(H)), az = Math.atan2(Math.sin(H), Math.cos(H) * Math.sin(L) - Math.tan(D) * Math.cos(L));
    return { az: mod(az / RAD + 180, 360), alt: alt / RAD };
  }
  function equatorial(lon, lat) {
    var e = 23.439 * RAD, l = lon * RAD, b = lat * RAD;
    return { ra: Math.atan2(Math.sin(l) * Math.cos(e) - Math.tan(b) * Math.sin(e), Math.cos(l)) / RAD, dec: Math.asin(Math.sin(b) * Math.cos(e) + Math.cos(b) * Math.sin(e) * Math.sin(l)) / RAD };
  }
  function sunLon(d) { var g = (357.529 + .98560028 * d) * RAD; return 280.459 + .98564736 * d + 1.915 * Math.sin(g) + .020 * Math.sin(2 * g); }
  function sun(date) { var d = days(date), q = equatorial(sunLon(d), 0); return horizontal(q.ra, q.dec, d); }
  function moon(date) {
    var d = days(date), M = (134.963 + 13.064993 * d) * RAD, F = (93.272 + 13.229350 * d) * RAD, D = (297.850 + 12.190749 * d) * RAD;
    var lon = 218.316 + 13.176396 * d + 6.289 * Math.sin(M) + 1.274 * Math.sin(2 * D - M) + .658 * Math.sin(2 * D), lat = 5.128 * Math.sin(F), q = equatorial(lon, lat), h = horizontal(q.ra, q.dec, d);
    var el = mod(lon - sunLon(d), 360); // 0 new, 180 full
    h.age = el / 360; h.lit = (1 - Math.cos(el * RAD)) / 2; return h;
  }
  // The brightest stars a Slovenian sky ever shows towards the south: right ascension (hours), declination, magnitude.
  var STARS = [6.752, -16.716, -1.46, 14.261, 19.182, -.05, 18.616, 38.784, .03, 5.278, 45.998, .08, 5.242, -8.202, .13, 7.655, 5.225, .34, 5.919, 7.407, .45, 19.846, 8.868, .77, 4.599, 16.509, .86, 16.490, -26.432, 1.06, 13.420, -11.161, .98,
    7.755, 28.026, 1.14, 22.961, -29.622, 1.16, 20.690, 45.280, 1.25, 10.139, 11.967, 1.35, 6.977, -28.972, 1.5, 7.577, 31.888, 1.58, 5.419, 6.350, 1.64, 5.438, 28.608, 1.65, 5.604, -1.202, 1.69, 5.679, -1.943, 1.77, 5.533, -.299, 2.23, 5.796, -9.670, 2.09,
    5.585, 9.934, 3.33, 5.591, -5.910, 2.77, 7.140, -26.393, 1.84, 6.378, -17.956, 1.98, 7.402, -29.303, 2.45, 6.629, 16.399, 1.93, 5.992, 44.947, 1.9, 5.995, 37.213, 2.62, 4.950, 33.166, 2.69, 3.791, 24.105, 2.87, 3.819, 24.053, 3.63, 3.748, 24.113, 3.7,
    3.763, 24.368, 3.87, 3.772, 23.948, 4.18, 2.120, 23.463, 2, 1.911, 20.808, 2.64, .727, -17.987, 2.04, 3.038, 4.090, 2.53, 1.162, 35.620, 2.05, .140, 29.090, 2.06, 2.065, 42.330, 2.26, 3.136, 40.956, 2.12, 23.079, 15.205, 2.49, 23.063, 28.083, 2.42,
    .220, 15.184, 2.83, 21.736, 9.875, 2.39, 9.460, -8.659, 1.98, 11.818, 14.572, 2.13, 10.333, 19.842, 2.01, 11.235, 20.524, 2.56, 15.578, 26.715, 2.23, 17.582, 12.560, 2.07, 18.921, -26.297, 2.05, 18.403, -34.385, 1.85, 17.560, -37.104, 1.63,
    16.006, -22.622, 2.32, 16.091, -19.805, 2.62, 5.545, -17.822, 2.58, 5.471, -20.759, 2.84, 7.453, 8.289, 2.89, 5.661, -34.074, 2.65, 5.627, 21.143, 3, 4.478, 15.871, 3.4, 4.330, 15.628, 3.65, 4.477, 19.180, 3.53, 4.831, 6.961, 3.19, 5.408, -2.397, 3.36,
    5.646, -2.600, 3.8, 6.732, 25.131, 2.98, 6.383, 22.514, 2.88, 6.248, 22.507, 3.28, 7.335, 21.982, 3.53];
  function stars(date) {
    var d = days(date), out = [];
    for (var i = 0; i < STARS.length; i += 3) { var h = horizontal(STARS[i] * 15, STARS[i + 1], d); if (h.alt > 12) out.push({ az: h.az, alt: h.alt, mag: STARS[i + 2] }); }
    return out;
  }

  // ---------- the weather ----------
  // Dagmar's five signs, by what they ask a pair to pack. cover: cloud; wind; snow: flakes; mist; wet: thaw.
  var SIGNS = {
    snowshoes: { name: "snow", cover: 1, wind: .42, snow: 1, mist: .16, wet: 0 },
    blankets: { name: "frost", cover: .04, wind: .10, snow: 0, mist: .02, wet: 0 },
    rope: { name: "mist", cover: .72, wind: .05, snow: 0, mist: 1, wet: 0 },
    lantern: { name: "cloud", cover: 1, wind: .36, snow: .05, mist: .08, wet: 0 },
    canvas: { name: "thaw", cover: .94, wind: .72, snow: 0, mist: .22, wet: 1 }
  };
  var BY_NAME = {}; Object.keys(SIGNS).forEach(function (k) { BY_NAME[SIGNS[k].name] = SIGNS[k]; });
  BY_NAME.clear = BY_NAME.frost; BY_NAME.white = { name: "white", cover: 1, wind: 1, snow: 2.2, mist: 1.6, wet: 0 };
  /** The weather now: the day's sign, a little stronger or weaker as the hours pass. open: how far the cloud has opened (by
   * day; Dagmar's sign stays what it is). steady: for the story, whose sky does what the line says and nothing by itself. */
  function weather(sign, date, steady) {
    var w = typeof sign === "object" ? sign : SIGNS[sign] || BY_NAME[sign] || SIGNS.lantern, h = (date ? date.getTime() : 0) / 3600000, k = .72 + .5 * wander(h * 1.7, 3), look = LOOK[w.name];
    return { name: w.name, cover: w.cover, wind: w.wind * (.75 + .5 * wander(h * 2.3, 9)), snow: w.snow * k, mist: w.mist * (.75 + .45 * wander(h * 1.1, 5)), wet: w.wet, open: w.open != null ? w.open : look ? steady ? look.steady : smooth(look.opens[1], look.opens[2], wander(h * look.opens[0], 31)) : 0 };
  }

  // ---------- what a day looks like (D107) ----------
  // An overcast sky is not the same from everywhere: it is brighter where the sun stands behind it, and that side gives a
  // winter day its shape. Two numbers are [closed, open]. All of it is gone before dusk: the night is what KEYS say.
  //   sky    the even light: colour, strength          from   the bright side of the sky: colour, strength
  //   sun    what gets through of the sun itself       zen, hor, side   the sky overhead, low down, on the sun's side
  //   clear  how much of the cloud opens               haze   how much of the mist between here and the hills
  //   flame  what a fire counts for                    lamps  whether somebody lights the lanterns by day
  //   bulk   how heavy the clouds are                  patch  sun and shadow wandering over the hills
  //   air    how much of the sun's colour hangs in the air on its side
  //   rooms  how far eyes open in a room on such a day, so that it doesn't get darker than it was
  //   opens  how often it opens (an hour), from where, up to where           steady   how open it is in a scene
  var LOOK = {
    frost: { sky: [[.74, 1.02, 1.56], .87], from: [[1, .86, .70], .32, .32], sun: [[1, .97, .92], 1.14, 1.14], zen: .96, hor: .92, side: 1.04, clear: 0, haze: .55, flame: 1.4, lamps: 0, bulk: [.70, .60], patch: 0, opens: [1, 0, 1], steady: 1, ex: 1, air: .7, rooms: 1 },
    cloud: { sky: [[.74, .95, 1.27], .47], from: [[1, .90, .76], .92, 1.05], sun: [[1, .88, .70], .20, .95], zen: .40, hor: .60, side: 1.16, clear: .42, haze: .36, flame: 1.9, lamps: .30, bulk: [.34, 1.25], patch: .60, opens: [1.5, .50, .86], steady: .22, ex: 1.10, air: .95, rooms: 1.45 },
    snow: { sky: [[.84, .96, 1.16], .50], from: [[1, .92, .80], .62, .74], sun: [[1, .90, .75], .02, .12], zen: .42, hor: .54, side: .76, clear: .05, haze: .8, flame: 2.5, lamps: .85, bulk: [.50, 1.00], patch: 0, opens: [1.1, .4, .9], steady: .2, ex: 1.10, air: .7, rooms: 1.45 },
    mist: { sky: [[.78, .94, 1.22], .46], from: [[1, .85, .62], 1.15, 1.35], sun: [[1, .82, .56], .30, .75], zen: .48, hor: .56, side: 1.85, clear: .25, haze: .82, flame: 1.9, lamps: .70, bulk: [.62, .75], patch: 0, opens: [.9, .35, .85], steady: .4, ex: 1.06, air: 1, rooms: 1.4 },
    thaw: { sky: [[.72, .95, 1.28], .42], from: [[1, .86, .66], .85, 1.05], sun: [[1, .82, .54], .22, 1.35], zen: .36, hor: .60, side: 1.45, clear: .66, haze: .40, flame: 1.8, lamps: .20, bulk: [.28, 1.40], patch: .80, opens: [4.2, .42, .74], steady: .5, ex: 1.12, air: 1, rooms: 1.5 }
  };

  // ---------- the light that makes ----------
  // By the sun's height: the open sky, the glow on its side, the sun itself, how the sky looks, how much a flame counts for
  // eyes that are used to it, and how far they have opened.
  var KEYS = [
    //  alt   sky (colour, strength)     glow                  sun                    zenith             horizon            on the sun's side   fire  exposure
    [-18, [.30, .45, 1], .021, [.5, .4, .5], 0, [1, .5, .3], 0, [.0035, .0070, .0170], [.0090, .0160, .0320], [.0095, .0165, .0320], 1, 1.45],
    [-11, [.30, .42, 1], .030, [.8, .42, .40], .012, [1, .5, .3], 0, [.0070, .0130, .0370], [.0240, .0340, .0700], [.0800, .0560, .0720], 1, 1.42],
    [-6, [.32, .44, 1], .095, [.95, .46, .38], .070, [1, .5, .3], 0, [.0240, .0460, .1320], [.1240, .1420, .2300], [.5400, .2500, .1900], .94, 1.2],
    [-2, [.40, .54, .94], .240, [1, .52, .33], .215, [1, .42, .2], 0, [.0720, .1300, .2850], [.3250, .3300, .4050], [1.050, .4600, .2400], .76, 1.03],
    [2.5, [.52, .63, 1], .34, [1, .58, .36], .31, [1, .50, .24], .85, [.1350, .2350, .5100], [.5600, .5500, .6300], [1.150, .7600, .4600], .48, .96],
    [9, [.55, .75, 1.16], .43, [1, .75, .55], .13, [1, .76, .52], 1.30, [.1700, .3350, .7100], [.6500, .7600, .9000], [.9500, .8800, .8000], .22, .84],
    [21, [.54, .75, 1.18], .47, [1, .9, .8], .05, [1, .87, .68], 1.42, [.1700, .3400, .7200], [.6500, .7800, .9500], [.7600, .8300, .9300], .15, .80],
    [62, [.58, .78, 1.12], .55, [1, 1, 1], .04, [1, .95, .84], 1.45, [.1600, .3400, .7600], [.6200, .7900, 1.000], [.7000, .8200, 1.000], .12, .78]
  ];
  function lum(c) { return c[0] * .2126 + c[1] * .7152 + c[2] * .0722; }
  function mix3(a, b, t) { return [mix(a[0], b[0], t), mix(a[1], b[1], t), mix(a[2], b[2], t)]; }
  function mul3(a, k) { return [a[0] * k, a[1] * k, a[2] * k]; }
  /** Everything a place needs to be lit. at: {date} or a moment made by when(); w: weather(). */
  function light(date, w) {
    var s = sun(date), m = moon(date), i = 0, a = s.alt; while (i < KEYS.length - 2 && a > KEYS[i + 1][0]) i++;
    var look = LOOK[w.name], lit = look ? smooth(-3, 5, a) : 0, open = w.open == null ? look ? look.steady : 0 : w.open; // lit: how much of the day's own look there is
    var A = KEYS[i], B = KEYS[i + 1], t = clamp((a - A[0]) / (B[0] - A[0]), 0, 1), c = w.cover * (1 - lit * open * (look ? look.clear : 0)), k = function (n) { return Array.isArray(A[n]) ? mix3(A[n], B[n], t) : mix(A[n], B[n], t); };
    var sky = mul3(k(1), k(2)), glow = mul3(k(3), k(4)), sunl = mul3(k(5), k(6)), zen = k(7), hor = k(8), side = k(9), day = smooth(-7, 3, a), bare = lum(sky), full = sunl;
    // under cloud the light comes from everywhere and has little colour; at night it hides moon and stars
    var gs = lum(sky) * mix(1.15, 1.28, day) + lum(glow) * .25 + lum(sunl) * .10, over = mul3(mix3([.66, .88, 1.36], [.92, .98, 1.07], day), gs * mix(1.75, 1, day)), gh = lum(hor) * mix(1.05, .98, day), clear = Math.pow(1 - c, 1.6);
    sky = mix3(sky, over, c); glow = mul3(glow, mix(1, .16, c)); sunl = mul3(sunl, clear);
    zen = mix3(zen, mul3(mix3([.62, .84, 1.40], [.90, .96, 1.06], day), gh * mix(.62, .80, day)), c); hor = mix3(hor, mul3(mix3([.72, .90, 1.28], [.94, .98, 1.05], day), gh), c); side = mix3(side, mix3(mul3(mix3([.80, .92, 1.18], [.96, .98, 1.02], day), gh * 1.05), side, .14 * (1 - day * .6)), c);
    if (w.wet) { zen = mul3(zen, .82); hor = mul3(hor, .86); }
    if (w.name === "snow" && day > .1) { var y = smooth(.1, .4, day); hor = mix3(hor, mul3([1.04, .99, .86], lum(hor)), .7 * y); zen = mix3(zen, mul3([1.02, .99, .90], lum(zen)), .5 * y); } // low and yellow
    var up = smooth(-1, 14, m.alt), dark = 1 - smooth(-9, 0, a), moonl = mul3([.56, .73, 1], .125 * m.lit * up * dark * Math.pow(1 - c, 1.3)); // the moon gives way to the day
    sky = [sky[0] + .010 * m.lit * up * dark * (1 - c * .6), sky[1] + .0145 * m.lit * up * dark * (1 - c * .6), sky[2] + .024 * m.lit * up * dark * (1 - c * .6)];
    zen = [zen[0] + .0016 * m.lit * up * dark * (1 - c), zen[1] + .0030 * m.lit * up * dark * (1 - c), zen[2] + .0065 * m.lit * up * dark * (1 - c)];
    var out = { sun: s, moon: m, day: day, dark: dark, sky: sky, glow: glow, sunl: sunl, moonl: moonl, zenith: zen, horizon: hor, side: side, flame: k(10), exposure: k(11), cover: c, stars: dark * dark * Math.pow(1 - c, 2) * (1 - .45 * m.lit * up), west: smooth(165, 195, s.az), haze: 1, lamps: 0, bulk: [.70, .60], patch: 0, near: hor, rooms: 1 };
    return lit > 0 ? byDay(out, look, lit, open, bare, full) : out;
  }
  /** The day's own look, over what the sun's height alone would give. */
  function byDay(L, look, lit, open, bare, full) {
    var low = smooth(17, 3, L.sun.alt), noon = 1 - low, hue = mix3([1, .97, .92], mix3([1, .74, .60], [1, .66, .40], L.west), low), two = function (p) { return mix(p[1], p[2], open); }, times = function (x, y, q) { return [x[0] * y[0] * q, x[1] * y[1] * q, x[2] * y[2] * q]; };
    L.sky = mix3(L.sky, mul3(look.sky[0], bare * 1.15 * look.sky[1] * (1 + .14 * noon)), lit); L.glow = mix3(L.glow, times(look.from[0], hue, bare * 2.2 * two(look.from) * (1 + .55 * noon)), lit); L.sunl = mix3(L.sunl, times(full, look.sun[0], two(look.sun)), lit); // rose in the morning, amber before dusk; at noon the sun stands behind the walls, and what lights them comes up from the snow
    var h = lum(L.horizon), soft = function (x, q) { return mix3(x, [1, 1, 1], q); };
    L.zenith = mix3(L.zenith, look.clear ? mul3(mix3(look.sky[0], [.36, .74, 1.50], open * look.clear), h * look.zen * (1 + .35 * open * look.clear)) : mul3(L.zenith, look.zen), lit); L.side = mix3(L.side, look.clear ? mul3(soft(hue, .18), h * look.side * (.92 + .16 * open)) : mul3(L.side, look.side), lit); var hor = look.clear ? mul3(soft(look.sky[0], .18), h * look.hor) : mul3(L.horizon, look.hor);
    L.near = mix3(L.near, mix3(hor, mul3(soft(hue, .12), h * look.side), .66 * look.air), lit); L.horizon = mix3(L.horizon, hor, lit); // near: what hangs in the air on the sun's side
    L.haze = mix(1, look.haze * (look === LOOK.mist ? 1 - .34 * noon * open : 1), lit); L.flame *= mix(1, look.flame, lit); L.exposure *= mix(1, look.ex, lit); L.rooms = mix(1, look.rooms * (1 - .15 * open), lit); L.lamps = look.lamps * (1 - .6 * open) * lit; L.bulk = [mix(L.bulk[0], look.bulk[0], lit), mix(L.bulk[1], look.bulk[1], lit)]; L.patch = look.patch * lit * (.45 + .55 * open);
    return L;
  }

  // ---------- moments ----------
  /** A moment today, or on any winter's day for the story: hour as a number or a word. */
  var HOURS = { night: 23.4, midnight: 0.3, small: 3.6, dawn: 7.1, morning: 9.2, day: 11.2, noon: 12.2, afternoon: 14.6, dusk: 16.5, evening: 18.4 };
  function when(hour, base) {
    var h = typeof hour === "number" ? hour : HOURS[hour] != null ? HOURS[hour] : hour && /^\d\d?:\d\d$/.test(hour) ? +hour.split(":")[0] + +hour.split(":")[1] / 60 : null, d = base ? new Date(base.getTime()) : new Date();
    if (h != null) d.setHours(Math.floor(h), Math.round((h % 1) * 60), 0, 0); return d;
  }
  /** How winter lies on the ground today: 0 bare, 1 snow. From the calendar, for places that have both. */
  function winter(date) { var d = (date - new Date(date.getFullYear(), 0, 0)) / 86400000; return Math.max(smooth(100, 58, d), smooth(318, 345, d)); }

  window.Sky = { sun: sun, moon: moon, stars: stars, weather: weather, light: light, when: when, winter: winter, wander: wander, hash: hash, SIGNS: SIGNS, NAMES: BY_NAME, HOURS: HOURS };
})();
