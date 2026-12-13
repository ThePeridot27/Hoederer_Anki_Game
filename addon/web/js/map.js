/* The campaign map: the company's road from Vell Toll north, drawn as one SVG.
 * The Siege circles the fort; each later leg of the march is a stretch of road with one
 * node per episode. Legs not yet reached stay under fog, untitled and without nodes.
 * Data comes from the bridge (story.map): legs[{leg, title, reached, done, nodes[{id, status, title}]}].
 */
(function () {
  "use strict";
  var ESC = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return ESC[c]; }); }

  var W = 1000, H = 620;
  var FORT = { x: 160, y: 500 };
  var RING = 78;
  // Waypoints for legs 1..11 (leg i runs from P[i-1] to P[i]); P[0] is where the road leaves the fort.
  var P = [
    { x: 246, y: 440 }, { x: 236, y: 350 }, { x: 330, y: 300 }, { x: 452, y: 344 }, { x: 552, y: 276 },
    { x: 500, y: 190 }, { x: 612, y: 132 }, { x: 732, y: 186 }, { x: 806, y: 282 }, { x: 900, y: 236 },
    { x: 868, y: 140 }, { x: 936, y: 62 },
  ];

  function ctrl(a, b, sign) {
    var mx = (a.x + b.x) / 2, my = (a.y + b.y) / 2;
    var dx = b.x - a.x, dy = b.y - a.y, len = Math.sqrt(dx * dx + dy * dy) || 1;
    return { x: mx - (dy / len) * 26 * sign, y: my + (dx / len) * 26 * sign };
  }
  function bez(a, c, b, t) {
    var u = 1 - t;
    return { x: u * u * a.x + 2 * u * t * c.x + t * t * b.x, y: u * u * a.y + 2 * u * t * c.y + t * t * b.y };
  }
  function legGeom(leg) {
    var a = P[leg - 1], b = P[leg], c = ctrl(a, b, leg % 2 ? 1 : -1);
    return { a: a, b: b, c: c, d: "M" + a.x + " " + a.y + " Q" + c.x.toFixed(1) + " " + c.y.toFixed(1) + " " + b.x + " " + b.y };
  }
  // Siege nodes sit on a ring around the fort, from the gate (south) round to the road (north-east).
  function ringPoint(i, n) {
    var start = Math.PI * 0.55, end = Math.PI * 2.22;
    var a = n <= 1 ? end : start + ((end - start) * i) / (n - 1);
    return { x: FORT.x + RING * Math.cos(a), y: FORT.y + RING * Math.sin(a) };
  }
  function nodePoints(leg, n) {
    var pts = [];
    if (leg === 0) { for (var i = 0; i < n; i++) pts.push(ringPoint(i, n)); return pts; }
    var g = legGeom(leg);
    for (var j = 0; j < n; j++) pts.push(bez(g.a, g.c, g.b, (j + 1) / (n + 1)));
    return pts;
  }

  function terrain() {
    var s = '<g class="mp-terrain">';
    // ridgelines
    [[60, 300, 7], [380, 470, 6], [640, 380, 8], [700, 70, 6], [300, 120, 7], [860, 420, 5]].forEach(function (r) {
      var d = "M" + r[0] + " " + r[1];
      for (var k = 0; k < r[2]; k++) d += " l" + (14 + (k % 3) * 4) + " " + (k % 2 ? 16 : -18);
      s += '<path class="mp-ridge" d="' + d + '"/>';
    });
    // pines
    [[90, 420], [110, 432], [74, 438], [300, 420], [318, 436], [420, 230], [436, 244], [404, 246], [660, 300], [676, 312],
     [780, 120], [796, 132], [560, 440], [578, 452], [946, 330], [930, 344], [250, 200], [266, 212]].forEach(function (p) {
      s += '<path class="mp-pine" d="M' + p[0] + " " + (p[1] - 13) + " l-7 15 h14z M" + p[0] + " " + (p[1] - 6) + " l-9 15 h18z\"/>";
    });
    // rivers from the hills down to the plain
    var river = "M992 372 C930 392 884 360 822 382 S700 430 640 412 S530 392 480 430 S400 500 340 560 S300 600 286 620";
    s += '<path class="mp-river" d="' + river + '"/><path class="mp-river-hi" d="' + river + '"/>';
    // contour rings
    s += '<ellipse class="mp-contour" cx="560" cy="160" rx="120" ry="54"/><ellipse class="mp-contour" cx="560" cy="160" rx="80" ry="32"/>' +
      '<ellipse class="mp-contour" cx="840" cy="420" rx="90" ry="40"/><ellipse class="mp-contour" cx="360" cy="230" rx="70" ry="30"/>';
    return s + "</g>";
  }

  function fort(name) {
    var x = FORT.x, y = FORT.y;
    return '<g class="mp-fort"><circle class="mp-wall" cx="' + x + '" cy="' + y + '" r="' + (RING - 14) + '"/>' +
      '<path class="mp-keep" d="M' + (x - 16) + " " + (y + 12) + " v-18 l5 -6 v6 h6 v-10 l5 -6 l5 6 v10 h6 v-6 l5 6 v18z\"/>" +
      '<text class="mp-label fort-label" x="' + x + '" y="' + (y + RING + 26) + '">' + esc(name || "Vell Toll") + "</text></g>";
  }

  function nodeSvg(n, p, isNext) {
    var cls = "mp-node st-" + n.status + (isNext ? " is-next" : "");
    var tip = n.title ? esc(n.title) : (n.status === "hidden" ? "Not yet" : "");
    return '<g class="' + cls + '" data-action="map-node" data-id="' + esc(n.id) + '" transform="translate(' + p.x.toFixed(1) + " " + p.y.toFixed(1) + ')">' +
      (isNext ? '<circle class="halo" r="15"/>' : "") +
      '<circle class="dot" r="' + (n.status === "hidden" ? 4 : 7.5) + '"/>' +
      (tip ? "<title>" + tip + "</title>" : "") + "</g>";
  }

  function svg(map, selectedLeg) {
    var legs = map.legs || [];
    var next = map.next;
    var out = '<svg class="mp-svg" viewBox="0 0 ' + W + " " + H + '" preserveAspectRatio="xMidYMid meet" role="img" aria-label="Campaign map">' +
      '<defs><filter id="mpFog" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="22"/></filter>' +
      '<radialGradient id="mpGlow"><stop offset="0" stop-color="rgba(229,100,46,.55)"/><stop offset="1" stop-color="rgba(229,100,46,0)"/></radialGradient></defs>' +
      '<rect class="mp-paper" x="0" y="0" width="' + W + '" height="' + H + '" rx="10"/>' + terrain();
    // roads
    var roads = "", ahead = "", holes = "", labels = "", nodes = "";
    for (var leg = 1; leg < P.length; leg++) {
      var info = legs[leg] || { reached: false, nodes: [] };
      var g = legGeom(leg);
      var cls = "mp-road" + (info.done ? " done" : info.reached ? " reached" : " fogged") + (selectedLeg === leg ? " selected" : "");
      if (!info.reached) {
        ahead += '<path class="' + cls + '" d="' + g.d + '"/>';
      } else {
        roads += '<path class="' + cls + '" d="' + g.d + '"/>';
        roads += '<path class="mp-road-hit" data-action="map-leg" data-leg="' + leg + '" d="' + g.d + '"/>';
        [0.15, 0.5, 0.85].forEach(function (t) { var q = bez(g.a, g.c, g.b, t); holes += '<circle cx="' + q.x.toFixed(0) + '" cy="' + q.y.toFixed(0) + '" r="92"/>'; });
      }
      if (info.reached && info.title) {
        var lm = bez(g.a, g.c, g.b, 0.5);
        labels += '<text class="mp-label leg-label" x="' + (lm.x + 18).toFixed(0) + '" y="' + (lm.y - 16).toFixed(0) + '">' + esc(info.title) + "</text>";
      }
    }
    // the Siege ring and fort
    var l0 = legs[0] || { nodes: [] };
    // nodes
    legs.forEach(function (info) {
      if (!info.nodes || !info.nodes.length || info.leg >= P.length) return;
      var pts = nodePoints(info.leg, info.nodes.length);
      info.nodes.forEach(function (n, i) { nodes += nodeSvg(n, pts[i], next && next.id === n.id); });
    });
    // the company: a banner at the last played episode (or the fort)
    var here = FORT, found = false;
    legs.forEach(function (info) {
      if (!info.nodes || info.leg >= P.length) return;
      var pts = nodePoints(info.leg, info.nodes.length);
      info.nodes.forEach(function (n, i) { if (n.status === "seen") { here = pts[i]; found = true; } });
    });
    var banner = '<g class="mp-banner" transform="translate(' + here.x.toFixed(1) + " " + (here.y - (found ? 10 : 30)).toFixed(1) + ')">' +
      '<circle class="glow" r="22" fill="url(#mpGlow)"/><path class="pole" d="M0 0 v-26"/><path class="flag" d="M0 -26 h14 l-4 5 l4 5 h-14z"/></g>';
    var dest = map.destination
      ? '<text class="mp-label dest-label" x="' + P[P.length - 1].x + '" y="' + (P[P.length - 1].y - 16) + '">' + esc(map.destination) + "</text>" : "";
    holes = '<circle cx="' + FORT.x + '" cy="' + FORT.y + '" r="' + (RING + 92) + '"/>' + holes;
    var fogMask = '<mask id="mpReveal"><rect x="0" y="0" width="' + W + '" height="' + H + '" fill="white"/><g filter="url(#mpFog)" fill="black">' + holes + "</g></mask>";
    out += fogMask + roads + '<rect class="mp-fogrect" x="0" y="0" width="' + W + '" height="' + H + '" rx="10" mask="url(#mpReveal)"/>' + ahead +
      fort(l0.title) + labels + dest + nodes + banner +
      '<text class="mp-compass" x="964" y="600">N ↑</text></svg>';
    return out;
  }

  var STATUS = {
    seen: "Played", ready: "Opened · ready to play", open: "Ready to open", short: "Not enough supplies",
    tomorrow: "Opens tomorrow", locked: "Locked", queued: "Waiting", hidden: "Not yet",
  };

  window.CampaignMap = { svg: svg, statusText: function (s) { return STATUS[s] || ""; }, legCount: P.length };
})();
