/* The campaign map (D69, D84): a sheet of parchment on the war table whose land stands up from it.
 *
 * The land is one picture, modelled and path-traced by day and by night (tools/art/campaign.py). This file puts it on the
 * screen with WebGL, together with what is alive on it: fog that fills the valleys of every road not walked yet and leaves
 * only the highest peaks out, cloud shadows, falling snow, and the light of the hour. Where WebGL can't run, a plain
 * canvas draws the same map with still fog.
 *
 * What the story has shown is laid on top, from the bridge's story.map: names and marks (the `map` knot tags), a wax seal
 * for each episode, the road walked so far, and the company's marker, which walks on from where it was last seen.
 * Nothing that hasn't been reached is named, marked or drawn: under the fog there is only landscape.
 *
 * Places are in map units (1000 x 640, y down), the same numbers as tools/art/geography.py. The camera is a middle point
 * and a scale (screen px per unit). app.js owns the state, the keys' meaning and the plaque; everything inside .mv is here.
 */
(function () {
  "use strict";
  var ESC = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return ESC[c]; }); }
  function clamp(v, a, b) { return Math.max(a, Math.min(b, v)); }
  function ease(t) { return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2; }
  function smooth(a, b, t) { t = clamp((t - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); }

  var URL = (function () { var s = document.currentScript && document.currentScript.src; return s ? s.replace(/js\/map\.js.*$/, "img/map/") : "img/map/"; })();
  var FORT = { x: 214, y: 508 }, RING = 84;
  var VIEW = { x: -290, y: -100, w: 1580, h: 850 }, SHEET = { x: -34, y: -30, w: 1068, h: 700 };
  // Where each leg of the march ends. Leg i runs from P[i-1] to P[i]; P[0] is the river crossing below Vell Toll, where
  // the Siege (leg 0, around the fort) hands over to the march.
  var P = [
    { x: 262, y: 404 }, { x: 452, y: 262 }, { x: 560, y: 214 }, { x: 640, y: 272 }, { x: 702, y: 362 },
    { x: 802, y: 420 }, { x: 870, y: 338 }, { x: 826, y: 236 }, { x: 884, y: 168 }, { x: 930, y: 116 },
    { x: 958, y: 70 }, { x: 980, y: 42 },
  ];

  // ---------- where things are ----------
  function legCurve(leg) {
    var a = P[leg - 1], b = P[leg], s = leg % 2 ? 1 : -1, dx = b.x - a.x, dy = b.y - a.y, l = Math.sqrt(dx * dx + dy * dy) || 1;
    var c = { x: (a.x + b.x) / 2 - (dy / l) * 24 * s, y: (a.y + b.y) / 2 + (dx / l) * 24 * s };
    return function (t) { var u = 1 - t; return { x: u * u * a.x + 2 * u * t * c.x + t * t * b.x, y: u * u * a.y + 2 * u * t * c.y + t * t * b.y }; };
  }
  function ringAngle(i, n) { var start = Math.PI * 0.62, end = Math.PI * 1.9; return n <= 1 ? end : start + ((end - start) * i) / (n - 1); }
  function atAngle(a) { return { x: FORT.x + RING * Math.cos(a), y: FORT.y + RING * Math.sin(a) * 0.86 }; }
  function line(fn, a, b, step) { var out = [], n = Math.max(2, Math.ceil(Math.abs(b - a) / step)); for (var i = 1; i <= n; i++) out.push(fn(a + ((b - a) * i) / n)); return out; }

  /** Every episode shown on the map, in order, with the piece of road that leads to it. */
  function buildRoute(map) {
    var out = [], from = null;
    (map.legs || []).forEach(function (info) {
      var n = (info.nodes || []).length;
      if (!n || info.leg >= P.length) return;
      if (info.leg === 0) {
        info.nodes.forEach(function (node, i) {
          var a = ringAngle(i, n);
          out.push({ node: node, leg: 0, p: atAngle(a), road: i ? line(atAngle, ringAngle(i - 1, n), a, 0.05) : [atAngle(a)] });
          from = { ring: a };
        });
        return;
      }
      var curve = legCurve(info.leg);
      info.nodes.forEach(function (node, i) {
        var t = (i + 1) / (n + 1), road = [];
        if (from && from.ring != null) { // from the fort to where the march begins
          var q = atAngle(from.ring), z = [[238, 462], [226, 454], [243, 446], [230, 438], [248, 428]].map(function (p) { return { x: p[0], y: p[1] }; });
          road = line(function (k) { return { x: q.x + (z[0].x - q.x) * k, y: q.y + (z[0].y - q.y) * k }; }, 0, 1, 0.1).concat(z, [P[0]]);
        } else if (from && from.leg !== info.leg) road = line(legCurve(from.leg), from.t, 1, 0.04);
        out.push({ node: node, leg: info.leg, p: curve(t), road: road.concat(line(curve, from && from.leg === info.leg ? from.t : 0, t, 0.04)) });
        from = { leg: info.leg, t: t };
      });
    });
    return out;
  }
  var PLACES = { // what the story can put on the map, and how much of the fog it lifts
    lances: { x: 326, y: 566, r: 116 }, goat_path: { x: 246, y: 436, r: 44 }, crossing: { x: 262, y: 404, r: 46 }, ring: { x: 300, y: 372, r: 40 },
    white: { x: 250, y: 262, r: 74 }, town: { x: 470, y: 272, r: 82 }, ore_road: { x: 570, y: 300, r: 84 }, fold: { x: 812, y: 492, r: 108 },
  };

  // ---------- the hour ----------
  /** How much of the night picture shows, and the colour of the light over either: short winter days. */
  function hourOf(h) {
    var night = h < 12 ? 1 - smooth(6.2, 8.2, h) : smooth(15.6, 17.8, h);
    var dawn = Math.max(0, 1 - Math.abs(h - 7.6) / 1.4), dusk = Math.max(0, 1 - Math.abs(h - 16.2) / 1.5);
    return { night: night, tint: [1 + 0.06 * dawn + 0.13 * dusk, 1 - 0.03 * dawn - 0.04 * dusk, 1 + 0.01 * dawn - 0.17 * dusk],
      fogLit: mixc([0.845, 0.830, 0.795], [0.250, 0.300, 0.400], night, [0.05 * dawn + 0.05 * dusk, -0.03 * dusk, -0.10 * dusk]),
      fogDim: mixc([0.520, 0.530, 0.560], [0.075, 0.098, 0.155], night, [0.05 * dusk, -0.02 * dusk, -0.05 * dusk]) };
  }
  function mixc(a, b, t, add) { return [0, 1, 2].map(function (i) { return a[i] + (b[i] - a[i]) * t + add[i]; }); }

  // ---------- names and marks: one layer, inked onto the land ----------
  var INK = "#24160c", RED = "#8a2414", D = 2.5;
  function sprites() { return window.MAP_ART || {}; }
  function put(g, name, x, y, k) { var a = sprites()[name], im = images[name]; if (a && im) g.drawImage(im, x + a[0] * k, y + a[1] * k, a[2] * k, a[3] * k); }
  function text(g, s, x, y, o) {
    g.save(); g.translate(x, y); if (o.turn) g.rotate(o.turn);
    g.font = (o.it ? "italic " : "") + o.size + "px " + (o.caps ? '"IM Fell English SC", ' : "") + '"IM Fell English", Georgia, serif';
    g.letterSpacing = (o.space || 0) + "px"; g.textAlign = o.align || "center";
    g.lineJoin = "round"; g.lineWidth = o.halo || 4.4; g.strokeStyle = "rgba(240,229,205,.70)"; g.filter = "blur(1.6px)"; g.strokeText(s, 0, 0); g.filter = "none";
    g.fillStyle = o.colour || INK; g.globalAlpha = o.alpha || 0.92; g.fillText(s, 0, 0); g.restore();
  }
  function textOn(g, s, curve, o) { // lettered along a road, letter by letter
    var pts = [], len = 0, i, L = [0];
    for (i = 0; i <= 60; i++) { pts.push(curve(i / 60)); if (i) { len += Math.hypot(pts[i].x - pts[i - 1].x, pts[i].y - pts[i - 1].y); L.push(len); } }
    g.save(); g.font = "italic " + o.size + 'px "IM Fell English", Georgia, serif';
    var w = Array.prototype.map.call(s, function (c) { return g.measureText(c).width + 1; }), total = w.reduce(function (a, b) { return a + b; }, 0), at = (len - total) / 2;
    Array.prototype.forEach.call(s, function (c, k) {
      var m = at + w[k] / 2, j = 1; at += w[k];
      while (j < 60 && L[j] < m) j++;
      var a = pts[j - 1], b = pts[j], f = clamp((m - L[j - 1]) / (L[j] - L[j - 1] || 1), -4, 4), an = Math.atan2(b.y - a.y, b.x - a.x);
      text(g, c, a.x + (b.x - a.x) * f - Math.sin(an) * -o.off, a.y + (b.y - a.y) * f + Math.cos(an) * -o.off, { size: o.size, it: true, turn: an, colour: "#5a2412", halo: 4 });
    });
    g.restore();
  }
  function pen(g, w, colour, dash, alpha) { g.lineWidth = w; g.strokeStyle = colour || INK; g.setLineDash(dash || []); g.globalAlpha = alpha == null ? 0.85 : alpha; g.lineCap = "round"; g.lineJoin = "round"; }
  function stroke(g, d, w, colour, dash, alpha) { g.save(); pen(g, w, colour, dash, alpha); g.stroke(new Path2D(d)); g.restore(); }
  function foot(g, x, y, an, side, k) { // one small mark of a chain
    g.save(); g.translate(x, y); g.rotate(an); g.scale(k, k * side); g.fillStyle = INK; g.globalAlpha = 0.8;
    g.beginPath(); g.ellipse(-1.2, 1.2, 1.15, 0.8, 0, 0, 7); g.ellipse(1.0, 1.35, 1.05, 0.95, 0, 0, 7); g.fill();
    for (var i = 0; i < 4; i++) { g.beginPath(); g.arc(2.6 + 0.18 * (1.5 - i), 0.5 + i * 0.55, 0.30, 0, 7); g.fill(); }
    g.restore();
  }
  function furniture(g, map) {
    // the title, in a drawn frame
    g.save(); g.translate(20, -14);
    stroke(g, "M76 20 h272 q9 0 9 9 v43 q0 9 -9 9 h-272 q-9 0 -9 -9 v-43 q0 -9 9 -9 z", 1.7); stroke(g, "M81 25 h262 q6 0 6 6 v39 q0 6 -6 6 h-262 q-6 0 -6 -6 v-39 q0 -6 6 -6 z", 0.8);
    stroke(g, "M67 50 q-16 -9 -5 -23 q8 -8 14 1 q3 8 -6 8 M357 50 q16 -9 5 -23 q-8 -8 -14 1 q-3 8 6 8 M67 52 q-16 9 -5 23 q8 8 14 -1 q3 -8 -6 -8 M357 52 q16 9 5 23 q-8 8 -14 -1 q-3 -8 6 -8", 1.3);
    text(g, "The March North", 212, 54, { size: 28, caps: true, space: 2 }); text(g, "in Luke’s hand", 212, 71, { size: 14, it: true, alpha: 0.8 });
    g.restore();
    // a compass rose
    var x = 930, y = 566, i, a, r, rr;
    g.save(); g.globalAlpha = 0.85;
    pen(g, 1.2); [41, 35].forEach(function (q) { g.beginPath(); g.ellipse(x, y, q, q * 0.92, 0, 0, 7); g.stroke(); });
    for (i = 0; i < 32; i++) { a = (i * Math.PI) / 16; rr = i % 4 ? 38 : 35.5; g.beginPath(); g.moveTo(x + Math.cos(a) * rr, y + Math.sin(a) * rr * 0.92); g.lineTo(x + Math.cos(a) * 41, y + Math.sin(a) * 41 * 0.92); g.lineWidth = 0.8; g.stroke(); }
    [1, 0].forEach(function (big) { for (i = 0; i < 4; i++) {
      a = i * Math.PI / 2 - Math.PI / 2 + (big ? Math.PI / 4 : 0); r = big ? 19 : 34;
      [-1, 1].forEach(function (s) { g.beginPath(); g.moveTo(x, y); g.lineTo(x + Math.cos(a + 0.42 * s) * 8, y + Math.sin(a + 0.42 * s) * 8 * 0.92); g.lineTo(x + Math.cos(a) * r, y + Math.sin(a) * r * 0.92); g.closePath();
        g.fillStyle = s > 0 ? "#e8d9b6" : !big && i === 0 ? RED : INK; g.fill(); g.lineWidth = 0.7; g.stroke(); });
    } });
    g.restore(); text(g, "N", x, y - 43, { size: 17, caps: true });
    // four days' march
    g.save(); g.globalAlpha = 0.85; for (i = 0; i < 4; i++) { g.fillStyle = i % 2 ? "#e8d9b6" : INK; g.strokeStyle = INK; g.lineWidth = 0.9; g.fillRect(440 + i * 30, 622, 30, 5); g.strokeRect(440 + i * 30, 622, 30, 5); } g.restore();
    text(g, "four days’ march", 500, 614, { size: 15, it: true });
    // the company's tally, under the title: how many walk with you
    if (map.count != null) {
      var d = "", n = Math.floor(map.count / 5), rest = map.count % 5, tx = 246 - (n * 25 + rest * 5) / 2, ty = 76, j;
      for (i = 0; i < n; i++) { for (j = 0; j < 4; j++) d += "M" + (tx + i * 25 + j * 4.4) + " " + ty + "l.6 11"; d += "M" + (tx + i * 25 - 3) + " " + (ty + 9) + "l19 -7"; }
      for (j = 0; j < rest; j++) d += "M" + (tx + n * 25 + j * 4.4) + " " + ty + "l.6 11";
      stroke(g, d, 1.4); text(g, String(map.count), tx - 17, ty + 11, { size: 16 });
    }
  }
  function drawMarks(map) {
    var c = document.createElement("canvas"), g, feats = {}, legs = map.legs || [], i, a, q;
    c.width = Math.round(SHEET.w * D); c.height = Math.round(SHEET.h * D); g = c.getContext("2d");
    g.scale(D, D); g.translate(-SHEET.x, -SHEET.y);
    (map.features || []).forEach(function (f) { feats[f] = 1; });
    furniture(g, map);
    text(g, (legs[0] || {}).title || "Vell Toll", FORT.x, FORT.y + 44, { size: 17, caps: true, space: 1.4 });
    if (feats.lances) { put(g, "lances", FORT.x, FORT.y, 1); text(g, "the Lances", 366, 509, { size: 15, it: true }); }
    if (feats.goat_path) { stroke(g, "M236 466 l-10 -11 l17 -8 l-13 -9 l18 -10 L" + P[0].x + " " + P[0].y, 1.6, INK, [4, 3]); text(g, "goat path", 285, 441, { size: 12.5, it: true, align: "left" }); }
    if (feats.crossing) {
      for (i = 0; i < 9; i++) { q = { x: 249 + i * 3.2, y: 421 - i * 4.4 }; g.save(); g.fillStyle = INK; g.globalAlpha = 0.8; [-2.1, 2.1].forEach(function (o) { g.beginPath(); g.ellipse(q.x + o, q.y + o * 0.6 + (o > 0 ? 1.6 : 0), 0.95, 1.5, 0.6, 0, 7); g.fill(); }); g.restore(); }
      stroke(g, "M276 414 l10 -8 M276 406 l10 8", 2.6, RED);
    }
    if (feats.ring) { for (i = 0; i < 26; i++) { a = (i / 26) * Math.PI * 2; foot(g, 296 + Math.cos(a) * 17, 374 + Math.sin(a) * 11, a + Math.PI / 2, i % 2 ? 1 : -1, 0.62); } }
    if (feats.white) {
      for (i = 0; i < 7; i++) stroke(g, "M" + (196 + i * 7) + " " + (246 + i * 6) + " q22 -13 46 -2 t44 -4 t24 3", 2.6 - (i % 3) * 0.7, "#f4f7fa", null, 0.55);
      text(g, "the white", 250, 300, { size: 15, it: true });
    }
    if (feats.town) { put(g, "town", 474, 266, 0.92); text(g, (legs[2] || {}).reached ? "Grauwacke" : "a mining town", 470, 330, (legs[2] || {}).reached ? { size: 16.5, caps: true, space: 1.1 } : { size: 15, it: true }); }
    if (feats.ore_road) { [0, 3.4].forEach(function (o) { stroke(g, "M516 " + (288 + o) + " q26 16 54 10 t58 12 t44 -2", 1.3, INK, [7, 3]); }); stroke(g, "M664 303 l11 6.6 l-9 7.6", 1.8); text(g, "the ore road", 590, 331, { size: 13, it: true }); }
    if (feats.fold) {
      put(g, "fold", 812, 486, 0.66); g.save(); g.translate(812, 486); g.rotate(-0.42);
      stroke(g, "M-50 14 q24 -13 48 -5 t44 -11 M-22 34 l4 -7 l4 7 M-8 36 l5 -9 l5 9 M30 -28 l4 -7 l4 7 M20 24 h0.1 M28 21 h0.1 M37 26 h0.1 M44 20 h0.1", 1.5, "#1c1008", null, 0.75); g.restore();
      text(g, "folded under", 716, 548, { size: 14, it: true });
    }
    for (i = 1; i < P.length; i++) if ((legs[i] || {}).reached && legs[i].title && !(i === 2 && feats.town)) textOn(g, legs[i].title, legCurve(i), { size: 15, off: 19 });
    return c;
  }

  // ---------- the pictures ----------
  var images = {}, loading = {}, noise = null;
  function load(name) {
    if (!loading[name]) loading[name] = new Promise(function (ok, no) {
      var im = new Image(); im.decoding = "async";
      im.onload = function () { (im.decode ? im.decode() : Promise.resolve()).then(function () { images[name] = im; ok(im); }, function () { images[name] = im; ok(im); }); };
      im.onerror = function () { delete loading[name]; no(new Error("map picture " + name)); };
      im.src = URL + name + ".webp";
    });
    return loading[name];
  }
  /** The pictures needed now: the hour's, and the places the story has shown. */
  function wanted(hour) { return ["height"].concat(["lances", "town", "fold"].filter(function (n) { return map && (map.features || []).indexOf(n) >= 0; }), hour.night < 0.995 ? ["day"] : [], hour.night > 0.005 ? ["night"] : []); }
  function fonts() { return document.fonts ? Promise.all(['20px "IM Fell English SC"', '20px "IM Fell English"', 'italic 20px "IM Fell English"'].map(function (f) { return document.fonts.load(f); })).catch(function () {}) : Promise.resolve(); }
  /** Smooth noise that repeats, four kinds at once: r and g billows, b wisps, a random dots. */
  function noisePixels(n) {
    var out = new Uint8Array(n * n * 4), s = 77;
    function rnd() { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; }
    for (var ch = 0; ch < 4; ch++) {
      var acc = new Float32Array(n * n), amp = 1, cells = ch === 2 ? 8 : 4, lo = 1e9, hi = -1e9, i, j, k;
      for (var o = 0; o < 5; o++) {
        var m = cells << o, grid = new Float32Array(m * m), step = n / m;
        for (k = 0; k < m * m; k++) grid[k] = rnd();
        for (j = 0; j < n; j++) for (i = 0; i < n; i++) {
          var x = i / step, y = j / step, xi = Math.floor(x), yi = Math.floor(y), u = x - xi, v = y - yi, a = (yi % m) * m, b = ((yi + 1) % m) * m, x1 = (xi + 1) % m;
          u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v);
          acc[j * n + i] += amp * ((grid[a + (xi % m)] * (1 - u) + grid[a + x1] * u) * (1 - v) + (grid[b + (xi % m)] * (1 - u) + grid[b + x1] * u) * v);
        }
        amp *= ch === 2 ? 0.62 : 0.5;
      }
      for (k = 0; k < n * n; k++) { if (acc[k] < lo) lo = acc[k]; if (acc[k] > hi) hi = acc[k]; }
      for (k = 0; k < n * n; k++) out[k * 4 + ch] = 255 * (acc[k] - lo) / (hi - lo);
    }
    return out;
  }

  // ---------- WebGL ----------
  var VERT = "#version 300 es\nin vec2 p; void main() { gl_Position = vec4(p, 0., 1.); }";
  var FRAG = "#version 300 es\nprecision highp float;\n" +
    "uniform sampler2D uDay, uNight, uMarks, uHeight, uFog, uNoise;\n" +
    "uniform vec2 uRes, uCam; uniform float uScale, uTime, uNightMix, uSnow, uFade; uniform vec3 uTint, uFogLit, uFogDim; uniform vec4 uView, uSheet;\n" +
    "out vec4 frag;\n" +
    "float hash(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }\n" +
    // how thick the fog lies: where nobody has walked, below the high peaks, and thinning off the paper's edges
    "float fogAt(vec2 m, vec4 n, float h) {\n" +
    "  float seen = texture(uFog, (m - uSheet.xy) / uSheet.zw).r;\n" +
    "  float f = smoothstep(.30, .72, 1. - seen + (n.r - .5) * .75 + (n.b - .5) * .25);\n" +
    "  vec2 e = min(m - uSheet.xy, uSheet.xy + uSheet.zw - m); float d = min(e.x, e.y);\n" +
    "  f *= smoothstep(-34., 10., d + (n.g - .5) * 46.);\n" +
    "  float top = 33. + (n.r - .5) * 52. + (n.b - .5) * 14.;\n" +
    "  return f * (1. - .86 * smoothstep(top - 12., top + 15., h)); }\n" +
    // rolling banks, soft all through: each layer is read a little blurred, and pushed about by the one below it
    "vec4 billow(vec2 m) { vec2 w = vec2(uTime * 1.7, -uTime * .8); vec4 a = textureLod(uNoise, (m + w) * .00125, 2.6), b = textureLod(uNoise, (m - w * 1.5) * .0033 + a.rg * .16, 2.2);\n" +
    "  float c = textureLod(uNoise, (m + w * 2.2) * .0085 + b.gr * .13, 1.6).b; return vec4(a.r * .50 + b.r * .42 + c * .08, a.g * .5 + b.g * .5, c, 1.); }\n" +
    "void main() {\n" +
    "  vec2 px = vec2(gl_FragCoord.x, uRes.y - gl_FragCoord.y), m = uCam + (px - uRes * .5) / uScale, v = (m - uView.xy) / uView.zw;\n" +
    "  vec3 c = mix(uNightMix < .995 ? texture(uDay, v).rgb : vec3(0.), uNightMix > .005 ? texture(uNight, v).rgb : vec3(0.), uNightMix) * uTint;\n" +
    "  vec2 off = max(max(-v, v - 1.), 0.); c *= 1. - .97 * smoothstep(0., .034, max(off.x, off.y));\n" + // the table goes on, mirrored, into the dark

    "  float h = texture(uHeight, v).r * 80.;\n" +
    "  vec2 s = (m - uSheet.xy) / uSheet.zw; float on = step(0., s.x) * step(0., s.y) * step(s.x, 1.) * step(s.y, 1.);\n" +
    "  vec4 k = texture(uMarks, s) * on; vec3 dim = mix(vec3(1.), vec3(.56, .56, .70), uNightMix) * uTint; vec3 kc = k.rgb / max(k.a, .001);\n" +
    "  dim = mix(dim, vec3(1.25, 1.1, 1.), uNightMix * smoothstep(.80, .97, kc.r) * smoothstep(.72, .42, kc.b));\n" +
    "  c = c * (1. - k.a) + k.rgb * dim;\n" +
    "  vec2 ed = min(m - uSheet.xy, uSheet.xy + uSheet.zw - m); float paper = smoothstep(0., 16., min(ed.x, ed.y));\n" +
    "  float cloud = texture(uNoise, (m + vec2(uTime * 5., uTime * 2.)) * .0011).g; c *= 1. - .20 * paper * smoothstep(.50, .78, cloud) * (1. - .5 * uNightMix);\n" +
    "  vec4 n = billow(m); float f = fogAt(m, n, h);\n" +
    "  vec4 n2 = billow(m + vec2(-24., -19.)); float f2 = fogAt(m + vec2(-13., -10.), n2, 0.);\n" +
    "  c *= 1. - .42 * f2 * (1. - f) * paper;\n" +                      // the bank's own shadow on the land beside it
    "  float lit = clamp(.60 + (n.r - n2.r) * 2.3 + (n.b - n2.b) * .35 + (n.r - .5) * 1.1 + .16 * smoothstep(8., 40., h) * f, 0., 1.);\n" +
    "  c = mix(c, mix(uFogDim, uFogLit, lit), f * (.90 + .09 * smoothstep(.35, .6, n.r)));\n" +
    // the candles on the table breathe
    "  float fl = .80 + .20 * sin(uTime * 7.3 + sin(uTime * 3.1) * 2.); vec2 q1 = m - vec2(-127., 52.), q2 = m - vec2(1213., 686.);\n" +
    "  c += vec3(1., .50, .17) * fl * (exp(-dot(q1, q1) / 5200.) + exp(-dot(q2, q2) / 4200.)) * mix(.10, .30, uNightMix);\n" +
    // snow, in three depths
    "  if (uSnow > 0.) { float sn = 0.; for (int i = 0; i < 3; i++) { float z = float(i), cell = (92. - z * 26.) * uSnow;\n" +
    "    vec2 g = (px + uCam * uScale * (1.25 - z * .18) + vec2(sin(uTime * .5 + z) * 16. - uTime * (15. - z * 3.), -uTime * (44. - z * 11.)) * uSnow) / cell, id = floor(g), r = vec2(hash(id + z * 17.), hash(id.yx + 7. + z * 31.));\n" +
    "    vec2 at = .5 + (r - .5) * .7 + vec2(sin(uTime * (1. + r.x) + r.y * 6.) * .10, 0.); float d = length(fract(g) - at) * cell, rad = (2.0 - z * .45) * uSnow * (.6 + r.y * .7);\n" +
    "    sn += smoothstep(rad, rad * .25, d) * step(r.x, .62) * (.80 - z * .18); }\n" +
    "    c = mix(c, mix(vec3(.97, .98, 1.), vec3(.62, .70, .86), uNightMix), sn * smoothstep(-40., 60., min(ed.x, ed.y)) * .85); }\n" +
    "  vec2 u = px / uRes - .5; c *= 1. - .55 * smoothstep(.42, .86, length(u * vec2(1.05, .95)));\n" +
    "  c *= mix(1., .55, smoothstep(.40, .5, -u.y) ) * uFade;\n" +          // under the bar at the top
    "  frag = vec4(c, 1.); }";

  function makeGL(canvas) {
    var gl = null, tex = {}, u = {}, prog;
    try { gl = canvas.getContext("webgl2", { alpha: false, antialias: false, depth: false, stencil: false, powerPreference: "default" }); } catch (e) { gl = null; }
    if (!gl || gl.getParameter(gl.MAX_TEXTURE_SIZE) < 4096) return null;
    function shader(type, src) { var s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s); if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error("map shader: " + gl.getShaderInfoLog(s)); return s; }
    prog = gl.createProgram(); gl.attachShader(prog, shader(gl.VERTEX_SHADER, VERT)); gl.attachShader(prog, shader(gl.FRAGMENT_SHADER, FRAG)); gl.linkProgram(prog);
    if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) throw new Error("map shader link");
    gl.useProgram(prog);
    var b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
    var loc = gl.getAttribLocation(prog, "p"); gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
    ["uDay", "uNight", "uMarks", "uHeight", "uFog", "uNoise"].forEach(function (n, i) { gl.uniform1i(gl.getUniformLocation(prog, n), i); tex[n] = { unit: i, t: gl.createTexture(), ready: false };
      gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, tex[n].t); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array(4)); });
    function U(n) { return u[n] || (u[n] = gl.getUniformLocation(prog, n)); }
    var aniso = gl.getExtension("EXT_texture_filter_anisotropic");
    var api = {
      kind: "webgl", gl: gl,
      has: function (n) { return tex[n].ready; },
      set: function (n, src, o) {
        o = o || {}; gl.activeTexture(gl.TEXTURE0 + tex[n].unit); gl.bindTexture(gl.TEXTURE_2D, tex[n].t);
        gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, !!o.alpha);
        if (o.size) gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, o.size, o.size, 0, gl.RGBA, gl.UNSIGNED_BYTE, src);
        else gl.texImage2D(gl.TEXTURE_2D, 0, o.alpha ? gl.RGBA : gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, src);
        var wrap = o.repeat ? gl.REPEAT : o.mirror ? gl.MIRRORED_REPEAT : gl.CLAMP_TO_EDGE; gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, wrap); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, wrap);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
        if (o.plain) gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
        else { gl.generateMipmap(gl.TEXTURE_2D); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); if (aniso) gl.texParameterf(gl.TEXTURE_2D, aniso.TEXTURE_MAX_ANISOTROPY_EXT, 4); }
        tex[n].ready = true;
      },
      draw: function (s) {
        gl.viewport(0, 0, canvas.width, canvas.height);
        gl.uniform2f(U("uRes"), canvas.width, canvas.height); gl.uniform2f(U("uCam"), s.x, s.y); gl.uniform1f(U("uScale"), s.z * s.ratio);
        gl.uniform1f(U("uTime"), s.time); gl.uniform1f(U("uNightMix"), s.hour.night); gl.uniform1f(U("uSnow"), s.snow ? s.ratio : 0); gl.uniform1f(U("uFade"), 1);
        gl.uniform3fv(U("uTint"), s.hour.tint); gl.uniform3fv(U("uFogLit"), s.hour.fogLit); gl.uniform3fv(U("uFogDim"), s.hour.fogDim);
        gl.uniform4f(U("uView"), VIEW.x, VIEW.y, VIEW.w, VIEW.h); gl.uniform4f(U("uSheet"), SHEET.x, SHEET.y, SHEET.w, SHEET.h);
        gl.drawArrays(gl.TRIANGLES, 0, 3);
      },
    };
    noise = noise || noisePixels(256);
    api.set("uNoise", noise, { size: 256, repeat: true });
    return api;
  }

  /** The same map without WebGL: the picture, the marks and a still fog. */
  function makePlain(canvas) {
    var g = canvas.getContext("2d"), pic = {}, fog = document.createElement("canvas"), fresh = false;
    fog.width = 356; fog.height = 234;
    return {
      kind: "plain", has: function (n) { return !!pic[n]; }, set: function (n, src) { pic[n] = src; if (n === "uFog") fresh = false; },
      draw: function (s) {
        var r = s.ratio * s.z, W = canvas.width, H = canvas.height, base = s.hour.night > 0.5 ? pic.uNight || pic.uDay : pic.uDay || pic.uNight;
        function at(o) { return [(o.x - s.x) * r + W / 2, (o.y - s.y) * r + H / 2, o.w * r, o.h * r]; }
        g.globalAlpha = 1; g.fillStyle = "#0b0807"; g.fillRect(0, 0, W, H);
        if (base) g.drawImage.apply(g, [base].concat(at(VIEW)));
        if (pic.uMarks) g.drawImage.apply(g, [pic.uMarks].concat(at(SHEET)));
        if (pic.uFog && !fresh) { fresh = true; cover(s.hour); }
        if (pic.uFog) g.drawImage.apply(g, [fog].concat(at({ x: SHEET.x - 44, y: SHEET.y - 44, w: SHEET.w + 88, h: SHEET.h + 88 })));
      },
    };
    function cover(hour) {
      var w = fog.width, h = fog.height, f = fog.getContext("2d"), px = f.createImageData(w, h), m = pic.uFog, seen = m.getContext("2d").getImageData(0, 0, m.width, m.height).data, high = null;
      noise = noise || noisePixels(256);
      if (pic.uHeight) { var hc = document.createElement("canvas"); hc.width = w; hc.height = h; var hg = hc.getContext("2d"), kx = pic.uHeight.width / VIEW.w; hg.drawImage(pic.uHeight, (SHEET.x - 44 - VIEW.x) * kx, (SHEET.y - 44 - VIEW.y) * kx, (SHEET.w + 88) * kx, (SHEET.h + 88) * kx, 0, 0, w, h); high = hg.getImageData(0, 0, w, h).data; }
      for (var j = 0; j < h; j++) for (var i = 0; i < w; i++) {
        var x = (i / w) * (SHEET.w + 88) - 44, y = (j / h) * (SHEET.h + 88) - 44, q = (j * w + i) * 4;
        var N = function (sx, k, ch) { return noise[((((Math.floor(y * k + sx) & 255) << 8) | (Math.floor(x * k + sx) & 255)) << 2) + ch] / 255; };
        var n = N(0, 0.62, 0) * 0.62 + N(40, 1.56, 0) * 0.38, b = N(9, 3.4, 2), n2 = N(-5, 0.62, 0) * 0.62 + N(28, 1.56, 0) * 0.38;
        var mi = clamp(Math.round((x / SHEET.w) * m.width), 0, m.width - 1), mj = clamp(Math.round((y / SHEET.h) * m.height), 0, m.height - 1), v = seen[(mj * m.width + mi) * 4] / 255;
        var a = smooth(0.30, 0.72, 1 - v + (n - 0.5) * 0.75 + (b - 0.5) * 0.25) * smooth(-34, 10, Math.min(x, y, SHEET.w - x, SHEET.h - y) + (n2 - 0.5) * 46);
        if (high) { var top = 44 + (n - 0.5) * 46 + (b - 0.5) * 20; a *= 1 - 0.8 * smooth(top - 9, top + 13, (high[q] / 255) * 80); }
        var l = clamp(0.56 + (n - n2) * 3.4 + (n - 0.5) * 0.55, 0, 1);
        for (var c = 0; c < 3; c++) px.data[q + c] = 255 * (hour.fogDim[c] + (hour.fogLit[c] - hour.fogDim[c]) * l);
        px.data[q + 3] = 250 * a;
      }
      f.putImageData(px, 0, 0);
    }
  }

  // ---------- the stage: one map, kept between visits ----------
  var box = null, land = null, over = null, og = null, seals = null, card = null, man = null, glx = null; // .mv and what is in it
  var map = null, route = [], len = [], opts = {}, sel = null, hover = null, hoverOut = 0;
  var cam = { x: 500, y: 320, z: 1 }, fly = null, want = null, W = 0, H = 0, ratio = 1, quality = 1, running = false, last = 0, clock = 0, dirty = true, slow = [], marksKey = "", hour = null;
  var hush = false; // looking at the whole road: no card until one is asked for
  var walk = null, reach = 0, veil = document.createElement("canvas"), veilDirty = true, stamped = {};
  veil.width = 267; veil.height = 175;

  function stage() {
    if (box) return box;
    box = document.createElement("div"); box.className = "mv-stage";
    land = document.createElement("canvas"); land.className = "mv-land"; over = document.createElement("canvas"); over.className = "mv-over"; og = over.getContext("2d");
    seals = document.createElement("div"); seals.className = "mv-seals"; card = document.createElement("div"); card.className = "mv-card t-paper"; card.hidden = true;
    man = document.createElement("div"); man.className = "mv-man"; man.innerHTML = '<img alt="" draggable="false" src="' + URL + 'marker.webp">';
    [land, over, seals, man, card].forEach(function (e) { box.appendChild(e); });
    try { glx = makeGL(land); } catch (e) { glx = null; if (window.console) console.warn(e.message); }
    if (!glx) plainStage();
    else land.addEventListener("webglcontextlost", function (e) { e.preventDefault(); plainStage(); marksKey = ""; pictures(); });
    return box;
  }
  function plainStage() {
    var c = document.createElement("canvas"); c.className = "mv-land"; box.replaceChild(c, land); land = c; glx = makePlain(c); W = 0;
  }
  function pictures() {
    hour = hourOf(opts.hour != null ? opts.hour : new Date().getHours() + new Date().getMinutes() / 60);
    return Promise.all(wanted(hour).map(load).concat([fonts()])).then(function () {
      if (images.day && !glx.has("uDay")) glx.set("uDay", images.day, { mirror: true });
      if (images.night && !glx.has("uNight")) glx.set("uNight", images.night, { mirror: true });
      if (!glx.has("uHeight")) glx.set("uHeight", images.height, { plain: true });
      var key = map ? JSON.stringify([map.features, map.count, map.destination, (map.legs || []).map(function (l) { return [l.reached, l.title]; })]) : "";
      if (map && key !== marksKey) { marksKey = key; glx.set("uMarks", drawMarks(map), { alpha: true }); }
      dirty = true;
    });
  }

  // ---------- the camera ----------
  function fitAll() { return Math.min(W / (SHEET.w + 90), (H - 132) / (SHEET.h + 10)); }
  function bound(c) {
    c.z = clamp(c.z, fitAll(), 3.2);
    var hw = W / 2 / c.z, hh = H / 2 / c.z, top = 52 / c.z, low = 100 / c.z; // the bar above, the plaque below
    c.x = hw * 2 > VIEW.w - 20 ? 500 : clamp(c.x, VIEW.x + 60 + hw, VIEW.x + VIEW.w - 60 - hw);
    var a = SHEET.y - 14 - top + hh, b = SHEET.y + SHEET.h + 14 + low - hh; c.y = a > b ? (a + b) / 2 : clamp(c.y, a, b);
    if (hw * 2 > SHEET.w + 60) c.x = clamp(c.x, 500 - 60, 500 + 60);
    return c;
  }
  function flyTo(c, secs) {
    c = bound({ x: c.x, y: c.y, z: c.z }); want = null;
    if (opts.still || !secs) { cam = c; fly = null; dirty = true; return; }
    fly = { a: { x: cam.x, y: cam.y, z: cam.z }, b: c, t: 0, d: secs };
  }
  function zoomAt(f, px, py) {
    var t = want || { x: cam.x, y: cam.y, z: cam.z }, mx = t.x + (px - W / 2) / t.z, my = t.y + (py - H / 2) / t.z, z = clamp(t.z * f, fitAll(), 3.2);
    want = bound({ z: z, x: mx - (px - W / 2) / z, y: my - (py - H / 2) / z }); fly = null; walk && (walk.free = true);
    if (opts.still) { cam = want; want = null; } dirty = true;
  }
  function pan(dx, dy) { var t = want || { x: cam.x, y: cam.y, z: cam.z }; want = bound({ x: t.x + dx / t.z, y: t.y + dy / t.z, z: t.z }); fly = null; walk && (walk.free = true); if (opts.still) { cam = want; want = null; } dirty = true; }
  function frameLeg(leg) {
    var pts = route.filter(function (r) { return r.leg === leg; }).map(function (r) { return r.p; });
    if (leg === 0) return { x: FORT.x + 22, y: FORT.y - 2, z: Math.min(2.25, (H - 140) / 250) };
    if (!pts.length) return { x: 500, y: 320, z: 0 };
    pts = pts.concat([legCurve(leg)(0), legCurve(leg)(1)]);
    var x0 = Math.min.apply(null, pts.map(function (p) { return p.x; })), x1 = Math.max.apply(null, pts.map(function (p) { return p.x; })), y0 = Math.min.apply(null, pts.map(function (p) { return p.y; })), y1 = Math.max.apply(null, pts.map(function (p) { return p.y; }));
    return { x: (x0 + x1) / 2, y: (y0 + y1) / 2 + 6, z: clamp(Math.min(W / (x1 - x0 + 210), (H - 170) / (y1 - y0 + 110)), 1.2, 2.3) };
  }

  // ---------- fog, road, marker ----------
  /** How far the road has been walked, as a length; each episode lies at len[i]. */
  function measure() { var s = 0; len = route.map(function (r, i) { var prev = i ? route[i - 1].p : r.p; r.road.forEach(function (q) { s += Math.hypot(q.x - prev.x, q.y - prev.y); prev = q; }); return s; }); }
  function along(s) {
    for (var i = 0; i < route.length; i++) {
      if (s > len[i] && i < route.length - 1) continue;
      var d = i ? len[i - 1] : 0, prev = i ? route[i - 1].p : route[0].p;
      for (var k = 0; k < route[i].road.length; k++) { var q = route[i].road[k], l = Math.hypot(q.x - prev.x, q.y - prev.y); if (d + l >= s && l > 0) { var f = (s - d) / l; return { x: prev.x + (q.x - prev.x) * f, y: prev.y + (q.y - prev.y) * f, dx: q.x - prev.x }; } d += l; prev = q; }
      return { x: route[i].p.x, y: route[i].p.y, dx: 1 };
    }
    return { x: atAngle(ringAngle(0, 9)).x, y: atAngle(ringAngle(0, 9)).y, dx: 1 };
  }
  function lastSeen() { var k = -1; route.forEach(function (r, i) { if (r.node.status === "seen") k = i; }); return k; }
  function drawVeil() {
    var g = veil.getContext("2d"), k = veil.width / SHEET.w; veilDirty = false;
    g.setTransform(1, 0, 0, 1, 0, 0); g.fillStyle = "#000"; g.fillRect(0, 0, veil.width, veil.height);
    g.setTransform(k, 0, 0, k, -SHEET.x * k, -SHEET.y * k); g.globalCompositeOperation = "lighten";
    function lift(x, y, r) { if (r < 3) return; var q = g.createRadialGradient(x, y, 0, x, y, r); q.addColorStop(0, "#fff"); q.addColorStop(0.62, "#fff"); q.addColorStop(1, "#000"); g.fillStyle = q; g.fillRect(x - r, y - r, 2 * r, 2 * r); }
    lift(FORT.x, FORT.y, 128);
    [90, 160, 232, 304, 374].forEach(function (x) { lift(x, 36, 74); }); lift(930, 562, 72); // the title and the rose are anybody's to read
    route.forEach(function (r, i) {
      var a = smooth(-80, 24, reach - len[i]), st = r.node.status;
      if (st !== "seen") a = st === "hidden" ? 0 : smooth(-6, 14, reach - (i ? len[i - 1] : 0)); // the next one stands at the fog's edge
      if (a > 0) { lift(r.p.x, r.p.y, (st === "seen" ? 92 : 58) * a); if (st === "seen" && r.leg) for (var j = 0; j < r.road.length; j += 3) lift(r.road[j].x, r.road[j].y, 72 * a); }
    });
    (map.features || []).forEach(function (f) { var q = PLACES[f]; if (q) lift(q.x, q.y, q.r * veilOf(f)); });
    g.globalCompositeOperation = "source-over";
    glx.set("uFog", veil, { plain: true });
  }
  function veilOf() { return walk ? smooth(0.55, 1, walk.t / walk.d) * (walk.first ? 1 : 1) : 1; }
  function drawRoad() {
    og.setTransform(1, 0, 0, 1, 0, 0); og.clearRect(0, 0, over.width, over.height);
    var r = ratio * cam.z, k = Math.pow(cam.z, -0.35); og.setTransform(r, 0, 0, r, over.width / 2 - cam.x * r, over.height / 2 - cam.y * r);
    og.lineCap = "round"; og.lineJoin = "round";
    var s = 0, prev = null, path = new Path2D(), ahead = new Path2D(), some = false, more = false, i, j;
    for (i = 0; i < route.length; i++) {
      var pts = route[i].road; prev = i ? route[i - 1].p : pts[0];
      if (i === 0) path.moveTo(prev.x, prev.y);
      for (j = 0; j < pts.length; j++) {
        var q = pts[j], l = Math.hypot(q.x - prev.x, q.y - prev.y);
        if (s + l <= reach) { path.lineTo(q.x, q.y); some = true; }
        else { if (s < reach) { var f = (reach - s) / l, c = { x: prev.x + (q.x - prev.x) * f, y: prev.y + (q.y - prev.y) * f }; path.lineTo(c.x, c.y); ahead.moveTo(c.x, c.y); some = true; } else ahead.moveTo(prev.x, prev.y); if (!walk && route[i].node.status !== "hidden") { ahead.lineTo(q.x, q.y); more = true; } }
        s += l; prev = q;
      }
    }
    if (some) { og.setLineDash([]); og.globalAlpha = 0.34; og.strokeStyle = "#f3e3bf"; og.lineWidth = 6.4 * k; og.stroke(path); og.globalAlpha = 0.92; og.strokeStyle = hour.night > 0.5 ? "#b2321c" : "#8c2212"; og.lineWidth = 2.7 * k; og.setLineDash([7 * k, 4.6 * k]); og.stroke(path); }
    if (more) { og.globalAlpha = 0.6; og.strokeStyle = hour.night > 0.5 ? "#d9c7a0" : "#3a2616"; og.lineWidth = 1.7 * k; og.setLineDash([0.1, 5 * k]); og.stroke(ahead); }
    if (map.destination) { // the one name the company was given: it stands over the fog
      og.setLineDash([]); og.globalAlpha = 0.9; og.fillStyle = hour.night > 0.5 ? "#cdd6e6" : "#3c2a1c"; og.textAlign = "center"; og.letterSpacing = "1.5px"; og.font = 22 * k + 'px "IM Fell English SC", Georgia, serif'; og.fillText(map.destination, 924, 74); og.letterSpacing = "0px";
      og.strokeStyle = og.fillStyle; og.lineWidth = 1.6 * k; og.stroke(new Path2D("M934 50 q26 -6 40 -20 M963 27 l12 2 l-3 12"));
    }
  }
  function placeThings() {
    var ks = clamp(0.58 + 0.52 * cam.z, 0.9, 2.25), km = clamp(0.95 + 0.72 * cam.z, 1.5, 3.1), a = sprites();
    Array.prototype.forEach.call(seals.children, function (el, i) {
      var r = route[i], x = (r.p.x - cam.x) * cam.z + W / 2, y = (r.p.y - cam.y) * cam.z + H / 2;
      el.style.transform = "translate(" + x.toFixed(1) + "px," + y.toFixed(1) + "px) scale(" + ks.toFixed(3) + ")";
      var up = r.node.status === "seen" ? reach >= len[i] - 1 : r.node.status !== "hidden" && (!walk || walk.t / walk.d > 0.9);
      if (el.classList.contains("up") !== up) { el.classList.toggle("up", up); if (up && walk && !walk.first) { el.classList.add("stamp"); if (opts.sound) opts.sound("stamp"); } }
    });
    var m = along(reach), hop = 0, tilt = 0;
    if (walk && walk.to > walk.from) { var beat = (reach - walk.from) / (walk.first ? 26 : 13); hop = Math.abs(Math.sin(beat * Math.PI)) * 5; tilt = Math.sin(beat * Math.PI * 2) * 3; if (Math.floor(beat) !== walk.beat) { walk.beat = Math.floor(beat); if (opts.sound && walk.beat % (walk.first ? 2 : 1) === 0) opts.sound("step"); } }
    var mx = (m.x - cam.x) * cam.z + W / 2 - 15 * ks, my = (m.y - cam.y) * cam.z + H / 2 + 7 * ks;
    man.style.transform = "translate(" + mx.toFixed(1) + "px," + (my - hop).toFixed(1) + "px) rotate(" + tilt.toFixed(1) + "deg) scale(" + km.toFixed(3) + ")";
    if (a.marker && !man.dataset.set) { man.dataset.set = "1"; var im = man.firstChild; im.style.left = a.marker[0] + "px"; im.style.top = a.marker[1] + "px"; im.style.width = a.marker[2] + "px"; im.style.height = a.marker[3] + "px"; }
    placeCard(ks);
  }

  // ---------- seals and the card ----------
  var FACE = { seen: "seal", ready: "seal_open", open: "seal_new" };
  function makeSeals() {
    var a = sprites();
    seals.innerHTML = route.map(function (r, i) {
      var f = FACE[r.node.status] || "seal_wait", b = a[f] || [-17, -15, 37, 32];
      return '<button class="mv-seal st-' + r.node.status + '" data-i="' + i + '" tabindex="-1" aria-label="' + esc(r.node.title || STATUS[r.node.status]) + '"><i></i><img alt="" draggable="false" src="' + URL + f + '.webp" style="left:' + b[0] + "px;top:" + b[1] + "px;width:" + b[2] + "px;height:" + b[3] + 'px"></button>';
    }).join("");
  }
  function shown() { return hover != null ? hover : sel; }
  function drawCard() {
    var i = shown(), r = route[i];
    Array.prototype.forEach.call(seals.children, function (el, k) { el.classList.toggle("on", k === i); });
    if (!r || walk || (hush && hover == null)) { card.hidden = true; return; }
    var html = opts.card ? opts.card(r.node, route.filter(function (q, k) { return q.leg === r.leg && k <= i; }).length) : esc(r.node.title);
    if (card.dataset.i !== String(i) || card._html !== html) { card.innerHTML = html; card._html = html; card.dataset.i = i; }
    card.hidden = false; placeCard();
  }
  function placeCard(ks) {
    var r = route[Number(card.dataset.i)]; if (card.hidden || !r) return;
    ks = ks || clamp(0.58 + 0.52 * cam.z, 0.9, 2.25);
    var x = (r.p.x - cam.x) * cam.z + W / 2, y = (r.p.y - cam.y) * cam.z + H / 2, w = card.offsetWidth, h = card.offsetHeight, gap = 13 * ks + 8, right = r.p.x < frameLeg(r.leg).x - 4 ? x - gap - w < 14 : x + gap + w < W - 14; // away from the middle of its leg
    card.style.transform = "translate(" + Math.round(right ? x + gap : x - gap - w) + "px," + Math.round(clamp(y - h * 0.42, 66, H - h - 120)) + "px)";
    card.style.visibility = x < -20 || y < 30 || x > W + 20 || y > H + 20 ? "hidden" : "";
  }
  function select(i, move) {
    if (i == null || !route[i] || route[i].node.status === "hidden") return;
    sel = i; hover = null; hush = false; drawCard();
    if (move) { var p = route[i].p, x = (p.x - cam.x) * cam.z + W / 2, y = (p.y - cam.y) * cam.z + H / 2; if (x < 150 || x > W - 330 || y < 130 || y > H - 170) flyTo({ x: p.x + 40 / cam.z, y: p.y, z: Math.max(cam.z, 1.5) }, 0.7); }
    if (opts.selected) opts.selected(route[i].node, route[i].leg);
  }
  function step(d) { var i = sel == null ? lastSeen() : sel; do { i += d; } while (route[i] && route[i].node.status === "hidden"); if (route[i]) select(i, true); }

  // ---------- the clock ----------
  function size() {
    var w = box.clientWidth, h = box.clientHeight, r = Math.min(window.devicePixelRatio || 1, 2);
    if (!w || (w === W && h === H && r * quality === ratio * 1 && land.width === Math.round(w * r * quality))) return;
    var first = !W; W = w; H = h; ratio = r * quality; land.width = Math.round(w * ratio); land.height = Math.round(h * ratio); over.width = Math.round(w * r); over.height = Math.round(h * r); og.k = r; bound(cam); if (first) cam = bound({ x: 500, y: 320, z: 0 }); dirty = true;
  }
  function busy() { return document.hidden || (window.Scene && Scene.active()) || document.querySelector("#overlay:not([hidden])"); }
  function frame(ts) {
    if (!running) return;
    if (!box.isConnected) { running = false; return; }
    requestAnimationFrame(frame);
    var dt = Math.min(0.1, (ts - (last || ts)) / 1000);
    if (busy()) { last = ts; return; }
    var moving = !!(fly || want || walk), pace = moving ? 0 : opts.still ? 0.4 : slowLand ? 0.25 : 0.030;
    if (!dirty && ts - last < pace * 1000) return;
    if (opts.still && !dirty && !moving) { last = ts; return; }
    last = ts; clock += dt; size();
    if (fly) { fly.t += dt; var t = ease(Math.min(1, fly.t / fly.d)); cam = { x: fly.a.x + (fly.b.x - fly.a.x) * t, y: fly.a.y + (fly.b.y - fly.a.y) * t, z: Math.exp(Math.log(fly.a.z) + (Math.log(fly.b.z) - Math.log(fly.a.z)) * t) }; if (fly.t >= fly.d) fly = null; }
    else if (want) { var q = 1 - Math.exp(-dt * 13); cam = { x: cam.x + (want.x - cam.x) * q, y: cam.y + (want.y - cam.y) * q, z: cam.z + (want.z - cam.z) * q }; if (Math.abs(cam.z - want.z) < 0.002 && Math.hypot(cam.x - want.x, cam.y - want.y) < 0.15) { cam = want; want = null; } }
    if (walk) advance(dt);
    draw();
    // a slow machine gets a coarser picture, then a stiller one, rather than a stutter
    if (moving && glx.kind === "webgl" && !document.hidden) { slow.push(dt); if (slow.length > 24) { var mid = slow.slice().sort()[12]; slow = []; if (mid > 0.045) { if (quality > 0.55) { quality = quality > 0.8 ? 0.72 : 0.5; W = 0; var keepCam = cam; size(); cam = bound(keepCam); } else slowLand = true; } } }
  }
  var slowLand = false;
  function draw() {
    if (!map || !W) return;
    dirty = false;
    if (veilDirty) drawVeil();
    glx.draw({ x: cam.x, y: cam.y, z: cam.z, ratio: ratio, time: opts.still ? 40 : clock, hour: hour, snow: !opts.still });
    var keep = ratio; ratio = og.k || ratio; drawRoad(); ratio = keep;
    placeThings();
  }
  function advance(dt) {
    walk.t += dt; var t = Math.min(1, walk.t / walk.d); reach = walk.from + (walk.to - walk.from) * (t < 0.92 ? ease(t / 0.92) : 1); veilDirty = true;
    if (!walk.free && !fly) { var m = along(reach), z = walk.first ? Math.min(1.75, cam.z + dt * 0.7) : cam.z, k = 1 - Math.exp(-dt * 3.2); cam = bound({ x: cam.x + (m.x + 20 - cam.x) * k, y: cam.y + (m.y - cam.y) * k, z: z }); }
    if (t >= 1) { var done = walk; walk = null; veilDirty = true; if (opts.walked) opts.walked(map.seen); if (done.first || done.free) { if (!done.free) flyTo(frameLeg(done.leg), 1.2); } drawCard(); }
  }
  function skipWalk() { if (walk) walk.t = walk.d; }

  // ---------- what app.js calls ----------
  /** Put the map into `host`. o: {still, hour, shown, leg, card(node, k), sound(name), selected(node, leg), walked(count)} */
  function show(host, data, o) {
    var fresh = !stage().isConnected, wasMap = map; opts = o || {}; map = data; hour = hour || hourOf(12);
    if (box.parentNode !== host) host.appendChild(box);
    box.classList.toggle("still", !!opts.still);
    route = buildRoute(map); measure(); makeSeals();
    size();
    var end = lastSeen(), to = end >= 0 ? len[end] : 0, from = opts.shown > 0 && route[opts.shown - 1] ? len[opts.shown - 1] : 0, go = end >= 0 && (opts.shown || 0) < map.seen && !opts.still;
    reach = go ? from : to; walk = null; veilDirty = true; hover = null;
    hush = false; sel = null; route.forEach(function (r, i) { if (sel == null && r.node.status !== "seen" && r.node.status !== "hidden") sel = i; }); if (sel == null) sel = end;
    var ready = pictures().then(function () {
      if (!box.isConnected || map !== data) return;
      host.classList.add("ready");
      if (go) {
        var first = !opts.shown && map.seen > 1;
        walk = { from: from, to: to, t: 0, d: first ? clamp(1.8 + (to - from) / 210, 2.6, 6.5) : clamp((to - from) / 42, 1.6, 3.4), first: first, leg: opts.leg, beat: -1 };
        if (fresh) { cam = bound({ x: 500, y: 320, z: 0 }); var s = along(from); flyTo({ x: s.x + 40, y: s.y, z: first ? 1.7 : 2.0 }, first ? 1.1 : 1.0); walk.t = -(first ? 0.7 : 0.9); }
      } else if (fresh) { cam = bound({ x: 500, y: 320, z: 0 }); flyTo(frameLeg(opts.leg), opts.quick ? 0 : 1.5); }
      drawCard(); draw(); start();
    });
    if (!wasMap) dirty = true;
    drawCard();
    return ready;
  }
  function start() { if (!running) { running = true; last = 0; requestAnimationFrame(frame); } }
  function active() { return !!(box && box.isConnected); }

  // hands on the map: drag, wheel, two fingers, a pinch
  var drag = null, touch = null;
  function inside(e) { return active() && !busy() && e.target.closest && e.target.closest(".mv"); }
  function local(e) { var b = box.getBoundingClientRect(); return { x: ((e.clientX - b.left) * W) / b.width, y: ((e.clientY - b.top) * H) / b.height }; }
  window.addEventListener("pointerdown", function (e) {
    if (!inside(e) || e.target.closest(".mv-card") || e.button > 1) return;
    drag = { x: e.clientX, y: e.clientY, sx: e.clientX, sy: e.clientY, far: false, seal: e.target.closest(".mv-seal") };
  });
  window.addEventListener("pointermove", function (e) {
    if (drag) {
      if (!drag.far && Math.hypot(e.clientX - drag.sx, e.clientY - drag.sy) > 5) { drag.far = true; box.classList.add("held"); }
      if (drag.far) { pan(drag.x - e.clientX, drag.y - e.clientY); if (want) { cam = want; want = null; } }
      drag.x = e.clientX; drag.y = e.clientY; return;
    }
    if (!active() || !e.target.closest) return;
    var s = e.target.closest(".mv-seal.up"), c = e.target.closest(".mv-card");
    if (s) { hoverOut = 0; if (hover !== Number(s.dataset.i)) { hover = Number(s.dataset.i); drawCard(); } }
    else if (!c && hover != null && !hoverOut) { hoverOut = setTimeout(function () { hoverOut = 0; hover = null; drawCard(); }, 260); }
    else if (c && hoverOut) { clearTimeout(hoverOut); hoverOut = 0; }
  });
  window.addEventListener("pointerup", function () {
    if (!drag) return; var d = drag; drag = null; box.classList.remove("held");
    if (!d.far && d.seal && d.seal.classList.contains("up")) select(Number(d.seal.dataset.i), false); else if (!d.far) skipWalk();
  });
  window.addEventListener("dblclick", function (e) { if (inside(e) && !e.target.closest(".mv-card, .mv-seal")) { var p = local(e); zoomAt(1.7, p.x, p.y); } });
  window.addEventListener("wheel", function (e) {
    if (!inside(e)) return;
    e.preventDefault(); e.stopPropagation();
    var k = e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? 400 : 1, dx = e.deltaX * k, dy = e.deltaY * k, p = local(e), now = performance.now();
    // two fingers on a touchpad move the map (small steps, both directions); a mouse wheel, like a pinch, zooms it
    if (!touch || now - touch.at > 260) touch = { pan: !e.ctrlKey && (dx !== 0 || Math.abs(dy) < 40), at: now }; touch.at = now;
    if (e.ctrlKey || !touch.pan) zoomAt(Math.exp(-clamp(dy, -60, 60) * (e.ctrlKey && Math.abs(dy) < 40 ? 0.012 : 0.0036)), p.x, p.y); else pan(dx, dy);
  }, { passive: false, capture: true });

  var STATUS = {
    seen: "Played", ready: "Opened · ready to play", open: "Ready to open", short: "Not enough supplies",
    tomorrow: "Opens tomorrow", locked: "Locked", queued: "Waiting", hidden: "Not yet", study: "After today's study",
  };
  window.CampaignMap = {
    url: URL,
    show: show, active: active, step: step, statusText: function (s) { return STATUS[s] || ""; }, legCount: P.length,
    selected: function () { var r = route[sel]; return r ? r.node : null; },
    leg: function (leg) { flyTo(frameLeg(leg), 0.9); route.some(function (r, i) { if (r.leg === leg && r.node.status !== "hidden") { select(leg === opts.leg && sel != null && route[sel].leg === leg ? sel : i, false); return true; } return false; }); },
    whole: function () { hush = true; drawCard(); flyTo({ x: 500, y: 320, z: 0 }, 0.8); }, zoom: function (f) { zoomAt(f, W / 2, H / 2); },
    /** While the camp is on screen and nothing happens: get the pictures ready, so that the map opens at once. */
    warm: function () { if (box) return; stage(); return pictures().catch(function () {}); },
    skip: skipWalk,
    _look: function () { return { cam: cam, kind: glx && glx.kind, walking: !!walk, reach: reach, quality: quality, ready: !!(glx && (glx.has("uDay") || glx.has("uNight"))), seals: route.length }; },
    _still: function (x, y, z) { fly = want = null; cam = bound({ x: x, y: y, z: z }); draw(); },
  };
})();
