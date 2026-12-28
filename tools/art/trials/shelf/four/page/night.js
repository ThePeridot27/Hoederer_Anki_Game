/* The sky over the camp: which constellations stand in it tonight, where, and what they are called. Their stars are real: places, brightness and
   colour from a star catalogue (tools/art/shelf/stars.py). No drawing here; shelf.js puts it on the screen. */
(function () {
  "use strict";
  var ALL = null, W = 1280, H = 680;
  function rng(seed) { var s = (seed * 2654435761) >>> 0; return function () { s = (s + 0x6d2b79f5) >>> 0; var t = Math.imul(s ^ (s >>> 15), s | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
  // a star's own colour, from its B-V: blue-white over yellow to orange
  var TINT = [[-.35, .66, .77, 1], [0, .80, .87, 1], [.35, .97, .97, 1], [.65, 1, .95, .86], [1, 1, .85, .67], [1.45, 1, .74, .49], [2, 1, .62, .36]];
  function tint(bv) { for (var i = 1; i < TINT.length; i++) if (bv <= TINT[i][0] || i === TINT.length - 1) { var a = TINT[i - 1], b = TINT[i], k = Math.min(1, Math.max(0, (bv - a[0]) / (b[0] - a[0]))); return [a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k, a[3] + (b[3] - a[3]) * k]; } }
  function seg(px, py, a, b) { var dx = b[0] - a[0], dy = b[1] - a[1], l = dx * dx + dy * dy, t = l ? Math.min(1, Math.max(0, ((px - a[0]) * dx + (py - a[1]) * dy) / l)) : 0; return Math.hypot(px - a[0] - dx * t, py - a[1] - dy * t); }
  function mags(q) { return Math.min.apply(null, q[2].map(function (s) { return s[2]; })); }
  /** topics: [{name, have, all}]. line: how far down the sky is open, 64 columns. Another seed, another sky. */
  function deal(topics, seed, line) {
    var r = rng(seed), n = Math.max(10 + Math.floor(r() * 5), Math.min(16, topics.length)), give = topics.map(function () { return 1; }), i, j, k;
    if (topics.length > 16) { var big = topics.map(function (t, i) { return i; }).sort(function (a, b) { return topics[b].all - topics[a].all; }).slice(0, 16); give = topics.map(function (t, i) { return big.indexOf(i) < 0 ? 0 : 1; }); }
    for (var left = n - give.reduce(function (a, b) { return a + b; }, 0); left > 0; left--) { var best = -1, most = -1; for (i = 0; i < topics.length; i++) if (topics.length < 4 || give[i] < 3) { var v = topics[i].all / Math.pow(give[i] + 1, 1.3) * (.85 + .3 * r()); if (v > most) { most = v; best = i; } } if (best < 0) break; give[best]++; }
    var want = []; topics.forEach(function (t, i) { for (var j = 0; j < give[i]; j++) want.push([i, j, give[i]]); });
    // some that everybody knows, the rest as they come; no two the same
    var bag = ALL.map(function (q) { return [r() + (mags(q) < 2.2 ? .35 : 0) + (q[2].length > 5 ? .15 : 0), q]; }).sort(function (a, b) { return b[0] - a[0]; }).slice(0, want.length).map(function (q) { return q[1]; }), out = [];
    bag.sort(function (a, b) { return b[1] - a[1]; }); want.sort(function () { return r() - .5; });
    var floor = function (x) { return Math.min(430, line[Math.max(0, Math.min(63, Math.floor(x / 20)))] - 16); };
    bag.forEach(function (q, b) {
      var size = (24 + 18 * Math.sqrt(q[1])) * (.92 + .22 * r()), best = null, score = -1e9;
      for (var go = 0; go < 420; go++) {
        if ((go === 200 || go === 310) && score < 0) size *= .84;
        var a = (r() * 2 - 1) * 1.25, c = Math.cos(a), s = Math.sin(a), x = 50 + r() * (W - 100), y = 60 + r() * 350, P = q[2].map(function (p) { return [x + (p[0] * c - p[1] * s) * size, y + (p[0] * s + p[1] * c) * size]; }), ok = 1e9, hid = 0;
        for (i = 0; i < P.length && ok > -200; i++) { var p = P[i]; ok = Math.min(ok, p[0] - 26, W - 26 - p[0], p[1] - 46, floor(p[0]) - p[1]); if (p[0] > 280 && p[0] < 1000 && p[1] > 205) hid++; }
        if (ok < 0) ok = ok * 4 - 100; else ok = 40; ok -= 90 * hid / P.length;
        for (k = 0; k < out.length && ok > score; k++) { var o = out[k], near = 1e9; for (i = 0; i < P.length; i++) { for (j = 0; j < o.L.length; j++) near = Math.min(near, seg(P[i][0], P[i][1], o.P[o.L[j][0]], o.P[o.L[j][1]])); } for (j = 0; j < o.P.length; j++) for (i = 0; i < q[3].length; i++) near = Math.min(near, seg(o.P[j][0], o.P[j][1], P[q[3][i][0]], P[q[3][i][1]])); ok = Math.min(ok, near < 30 ? near * 3 - 120 : Math.min(near, 95) - 20); }
        if (ok > score) { score = ok; best = { P: P, c: c, s: s, x: x, y: y, size: size }; }
      }
      if (!best || score < -60) return; var w = want[out.length]; if (!w) return;
      var M = function (p) { return [best.x + (p[0] * best.c - p[1] * best.s) * best.size, best.y + (p[0] * best.s + p[1] * best.c) * best.size]; };
      out.push({ name: q[0], topic: w[0], part: w[1], of: w[2], P: best.P, L: q[3], stars: q[2].map(function (p, i) { return best.P[i].concat([p[2], tint(p[3])]); }), extra: q[4].map(function (p) { return M(p).concat([p[2], tint(p[3])]); }) });
    });
    // whatever found no room leaves its topic to the others of the same one; a topic without any takes the place of a third or second one
    topics.forEach(function (t, i) { if (!give[i] || out.some(function (o) { return o.topic === i; })) return; var rich = out.filter(function (o) { return out.filter(function (e) { return e.topic === o.topic; }).length > 1; }); if (rich.length) rich[rich.length - 1].topic = i; });
    topics.forEach(function (t, i) { var m = out.filter(function (o) { return o.topic === i; }); m.forEach(function (o, j) { o.part = j; o.of = m.length; }); });
    return out;
  }
  /** How far a constellation shines when its topic is held so far: a topic with two or three fills them one after the other. */
  function shine(o, topics) { var t = topics[o.topic]; return t && t.all ? Math.min(1, Math.max(0, t.have / t.all * o.of - o.part)) : 0; }
  function at(figs, x, y) { var best = null, d = 24; figs.forEach(function (o) { o.L.forEach(function (l) { var q = seg(x, y, o.P[l[0]], o.P[l[1]]); if (q < d) { d = q; best = o; } }); }); return best; }
  window.Night = { load: function (url) { return fetch(url).then(function (r) { return r.json(); }).then(function (j) { ALL = j; }); }, deal: deal, shine: shine, at: at, rng: rng };
})();
