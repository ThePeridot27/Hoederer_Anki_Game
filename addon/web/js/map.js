/* The campaign map (D69): Luke's own map, inked into the back of the company ledger as the
 * company marches. Everything is drawn here in SVG from a fixed seed, so it looks the same on
 * every visit.
 *
 * Layers, bottom to top: ledger paper (grain, stains, ruled lines, margin); the whole country in
 * faint pencil (what can be seen from far off, unnamed); the same country in iron-gall ink where
 * the company has been (a soft mask around every place reached); the story's marks, only those
 * that played episodes have revealed (the `map` knot tags); then the road, the episodes, the
 * company's banner, the compass, the cartouche and the margin tally of the company.
 * Nothing that hasn't been reached is named, inked or marked, so the map can't spoil anything.
 *
 * Data comes from the bridge (story.map): legs[{leg, title, reached, done, nodes[{id, status, title}]}],
 * next, features[], count.
 */
(function () {
  "use strict";
  var ESC = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return ESC[c]; }); }

  var W = 1000, H = 640;
  var FORT = { x: 214, y: 508 }, RING = 84;
  // the drawing sits in a window inside the page (right of the margin) that zooms to where the company is
  var IX = 64, IY = 8, IW = 1000 - 72, IH = 640 - 16;
  // Where each leg of the march ends. Leg i runs from P[i-1] to P[i]; P[0] is the river crossing
  // below Vell Toll, where the Siege (leg 0, around the fort) hands over to the march.
  var P = [
    { x: 262, y: 404 }, { x: 452, y: 262 }, { x: 560, y: 214 }, { x: 640, y: 272 }, { x: 702, y: 362 },
    { x: 802, y: 420 }, { x: 870, y: 338 }, { x: 826, y: 236 }, { x: 884, y: 168 }, { x: 930, y: 116 },
    { x: 958, y: 70 }, { x: 980, y: 42 },
  ];

  // ---------- a seeded random stream ----------
  function rng(seed) {
    var a = seed >>> 0;
    return function () {
      a = (a + 0x6d2b79f5) >>> 0;
      var t = a;
      t = Math.imul(t ^ (t >>> 15), t | 1);
      t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  function f1(n) { return Math.round(n * 10) / 10; }

  // ---------- geometry ----------
  function ctrl(a, b, sign) {
    var mx = (a.x + b.x) / 2, my = (a.y + b.y) / 2, dx = b.x - a.x, dy = b.y - a.y, len = Math.sqrt(dx * dx + dy * dy) || 1;
    return { x: mx - (dy / len) * 24 * sign, y: my + (dx / len) * 24 * sign };
  }
  function bez(a, c, b, t) { var u = 1 - t; return { x: u * u * a.x + 2 * u * t * c.x + t * t * b.x, y: u * u * a.y + 2 * u * t * c.y + t * t * b.y }; }
  function legGeom(leg) {
    var a = P[leg - 1], b = P[leg], c = ctrl(a, b, leg % 2 ? 1 : -1);
    return { a: a, b: b, c: c, d: "M" + a.x + " " + a.y + " Q" + f1(c.x) + " " + f1(c.y) + " " + b.x + " " + b.y };
  }
  function ringAngle(i, n) { var start = Math.PI * 0.62, end = Math.PI * 1.9; return n <= 1 ? end : start + ((end - start) * i) / (n - 1); }
  function atAngle(a) { return { x: FORT.x + RING * Math.cos(a), y: FORT.y + RING * Math.sin(a) * 0.86 }; }
  function ringPoint(i, n) { return atAngle(ringAngle(i, n)); }
  function nodePoints(leg, n) {
    var pts = [], i;
    if (leg === 0) { for (i = 0; i < n; i++) pts.push(ringPoint(i, n)); return pts; }
    var g = legGeom(leg);
    for (i = 0; i < n; i++) pts.push(bez(g.a, g.c, g.b, (i + 1) / (n + 1)));
    return pts;
  }
  function near(p, q, r) { var dx = p.x - q.x, dy = p.y - q.y; return dx * dx + dy * dy < r * r; }
  function nearRoad(p, r) {
    if (near(p, FORT, RING + 30)) return true;
    for (var leg = 1; leg < P.length; leg++) {
      var g = legGeom(leg);
      for (var t = 0; t <= 1; t += 0.1) if (near(p, bez(g.a, g.c, g.b, t), r)) return true;
    }
    return false;
  }

  // ---------- the country (generated once) ----------
  var RIVER_MAIN = "M64 430 C120 418 170 452 236 418 S330 380 398 410 S520 452 600 420 S690 380 742 392 S860 452 994 430";
  var RIVER_SIDE = "M700 30 C690 110 720 160 700 230 S660 320 708 372 S760 470 740 632";
  var country = null;
  function buildCountry() {
    var R = rng(1729), mtn = "", shade = "", hills = "", pines = "", ripples = "", flats = "";
    function peak(x, y, s) {
      var w = s * (0.9 + R() * 0.4), h = s * (1.0 + R() * 0.5), ty = y - h;
      mtn += "M" + f1(x - w) + " " + f1(y) + " Q" + f1(x - w * 0.45) + " " + f1(ty + h * 0.3) + " " + f1(x) + " " + f1(ty) +
        " Q" + f1(x + w * 0.4) + " " + f1(ty + h * 0.35) + " " + f1(x + w) + " " + f1(y) + " ";
      var n = 3 + Math.floor(s / 4);
      for (var i = 1; i <= n; i++) {
        var t = i / (n + 1), sx = x + w * t * 0.92, sy = ty + h * t * 1.05;
        shade += "M" + f1(sx) + " " + f1(sy) + " l" + f1(w * 0.18 + R() * 2) + " " + f1(h * (0.55 - t * 0.35)) + " ";
      }
      if (s > 13) mtn += "M" + f1(x - w * 0.22) + " " + f1(ty + h * 0.28) + " l" + f1(w * 0.12) + " " + f1(-h * 0.06) + " l" + f1(w * 0.14) + " " + f1(h * 0.08) + " ";
    }
    // the range the company must cross, from the western hills to the far north-east
    [[300, 150, 70], [400, 120, 60], [500, 115, 60], [610, 120, 60], [700, 96, 56], [790, 120, 70], [880, 210, 70], [960, 260, 50], [930, 70, 40], [560, 560, 50], [660, 590, 40], [940, 420, 40], [180, 220, 50]].forEach(function (c) {
      for (var i = 0; i < 9; i++) {
        var x = c[0] + (R() - 0.5) * c[2] * 2, y = c[1] + (R() - 0.5) * c[2] * 0.9;
        if (x > 80 && x < W - 20 && y > 30 && !nearRoad({ x: x, y: y }, 26)) peak(x, y, 9 + R() * 10);
      }
    });
    // low hills
    for (var k = 0; k < 46; k++) {
      var hx = 90 + R() * 870, hy = 300 + R() * 300;
      if (nearRoad({ x: hx, y: hy }, 30) || near({ x: hx, y: hy }, FORT, 120)) continue;
      var hw = 7 + R() * 7;
      hills += "M" + f1(hx - hw) + " " + f1(hy) + " Q" + f1(hx) + " " + f1(hy - hw * 0.9) + " " + f1(hx + hw) + " " + f1(hy) + " ";
      hills += "M" + f1(hx + hw * 0.2) + " " + f1(hy - hw * 0.35) + " l" + f1(hw * 0.35) + " " + f1(hw * 0.3) + " ";
    }
    // forests
    function pine(x, y, s) {
      pines += "M" + f1(x) + " " + f1(y) + " v" + f1(-s) + " M" + f1(x - s * 0.42) + " " + f1(y - s * 0.32) + " L" + f1(x) + " " + f1(y - s * 0.95) +
        " L" + f1(x + s * 0.42) + " " + f1(y - s * 0.32) + " M" + f1(x - s * 0.3) + " " + f1(y - s * 0.62) + " L" + f1(x) + " " + f1(y - s * 1.12) + " L" + f1(x + s * 0.3) + " " + f1(y - s * 0.62) + " ";
    }
    [[300, 330, 120, 70, 70], [190, 330, 90, 60, 40], [420, 360, 80, 40, 24], [560, 330, 70, 50, 26], [620, 180, 60, 40, 18],
     [830, 300, 50, 40, 16], [130, 530, 50, 40, 18], [380, 560, 80, 40, 24], [880, 520, 60, 50, 18],
     [620, 500, 60, 40, 20], [780, 250, 50, 40, 16], [980, 340, 30, 50, 12], [520, 300, 40, 30, 12]].forEach(function (g) {
      for (var i = 0; i < g[4]; i++) {
        var a = R() * Math.PI * 2, r = Math.sqrt(R()), x = g[0] + Math.cos(a) * g[2] * r, y = g[1] + Math.sin(a) * g[3] * r;
        if (x < 80 || nearRoad({ x: x, y: y }, 16) || near({ x: x, y: y }, FORT, 110)) continue;
        pine(x, y, 6 + R() * 5);
      }
    });
    for (var q = 0; q < 40; q++) ripples += "M" + f1(90 + R() * 880) + " " + f1(392 + R() * 50) + " q3 -2 6 0 t6 0 ";
    for (var s = 0; s < 220; s++) {
      var a2 = R() * Math.PI * 2, r2 = Math.sqrt(R());
      flats += "M" + f1(820 + Math.cos(a2) * 95 * r2) + " " + f1(480 + Math.sin(a2) * 45 * r2) + " h0.7 ";
    }
    country = { mtn: mtn, shade: shade, hills: hills, pines: pines, ripples: ripples, flats: flats };
    return country;
  }
  function countryLayer(cls) {
    var c = country || buildCountry();
    return '<g class="' + cls + '">' +
      '<path class="c-river-wash" d="' + RIVER_MAIN + '"/><path class="c-river" d="' + RIVER_MAIN + '"/>' +
      '<path class="c-river-wash thin" d="' + RIVER_SIDE + '"/><path class="c-river thin" d="' + RIVER_SIDE + '"/>' +
      '<path class="c-ripple" d="' + c.ripples + '"/><path class="c-flats" d="' + c.flats + '"/>' +
      '<path class="c-hill" d="' + c.hills + '"/><path class="c-mtn" d="' + c.mtn + '"/><path class="c-shade" d="' + c.shade + '"/>' +
      '<path class="c-pine" d="' + c.pines + '"/></g>';
  }

  // ---------- the paper ----------
  var paperCache = null;
  function paper() {
    if (paperCache) return paperCache;
    var R = rng(77), stains = "", fox = "", rules = "";
    [[180, 130, 120, 0.6], [760, 520, 160, 0.5], [880, 90, 90, 0.45], [430, 600, 110, 0.4]].forEach(function (s) {
      stains += '<ellipse cx="' + s[0] + '" cy="' + s[1] + '" rx="' + s[2] + '" ry="' + f1(s[2] * 0.7) + '" fill="url(#mpStain)" opacity="' + s[3] + '"/>' +
        "";
    });
    for (var i = 0; i < 40; i++) fox += '<circle cx="' + f1(R() * W) + '" cy="' + f1(R() * H) + '" r="' + f1(0.6 + R() * 2.2) + '"/>';
    for (var y = 92; y < H - 20; y += 30) rules += "M70 " + y + " H" + (W - 18) + " ";
    paperCache = '<rect class="mp-page" x="6" y="6" width="' + (W - 12) + '" height="' + (H - 12) + '" rx="6"/>' +
      '<rect x="6" y="6" width="' + (W - 12) + '" height="' + (H - 12) + '" rx="6" filter="url(#mpGrain)" opacity="0.5"/>' +
      stains + '<g class="mp-fox">' + fox + "</g>" +
      '<path class="mp-rule" d="' + rules + '"/><path class="mp-margin" d="M58 8 V' + (H - 8) + " M62 8 V" + (H - 8) + '"/>';
    return paperCache;
  }

  // ---------- the story's marks ----------
  // Vell Toll, drawn the old way: a little castle in elevation on its hill (keep, curtain wall, two towers, gatehouse)
  function block(x0, x1, top, bottom) {
    var w = x1 - x0, n = Math.max(2, Math.round(w / 7)), step = w / (2 * n - 1), d = "M" + x0 + " " + bottom + " V" + (top - 4);
    for (var i = 0; i < 2 * n - 1; i++) d += " H" + f1(x0 + step * (i + 1)) + " V" + (i % 2 === 0 ? top : top - 4);
    return '<path class="bk" d="' + d + " V" + bottom + ' Z"/>';
  }
  function fort(name) {
    var x = FORT.x, y = FORT.y;
    var mound = "M" + (x - 66) + " " + (y + 30) + " Q" + x + " " + (y + 12) + " " + (x + 66) + " " + (y + 30);
    var hatch = "";
    for (var i = 0; i < 9; i++) { var hx = x - 56 + i * 14; hatch += "M" + hx + " " + (y + 30 - (i > 1 && i < 7 ? 4 : 1)) + " l-4 7 "; }
    return '<g class="mk-fort"><path class="mound" d="' + mound + '"/><path class="hatch" d="' + hatch + '"/>' +
      block(x - 22, x + 4, y - 44, y - 2) + '<path class="slit" d="M' + (x - 9) + " " + (y - 34) + " v7 M" + (x - 9) + " " + (y - 20) + ' v5"/>' +
      block(x - 36, x + 36, y - 8, y + 24) +
      block(x - 50, x - 32, y - 22, y + 26) + block(x + 32, x + 50, y - 22, y + 26) +
      '<path class="slit" d="M' + (x - 41) + " " + (y - 12) + " v6 M" + (x + 41) + " " + (y - 12) + " v6 M" + (x - 41) + " " + (y + 4) + " v6 M" + (x + 41) + " " + (y + 4) + ' v6"/>' +
      block(x - 11, x + 11, y - 18, y + 24) +
      '<path class="door" d="M' + (x - 6) + " " + (y + 24) + " V" + (y + 10) + " Q" + x + " " + (y + 2) + " " + (x + 6) + " " + (y + 10) + " V" + (y + 24) + ' Z"/>' +
      '<path class="stone" d="M' + (x - 30) + " " + (y + 4) + " h8 M" + (x + 18) + " " + (y + 10) + " h9 M" + (x - 26) + " " + (y + 15) + " h7 M" + (x - 18) + " " + (y - 30) + ' h7"/>' +
      '<text class="lbl caps" x="' + x + '" y="' + f1(y + RING * 0.86 + 34) + '">' + esc(name || "Vell Toll") + "</text></g>";
  }
  function siegeArc(a0, a1) {
    var a = atAngle(a0), b = atAngle(a1);
    return "M" + f1(a.x) + " " + f1(a.y) + " A" + RING + " " + f1(RING * 0.86) + " 0 " + (a1 - a0 > Math.PI ? 1 : 0) + " 1 " + f1(b.x) + " " + f1(b.y);
  }
  function lances() {
    var R = rng(5), s = "", fires = "";
    for (var i = 0; i < 26; i++) {
      var a = Math.PI * (0.05 + R() * 0.55), r = RING + 48 + R() * 26, x = FORT.x + Math.cos(a) * r * 1.3, y = FORT.y + Math.sin(a) * r * 0.55 + 6;
      if (y > H - 28 || x < 80) continue;
      s += "M" + f1(x - 5) + " " + f1(y) + " L" + f1(x) + " " + f1(y - 8) + " L" + f1(x + 5) + " " + f1(y) + " Z M" + f1(x) + " " + f1(y - 8) + " v-3 ";
      if (R() < 0.25) fires += '<circle cx="' + f1(x + 8) + '" cy="' + f1(y - 2) + '" r="1.6"/>';
    }
    return '<g class="mk-lances"><path d="' + s + '"/><g class="fires">' + fires + "</g>" +
      '<text class="lbl it" x="' + (FORT.x + 176) + '" y="' + (FORT.y + 70) + '">the Lances</text></g>';
  }
  function goatPath() {
    return '<g class="mk-goat"><path d="M' + (FORT.x + 20) + " " + (FORT.y - 50) + " l-10 -8 l15 -8 l-12 -8 l16 -7 L" + P[0].x + " " + P[0].y + '"/>' +
      '<text class="lbl it sm end" x="' + (P[0].x - 14) + '" y="' + (P[0].y - 8) + '">goat path</text></g>';
  }
  function crossing() {
    var x = P[0].x, y = P[0].y;
    return '<g class="mk-cross"><path d="M' + (x - 12) + " " + (y - 5) + " l24 10 M" + (x - 12) + " " + (y + 5) + ' l24 -10"/></g>';
  }
  function ring() {
    var g = legGeom(1), p = bez(g.a, g.c, g.b, 0.2), cx = p.x - 26, cy = p.y + 8, s = "";
    for (var i = 0; i < 20; i++) { var a = (i / 20) * Math.PI * 2; s += '<circle cx="' + f1(cx + Math.cos(a) * 14) + '" cy="' + f1(cy + Math.sin(a) * 8) + '" r="0.9"/>'; }
    return '<g class="mk-ring">' + s + "</g>";
  }
  function white() {
    var cx = 250, cy = 262, d = "";
    for (var i = 0; i < 4; i++) d += "M" + (cx - 30 + i * 6) + " " + (cy - 6 + i * 6) + " q16 -10 32 0 t32 0 ";
    return '<g class="mk-white"><path d="' + d + '"/><text class="lbl it sm" x="' + (cx - 34) + '" y="' + (cy + 34) + '">the white</text></g>';
  }
  function town(named) {
    var x = P[1].x + 22, y = P[1].y + 2, houses = "", R = rng(31);
    for (var i = 0; i < 9; i++) { var hx = x - 24 + R() * 40, hy = y + 8 + R() * 14; houses += "M" + f1(hx) + " " + f1(hy) + " h5 v-4 l-2.5 -3 l-2.5 3 z "; }
    return '<g class="mk-town"><path class="houses" d="' + houses + '"/>' +
      '<path class="stack" d="M' + (x + 22) + " " + (y + 20) + " v-24 h5 v24\"/>" +
      '<path class="smoke" d="M' + (x + 24) + " " + (y - 8) + ' q-6 -8 2 -14 t-2 -14 t6 -12"/>' +
      '<text class="lbl ' + (named ? "caps" : "it") + ' sm" x="' + (x - 4) + '" y="' + (y + 44) + '">' + (named ? "Grauwacke" : "a mining town") + "</text></g>";
  }
  // the road the ore goes down, out of the town to the east
  function oreRoad() {
    var x = P[1].x + 52, y = P[1].y + 16;
    return '<g class="mk-ore"><path d="M' + x + " " + y + " q26 16 54 10 t58 12 t50 -2 m-9 -6 l10 6 l-9 7\"/>" +
      '<text class="lbl it sm" x="' + (x + 58) + '" y="' + (y + 42) + '">the ore road</text></g>';
  }
  // a turned-down corner, held by a tin
  function fold() {
    return '<g class="mk-fold"><path class="shade" d="M734 566 Q800 500 918 414 L926 430 Q812 512 746 574 z"/>' +
      '<path class="back" d="M726 556 L910 406 Q838 420 790 450 Q742 490 726 556 z"/>' +
      '<path class="crease" d="M726 556 L910 406"/><circle class="tin" cx="782" cy="482" r="11"/><circle class="tin" cx="782" cy="482" r="7.5"/>' +
      '<text class="lbl it sm end" x="694" y="512">folded under</text></g>';
  }
  function destination() {
    return '<g class="mk-dest"><path d="M884 66 q30 -8 54 -26 m-12 -2 l12 2 l-4 11"/>' +
      '<text class="lbl caps sm" x="900" y="86">Kesselhall</text></g>';
  }

  // ---------- furniture ----------
  var furnCache = null;
  function furniture() {
    if (furnCache) return furnCache;
    var x = 930, y = 560, star = "", ticks = "", i;
    for (i = 0; i < 8; i++) {
      var a = (i * Math.PI) / 4 - Math.PI / 2, r = i % 2 === 0 ? 34 : 19;
      var p = { x: x + Math.cos(a) * r, y: y + Math.sin(a) * r };
      var l = { x: x + Math.cos(a - 0.4) * 8, y: y + Math.sin(a - 0.4) * 8 }, rr = { x: x + Math.cos(a + 0.4) * 8, y: y + Math.sin(a + 0.4) * 8 };
      star += '<path class="' + (i === 0 ? "pt red" : "pt") + '" d="M' + x + " " + y + " L" + f1(l.x) + " " + f1(l.y) + " L" + f1(p.x) + " " + f1(p.y) + ' Z"/>' +
        '<path class="pt light" d="M' + x + " " + y + " L" + f1(rr.x) + " " + f1(rr.y) + " L" + f1(p.x) + " " + f1(p.y) + ' Z"/>';
    }
    for (i = 0; i < 32; i++) {
      var b = (i * Math.PI) / 16, ri = i % 4 === 0 ? 36.5 : 39;
      ticks += "M" + f1(x + Math.cos(b) * ri) + " " + f1(y + Math.sin(b) * ri) + " L" + f1(x + Math.cos(b) * 42) + " " + f1(y + Math.sin(b) * 42) + " ";
    }
    var compass = '<g class="mk-compass"><circle class="plate" cx="' + x + '" cy="' + y + '" r="50"/><circle cx="' + x + '" cy="' + y + '" r="42"/><circle cx="' + x + '" cy="' + y + '" r="36"/><path class="ticks" d="' + ticks + '"/>' + star +
      '<circle class="hub" cx="' + x + '" cy="' + y + '" r="2.4"/><text class="lbl caps" x="' + x + '" y="' + (y - 48) + '">N</text></g>';
    var sx = 440, sy = 610, bars = "";
    for (i = 0; i < 4; i++) bars += '<rect x="' + (sx + i * 30) + '" y="' + sy + '" width="30" height="5" class="' + (i % 2 ? "w" : "b") + '"/>';
    var scale = '<g class="mk-scale">' + bars + '<text class="lbl it sm" x="' + (sx + 60) + '" y="' + (sy - 9) + '">four days’ march</text></g>';
    var cart = '<g class="mk-cart"><path class="frame" d="M84 22 h268 q10 0 10 10 v40 q0 10 -10 10 h-268 q-10 0 -10 -10 v-40 q0 -10 10 -10 z"/>' +
      '<path class="frame thin" d="M90 28 h256 q6 0 6 6 v36 q0 6 -6 6 h-256 q-6 0 -6 -6 v-36 q0 -6 6 -6 z"/>' +
      '<path class="curl" d="M74 52 q-14 -10 -4 -22 q8 -8 14 2 M362 52 q14 -10 4 -22 q-8 -8 -14 2"/>' +
      '<text class="title" x="218" y="57">The March North</text>' +
      '<text class="sub" x="218" y="73">in Luke’s hand, at the back of the ledger</text></g>';
    furnCache = { ink: compass, cart: cart };
    return furnCache;
  }
  function scale(zoom) {
    var sx = 440, sy = 612, u = 30 * zoom, bars = "";
    for (var i = 0; i < 4; i++) bars += '<rect x="' + f1(sx + i * u) + '" y="' + sy + '" width="' + f1(u) + '" height="5" class="' + (i % 2 ? "w" : "b") + '"/>';
    return '<g class="mk-scale">' + bars + '<text class="lbl it sm" x="' + f1(sx + u) + '" y="' + (sy - 9) + '">four days\u2019 march</text></g>';
  }
  function crop(legs, feats) {
    var b = { x0: FORT.x - RING - 70, x1: FORT.x + RING + 200, y0: FORT.y - RING - 60, y1: FORT.y + RING + 60 };
    function add(p, r) { b.x0 = Math.min(b.x0, p.x - r); b.x1 = Math.max(b.x1, p.x + r); b.y0 = Math.min(b.y0, p.y - r); b.y1 = Math.max(b.y1, p.y + r); }
    add(P[0], 50);
    for (var leg = 1; leg < P.length; leg++) {
      if (!(legs[leg] || {}).reached) continue;
      var g = legGeom(leg); add(g.a, 70); add(g.b, 100); add(g.c, 50);
    }
    if (feats.white) add({ x: 250, y: 262 }, 70);
    if (feats.ore_road) add({ x: P[1].x + 200, y: P[1].y + 40 }, 40);
    if (feats.fold) add({ x: 800, y: 490 }, 100);
    var aspect = IW / IH, w = Math.max(b.x1 - b.x0, 700), h = b.y1 - b.y0;
    if (w / h < aspect) w = h * aspect; else h = w / aspect;
    if (w >= W) { w = W; h = W / aspect; return { x: 0, y: (H - h) / 2, w: w, h: h }; }
    var x = Math.min(Math.max((b.x0 + b.x1) / 2 - w / 2, 0), W - w);
    var y = h >= H ? (H - h) / 2 : Math.min(Math.max((b.y0 + b.y1) / 2 - h / 2, 0), H - h);
    return { x: x, y: y, w: w, h: h };
  }
  function tally(count) {
    if (count == null) return "";
    var marks = "", x = 22, y = 132, groups = Math.floor(count / 5), rest = count % 5, i, j;
    for (i = 0; i < groups; i++) {
      var gy = y + i * 20;
      for (j = 0; j < 4; j++) marks += "M" + (x + j * 5) + " " + gy + " v12 ";
      marks += "M" + (x - 3) + " " + (gy + 10) + " L" + (x + 19) + " " + (gy + 2) + " ";
    }
    for (j = 0; j < rest; j++) marks += "M" + (x + j * 5) + " " + (y + groups * 20) + " v12 ";
    return '<g class="mk-tally"><text class="lbl caps sm" x="31" y="' + (y - 12) + '">' + count + '</text><path d="' + marks + '"/></g>';
  }

  // ---------- episodes ----------
  function nodeSvg(n, p, isNext) {
    var cls = "mp-node st-" + n.status + (isNext ? " is-next" : "");
    var tip = n.title ? esc(n.title) : (n.status === "hidden" ? "Not yet" : "");
    var mark;
    if (n.status === "seen") mark = '<circle class="back" r="11.5"/><circle class="dot" r="8.5"/><path class="tick" d="M-4 0.3 l2.8 3 l5.4 -6"/>';
    else if (n.status === "ready") mark = '<circle class="back" r="15.5"/><circle class="seal" r="13"/><circle class="seal-in" r="8"/>';
    else if (n.status === "hidden") mark = '<circle class="dot" r="3.6"/>';
    else mark = '<circle class="back" r="14"/><circle class="ring" r="11"/>';
    return '<g class="' + cls + '" data-action="map-node" data-id="' + esc(n.id) + '" transform="translate(' + f1(p.x) + " " + f1(p.y) + ')">' +
      (isNext ? '<circle class="halo" r="19"/>' : "") + '<circle class="hit" r="18"/>' + mark + (tip ? "<title>" + tip + "</title>" : "") + "</g>";
  }

  var DEFS = "<defs>" +
    '<filter id="mpGrain" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.85" numOctaves="2" seed="3"/>' +
    '<feColorMatrix values="0 0 0 0 0.35  0 0 0 0 0.25  0 0 0 0 0.12  0 0 0 0.55 0"/></filter>' +
    '<filter id="mpRough" x="-2%" y="-2%" width="104%" height="104%"><feTurbulence type="fractalNoise" baseFrequency="0.035" numOctaves="2" seed="9" result="n"/>' +
    '<feDisplacementMap in="SourceGraphic" in2="n" scale="2.6"/></filter>' +
    '<filter id="mpSoft" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="34"/></filter>' +
    '<radialGradient id="mpStain"><stop offset="0" stop-color="#8a6a3c" stop-opacity="0.16"/><stop offset="0.7" stop-color="#8a6a3c" stop-opacity="0.06"/><stop offset="1" stop-color="#8a6a3c" stop-opacity="0"/></radialGradient>' +
    '<radialGradient id="mpEdge" cx="50%" cy="50%" r="72%"><stop offset="0.62" stop-color="#3a2410" stop-opacity="0"/><stop offset="1" stop-color="#3a2410" stop-opacity="0.26"/></radialGradient>' +
    '<pattern id="mpHatch" width="4" height="4" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><path d="M0 0 v4" stroke="#2a1f16" stroke-width="0.9"/></pattern>' +
    '<radialGradient id="mpSeal"><stop offset="0" stop-color="#c2412a"/><stop offset="0.7" stop-color="#8e2a1b"/><stop offset="1" stop-color="#5e1a10"/></radialGradient>';

  function svg(map, selectedLeg) {
    var legs = map.legs || [], next = map.next, feats = {};
    (map.features || []).forEach(function (f) { feats[f] = 1; });
    var holes = '<ellipse cx="' + FORT.x + '" cy="' + FORT.y + '" rx="190" ry="150"/>';
    var roads = "", ahead = "", labels = "", nodes = "";
    for (var leg = 1; leg < P.length; leg++) {
      var info = legs[leg] || { reached: false, nodes: [] }, g = legGeom(leg);
      if (!info.reached) { ahead += '<path class="mp-road ahead" d="' + g.d + '"/>'; continue; }
      [0.1, 0.4, 0.7, 1].forEach(function (t) { var q = bez(g.a, g.c, g.b, t); holes += '<circle cx="' + f1(q.x) + '" cy="' + f1(q.y) + '" r="120"/>'; });
      roads += '<path id="mpLeg' + leg + '" class="mp-road' + (info.done ? " done" : " reached") + (selectedLeg === leg ? " selected" : "") + '" d="' + g.d + '"/>' +
        '<path class="mp-road-hit" data-action="map-leg" data-leg="' + leg + '" d="' + g.d + '"/>';
      if (info.title && !(leg === 2 && feats.town)) labels += '<text class="lbl leg" dy="-15"><textPath href="#mpLeg' + leg + '" startOffset="50%" text-anchor="middle">' + esc(info.title) + "</textPath></text>";
    }
    if (feats.town) holes += '<circle cx="' + P[1].x + '" cy="' + P[1].y + '" r="110"/>';
    var here = { x: FORT.x, y: FORT.y - 44 };
    legs.forEach(function (info) {
      if (!info.nodes || !info.nodes.length || info.leg >= P.length) return;
      var pts = nodePoints(info.leg, info.nodes.length);
      info.nodes.forEach(function (n, k) {
        nodes += nodeSvg(n, pts[k], next && next.id === n.id);
        if (n.status === "seen") here = { x: pts[k].x - 30, y: pts[k].y + 7 };
      });
    });
    var banner = '<g class="mp-banner" transform="translate(' + f1(here.x) + " " + f1(here.y) + ')"><ellipse class="shadow" cx="3" cy="0.5" rx="6" ry="1.8"/>' +
      '<path class="pole" d="M0 0 v-28"/><circle class="knob" cy="-29" r="1.6"/><path class="flag" d="M0.8 -27 q9 -3 18 0 l-6 5.5 l6 5.5 q-9 -3 -18 0 z"/></g>';
    var marks = (feats.lances ? lances() : "") + (feats.goat_path ? goatPath() : "") + (feats.crossing ? crossing() : "") +
      (feats.ring ? ring() : "") + (feats.white ? white() : "") + (feats.town ? town((legs[2] || {}).reached) : "") +
      (feats.ore_road ? oreRoad() : "") + (feats.fold ? fold() : "");
    // the Siege's track: inked as far as the episodes reached, pencil after
    var l0 = legs[0] || {}, n0 = (l0.nodes || []).length, siege = "", k = 0;
    (l0.nodes || []).forEach(function (n, i) { if (n.status !== "hidden") k = i; });
    if (n0 > 1) {
      var a0 = ringAngle(0, n0), aK = ringAngle(k, n0), aE = ringAngle(n0 - 1, n0);
      if (k > 0) siege += '<path class="mp-road ' + (l0.done ? "done" : "reached") + (selectedLeg === 0 ? " selected" : "") + '" d="' + siegeArc(a0, aK) + '"/>';
      if (aK < aE) siege += '<path class="mp-road ahead" d="' + siegeArc(aK, aE) + '"/>';
      siege += '<path class="mp-road-hit" data-action="map-leg" data-leg="0" d="' + siegeArc(a0, aE) + '"/>';
    }
    var v = crop(legs, feats), zoom = IW / v.w, furn = furniture();
    return '<svg class="mp-svg" viewBox="0 0 ' + W + " " + H + '" preserveAspectRatio="xMidYMid meet" role="img" aria-label="Campaign map">' +
      DEFS + "</defs>" + paper() +
      '<svg x="' + IX + '" y="' + IY + '" width="' + IW + '" height="' + IH + '" viewBox="' + [v.x, v.y, v.w, v.h].map(f1).join(" ") + '" preserveAspectRatio="xMidYMid meet">' +
      '<defs><mask id="mpInked"><rect x="-50" y="-50" width="' + (W + 100) + '" height="' + (H + 100) + '" fill="black"/><g fill="white" filter="url(#mpSoft)">' + holes + "</g></mask></defs>" +
      '<g class="mp-pencil">' + countryLayer("country pencil") + "</g>" +
      '<g class="mp-ink" mask="url(#mpInked)" filter="url(#mpRough)">' + countryLayer("country ink") + "</g>" +
      '<g class="mp-ahead">' + ahead + "</g>" +
      '<g class="mp-marks" filter="url(#mpRough)">' + marks + fort(l0.title) + "</g>" +
      '<g filter="url(#mpRough)">' + siege + roads + "</g>" + labels + nodes + banner + "</svg>" +
      '<g class="mp-marks" filter="url(#mpRough)">' + furn.ink + scale(zoom) + tally(map.count) + (map.destination ? destination() : "") + "</g>" + furn.cart +
      '<rect x="6" y="6" width="' + (W - 12) + '" height="' + (H - 12) + '" rx="6" fill="url(#mpEdge)" pointer-events="none"/>' +
      "</svg>";
  }

  var STATUS = {
    seen: "Played", ready: "Opened · ready to play", open: "Ready to open", short: "Not enough supplies",
    tomorrow: "Opens tomorrow", locked: "Locked", queued: "Waiting", hidden: "Not yet", study: "After today's study",
  };

  window.CampaignMap = { svg: svg, statusText: function (s) { return STATUS[s] || ""; }, legCount: P.length };
})();
