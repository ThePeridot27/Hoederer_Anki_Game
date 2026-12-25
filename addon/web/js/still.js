/* The camp without a graphics card (D101): the same pictures and the same light as in place.js, added up on the processor.
 *
 * One picture, half the size, worked out again when the light has changed (once a minute, or when something happens), with
 * flames and a little snow drawn over it a few times a second. What was bought and what changes from day to day stands there
 * too. No moving eye, no smoke, no mist that drifts. place.js hands
 * over here by itself when WebGL2 isn't there or gives up; whoever calls Place.show never has to know.
 */
window.Still = function (T) { // T: what place.js lends
  "use strict";
  var W = 1040, H = 0, pl = null, base = null, top = null, buf = null, timer = 0, minute = 0, soon = 0, flakes = [], t0 = 0, fires = {};
  var clamp = function (x, a, b) { return x < a ? a : x > b ? b : x; };
  function pixels(im) { var c = document.createElement("canvas"); c.width = W; c.height = H; var x = c.getContext("2d", { willReadFrequently: true }); x.drawImage(im, 0, 0, W, H); return x.getImageData(0, 0, W, H).data; }
  function grey(im, hi) { var d = pixels(im), n = W * H, a = new Float32Array(n), lut = new Float32Array(256), i; for (i = 0; i < 256; i++) lut[i] = hi == null ? i / 255 : Math.pow(i / 255, 3) * hi; for (i = 0; i < n; i++) a[i] = lut[d[i * 4]]; return a; }
  function flame(im, S) { // the strip is grey: once, in the colours of a fire
    var c = document.createElement("canvas"); c.width = im.naturalWidth; c.height = im.naturalHeight; var x = c.getContext("2d"); x.drawImage(im, 0, 0); var q = x.getImageData(0, 0, c.width, c.height), d = q.data;
    for (var i = 0; i < d.length; i += 4) { var v = d[i] / 255, t = v * v * 1.4; d[i] = 255 * clamp(1.5 * Math.pow(t, .55), 0, 1); d[i + 1] = 255 * clamp(1.05 * Math.pow(t, .95), 0, 1); d[i + 2] = 255 * clamp(.62 * Math.pow(t, 1.8), 0, 1); d[i + 3] = 255 * clamp(t * 2.2, 0, 1); }
    x.putImageData(q, 0, 0); return { c: c, S: S, w: c.width / S.across, h: c.height / S.rows };
  }
  function edge(n, w, h) { var x = n % w, y = Math.floor(n / w); return Math.min(1, (Math.min(x, w - 1 - x, y, h - 1 - y) + .5) / 5); } // a piece begins softly
  /** Other things standing there: laid into the picture's numbers, each at its place. pieces: [{p: where and how big, im: [its lights, its colours]}] */
  function lay_in(p, pieces) {
    var hi = p.art.sets.n.hi, order = p.art.lights.concat(["z", "a"]);
    pieces.forEach(function (q) {
      var a = q.p.at, x0 = Math.round(a[0] * W), y0 = Math.round(a[1] * H), w = Math.min(W, Math.round(a[2] * W)) - x0, h = Math.min(H, Math.round(a[3] * H)) - y0; if (w < 1 || h < 1) return;
      var c = document.createElement("canvas"); c.width = w; c.height = h; var x = c.getContext("2d", { willReadFrequently: true }), read = function (im, sx, sy) { x.drawImage(im, sx, sy, q.p.w, q.p.h, 0, 0, w, h); return x.getImageData(0, 0, w, h).data; };
      order.forEach(function (k, i) {
        var d = read(q.im[0], (i % 5) * q.p.w, Math.floor(i / 5) * q.p.h), to = k === "z" ? buf.far : k === "a" ? buf.solid : buf.lights[k];
        for (var n = 0; n < w * h; n++) { var v = d[n * 4] / 255, j0 = (y0 + Math.floor(n / w)) * W + x0 + n % w, m = edge(n, w, h); to[j0] = to[j0] * (1 - m) + m * (k === "z" ? p.art.near * Math.pow(2, v * p.art.octaves) : k === "a" ? v : v * v * v * hi[k]); }
      });
      var d = read(q.im[1], 0, 0); for (var n = 0; n < w * h; n++) { var j = ((y0 + Math.floor(n / w)) * W + x0 + n % w) * 3; var m = edge(n, w, h); for (var e = 0; e < 3; e++) buf.col[j + e] = buf.col[j + e] * (1 - m) + m * Math.pow(d[n * 4 + e] / 255, 2.2); }
    });
  }
  function show(host, p, set, pieces) {
    pl = p; H = Math.round(W * p.art.size[1] / p.art.size[0]); var n = W * H, i, hi = p.art.sets[set].hi, im = p.set[set]; if (!base) { base = document.createElement("canvas"); top = document.createElement("canvas"); base.className = "pl-view"; top.className = "pl-view"; }
    base.width = W; base.height = H; host.insertBefore(top, host.firstChild); host.insertBefore(base, top); buf = { lights: {}, col: new Float32Array(n * 3), out: base.getContext("2d").createImageData(W, H) };
    p.art.lights.forEach(function (k) { buf.lights[k] = grey(im[k], hi[k]); }); var c = pixels(im.c), lut = new Float32Array(256); for (i = 0; i < 256; i++) lut[i] = Math.pow(i / 255, 2.2); for (i = 0; i < n; i++) { buf.col[i * 3] = lut[c[i * 4]]; buf.col[i * 3 + 1] = lut[c[i * 4 + 1]]; buf.col[i * 3 + 2] = lut[c[i * 4 + 2]]; }
    buf.solid = grey(im.a); buf.far = grey(im.z); for (i = 0; i < n; i++) buf.far[i] = p.art.near * Math.pow(2, buf.far[i] * p.art.octaves);
    if (!fires.fire) { var S = T.flames(); fires.fire = flame(S.im.fire, S.art.fire); fires.torch = flame(S.im.torch, S.art.torch); } if (!flakes.length) for (i = 0; i < 220; i++) flakes.push([Math.random(), Math.random(), Math.random()]);
    lay_in(p, pieces || []); draw(); start();
  }
  function draw() { // the sums of place.js, without what flickers
    if (!pl) return; var c = T.light(pl), n = W * H, L = buf.lights, keys = Object.keys(L).filter(function (k) { var q = c.by[k]; return q && q[0] + q[1] + q[2] > 1e-5; }), o = buf.out.data, r = new Float32Array(n), g = new Float32Array(n), b = new Float32Array(n), i, x, y;
    keys.forEach(function (k) { var a = L[k], q = c.by[k], q0 = q[0], q1 = q[1], q2 = q[2]; for (i = 0; i < n; i++) { var v = a[i]; r[i] += v * q0; g[i] += v * q1; b[i] += v * q2; } });
    var tone = new Uint8ClampedArray(4096), hz = pl.hz * H; for (i = 0; i < 4096; i++) { x = Math.pow(i / 4095, 2) * 12; tone[i] = 255 * Math.pow(clamp(x * (x * 2.51 + .03) / (x * (x * 2.43 + .59) + .14), 0, 1), 1 / 2.2); } var at = function (v) { return tone[Math.min(4095, (Math.sqrt(v * (1 / 12)) * 4095) | 0)]; };
    for (y = 0, i = 0; y < H; y++) {
      var up = Math.pow(clamp((hz - .30 * H - y) / hz * 1.5, 0, 1), .62), s0 = c.hor[0] + (c.zen[0] - c.hor[0]) * up, s1 = c.hor[1] + (c.zen[1] - c.hor[1]) * up, s2 = c.hor[2] + (c.zen[2] - c.hor[2]) * up;
      for (x = 0; x < W; x++, i++) {
        var j = i * 3, a = buf.solid[i], R = buf.col[j] * r[i], G = buf.col[j + 1] * g[i], B = buf.col[j + 2] * b[i], d = buf.far[i]; if (c.brim && d <= c.room) { var o = 1 / (1 + c.brim * (.21 * R + .72 * G + .07 * B)); R *= o; G *= o; B *= o; } else if (d > c.room) { R *= c.beyond; G *= c.beyond; B *= c.beyond; var f = 1 - Math.exp(-(d - 2.5) * c.fog); if (f > 0) { R += (c.fogC[0] - R) * f; G += (c.fogC[1] - G) * f; B += (c.fogC[2] - B) * f; } }
        if (a < .99) { R = s0 + (R - s0) * a; G = s1 + (G - s1) * a; B = s2 + (B - s2) * a; } var k = i * 4; o[k] = at(R); o[k + 1] = at(G); o[k + 2] = at(B); o[k + 3] = 255;
      }
    }
    base.getContext("2d").putImageData(buf.out, 0, 0); lay();
  }
  function lay() { // the part of the picture the window shows
    if (!base || !base.parentNode || !base.parentNode.clientWidth) return; var w = T.window(pl, base.parentNode); [base, top].forEach(function (c) { c.style.width = 100 / w[2] + "%"; c.style.height = 100 / w[3] + "%"; c.style.left = -100 * w[0] / w[2] + "%"; c.style.top = -100 * w[1] / w[3] + "%"; }); T.moved();
  }
  function tick() {
    if (!pl || document.visibilityState !== "visible") return; var t = (performance.now() - t0) / 1000, c = T.now(), x; if (top.width !== W) { top.width = W; top.height = H; } x = top.getContext("2d"); x.clearRect(0, 0, W, H); x.globalCompositeOperation = "lighter";
    var put = function (F, page, m, size, i) { var S = F.S, f = Math.floor(t * 12 + i * 17) % S.frames, h = size * pl.fy * H / page[2], w = h * S.ratio; x.drawImage(F.c, (f % S.across) * F.w, Math.floor(f / S.across) * F.h, F.w, F.h, page[0] * W - w / 2, page[1] * H - h * m, w, h); };
    var f = pl.art.fire; if (f && f.page[0] > 0 && f.page[0] < 1 && c.burn.fire > .03) put(fires.fire, f.page, .96, (.42 + 1.3 * clamp(c.burn.fire, 0, 1)) * (f.size || 1), 0); if (c.burn.torch > .05) pl.art.flames.forEach(function (q, i) { if (q.kind === "torch") put(fires.torch, q.page, .84, .62, i); });
    var many = Math.round(200 * Math.min(1, c.wet ? .7 : c.snow)); if (many && !pl.art.indoors) { x.globalCompositeOperation = "source-over"; x.fillStyle = "rgba(" + c.flake.map(function (v) { return Math.round(v); }).join(",") + ",.75)"; for (var i = 0; i < many; i++) { var q = flakes[i], s = 1 + q[2] * 2.2; x.fillRect(((q[0] + t * (.01 + .05 * c.gust) * (.5 + q[2])) % 1) * W, ((q[1] + t * (c.wet ? .7 : .07) * (.5 + q[2])) % 1) * H, c.wet ? 1 : s, c.wet ? 7 : s); } }
  }
  function start() { if (timer) return; t0 = t0 || performance.now(); timer = setInterval(tick, 85); minute = setInterval(draw, 60000); }
  function stop() { clearInterval(timer); clearInterval(minute); timer = minute = 0; }
  return { show: show, start: start, stop: stop, lay: function () { if (pl) lay(); }, again: function () { clearTimeout(soon); soon = setTimeout(function () { if (timer) draw(); }, 140); }, _draw: draw, _tick: tick, get canvas() { return base; } };
};
