/* Reflection (D98): Luke's mind as black water with one light for each word, and the empty places under it, where every
 * lamp is one word (or one card of the medic's shelf).
 *
 * Player: what happens in the dark is written in here. Don't read it if you want to meet it yourself.
 *
 * WebGL2, no libraries. The places are stretches ("bays") modelled in Blender, one per word (tools/art/reflection). Their
 * light was worked out beforehand, one lamp at a time (img/reflection/*_a.webp, *_b.webp), so here it only has to be added
 * up: each bay sums its own lamp, two on either side and a soft remainder. That is why every word can be dimmed on its own
 * at almost no cost.
 *
 * One layer behind the page, kept for good, used three ways:
 *   open()    the whole window: the water, sinking into a place, walking through it
 *   beside()  behind a card: the word's own door and lamp, while the card stays plain HTML in front
 *   lights()  after a session: the lights that were answered come on, one by one
 * It only shows what hoederer/reflection.py reads from Anki; nothing here can grade, schedule or pay. Without WebGL2, and
 * whenever something fails to load, the game goes on without it.
 *
 * Main parts: words and their light · GL helpers · the water · the places · the camera · beside a card · after a session ·
 * the panels · the loop.
 */
(function () {
  "use strict";
  var A = {}; // lent by app.js: call, leave, study, clarity
  var BASE = (function () { var s = document.currentScript && document.currentScript.src; return s ? s.replace(/js\/reflection\.js.*$/, "img/reflection/") : "img/reflection/"; })();
  var root = null, canvas = null, gl = null, dead = false; // dead: this computer can't draw it
  var opt = { horror: "full", calm: false, volume: .5, ambience: true };
  var TAU = Math.PI * 2, PITCH = -.74, FOV = .66; // the water is seen from one height and angle
  var clamp = function (x, a, b) { return x < a ? a : x > b ? b : x; };
  var mix = function (a, b, t) { return a + (b - a) * t; };
  var smooth = function (a, b, x) { x = clamp((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); };
  var ease = function (t) { return t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2; };
  function rnd(i) { var x = Math.sin(i * 127.1 + 11.7) * 43758.5453; return x - Math.floor(x); }
  function fmt(n) { return Number(n).toLocaleString("en-US"); }
  function many(n, one, more) { return fmt(n) + " " + (n === 1 ? one : more || one + "s"); }

  // ---------- words and their light ----------
  // W: {id, region, w, r, m, st, S, ago, dec, place, at} · P: places · st: n not met, l lost, u not counted, c being learned, h held
  var W = [], P = [], META = window.REFLECTION_ART || {}, days = 0, byId = {}, homes = {}, loaded = null;
  // Anki's own curve (FSRS): how likely a word is still there after t days, if it lasts S days
  function recall(w) { return Math.pow(1 + (Math.pow(.9, -1 / w.dec) - 1) * (w.ago + days) / w.S, -w.dec); }
  // The numbers themselves fall slowly, so the light exaggerates them: 97% is full, 74% is out
  function strength(w) {
    if (w.st === "n") return .05;
    if (w.st === "c") return .15 * smooth(5, 1.5, w.ago + days); // a candle burns down in a few days
    if (w.st !== "h") return 0;
    return smooth(.74, .97, recall(w));
  }
  function warmth(w) { return w.st === "c" ? 1 : w.st === "h" ? smooth(3, 90, w.S) : 0; }
  function stage(w) { return w.st === "n" ? 0 : w.st === "h" && w.S >= 60 ? 2 : 1; }
  function lampColor(w) {
    if (w.st === "c") return [1, .52, .17];
    var k = warmth(w); return [mix(.86, 1, k), mix(.97, .74, k), mix(.90, .44, k)];
  }
  function flicker(w, i, t) {
    if (w.lit != null) { // just answered: a tube that catches
      var a = t - w.lit; if (a > 1.1 || a < 0) w.lit = null;
      else return a < .04 ? .2 : a < .12 ? 1.25 : a < .24 ? .05 : a < .30 ? .8 : a < .42 ? .12 : 1 + .18 * Math.exp(-(a - .42) * 5);
    }
    if (w.st === "c") return .82 + .12 * Math.sin(t * 7.3 + i) + .10 * Math.sin(t * 12.9 + i * 2.3) * Math.sin(t * 3.1);
    var L = w.L; if (w.st !== "h" || L > .72 || L < .02) return 1;
    var slot = Math.floor(t * 11 + i * 3.7), bad = (.72 - L) * .9; // the weaker, the more often it drops out
    var spell = rnd(Math.floor(t / 1.7 + i * .37) + i * 13) < bad;
    return spell && rnd(slot + i * 71) < .5 ? .18 : 1 - .06 * rnd(slot);
  }
  function share(p) { p.lit = p.words.reduce(function (a, i) { return a + (W[i].L > .3 ? 1 : 0); }, 0) / p.words.length; }
  function relight(w) { // one word, or all of them
    if (w) { w.L = strength(w); share(P[w.place]); } else { W.forEach(function (x) { x.L = strength(x); }); P.forEach(share); }
    waterDirty = true;
  }
  function take(w, light) { w.st = light[0]; w.S = light[1] || 1; w.ago = light[2] || 0; w.dec = light[3] || .5; relight(w); }

  /** What reflection.py sends: regions of places of words. The shelf lies far off over the same water. */
  function accept(data) {
    putBack(); W = []; P = []; byId = {}; homes = {}; place = null; hover = -1; going++; changed = false;
    (data.regions || []).forEach(function (reg, ri) {
      byId[reg.key] = {};
      var mine = [];
      reg.places.forEach(function (p) {
        var pi = P.length, q = { key: p.key, title: p.title, kana: p.kana, kind: p.kind, region: reg.key, r: p.r, x: p.x + ri * 170, z: p.z, words: [] };
        p.words.forEach(function (a, k) {
          var w = { id: a[0], region: reg.key, w: a[1], r: a[2], m: a[3], place: pi, at: k, L: 0, lit: null, shown: null };
          byId[reg.key][w.id] = w; q.words.push(W.length); W.push(w); w.st = a[4]; w.S = a[5] || 1; w.ago = a[6]; w.dec = a[7] || .5;
        });
        P.push(q); mine.push(q);
      });
      homes[reg.key] = fit(mine);
    });
    W.forEach(function (w) { w.L = strength(w); }); P.forEach(share); waterDirty = true;
    if (gl) buildWater();
    loaded = data; session.list = renew(session.list); if (end) end.list = renew(end.list);
    if (mode === "beside") { var b = side; side = null; if (!b || !beside(b.region, b.id, b)) close(); } else if (mode === "dive" || mode === "place" || mode === "rise") toWater();
    return W.length;
  }
  function renew(list) { return list.map(function (w) { var n = (byId[w.region] || {})[w.id]; if (n) { n.star = w.star; n.shown = w.shown; } return n; }).filter(Boolean); }
  /** The nearest camera from which every cluster of a region is in the picture. */
  function fit(ps) {
    var x0 = 1e9, x1 = -1e9, z0 = 1e9, z1 = -1e9, c = Math.cos(PITCH), s = Math.sin(PITCH), t = Math.tan(FOV / 2), a = 16 / 9;
    var front = ps.length && ps[0].region !== "words" ? 2.4 : 0; // room for the topics' names
    ps.forEach(function (p) { x0 = Math.min(x0, p.x - p.r); x1 = Math.max(x1, p.x + p.r); z0 = Math.min(z0, p.z - p.r); z1 = Math.max(z1, p.z + p.r); });
    var cx = (x0 + x1) / 2, best = null;
    function sees(d, z) { return ps.every(function (p) { return [[-Math.max(p.r, front), 0], [Math.max(p.r, front), 0], [0, -p.r], [0, p.r + front]].every(function (o) { var dx = p.x + o[0] - cx, dy = s * d, dz = p.z + o[1] - (z + c * d), w = dy * s - dz * c, ny = (dy * c + dz * s) / (w * t); return Math.abs(dx / (w * t * a)) < .97 && ny < .84 && ny > -.86; }); }); }
    for (var d = 24; d < 260 && !best; d += 1) for (var z = z0; z <= z1 + 6 && !best; z += .5) if (sees(d, z)) best = { x: cx, z: z, d: d };
    best = best || { x: cx, z: (z0 + z1) / 2, d: 260 }; best.pitch = PITCH; best.w = (x1 - x0) / 2; best.h = (z1 - z0) / 2; return best;
  }

  // ---------- small matrices ----------
  function mul(a, b) { var o = new Float32Array(16); for (var c = 0; c < 4; c++) for (var r = 0; r < 4; r++) { var s = 0; for (var k = 0; k < 4; k++) s += a[k * 4 + r] * b[c * 4 + k]; o[c * 4 + r] = s; } return o; }
  function persp(fov, asp, n, f, shift) { var t = 1 / Math.tan(fov / 2), o = new Float32Array(16); o[0] = t / asp; o[5] = t; o[8] = -(shift || 0); o[10] = (f + n) / (n - f); o[11] = -1; o[14] = 2 * f * n / (n - f); return o; }
  function look(e, yaw, pitch) {
    var cy = Math.cos(yaw), sy = Math.sin(yaw), cp = Math.cos(pitch), sp = Math.sin(pitch);
    var f = [sy * cp, sp, -cy * cp], r = [cy, 0, sy], u = [r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0]];
    return new Float32Array([r[0], u[0], -f[0], 0, r[1], u[1], -f[1], 0, r[2], u[2], -f[2], 0, -(r[0] * e[0] + r[1] * e[1] + r[2] * e[2]), -(u[0] * e[0] + u[1] * e[1] + u[2] * e[2]), f[0] * e[0] + f[1] * e[1] + f[2] * e[2], 1]);
  }
  function project(m, x, y, z) { var w = m[3] * x + m[7] * y + m[11] * z + m[15]; return [(m[0] * x + m[4] * y + m[8] * z + m[12]) / w, (m[1] * x + m[5] * y + m[9] * z + m[13]) / w, w]; }

  // ---------- GL helpers ----------
  // Programs are only started here and collected later: asking for one at once would hold the page until it is ready.
  var pending = [], async_ = null;
  function program(vs, fs) {
    var p = gl.createProgram(), o = { p: p, u: {}, s: [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]].map(function (s) {
      var x = gl.createShader(s[0]); gl.shaderSource(x, "#version 300 es\nprecision highp float;\n" + s[1]); gl.compileShader(x); gl.attachShader(p, x); return x;
    }) };
    gl.linkProgram(p); pending.push(o); return o;
  }
  function collect() {
    pending.splice(0).forEach(function (o) {
      if (!gl.getProgramParameter(o.p, gl.LINK_STATUS)) throw new Error("shader: " + (gl.getShaderInfoLog(o.s[0]) || gl.getShaderInfoLog(o.s[1]) || gl.getProgramInfoLog(o.p)));
      for (var i = 0, n = gl.getProgramParameter(o.p, gl.ACTIVE_UNIFORMS); i < n; i++) { var nm = gl.getActiveUniform(o.p, i).name; o.u[nm.replace("[0]", "")] = gl.getUniformLocation(o.p, nm); }
    });
  }
  function vao(list) { // list: [buffer, location, size, type, normalised, stride, offset, divisor]
    var v = gl.createVertexArray(); gl.bindVertexArray(v);
    list.forEach(function (a) { gl.bindBuffer(gl.ARRAY_BUFFER, a[0]); gl.enableVertexAttribArray(a[1]); gl.vertexAttribPointer(a[1], a[2], a[3], a[4], a[5], a[6]); if (a[7]) gl.vertexAttribDivisor(a[1], a[7]); });
    return v;
  }
  function buffer(data, use) { var b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, data, use || gl.STATIC_DRAW); return b; }
  function texture(src, srgb, mips) {
    var t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, true); gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE);
    gl.texImage2D(gl.TEXTURE_2D, 0, srgb ? gl.SRGB8_ALPHA8 : gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, src);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, mips ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    if (mips) { gl.generateMipmap(gl.TEXTURE_2D); if (aniso) gl.texParameterf(gl.TEXTURE_2D, aniso.TEXTURE_MAX_ANISOTROPY_EXT, 4); }
    return t;
  }
  function image(url) { var i = new Image(); i.src = url; return i.decode().then(function () { return i; }, function () { throw new Error(url); }); }
  // Pictures go to the graphics card one at a time, with room for a frame between them.
  var queue = Promise.resolve();
  function inTurn(make) { var p = queue.then(function () { return new Promise(function (k) { setTimeout(k, 24); }); }).then(make); queue = p.catch(function () {}); return p; }
  var FINISH = "vec3 finish(vec3 c, vec2 px) { c = c * (c * 2.51 + .03) / (c * (c * 2.43 + .59) + .14); c = pow(clamp(c, 0., 1.), vec3(1. / 2.2));" +
    " return c + (fract(52.9829189 * fract(dot(px, vec2(.06711056, .00583715)))) - .5) / 200.; }\n";
  var RIPPLE = "uniform vec4 uRip[8]; uniform float uT;\n" +
    "vec3 ripples(vec2 p) { vec2 g = vec2(0.); float h = 0.; for (int i = 0; i < 8; i++) { float age = uT - uRip[i].z; if (age < 0. || age > 7.) continue; vec2 d = p - uRip[i].xy; float r = length(d) + 1e-3, f = r - age * 4.2;" +
    " float a = uRip[i].w * exp(-age * .75) * exp(-f * f * .55) * sin(f * 3.4); h += a; g += d / r * a; } return vec3(g, h); }\n";
  var BAYFS = FINISH +
    "in vec2 vUv; in vec3 vP; in vec3 vN; in vec3 vW; in float vT; out vec4 o; uniform sampler2D uC, uA, uB, uRef; uniform vec3 uS[2], uL[6], uCamP, uFog; uniform vec2 uWet, uRes; uniform float uExp, uThick, uGloss, uT, uRefl;\n" +
    "void main() { bool floor_ = vN.z > .9 && vP.z < .004; if (uRefl > .5 && (floor_ || vP.z < 0.)) discard;\n" +
    " vec3 a = texture(uA, vUv).rgb, b = texture(uB, vUv).rgb; a *= a * uS[0]; b *= b * uS[1]; vec3 alb = texture(uC, vUv).rgb;\n" +
    " vec3 l = uL[0] * a.r + uL[1] * a.g + uL[2] * a.b + uL[3] * b.r * smoothstep(0., .8, vT) + uL[4] * b.g * smoothstep(1., .2, vT) + uL[5] * b.b;\n" +
    " vec3 c = alb * l; vec3 v = uCamP - vW; float d = length(v);\n" +
    " if (floor_ && uRefl < .5) { float n = sin(vW.x * 2.1 + sin(vW.z * 1.3) * 1.4) * sin(vW.z * 1.7 + vW.x * .6) * .5 + .5; float w = mix(uWet.x, uWet.y, vT); w = smoothstep(.30, .62, w + n * .28 * smoothstep(0., .4, w)); w = max(w, smoothstep(.75, .95, mix(uWet.x, uWet.y, vT)));\n" +
    "  float cs = v.y / d, fr = pow(1. - cs, 4.); vec2 rip = vec2(sin(vW.z * 7. + uT * .9 + sin(vW.x * 5.) * 1.2) + sin(vW.x * 9. - uT * .7), 0.) * .0024 * w * clamp(4. / d, .25, 1.); vec2 q = gl_FragCoord.xy / uRes;\n" +
    "  float bl = (1. - w) * .010; vec3 r = texture(uRef, q + rip).rgb * .4 + texture(uRef, q + rip + vec2(0., bl)).rgb * .3 + texture(uRef, q + rip - vec2(0., bl)).rgb * .3;\n" +
    "  c = mix(c, c * .34, w) + r * mix(uGloss * (.10 + .75 * fr), .14 + .82 * fr, w); }\n" +
    " c = mix(uFog, c, exp(-max(0., d - 1.) * uThick)); c *= uExp; o = uRefl > .5 ? vec4(c / uExp, 1.) : vec4(finish(c, gl_FragCoord.xy), 1.); }";
  var pWater, pLight, pGlyph, pFly, pBay, pGlass, pLamp, pHalo, quadVao, glassVao, flyBuf, flyVao, blank, half, aniso;
  /** The programs and fixed shapes, made once. Throws where WebGL2 isn't what it claims to be. */
  function build() {
    pending = []; async_ = gl.getExtension("KHR_parallel_shader_compile"); aniso = gl.getExtension("EXT_texture_filter_anisotropic"); half = gl.getExtension("EXT_color_buffer_float") || gl.getExtension("EXT_color_buffer_half_float");
    pWater = program("layout(location=0) in vec2 p; out vec2 v; void main() { v = p; gl_Position = vec4(p, 0., 1.); }", FINISH + RIPPLE +
    "in vec2 v; out vec4 o; uniform vec3 uCam, uF, uR, uU; uniform vec2 uTan; uniform float uDim;\n" +
    "void main() { vec3 d = normalize(uF + v.x * uTan.x * uR + v.y * uTan.y * uU); vec3 c;\n" +
    " vec3 mist = vec3(.016, .024, .032);\n" +
    " if (d.y > -.004) c = mist * exp(-d.y * 7.); else { float t = -uCam.y / d.y; vec2 q = uCam.xz + d.xz * t; float far = exp(-t * .0085);\n" +
    "  vec2 g = .018 * vec2(cos(q.x * .55 + q.y * .21 + uT * .33) + .6 * cos(q.x * 1.3 - q.y * .8 - uT * .52), cos(q.y * .63 - q.x * .17 - uT * .28) + .6 * cos(q.y * 1.5 + q.x * .7 + uT * .47));\n" +
    "  vec2 e = q * 1.9 + vec2(sin(q.y * .9 + uT * .4), sin(q.x * .8 - uT * .3)); float near = exp(-t * .016); g += near * .034 * vec2(cos(e.x * 1.1 + e.y * 2.3 + uT * .8) + cos(e.x * 2.7 - e.y * 1.3 - uT * 1.1), cos(e.y * 2.1 - e.x * .6 + uT * .9) + cos(e.y * 3.4 + e.x * 1.7 - uT * 1.3));\n" +
    "  vec3 rp = ripples(q); g += rp.xy * .20; vec3 n = normalize(vec3(-g.x, 1., -g.y)); vec3 r = reflect(d, n);\n" +
    "  float fr = .03 + .97 * pow(1. - max(0., dot(-d, n)), 5.); float sky = pow(max(0., 1. - abs(r.y) * 1.15), 3.);\n" +
    "  float glint = pow(max(0., dot(r, normalize(vec3(.12, .62, -1.)))), 26.); c = vec3(.0016, .0030, .0044) + mist * (fr * 1.9 + sky * .16) + vec3(.055, .075, .09) * glint * .42 + vec3(.10, .13, .15) * max(0., rp.z) * .22; c = mix(mist, c, far); }\n" +
    " float vig = 1. - .35 * dot(v, v) * .5; o = vec4(finish(c * vig * uDim * 1.45, gl_FragCoord.xy), 1.); }");
    pLight = program(RIPPLE +
    "layout(location=0) in vec3 a; layout(location=1) in vec2 l; uniform mat4 uVP; uniform float uPx, uFade, uPick; uniform vec4 uUnder; out vec3 vL; out float vS; flat out float vOn;\n" +
    "void main() { float seed = a.z; vec2 p = a.xy; float place = floor(l.y); float warm = fract(l.y);\n" +
    " vec3 r = ripples(p); p += r.xy * .55 + .07 * vec2(sin(uT * .6 + p.y * .9 + seed * 9.), cos(uT * .5 + p.x * .8 + seed * 7.));\n" +
    " float L = l.x, t = floor(uT * 9. + seed * 60.); float bad = L < .72 && L > .16 ? (.72 - L) * .8 : 0.; float on = fract(sin(floor(uT * .6 + seed * 31.) * 91.7 + seed * 77.) * 4375.5) < bad && fract(sin(t * 12.9 + seed * 7.) * 4375.5) < .5 ? .25 : 1.;\n" +
    " float under = uUnder.w * smoothstep(uUnder.z, uUnder.z * .45, length(p - uUnder.xy)); L *= 1. - under;\n" +
    " float mine = uPick < 0. ? 1. : (abs(place - uPick) < .5 ? 1. : uFade);\n" +
    " vOn = L; vL = mix(vec3(.80, .93, 1.), vec3(1., .69, .34), warm) * (L * on * (1. + .3 * r.z)) * mine; if (L < .02) vL = vec3(.09, .13, .17) * mine * (1. - under); vS = seed;\n" +
    " gl_Position = uVP * vec4(p.x, 0., p.y, 1.); gl_PointSize = clamp(uPx * mix(.9, 2.05, sqrt(L)) / gl_Position.w, 2.5, 130.); }",
    "in vec3 vL; in float vS; flat in float vOn; out vec4 o; uniform float uT;\n" +
    "void main() { vec2 p = gl_PointCoord * 2. - 1.; if (vOn < .02) { o = vec4(vL * exp(-dot(p, p) * 9.) * .8, 1.); return; }\n" +
    " p.y = p.y + .28; p.x += (sin(p.y * 9. - uT * 1.6 + vS * 40.) * .10 + sin(p.y * 21. + uT * 2.7 + vS * 11.) * .035) * max(0., p.y); float core = exp(-dot(p * vec2(6.2, 5.2), p * vec2(6.2, 5.2))), halo = exp(-dot(p, p) * 7.) * .13;\n" +
    " float streak = p.y > 0. ? exp(-p.x * p.x * 60. - p.y * p.y * 3.4) * (.55 + .45 * sin(p.y * 27. - uT * 3.1 + vS * 20.)) : 0.; float edge = smoothstep(1.28, .8, p.y) * smoothstep(1., .5, abs(p.x)) * smoothstep(-.72, -.4, p.y);\n" +
    " o = vec4(vL * (core * 1.25 + streak * .60 + halo) * edge, 1.); }");
    pGlyph = program("layout(location=0) in vec4 a; layout(location=1) in vec2 l; uniform mat4 uVP; uniform float uPick; out vec2 v; out float vA; void main() { v = a.zw; vA = uPick < -.5 ? l.x : abs(l.y - uPick) < .5 ? max(l.x, .5) + .35 : l.x * .55; gl_Position = uVP * vec4(a.x, 0., a.y, 1.); }",
    "in vec2 v; in float vA; out vec4 o; uniform sampler2D uTex; uniform float uAll; void main() { float a = texture(uTex, v).a; o = vec4(vec3(.44, .55, .62) * a * vA * uAll, 1.); }");
    pFly = program("layout(location=0) in vec4 a; layout(location=1) in vec3 c; out vec3 vC; void main() { vC = c; gl_Position = vec4(a.xy, 0., 1.); gl_PointSize = a.z; }",
    "in vec3 vC; out vec4 o; void main() { vec2 p = gl_PointCoord * 2. - 1.; float r = dot(p, p); o = vec4(vC * (exp(-r * 22.) * 1.3 + exp(-r * 5.) * .22) * smoothstep(1., .5, sqrt(r)), 1.); }");
    pBay = program("layout(location=0) in vec3 p; layout(location=1) in vec3 n; layout(location=2) in vec2 uv; uniform mat4 uVP; uniform vec4 uBay; out vec2 vUv; out vec3 vP, vN, vW; out float vT;\n" +
    "void main() { vec3 b = p / 4000.; vP = b; vN = n; vUv = uv; vT = b.y / (2. * uBay.z) + .5; vW = vec3(b.x * uBay.x, b.z, -(b.y + uBay.y)); gl_Position = uVP * vec4(vW.x, vW.y * uBay.w, vW.z, 1.); }", BAYFS);
    pGlass = program("layout(location=0) in vec4 a; uniform mat4 uVP; uniform vec4 uG, uBay; uniform vec4 uCell; out vec2 v, vC; out vec3 vW; void main() { v = a.xy; vC = mix(uCell.xy, uCell.zw, vec2(a.x * .5 + .5, .5 - a.y * .5)); vW = vec3(uG.x * uBay.x, uG.y + a.y * uG.w, -(uBay.y - a.x * uG.z * uBay.x)); gl_Position = uVP * vec4(vW.x, vW.y * uBay.w, vW.z, 1.); }",
    FINISH + "in vec2 v, vC; in vec3 vW; out vec4 o; uniform sampler2D uTex; uniform vec3 uLit, uGlow, uCamP, uFog; uniform float uInk, uExp, uThick, uRefl; float h(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5); }\n" +
    "void main() { vec2 g = floor((v + 2.) * vec2(46., 70.)); float gr = .92 + .08 * h(g); float e = smoothstep(1., .82, abs(v.x)) * smoothstep(1., .88, abs(v.y)); vec3 c = (uLit * vec3(.72, .78, .75) + uGlow * (.45 + .55 * exp(-dot(v, v) * .9))) * gr * mix(.45, 1., e);\n" +
    " if (uInk > 0.) { float a = texture(uTex, vC).a; c = mix(c, c * .06, a * uInk); }\n" +
    " float d = length(uCamP - vW); c = mix(uFog, c, exp(-max(0., d - 1.) * uThick)); o = uRefl > .5 ? vec4(c, 1.) : vec4(finish(c * uExp, gl_FragCoord.xy), 1.); }");
    pLamp = program("layout(location=0) in vec4 a; uniform mat4 uVP; uniform vec4 uAt; uniform vec3 uCamP; out float vK; out vec3 vN, vW; void main() { vK = a.w; vW = a.xyz + uAt.xyz; vN = normalize(a.xyz * vec3(1., 1.2, 1.) + vec3(0., 1e-4, 0.)); gl_Position = uVP * vec4(vW.x, vW.y * uAt.w, vW.z, 1.); }",
    FINISH + "in float vK; in vec3 vN, vW; out vec4 o; uniform vec3 uOn, uAmb, uCamP, uFog; uniform float uExp, uThick, uRefl; void main() { vec3 v = normalize(uCamP - vW); float f = abs(dot(v, vN)); vec3 c = vK > .5 ? uOn * mix(vec3(.34, .27, .20), vec3(1.), pow(f, .85)) + uAmb * vec3(.34, .34, .32) * (.25 + .75 * f) : uAmb * .12;\n" +
    " float d = length(uCamP - vW); c = mix(uFog, c, exp(-max(0., d - 1.) * uThick * .8)); o = uRefl > .5 ? vec4(c, 1.) : vec4(finish(c * uExp, gl_FragCoord.xy), 1.); }");
    pHalo = program("layout(location=0) in vec4 a; uniform mat4 uVP; uniform vec4 uAt; uniform vec3 uR, uU; uniform float uSize; out vec2 v; void main() { v = a.xy; vec3 w = uAt.xyz + (uR * a.x + uU * a.y) * uSize; gl_Position = uVP * vec4(w.x, w.y * uAt.w, w.z, 1.); gl_Position.z -= .9 * (gl_Position.w > 1.5 ? 1. : 0.) * .02; }",
    "in vec2 v; out vec4 o; uniform vec3 uOn; void main() { float r = dot(v, v); if (r > 1.) discard; o = vec4(uOn * (exp(-r * 9.) * .55 + pow(1. - sqrt(r), 2.) * .20), 1.); }");
    quadVao = vao([[buffer(new Float32Array([-1, -1, 3, -1, -1, 3])), 0, 2, gl.FLOAT, false, 0, 0]]);
    glassVao = vao([[buffer(new Float32Array([-1, -1, 0, 0, 1, -1, 0, 0, 1, 1, 0, 0, -1, -1, 0, 0, 1, 1, 0, 0, -1, 1, 0, 0])), 0, 4, gl.FLOAT, false, 0, 0]]);
    flyBuf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, flyBuf); gl.bufferData(gl.ARRAY_BUFFER, FLY_MAX * 28, gl.DYNAMIC_DRAW);
    flyVao = vao([[flyBuf, 0, 4, gl.FLOAT, false, 28, 0], [flyBuf, 1, 3, gl.FLOAT, false, 28, 16]]);
    blank = texture(new ImageData(new Uint8ClampedArray([0, 0, 0, 255]), 1, 1), false, false);
  }
  var FLY_MAX = 400;
  /** The canvas and its context, ready to draw. soon: only begin, if they aren't there yet. */
  function wake(soon) {
    if (!gl) begin(); if (!gl) return false; if (pending.length && !soon) try { collect(); } catch (e) { broken(e); } return !!gl;
  }
  function broken(e) { if (A.report && e) A.report(e); gl = null; dead = true; if (canvas) canvas.remove(); }
  /** The same without holding the page: resolves when the programs are ready. */
  function rouse() {
    if (!wake(true)) return Promise.resolve(false); if (!async_) return Promise.resolve(wake());
    return new Promise(function (ok) { (function look() { if (!gl || !pending.length) ok(wake()); else if (pending.every(function (o) { return gl.getProgramParameter(o.p, async_.COMPLETION_STATUS_KHR); })) ok(wake()); else setTimeout(look, 30); })(); });
  }
  function begin() { // when first needed, and again if the graphics driver took them away
    if (dead || !root) return;
    canvas = document.createElement("canvas"); canvas.className = "mn-view"; canvas.setAttribute("aria-hidden", "true");
    try { gl = canvas.getContext("webgl2", { antialias: true, alpha: false, powerPreference: "default" }); if (gl) build(); } catch (e) { broken(e); }
    if (!gl) { dead = true; return; }
    var mine = canvas; canvas.addEventListener("webglcontextlost", function () { if (canvas === mine) drop(); });
    root.insertBefore(canvas, root.firstChild); if (W.length) buildWater();
  }
  var drops = 0;
  function drop() { // the graphics driver restarted: everything on the card is gone, so begin again, but not for ever
    canvas.remove(); gl = null; kinds = {}; refl = null; place = null; ink = null; lightVao = null; going++; if (++drops > 2) dead = true;
    if (mode === "lights") finish(); else if (mode === "beside") { putBack(); var b = side; side = null; if (!b || !beside(b.region, b.id, b)) close(); } else if (mode !== "off" && mode !== "load") { if (wake()) toWater(); else fail(); }
  }

  // ---------- the water ----------
  var water = { x: 0, z: 4.0, d: 63, tx: 0, tz: 4.0, td: 63, pitch: PITCH }, waterDirty = true, rips = new Float32Array(32), ripAt = 0, lightVao, lightBuf, lightData, glyphVao, glyphBuf, glyphN = 0, glyphTex, spare = [], under = { x: 0, z: 0, r: 7, a: 0, on: false, next: 38 };
  for (var i0 = 0; i0 < 8; i0++) rips[i0 * 4 + 2] = -99;
  function ripple(x, z, a) { rips.set([x, z, now, a], ripAt * 4); ripAt = (ripAt + 1) % 8; }

  function sign(g, p, cx, cy, S) { // what each cluster shares: one part of a kanji, or a topic in a few words (two cells wide)
    if (p.region === "words") { g.font = "600 " + S * .74 + "px " + JP; g.fillText(p.title, cx, cy + S * .04); return; }
    for (var z = 40; ; z -= 2) { g.font = "600 " + z + "px " + STORY; var ls = wrap(g, p.title, S * 1.94), whole = ls.every(function (l) { return !/-$/.test(l); }); if (ls.length <= 2 && whole && ls.length * z * 1.02 <= S * .98 || z < 17) break; }
    ls.slice(0, 3).forEach(function (l, i) { g.fillText(l, cx, cy - S * .5 + (i + .55) * z * 1.02); });
  }
  function wrap(g, text, wide) {
    var out = [], line = ""; text.split(" ").forEach(function (word) {
      var next = line ? line + " " + word : word; if (g.measureText(next).width <= wide || !line) line = next; else { out.push(line); line = word; }
      while (g.measureText(line).width > wide && line.length > 4) { var n = line.length - 1; while (n > 3 && g.measureText(line.slice(0, n) + "-").width > wide) n--; out.push(line.slice(0, n) + "-"); line = line.slice(n); }
    }); if (line) out.push(line); return out;
  }
  function buildWater() {
    if (lightVao) { gl.deleteTexture(glyphTex); spare.forEach(function (b) { gl.deleteBuffer(b); }); gl.deleteVertexArray(lightVao); gl.deleteVertexArray(glyphVao); }
    var pos = new Float32Array(W.length * 3); lightData = new Float32Array(W.length * 2);
    P.forEach(function (p, pi) {
      p.words.forEach(function (wi, k) {
        var r = .40 * Math.sqrt(k + .6), a = k * 2.39996 + pi, w = W[wi]; w.x = p.x + r * Math.cos(a) + (rnd(wi) - .5) * .14; w.z = p.z + r * Math.sin(a) + (rnd(wi + 9) - .5) * .14;
        w.seed = rnd(wi * 3 + 1); pos.set([w.x, w.z, w.seed], wi * 3);
      });
    });
    var at = buffer(pos); lightBuf = buffer(lightData, gl.DYNAMIC_DRAW); lightVao = vao([[at, 0, 3, gl.FLOAT, false, 0, 0], [lightBuf, 1, 2, gl.FLOAT, false, 0, 0]]);
    var S = 104, n = 9, c = document.createElement("canvas"); c.width = S * 2 * n; c.height = S * Math.max(1, Math.ceil(P.length / n)); var g = c.getContext("2d");
    g.textAlign = "center"; g.textBaseline = "middle"; g.fillStyle = "#fff";
    var q = []; P.forEach(function (p, i) {
      var cx = i % n, cy = Math.floor(i / n), part = p.region === "words"; g.save(); g.beginPath(); g.rect(cx * S * 2, cy * S, S * 2, S); g.clip(); sign(g, p, (cx * 2 + 1) * S, (cy + .5) * S, S); g.restore();
      // a part lies under its lights, a topic in front of them
      var h = part ? p.r * .86 : 1.05, wd = part ? h : h * 2, z = part ? p.z : p.z + p.r + .85, u0 = (cx + (part ? .25 : 0)) / n, u1 = (cx + (part ? .75 : 1)) / n, H = c.height / S, v0 = 1 - cy / H, v1 = 1 - (cy + 1) / H;
      [[-1, -1, u0, v0], [1, -1, u1, v0], [1, 1, u1, v1], [-1, -1, u0, v0], [1, 1, u1, v1], [-1, 1, u0, v1]].forEach(function (k) { q.push(p.x + k[0] * wd, z + k[1] * h, k[2], k[3]); });
    });
    glyphN = P.length * 6; glyphTex = texture(c, false, true); glyphBuf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, glyphBuf); gl.bufferData(gl.ARRAY_BUFFER, Math.max(8, glyphN * 8), gl.DYNAMIC_DRAW);
    var quads = buffer(new Float32Array(q)); spare = [at, lightBuf, quads, glyphBuf]; glyphVao = vao([[quads, 0, 4, gl.FLOAT, false, 0, 0], [glyphBuf, 1, 2, gl.FLOAT, false, 0, 0]]); waterDirty = true;
  }
  function fillWater() {
    W.forEach(function (w, i) { lightData[i * 2] = (w.shown != null ? w.shown : w.L) * (w.star ? 1 : hushed); lightData[i * 2 + 1] = w.place + clamp(warmth(w), 0, .99); });
    gl.bindBuffer(gl.ARRAY_BUFFER, lightBuf); gl.bufferSubData(gl.ARRAY_BUFFER, 0, lightData);
    var d = new Float32Array(glyphN * 2); P.forEach(function (p, i) { var a = (p.region === "words" ? .10 : .62) + .30 * p.lit; for (var k = 0; k < 6; k++) d.set([a * hushed, i], (i * 6 + k) * 2); });
    gl.bindBuffer(gl.ARRAY_BUFFER, glyphBuf); gl.bufferSubData(gl.ARRAY_BUFFER, 0, d); waterDirty = false;
  }
  var hushed = 1, hushTo = 1; // while the lights of a session come on, the others hold back
  function waterCam(o) {
    var c = Math.cos(o.pitch), s = Math.sin(o.pitch), fov = FOV, asp = canvas.width / canvas.height, f = asp < 1.45 ? 2 * Math.atan(Math.tan(fov / 2) * 1.45 / asp) : fov;
    var eye = [o.x, -s * o.d, o.z + c * o.d], V = look(eye, 0, o.pitch);
    return { eye: eye, vp: mul(persp(f, asp, .1, 400), V), f: [0, s, -c], u: [0, c, s], tan: [Math.tan(f / 2) * asp, Math.tan(f / 2)], px: canvas.height / (2 * Math.tan(f / 2)) };
  }
  function drawWater(cam, pick, fade, dim) {
    if (hushed !== hushTo) { hushed += clamp(hushTo - hushed, -.02, .012); if (Math.abs(hushTo - hushed) < .013) hushed = hushTo; waterDirty = true; }
    if (waterDirty) fillWater();
    gl.disable(gl.DEPTH_TEST); gl.disable(gl.BLEND); gl.useProgram(pWater.p); var u = pWater.u;
    gl.uniform3fv(u.uCam, cam.eye); gl.uniform3fv(u.uF, cam.f); gl.uniform3f(u.uR, 1, 0, 0); gl.uniform3fv(u.uU, cam.u); gl.uniform2fv(u.uTan, cam.tan); gl.uniform1f(u.uT, now); gl.uniform1f(u.uDim, dim); gl.uniform4fv(u.uRip, rips);
    gl.bindVertexArray(quadVao); gl.drawArrays(gl.TRIANGLES, 0, 3);
    gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE);
    gl.useProgram(pGlyph.p); u = pGlyph.u; gl.uniformMatrix4fv(u.uVP, false, cam.vp); gl.uniform1f(u.uPick, pick >= 0 ? pick : hover); gl.uniform1f(u.uAll, dim * fade); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, glyphTex); gl.uniform1i(u.uTex, 0);
    gl.bindVertexArray(glyphVao); gl.drawArrays(gl.TRIANGLES, 0, glyphN);
    gl.useProgram(pLight.p); u = pLight.u; gl.uniformMatrix4fv(u.uVP, false, cam.vp); gl.uniform1f(u.uT, now); gl.uniform4fv(u.uRip, rips); gl.uniform1f(u.uPx, cam.px * 1.05); gl.uniform1f(u.uPick, pick); gl.uniform1f(u.uFade, fade); gl.uniform4f(u.uUnder, under.x, under.z, under.r, under.a);
    gl.bindVertexArray(lightVao); gl.drawArrays(gl.POINTS, 0, W.length); gl.disable(gl.BLEND);
  }

  // ---------- the places ----------
  function lampMesh(kind) { // the fixture: a rod, a cap and an opal globe (or a flat opal dish in the office)
    var t = [], dish = kind === "office", R = kind === "station" ? .21 : .155, top = kind === "station" ? 1.25 : kind === "office" ? .5 : .58;
    function ring(r0, y0, r1, y1, k) { for (var i = 0; i < 18; i++) { var a = i / 18 * TAU, b = (i + 1) / 18 * TAU, p = [[r0, y0, a], [r0, y0, b], [r1, y1, b], [r0, y0, a], [r1, y1, b], [r1, y1, a]]; p.forEach(function (q) { t.push(q[0] * Math.cos(q[2]), q[1], q[0] * Math.sin(q[2]), k); }); } }
    var n = 9; for (var j = 0; j < n; j++) { var a = -Math.PI / 2 + Math.PI * j / n, b = -Math.PI / 2 + Math.PI * (j + 1) / n; ring((dish ? .27 : R) * Math.cos(a), (dish ? .085 : R) * Math.sin(a), (dish ? .27 : R) * Math.cos(b), (dish ? .085 : R) * Math.sin(b), 1); }
    var h = dish ? .085 : R; ring(.07, h - .02, .05, h + .06, 0); ring(.014, h + .05, .014, top, 0); ring(.09, top - .03, .09, top, 0);
    return { v: vao([[buffer(new Float32Array(t)), 0, 4, gl.FLOAT, false, 0, 0]]), n: t.length / 4 };
  }
  var LOOK = { // how each kind is lit and seen
    hall: { gain: .62, fov: .98, back: 1.75, eye: 1.60, thick: .040, gloss: .30, far: 15, amb: 1.15 },
    station: { gain: .60, fov: .96, back: 2.7, eye: 1.62, thick: .026, gloss: .42, far: 12, amb: 3.6, tilt: .075 },
    office: { gain: .62, fov: .98, back: 2.5, eye: 1.60, thick: .034, gloss: .16, far: 12, amb: 2.1 },
    library: { gain: .66, fov: .98, back: 2.35, eye: 1.62, thick: .034, gloss: .20, far: 12, amb: 2.2, tilt: .03 }
  };
  var FOG = [.0016, .0022, .0028], kinds = {}, refl = null;
  function loadKind(kind) {
    if (kinds[kind]) return kinds[kind];
    var on = gl, all = [0, 1, 2].map(function (v) {
      var n = kind + v, m = META[n];
      return Promise.all([image(BASE + n + "_c.webp"), image(BASE + n + "_a.webp"), image(BASE + n + "_b.webp"), fetch(BASE + n + ".bin").then(function (r) { if (!r.ok) throw new Error(n); return r.arrayBuffer(); })]).then(function (r) {
        if (gl !== on) throw new Error("the graphics driver restarted");
        var vb = buffer(new Uint8Array(r[3], 0, m.verts * 16)), va = vao([[vb, 0, 3, gl.SHORT, false, 16, 0], [vb, 1, 3, gl.SHORT, true, 16, 6], [vb, 2, 2, gl.SHORT, true, 16, 12]]), ib = gl.createBuffer();
        gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ib); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint8Array(r[3], m.verts * 16, m.idx * 2), gl.STATIC_DRAW); gl.bindVertexArray(null);
        var out = { m: m, vao: va }; return Promise.all(["c", "a", "b"].map(function (k, i) { return inTurn(function () { if (gl !== on) throw new Error("the graphics driver restarted"); out[k] = texture(r[i], !i, !i); r[i] = null; }); })).then(function () { return out; });
      });
    });
    var k = kinds[kind] = Promise.all(all).then(function (v) { k.ready = { v: v, lamp: lampMesh(kind), look: LOOK[kind], m: v[1].m }; return k.ready; });
    k.catch(function () { delete kinds[kind]; }); return k;
  }

  // The names on the doors. Only the doors near enough to read are painted: a sheet of 36, painted over as you walk.
  var CELL = [160, 250], COLS = 12, ROWS = 3, NEAR = COLS * ROWS;
  function newInk() {
    var t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, CELL[0] * COLS, CELL[1] * ROWS, 0, gl.RGBA, gl.UNSIGNED_BYTE, null);
    [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T].forEach(function (k) { gl.texParameteri(gl.TEXTURE_2D, k, gl.CLAMP_TO_EDGE); }); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    if (aniso) gl.texParameterf(gl.TEXTURE_2D, aniso.TEXTURE_MAX_ANISOTROPY_EXT, 4);
    var c = document.createElement("canvas"); c.width = CELL[0]; c.height = CELL[1]; return { tex: t, has: [], c: c, g: c.getContext("2d", { willReadFrequently: true }) };
  }
  function letter(g, w) {
    var X = CELL[0], Y = CELL[1]; g.clearRect(0, 0, X, Y); g.textAlign = "center"; g.textBaseline = "middle"; g.fillStyle = "#000";
    if (w.region !== "words") { // a question, small, as on a notice
      for (var f = 25; f > 13; f--) { g.font = "600 " + f + "px " + STORY; var ls = wrap(g, w.w, X - 20); if (ls.length * f * 1.16 <= Y - 26) break; }
      ls.forEach(function (l, i) { g.fillText(l, X / 2, Y / 2 + (i - (ls.length - 1) / 2) * f * 1.16); }); return;
    }
    var s = Array.from(w.w), z = Math.min(104, (Y - 26) / s.length), y0 = Y / 2 - (s.length - 1) * z / 2; g.font = "600 " + z * .94 + "px " + JP; // written downwards
    s.forEach(function (ch, i) {
      g.save(); g.translate(X / 2, y0 + i * z);
      if ("ー〜~-…".indexOf(ch) >= 0) g.rotate(Math.PI / 2); else if ("っゃゅょぁぃぅぇぉッャュョァィゥェォ".indexOf(ch) >= 0) g.translate(z * .13, -z * .13);
      g.fillText(ch, 0, z * .03); g.restore();
    });
  }
  function paint(pl, i0, i1) {
    var k = pl.ink, did = false;
    for (var i = Math.max(0, i0); i <= Math.min(pl.n - 1, i1); i++) {
      var c = i % NEAR, id = pl.p.words[i]; if (k.has[c] === id) continue; k.has[c] = id; letter(k.g, W[id]);
      gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, k.tex); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, true); gl.texSubImage2D(gl.TEXTURE_2D, 0, (c % COLS) * CELL[0], (ROWS - 1 - Math.floor(c / COLS)) * CELL[1], gl.RGBA, gl.UNSIGNED_BYTE, k.c); did = true;
    }
    if (did) gl.generateMipmap(gl.TEXTURE_2D);
  }

  var place = null, going = 0, ink = null; // place: {p, pi, k (its kind's pictures), n, ink, s, ts, v, exp, idle, ghost, mx, my}
  function enter(pi, at) { // resolves to nothing if another place was asked for in the meantime
    var p = P[pi], mine = ++going; return loadKind(p.kind).then(function (k) {
      if (mine !== going || !gl) return null;
      ink = ink || newInk(); ink.has = [];
      place = { p: p, pi: pi, k: k, n: p.words.length, ink: ink, s: at, ts: at, v: 0, idle: 0, ghost: null, exp: 1, mx: 0, my: 0 }; place.exp = wantExposure(place, at); return place;
    });
  }
  function wordAt(pl, i) { return i >= 0 && i < pl.n ? W[pl.p.words[i]] : null; }
  function lampAt(pl, i, t) { // light and colour of lamp i now
    var w = wordAt(pl, i); if (!w) return [0, 0, 0]; var L = (w.shown != null ? w.shown : w.L) * flicker(w, i, t), c = lampColor(w); return [c[0] * L, c[1] * L, c[2] * L];
  }
  var LM = [];
  function gather(pl, i0, i1, t, ghost) {
    LM.length = 0; for (var i = i0 - 8; i <= i1 + 8; i++) LM.push(ghost ? ghost(i, lampAt(pl, i, t)) : lampAt(pl, i, t)); LM.i0 = i0 - 8;
    // what comes from farther than two lamps away, and never quite nothing
    LM.far = []; for (i = i0; i <= i1; i++) { var a = [.0075, .0105, .0130]; for (var k = -7; k <= 7; k++) if (Math.abs(k) > 2) { var l = LM[i + k - LM.i0], f = .030 * Math.exp(-Math.abs(k) * .42); a[0] += l[0] * f; a[1] += l[1] * f; a[2] += l[2] * f; } LM.far.push(a); }
  }
  function wantExposure(pl, s) { // eyes get used to the dark, but never all the way
    var sum = 0; for (var k = -2; k <= 4; k++) { var c = lampAt(pl, Math.round(s) + k, 0); sum += c[1] * Math.exp(-Math.abs(k - .6) * .55); } return clamp(1.55 / (.36 + sum), .72, 4);
  }
  var tmpA = new Float32Array(18);
  function drawBays(pl, vp, eye, exp, i0, i1, flip) {
    var K = pl.k, L = K.m.dim[1], g = K.look.gain, u = pBay.u, dir = 1, i, w, b, dry = flip < 0;
    gl.enable(gl.DEPTH_TEST); gl.depthMask(true); gl.useProgram(pBay.p); gl.uniformMatrix4fv(u.uVP, false, vp); gl.uniform3fv(u.uCamP, eye); gl.uniform3fv(u.uFog, FOG); gl.uniform1f(u.uExp, exp); gl.uniform1f(u.uThick, K.look.thick); gl.uniform1f(u.uGloss, K.look.gloss); gl.uniform1f(u.uT, now); gl.uniform1f(u.uRefl, dry ? 1 : 0);
    gl.uniform2f(u.uRes, canvas.width, canvas.height); gl.uniform1i(u.uC, 0); gl.uniform1i(u.uA, 1); gl.uniform1i(u.uB, 2); gl.uniform1i(u.uRef, 3); gl.activeTexture(gl.TEXTURE3); gl.bindTexture(gl.TEXTURE_2D, dry ? blank : refl.t);
    var wetOf = function (j) { var x = wordAt(pl, j); return !x ? .55 : x.st === "l" ? 1 : x.st === "u" ? .5 : x.st === "n" ? .12 : (1 - x.L) * .45; }, last = -1;
    for (i = i0; i <= i1; i++) {
      w = wordAt(pl, i); var st = w ? stage(w) : 0; b = K.v[st];
      if (st !== last) { gl.bindVertexArray(b.vao); [b.c, b.a, b.b].forEach(function (t, k) { gl.activeTexture(gl.TEXTURE0 + k); gl.bindTexture(gl.TEXTURE_2D, t); }); var s = b.m.scale; gl.uniform3fv(u.uS, [s[0] * g, s[1] * g, s[2] * g, s[3] * g, s[4] * g, s[5] * g]); last = st; }
      [0, 1, -1, 2, -2].forEach(function (k, j) { tmpA.set(LM[i + k - LM.i0], j * 3); }); var f = LM.far[i - i0], am = K.look.amb; tmpA.set([f[0] * am, f[1] * am, f[2] * am], 15); gl.uniform3fv(u.uL, tmpA);
      gl.uniform4f(u.uBay, i & 1 ? -1 : 1, i * L, L / 2, flip); gl.uniform2f(u.uWet, (wetOf(i) + wetOf(i - 1)) / 2, (wetOf(i) + wetOf(i + 1)) / 2);
      gl.drawElements(gl.TRIANGLES, b.m.idx, gl.UNSIGNED_SHORT, 0);
    }
    // the glass
    gl.useProgram(pGlass.p); u = pGlass.u; gl.uniformMatrix4fv(u.uVP, false, vp); gl.uniform3fv(u.uCamP, eye); gl.uniform3fv(u.uFog, FOG); gl.uniform1f(u.uExp, exp); gl.uniform1f(u.uThick, K.look.thick); gl.uniform1f(u.uRefl, dry ? 1 : 0); gl.uniform1i(u.uTex, 0); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, pl.ink.tex); gl.bindVertexArray(glassVao);
    for (i = i0; i <= i1; i++) {
      w = wordAt(pl, i); if (!w || stage(w) === 0) continue; var c0 = LM[i - LM.i0], cp = LM[i + 1 - LM.i0], cm = LM[i - 1 - LM.i0], fa = LM.far[i - i0], q = [0, 1, 2].map(function (k) { return c0[k] * .30 + (cp[k] + cm[k]) * .045 + fa[k] * .85; });
      gl.uniform3fv(u.uLit, q); gl.uniform4f(u.uBay, i & 1 ? -1 : 1, i * L, L / 2, flip);
      var warm = w.st === "h" ? .16 * w.L * (.3 + .7 * warmth(w)) : 0; gl.uniform3f(u.uGlow, warm, warm * .66, warm * .32);
      K.v[stage(w)].m.glass.forEach(function (gl4) {
        gl.uniform4f(u.uG, gl4[0], gl4[2], gl4[3], gl4[4]); gl.uniform1f(u.uInk, gl4[5] ? (w.st === "l" ? .42 : .93) * (pl.secret ? 0 : 1) : 0); var cx = i % NEAR % COLS, cy = Math.floor(i % NEAR / COLS), rw = ROWS; gl.uniform4f(u.uCell, cx / COLS, 1 - cy / rw, (cx + 1) / COLS, 1 - (cy + 1) / rw); gl.drawArrays(gl.TRIANGLES, 0, 6);
      });
    }
    // the lamps, then their glow
    var at = K.m.lamp; gl.useProgram(pLamp.p); u = pLamp.u; gl.uniformMatrix4fv(u.uVP, false, vp); gl.uniform3fv(u.uCamP, eye); gl.uniform3fv(u.uFog, FOG); gl.uniform1f(u.uExp, exp); gl.uniform1f(u.uThick, K.look.thick); gl.uniform1f(u.uRefl, dry ? 1 : 0); gl.bindVertexArray(K.lamp.v);
    for (i = i0; i <= i1; i++) { if (!wordAt(pl, i)) continue; var c = LM[i - LM.i0], a = LM.far[i - i0], n1 = LM[i + 1 - LM.i0], n2 = LM[i - 1 - LM.i0]; gl.uniform3f(u.uOn, c[0] * 1.35, c[1] * 1.35, c[2] * 1.35); gl.uniform3f(u.uAmb, a[0] * 1.5 + (n1[0] + n2[0]) * .09, a[1] * 1.5 + (n1[1] + n2[1]) * .09, a[2] * 1.5 + (n1[2] + n2[2]) * .09); gl.uniform4f(u.uAt, at[0], at[2], -(i * L + at[1]), flip); gl.drawArrays(gl.TRIANGLES, 0, K.lamp.n); }
    gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE); gl.depthMask(false); gl.useProgram(pHalo.p); u = pHalo.u; gl.uniformMatrix4fv(u.uVP, false, vp); gl.uniform3fv(u.uR, camR); gl.uniform3f(u.uU, camU[0], camU[1] * flip, camU[2]); gl.bindVertexArray(glassVao);
    for (i = i1; i >= i0; i--) { c = LM[i - LM.i0]; if (c[0] < .01) continue; var z = -(i * L + at[1]), d = Math.hypot(eye[0], eye[1] - at[2], eye[2] - z), h = .30 * Math.min(1.35, Math.sqrt(exp)) * smooth(.4, 2.2, d) * Math.exp(-d * K.look.thick * .7); gl.uniform1f(u.uSize, pl.p.kind === "station" ? 1.5 : 1.05); gl.uniform4f(u.uAt, at[0], at[2], z, flip); gl.uniform3f(u.uOn, c[0] * h, c[1] * h, c[2] * h); gl.drawArrays(gl.TRIANGLES, 0, 6); }
    gl.depthMask(true); gl.disable(gl.BLEND);
  }
  var camR = [1, 0, 0], camU = [0, 1, 0];

  function placeCam(pl, view) {
    var K = pl.k.look, L = pl.k.m.dim[1], s = pl.s, asp = canvas.width / canvas.height, i = Math.round(s), side = i & 1 ? -1 : 1, near = Math.cos(clamp((s - i) * Math.PI, -1.5708, 1.5708)), settle = smooth(2.4, .25, Math.abs(pl.v));
    var narrow = asp < 1.1, turn = (i >= 0 ? 1 : 0) * near * near * settle * (view.turn || 0), door = pl.k.v[1].m.glass[0], back = K.back * (view.close || 1);
    var ex = -side * turn * pl.k.m.dim[0] * (view.off || .13) * near, ez = -(s * L - back), dx = door[0] * side - ex, yaw = (Math.atan2(dx, back) * (view.face || .62) - side * (view.lead || 0)) * turn;
    yaw += pl.mx * .16 * (opt.calm ? 0 : 1); var pitch = -.015 + pl.my * .07 * (opt.calm ? 0 : 1) + turn * (.01 + (view.lead ? K.tilt || 0 : 0)), bob = opt.calm ? 0 : Math.sin(now * .8) * .006;
    var eye = [ex, K.eye + bob, ez], f = K.fov * (narrow ? 1.25 : 1), sh = (view.shift || 0) * (narrow ? 0 : 1);
    camR = [Math.cos(yaw), 0, Math.sin(yaw)]; camU = [-Math.sin(yaw) * Math.sin(pitch), Math.cos(pitch), Math.cos(yaw) * Math.sin(pitch)];
    var Pm = persp(f, asp, .06, 120, sh), V = look(eye, yaw, pitch); return { vp: mul(Pm, V), eye: eye };
  }
  // what the floor shows is drawn first, at half size, with its own lamps
  function drawPlace(pl, view, dim) {
    var cam = placeCam(pl, view), i0 = Math.floor(pl.s - .9), i1 = i0 + pl.k.look.far, exp = pl.exp * dim;
    if (!refl || refl.w !== canvas.width >> 1 || refl.h !== canvas.height >> 1) sizeRefl(); paint(pl, i0, i1);
    gather(pl, i0, i1, now, ghostLight(pl)); gl.bindFramebuffer(gl.FRAMEBUFFER, refl.f); gl.viewport(0, 0, refl.w, refl.h); gl.clearColor(FOG[0], FOG[1], FOG[2], 1); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT); drawBays(pl, cam.vp, cam.eye, 1, i0, i1, -1);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, canvas.width, canvas.height); var far = FOG.map(function (x) { x *= exp; return Math.pow(clamp(x * (x * 2.51 + .03) / (x * (x * 2.43 + .59) + .14), 0, 1), 1 / 2.2); }); gl.clearColor(far[0], far[1], far[2], 1); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    gather(pl, i0, i1, now); drawBays(pl, cam.vp, cam.eye, exp, i0, i1, 1); return cam;
  }
  function sizeRefl() {
    if (refl) { gl.deleteTexture(refl.t); gl.deleteFramebuffer(refl.f); gl.deleteRenderbuffer(refl.d); }
    refl = { w: Math.max(1, canvas.width >> 1), h: Math.max(1, canvas.height >> 1), t: gl.createTexture(), f: gl.createFramebuffer(), d: gl.createRenderbuffer() };
    gl.activeTexture(gl.TEXTURE3); gl.bindTexture(gl.TEXTURE_2D, refl.t); if (half) gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA16F, refl.w, refl.h, 0, gl.RGBA, gl.HALF_FLOAT, null); else gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, refl.w, refl.h, 0, gl.RGBA, gl.UNSIGNED_BYTE, null);
    [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER].forEach(function (k) { gl.texParameteri(gl.TEXTURE_2D, k, gl.LINEAR); }); [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T].forEach(function (k) { gl.texParameteri(gl.TEXTURE_2D, k, gl.CLAMP_TO_EDGE); });
    gl.bindRenderbuffer(gl.RENDERBUFFER, refl.d); gl.renderbufferStorage(gl.RENDERBUFFER, gl.DEPTH_COMPONENT24, refl.w, refl.h);
    gl.bindFramebuffer(gl.FRAMEBUFFER, refl.f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, refl.t, 0); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.RENDERBUFFER, refl.d); gl.bindFramebuffer(gl.FRAMEBUFFER, null);
  }


  // ---------- what isn't ours ----------
  function ghostLight(pl) {
    var g = pl.ghost; if (!g) return null; var at = Math.round(pl.s) + g.far, out = g.out;
    return function (i, c) { if (out) return [0, 0, 0]; return i === at ? [Math.max(c[0], .50), Math.max(c[1], .60), Math.max(c[2], .58)] : c; };
  }
  function tier() { return A.clarity ? A.clarity() : 0; }
  function haunt(pl, dt) { // beside a card it waits longer and never comes close
    var i = Math.round(pl.s), dark = 0, card = mode === "beside", stop = card ? 4 : 1; for (var k = -1; k <= 3; k++) { var w = wordAt(pl, i + k); dark += !w || w.L < .2 ? 1 : 0; }
    pl.idle = Math.abs(pl.v) > .02 || opt.horror !== "full" || dark < (card ? 3 : 4) || (mode !== "place" && !card) || answerOpen ? 0 : pl.idle + dt;
    if (!pl.idle) { pl.ghost = null; return; }
    if (!pl.ghost && pl.idle > (card ? 26 : 8 - tier() * 1.5)) { pl.ghost = { far: 9, t: 0, out: 0 }; Hush.lamp(.10); }
    var g = pl.ghost; if (!g) return; g.t += dt;
    if (g.out) { if (g.t > 1.5) { pl.ghost = null; pl.idle = card ? -90 : -26; } return; }
    if (g.t > (card ? 3.4 : 2.3) - (9 - g.far) * .13) { g.t = 0; g.far--; Hush.lamp(.10 + (9 - g.far) * .035); if (g.far < stop) { g.out = 1; Hush.out(card ? .5 : .9); } }
  }
  function hauntWater(dt) { // something large goes by below, and the lights over it dim
    var u = under; if (mode !== "water" || opt.horror === "off") { u.a = Math.max(0, u.a - dt); u.on = u.on && u.a > 0; return; }
    if (!u.on) { u.next -= dt * (1 + tier() * .5); if (u.next < 0) { u.on = true; u.t = 0; var a = Math.random() * TAU; u.sx = water.x - Math.cos(a) * 62; u.sz = water.z - Math.sin(a) * 40; u.ex = water.x + Math.cos(a + .5) * 62; u.ez = water.z + Math.sin(a + .5) * 40; } return; }
    u.t += dt / 26; var k = u.t; u.x = mix(u.sx, u.ex, k) + Math.sin(k * 7) * 4; u.z = mix(u.sz, u.ez, k) + Math.cos(k * 6) * 3; u.r = 6.5; u.a = .86 * smooth(0, .15, k) * smooth(1, .85, k); if (k >= 1) { u.on = false; u.a = 0; u.next = 60 + Math.random() * 50; }
  }

  // ---------- moving between them ----------
  // mode: off · load · water · dive · place · rise · beside (a card) · lights (after a session)
  var mode = "off", region = "words", now = 0, hover = -1, dive = null, side = null, mouse = { x: 0, y: 0, down: null }, veil = 0;
  function home() { return homes[region] || homes.words || homes.shelf; }
  function settle() { var h = home(); water.x = water.tx = h.x; water.z = water.tz = h.z; water.d = water.td = h.d; water.pitch = h.pitch; }
  function toWater() { mode = "water"; dive = null; settle(); chrome(); start(); }
  function sink(pi) {
    var c = P[pi]; dive = { pi: pi, t: 0, from: { x: water.x, z: water.z, d: water.d, pitch: water.pitch }, ready: false, at: -.85 }; mode = "dive"; chrome(); Hush.plunge(false); ripple(c.x, c.z, 1.3);
    enter(pi, dive.at).then(function (p) { if (p && dive && dive.pi === pi) dive.ready = true; }, function (e) { if (dive && dive.pi === pi) { toWater(); fail(e); } });
  }
  function rise() {
    if (mode !== "place") return; var c = place.p, h = home(); mode = "rise"; dive = { t: 0, to: { x: h.x, z: h.z, d: h.d, pitch: h.pitch }, from: { x: c.x, z: c.z, d: 7, pitch: -.8 } }; chrome(); Hush.plunge(true); Hush.set(0, .5);
  }
  function other(key) { // across the water to the other region
    if (mode !== "water" || !homes[key] || key === region) return; region = key; var h = home(); water.tx = h.x; water.tz = h.z; water.td = h.d; hover = -1; Hush.drop(1); chrome();
  }

  function stepDive(dt) {
    var d = dive, c = P[d.pi], a = opt.calm ? 1.2 : 1.9; if (d.quick) dt *= 4; d.t += dt; var k = clamp(d.t / a, 0, 1), e = ease(k), o = { x: mix(d.from.x, c.x, Math.min(1, e * 1.25)), z: mix(d.from.z, c.z, Math.min(1, e * 1.25)), d: d.from.d * Math.pow(6 / d.from.d, e), pitch: mix(d.from.pitch, -1.25, e) };
    if (!d.fly) {
      var cam = waterCam(o); drawWater(cam, d.pi, 1 - smooth(.15, .75, k), 1 - .85 * smooth(.55, 1, k)); if (k < 1 || !d.ready) return;
      d.fly = c.words.map(function (wi) { var w = W[wi], q = project(cam.vp, w.x, 0, w.z); return [q[0], q[1], cam.px * .42 / q[2]]; }); d.t2 = 0;
    }
    // the lights of the cluster fall into line and become the lamps
    d.t2 += dt; var f = clamp(d.t2 / (opt.calm ? .6 : 1.5), 0, 1), pl = place; pl.exp = wantExposure(pl, pl.s); var bright = smooth(.45, 1, f), pc = drawPlace(pl, VIEWS.place, bright * bright), K = pl.k, L = K.m.dim[1], at = K.m.lamp, few = Math.min(FLY_MAX, c.words.length), buf = new Float32Array(few * 7), n = 0;
    c.words.slice(0, few).forEach(function (wi, i) {
      var w = W[wi], q = project(pc.vp, at[0], at[2], -(i * L + at[1])), s = d.fly[i], g = ease(clamp(f * 1.35 - Math.min(i, 14) * .022, 0, 1)), col = lampColor(w), b = Math.max(w.L, .10) * (1 - smooth(.72, 1, f)) * (i > 14 ? 1 - f : 1), hid = q[2] < .1;
      if (hid) q = [s[0], 1.4, 4]; var size = mix(s[2] * 1.2, canvas.height * .30 / Math.max(.8, q[2]), g); buf.set([mix(s[0], q[0], g), mix(s[1], q[1], g) + Math.sin(g * Math.PI) * .05 * (i % 2 ? 1 : -1), clamp(size, 4, 160), 0, col[0] * b, col[1] * b, col[2] * b], 7 * n++);
    });
    gl.bindBuffer(gl.ARRAY_BUFFER, flyBuf); gl.bufferSubData(gl.ARRAY_BUFFER, 0, buf); gl.disable(gl.DEPTH_TEST); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE); gl.useProgram(pFly.p); gl.bindVertexArray(flyVao); gl.drawArrays(gl.POINTS, 0, n); gl.disable(gl.BLEND);
    if (f >= 1) { mode = "place"; dive = null; chrome(); tell(true); }
  }
  function stepRise(dt) {
    var d = dive; d.t += dt; if (d.t < .45) { drawPlace(place, VIEWS.place, Math.pow(1 - d.t / .45, 2)); return; }
    var k = clamp((d.t - .45) / (opt.calm ? .7 : 1.7), 0, 1), e = 1 - Math.pow(1 - k, 3); ["x", "z", "pitch"].forEach(function (q) { water[q] = mix(d.from[q], d.to[q], e); }); water.d = d.from.d * Math.pow(d.to.d / d.from.d, e); water.tx = d.to.x; water.tz = d.to.z; water.td = d.to.d;
    if (!d.rip) { d.rip = 1; ripple(place.p.x, place.p.z, 1.1); } drawWater(waterCam(water), -1, 1, smooth(0, .5, k)); if (k >= 1) { dive = null; mode = "water"; chrome(); }
  }

  // ---------- walking ----------
  var VIEWS = { place: { turn: 1, face: .62 }, beside: { turn: 1, face: 1, lead: .25, off: .28, shift: .47, close: 1.1 } }; // beside a card the door and its lamp share the right half
  function walk(n) { if (mode !== "place") return; openAnswer(false); var t = place.ts < 0 ? (n > 0 ? 0 : -.85) : place.ts + n; place.ts = clamp(Math.round(t * 100) / 100, -.85, place.n - 1); if (place.ts > -.85 && place.ts < 0) place.ts = -.85; if (place.ts >= 0) place.ts = Math.round(place.ts); }
  function stepPlace(dt, view) {
    var pl = place, a = pl.ts - pl.s, fast = Math.max(3.4, Math.abs(a) * 1.1), want = clamp(a * 2.6, -fast, fast); pl.v += (want - pl.v) * Math.min(1, dt * 5); pl.s += pl.v * dt; if (Math.abs(a) < .002 && Math.abs(pl.v) < .01) { pl.s = pl.ts; pl.v = 0; }
    pl.mx += ((mode === "place" ? mouse.x : 0) - pl.mx) * Math.min(1, dt * 3); pl.my += ((mode === "place" ? mouse.y : 0) - pl.my) * Math.min(1, dt * 3);
    pl.exp += (wantExposure(pl, pl.s) - pl.exp) * Math.min(1, dt * .9); haunt(pl, dt); drawPlace(pl, view, veil);
    if (mode === "place") { var c = lampAt(pl, Math.round(pl.s), now), d = lampAt(pl, Math.round(pl.s) + 1, now); Hush.set(c[1] + d[1] * .3, 1); drip(pl, dt); }
  }
  var dripIn = 3; function drip(pl, dt) { dripIn -= dt; if (dripIn > 0) return; var w = wordAt(pl, Math.round(pl.s)); dripIn = 2 + Math.random() * 7; if (!w || w.L < .3) Hush.drop(.5 + Math.random() * .5); }

  // ---------- beside a card ----------
  // The card is there at once; the place behind it follows. Nothing here can hold a card up: it only listens.
  function beside(reg, id, o) {
    var w = (byId[reg] || {})[id]; if (!w || !wake()) return false; o = o || {};
    if (side && side.id === id && side.region === reg) { side.secret = !!o.secret; if (place) place.secret = o.secret ? id : 0; return true; }
    putBack(); var from = mode; if (mode !== "beside") { mode = "beside"; veil = 0; chrome(); }
    side = { region: reg, id: id, w: w, secret: !!o.secret, wait: from === "beside" && place ? (changed ? .5 : .12) : 0, asked: false, ready: false }; changed = false;
    var near = place && place.pi === w.place && from === "beside" && Math.abs(place.ts - w.at) <= 4;
    if (place && side.secret) place.secret = id; // from this moment: another door may bear the same word, and any of them its first sound
    if (near) { going++; side.wait = 0; side.asked = side.ready = true; place.ts = w.at; place.secret = side.secret ? id : 0; }
    start(); return true;
  }
  var changed = false; // the last card's lamp has only just changed: let it be seen before the place goes
  function stepBeside(dt) {
    var s = side; if (!s) return;
    if (!s.ready) {
      s.wait -= dt; if (s.wait > 0) { if (place) stepPlace(dt, VIEWS.beside); return; }
      if (!s.asked) { s.asked = true; enter(s.w.place, s.w.at).then(function (p) { if (p && side === s) { p.secret = s.secret ? s.id : 0; s.arrived = true; start(); } }, function (e) { if (A.report) A.report(e); }); }
      if (s.arrived && (veil <= 0 || !place)) s.ready = true;
      veil = Math.max(0, veil - dt * 9); if (place && !s.arrived) stepPlace(dt, VIEWS.beside); else if (!s.ready) { gl.clearColor(0, 0, 0, 1); gl.clear(gl.COLOR_BUFFER_BIT); }
      if (!s.ready) return;
    }
    veil = Math.min(1, veil + dt * 4.5); stepPlace(dt, VIEWS.beside);
  }
  /** The reading was checked: its lamp catches, or doesn't, before the card is graded. */
  function show(right, lost) {
    if (mode !== "beside" || !side) return; var w = side.w; if (place) place.secret = 0; putBack();
    side.was = [w.st, w.S, w.ago, w.dec]; if (right) { if (w.st !== "h") w.S = Math.max(w.S, 4); w.st = "h"; w.ago = -days; w.lit = now; Hush.lamp(.55); } else { w.st = lost ? "l" : "c"; w.ago = 0; Hush.out(.3); }
    relight(w); if (place) place.idle = 0; start();
  }
  function putBack() { if (side && side.was) { var b = side.was; side.was = null; side.w.st = b[0]; side.w.S = b[1]; side.w.ago = b[2]; side.w.dec = b[3]; relight(side.w); } }

  // ---------- after a session ----------
  var session = { list: [], was: {}, last: null };
  function forget() { session = { list: [], was: {}, last: null }; }
  /** What Anki made of an answer. Also what an undo sends back. */
  function answered(l) {
    if (!l || !l.light) return; var w = (byId[l.region] || {})[l.id]; if (!w) return; var key = l.region + ":" + l.id;
    if (side && side.w === w && side.was) { w.st = side.was[0]; w.S = side.was[1]; w.ago = side.was[2]; w.dec = side.was[3]; side.was = null; w.L = strength(w); }
    session.last = null; if (!(key in session.was)) { session.was[key] = w.L; session.list.push(w); session.last = key; }
    var before = w.st; take(w, l.light); if (before === "n") changed = true; start();
  }
  function undone(l) {
    if (l && l.light) { var w = (byId[l.region] || {})[l.id]; if (w) { if (side && side.w === w) side.was = null; take(w, l.light); } }
    if (session.last) { var k = session.last; session.last = null; delete session.was[k]; session.list = session.list.filter(function (w) { return w.region + ":" + w.id !== k; }); }
  }
  var end = null;
  function lights(done) {
    putBack(); var list = session.list.slice(); if (!list.length || !wake()) return false; var was = session.was; forget(); side = null; region = list[0].region;
    list = list.filter(function (w) { return w.region === region; }); list.forEach(function (w) { w.shown = was[w.region + ":" + w.id]; w.star = true; });
    settle(); hushed = hushTo = .10; waterDirty = true; veil = 0; end = { list: list, at: 0, t: 0, next: .7, gap: clamp(6 / list.length, .04, .34), rung: -1, done: done, all: 0 }; mode = "lights"; chrome(); start(); return true;
  }
  function comeOn(e, w) {
    w.shown = null; w.lit = null; waterDirty = true; ripple(w.x, w.z, w.st === "h" ? 1.5 : .7);
    if (e.t - e.rung > .11) { if (w.st === "h") Hush.note(e.notes = (e.notes || 0) + 1); else if (w.st === "c") Hush.drop(1); else Hush.out(.35); e.rung = e.t; }
  }
  function stepLights(dt) {
    var e = end; e.t += dt; veil = Math.min(1, veil + dt * 1.6); drawWater(waterCam(water), -1, 1, veil); Hush.set(0, .4);
    while (e.at < e.list.length && e.t >= e.next) { comeOn(e, e.list[e.at++]); e.next += e.gap; }
    if (e.at >= e.list.length && !e.all) { e.all = e.t; hushTo = 1; caption(e.list); }
    if (e.all && e.t > e.all + 3.4) finish();
  }
  function hurry() { // a key: first the rest at once, then on to the summary
    var e = end; if (!e || e.t < .5) return; if (e.at < e.list.length) { while (e.at < e.list.length) comeOn(e, e.list[e.at++]); return; } if (e.t > e.all + .35) finish();
  }
  function finish() { var e = end; if (!e) return; end = null; e.list.forEach(function (w) { w.star = false; w.shown = null; }); waterDirty = true; hushed = hushTo = 1; close(); e.done(); }
  function caption(list) {
    var n = { h: 0, c: 0, l: 0 }; list.forEach(function (w) { n[w.st] = (n[w.st] || 0) + 1; });
    var one = many(n.h, "lamp") + (n.h === 1 ? " is" : " are") + " lit.", two = []; if (n.c) two.push(many(n.c, "candle") + (n.c === 1 ? " is" : " are") + " left burning."); if (n.l) two.push(many(n.l, "lamp") + (n.l === 1 ? " stays" : " stay") + " dark.");
    var all = tally(W.filter(function (w) { return w.region === region; })); two.push(fmt(all.on) + " of " + fmt(all.met) + " burn in all.");
    ui.cap.children[0].textContent = one; ui.cap.children[1].textContent = two.join(" "); ui.cap.hidden = false;
  }

  // ---------- the panels ----------
  var ui = {}, answerOpen = false, JP = "serif", STORY = "serif";
  var HUD = '<header class="mn-head"><h1></h1><p></p></header><nav class="mn-bar"><span class="mn-seg" hidden><button class="btn" data-mn="words">Words <span class="kbd">1</span></button><button class="btn" data-mn="shelf">The shelf <span class="kbd">2</span></button></span>' +
    '<button class="btn" data-mn="rise" hidden>Back to the water <span class="kbd">Esc</span></button><button class="btn" data-mn="study" hidden></button><button class="btn" data-mn="leave">Back to the table <span class="kbd">R</span></button></nav>' +
    '<div class="mn-tip" hidden><b></b><span></span><i lang="ja"></i></div>' +
    '<section class="mn-word" hidden aria-live="polite"><div class="w" lang="ja"></div><div class="r" lang="ja"></div><div class="m"></div><div class="s"></div><button class="btn" data-mn="answer" hidden>Show the answer <span class="kbd">Enter</span></button></section><section class="mn-answer" hidden tabindex="-1"></section>' +
    '<nav class="mn-walk" hidden><button class="btn" data-mn="prev" aria-label="Back one door">←</button><button class="btn" data-mn="next">Walk on <span class="kbd">→</span></button></nav>' +
    '<label class="mn-ahead">If you stopped studying for <input type="range" min="0" max="120" value="0"><b>0 days</b></label><div class="mn-cap" hidden><p></p><p></p></div><p class="mn-load" role="status"></p>';
  function kindName(p) { return p.kana ? "waiting hall" : { hall: "hallway", station: "waiting hall", office: "office after hours", library: "the stacks" }[p.kind]; }
  function thing(n, p) { return p.region === "words" ? many(n, "word") : many(n, "card"); }
  function tally(list) { var t = { on: 0, weak: 0, met: 0, h: 0, n: 0, l: 0, u: 0, c: 0 }; list.forEach(function (w) { t[w.st]++; if (w.st !== "n") t.met++; if (w.st === "h" && w.L > .3) { t.on++; if (w.L <= .72) t.weak++; } }); return t; }
  function rest(c) { var s = []; if (c.l) s.push(fmt(c.l) + " lost"); if (c.u) s.push(fmt(c.u) + " not counted yet"); if (c.n) s.push(fmt(c.n) + " not met yet"); return s; }
  function summary(p) { var c = tally(p.words.map(function (i) { return W[i]; })), s = [c.on + " of " + thing(p.words.length, p) + " lit"]; if (c.weak) s.push(c.weak + " of them fading"); return s.concat(rest(c)).join(", ") + "."; }
  function whole() {
    var c = tally(W.filter(function (w) { return w.region === region; })); if (days) return "After " + many(days, "day") + " without studying, " + fmt(c.on) + (c.on === 1 ? " lamp would" : " lamps would") + " still be lit.";
    return fmt(c.on) + " of " + fmt(c.met) + " lamps are lit" + (c.weak ? ", " + fmt(c.weak) + " of them fading" : "") + (c.c ? ". " + many(c.c, "candle") + (c.c === 1 ? " burns" : " burn") : "") + (c.l || c.u ? ". " + rest({ l: c.l, u: c.u }).join(", ").replace(/^./, function (x) { return x.toUpperCase(); }) : "") + ".";
  }
  function about(p) {
    var n = p.words.length, one = n === 1; if (p.region !== "words") return many(n, "card") + " on " + p.title;
    return many(n, "word") + (p.kana ? (one ? " that begins in the " : " that begin in the ") + p.title + " row" : p.key === "他" ? (one ? " that shares" : " that share") + " no part with others" : " with " + p.title + (one ? " in it" : " in them"));
  }
  function chrome() {
    if (!root) return; var w = mode === "water", p = mode === "place", full = mode !== "off" && mode !== "beside";
    root.hidden = mode === "off"; root.className = "mn" + (full ? " full" : " behind") + (mode === "beside" ? " on" : full ? " on" : ""); root.toggleAttribute("inert", mode === "beside");
    document.body.classList.toggle("on-mind", full); document.body.classList.toggle("on-lamp", mode === "beside");
    ui.head.hidden = !(w || p); ui.bar.hidden = !(w || p || mode === "load"); ui.seg.hidden = !(w && homes.words && homes.shelf); ui.rise.hidden = !p; ui.word.hidden = ui.walk.hidden = !p; ui.ahead.hidden = !(w || p); ui.tip.hidden = true; ui.load.hidden = mode !== "load"; if (mode !== "lights") ui.cap.hidden = true; if (!p) openAnswer(false);
    var go = w && A.studyLabel ? A.studyLabel(region) : ""; ui.study.hidden = !go; if (go) ui.study.innerHTML = go + ' <span class="kbd">S</span>';
    ["words", "shelf"].forEach(function (k) { ui.seg.querySelector('[data-mn="' + k + '"]').classList.toggle("on", region === k); });
    canvas && canvas.classList.remove("can"); ui.title.textContent = w ? "Reflection" : p ? place.p.title + (place.p.region === "words" ? "  " : ", ") + kindName(place.p) : ""; ui.title.className = p && place.p.region === "words" ? "jp" : ""; heads();
  }
  function heads() { ui.sub.textContent = mode === "water" ? whole() : mode === "place" ? summary(place.p) : ""; }
  function fail(e) { if (e && A.report) A.report(e); mode = "load"; chrome(); ui.load.textContent = dead ? "This computer can't draw the water: Anki's graphics are set to software, or WebGL 2 is missing. In Anki, Preferences has a “Video driver” to try." : "The water didn't load. Go back to the table and try again."; }
  var told = null;
  function tell(force) { // the word whose door you stand at
    if (mode !== "place") return; var i = Math.round(place.ts), w = place.ts < 0 ? null : wordAt(place, i), key = place.pi + ":" + i + ":" + days + ":" + (w && w.st); if (!force && told === key) return; told = key; var el = ui.word.children, shelf = place.p.region !== "words";
    ui.word.classList.toggle("shelf", shelf); el[4].hidden = !(w && shelf && w.st !== "n"); el[3].className = "s" + (w && (w.L > .3 || w.st === "c") ? "" : " off");
    if (!w) { el[0].textContent = el[1].textContent = ""; el[2].textContent = about(place.p); el[3].textContent = "One lamp and one door for each. Use the arrow keys or the wheel."; return; }
    if (w.st === "n") { el[0].textContent = el[1].textContent = ""; el[2].textContent = "A door with no name yet"; el[3].textContent = (shelf ? "A card" : "A word") + " you haven't met. Nobody has finished this part."; return; }
    el[0].textContent = w.w; el[1].textContent = w.r === w.w ? "" : w.r; el[2].textContent = w.m; var r = Math.round(recall(w) * 100);
    el[3].textContent = w.st === "l" ? "Lost. The lamp is out and the water came in." : w.st === "u" ? "Not counted yet. The lamp is off." : w.st === "c" ? (w.L > .03 ? "Still unsteady. A candle is left burning." : "Still unsteady, and left alone too long. The candle has burned down.") :
      w.L > .72 ? "Steady. " + r + "% likely to be there" + (w.S >= 60 ? ", and held long enough to live in." : ".") : (w.L > .3 ? "Fading. " : "Left too long, the lamp is failing. ") + r + "% by Anki's measure, and falling.";
  }
  function openAnswer(on) {
    if (!on) { if (answerOpen) { answerOpen = false; ui.answer.hidden = true; ui.word.hidden = mode !== "place"; ui.answer.textContent = ""; } return; }
    var w = place && place.ts >= 0 && wordAt(place, Math.round(place.ts)); if (!w || w.region === "words" || w.st === "n" || answerOpen) return;
    answerOpen = true; A.call("reflection.card", { cid: w.id }).then(function (r) {
      if (!answerOpen) return; ui.answer.innerHTML = '<div class="q">' + r.question + '</div><div class="a">' + r.answer + "</div>"; ui.answer.hidden = false; ui.word.hidden = true; ui.answer.scrollTop = 0;
    }, function () { answerOpen = false; });
  }

  // ---------- pointing, keys ----------
  function at(x, y) { var r = canvas.getBoundingClientRect(); return [(x - r.left) / r.width * 2 - 1, 1 - (y - r.top) / r.height * 2, r]; }
  function under_(x, y) { // the cluster under the pointer
    var cam = waterCam(water), n = at(x, y), d = [n[0] * cam.tan[0], cam.f[1] + n[1] * cam.tan[1] * cam.u[1], cam.f[2] + n[1] * cam.tan[1] * cam.u[2]]; if (d[1] > -.01) return { hit: -1 };
    var t = -cam.eye[1] / d[1], px = cam.eye[0] + d[0] * t, pz = cam.eye[2] + d[2] * t, best = -1, bd = 1e9; P.forEach(function (p, i) { var q = Math.hypot(p.x - px, p.z - pz) - p.r; if (q < bd) { bd = q; best = i; } }); return { hit: bd < .45 ? best : -1, x: px, z: pz };
  }
  var tipAt = -2;
  function point(e) {
    if (!canvas) return; var n = at(e.clientX, e.clientY), box = n[2]; mouse.x = clamp(n[0], -1, 1); mouse.y = clamp(n[1], -1, 1);
    if (mode !== "water") return; var u = under_(e.clientX, e.clientY), hm = home(); hover = u.hit;
    if (mouse.down && e.buttons) { var k = water.d * 1.05 / box.height; water.tx = clamp(mouse.down.x - (e.clientX - mouse.down.px) * k * .53, hm.x - hm.w, hm.x + hm.w); water.tz = clamp(mouse.down.z - (e.clientY - mouse.down.py) * k * .64, hm.z - hm.h, hm.z + hm.h); if (Math.hypot(e.clientX - mouse.down.px, e.clientY - mouse.down.py) > 6) mouse.down.moved = true; }
    canvas.classList.toggle("can", hover >= 0); ui.tip.hidden = !(hover >= 0 && !(mouse.down && mouse.down.moved)); if (hover < 0) { tipAt = -2; return; }
    var p = P[hover], key = hover + ":" + days; if (tipAt !== key) { tipAt = key; var c = ui.tip.children; c[0].textContent = p.title; c[0].className = p.region === "words" ? "jp" : ""; c[1].textContent = summary(p).replace(/\.$/, ""); c[2].textContent = p.region !== "words" ? "" : p.words.filter(function (i) { return W[i].st !== "n"; }).slice(0, 5).map(function (i) { return W[i].w; }).join("　"); }
    // the page can be magnified: its own measure is the layer's, not the screen's
    var f = root.clientWidth / box.width, x = (e.clientX - box.left) * f, y = (e.clientY - box.top) * f, tw = ui.tip.offsetWidth, th = ui.tip.offsetHeight; ui.tip.style.transform = "translate(" + clamp(x + 18, 8, root.clientWidth - tw - 8) + "px," + clamp(y - th - 14, 8, root.clientHeight - th - 8) + "px)";
  }
  function press(e) {
    if (e.target !== canvas) return; if (mode === "lights") { hurry(); return; } if (mode === "dive") dive.quick = true; mouse.down = { px: e.clientX, py: e.clientY, x: water.tx, z: water.tz };
    if (mode === "water") { var u = under_(e.clientX, e.clientY); if (u.x != null) { ripple(u.x, u.z, .8); Hush.drop(.6); } }
  }
  function release(e) {
    var d = mouse.down; mouse.down = null; if (!d || e.target !== canvas) return;
    if (mode === "water" && !d.moved) { var u = under_(e.clientX, e.clientY); if (u.hit >= 0) sink(u.hit); }
    else if (mode === "place") { // go to the door that was clicked
      if (answerOpen) { openAnswer(false); return; }
      var c = placeCam(place, VIEWS.place), n = at(e.clientX, e.clientY), best = null, bd = .22, g = place.k.v[1].m.glass[0], L = place.k.m.dim[1]; for (var i = 0; i < place.n; i++) { var q = project(c.vp, g[0] * (i & 1 ? -1 : 1), g[2], -i * L); if (q[2] < .3 || q[2] > 40) continue; var a = Math.hypot((q[0] - n[0]) * 1.6, q[1] - n[1]); if (a < bd) { bd = a; best = i; } } if (best != null) place.ts = best; else walk(1); tell();
    }
  }
  var wheelAt = 0;
  function wheel(e) {
    if (!e.ctrlKey && e.target.closest(".mn-answer")) return; // it scrolls
    e.preventDefault(); if (e.ctrlKey && mode !== "water") return; // a pinch: closer to the water, and nothing else
    if (mode === "water") { var h = home(); water.td = clamp(water.td * Math.exp(e.deltaY * (e.ctrlKey ? .009 : .0012)), 18, h.d + 2); if (water.td > h.d - 1) { water.tx = h.x; water.tz = h.z; } else if (e.deltaY < 0) { var u = under_(e.clientX, e.clientY); if (u.x != null) { water.tx = clamp(mix(water.tx, u.x, .22), h.x - h.w, h.x + h.w); water.tz = clamp(mix(water.tz, u.z, .22), h.z - h.h, h.z + h.h); } } }
    else if (mode === "place" && performance.now() - wheelAt > 130) { wheelAt = performance.now(); walk(e.deltaY > 0 ? 1 : -1); tell(); }
  }
  function act(a) {
    if (a === "leave") leave(); else if (a === "rise") rise(); else if (a === "words" || a === "shelf") other(a); else if (a === "next" || a === "prev") { walk(a === "next" ? 1 : -1); tell(); }
    else if (a === "answer") openAnswer(true); else if (a === "study") { var r = region; close(); A.study(r); }
  }
  function leave() { close(); A.leave(); }
  /** Keys while the layer fills the window. app.js sends every key here, held ones too: only walking may repeat. */
  function key(e) {
    var k = e.key, low = k.length === 1 ? k.toLowerCase() : k, walkKeys = { ArrowRight: 1, ArrowUp: 1, " ": 1, w: 1, d: 1, ArrowLeft: -1, ArrowDown: -1, a: -1, s: -1 };
    if (e.ctrlKey || e.metaKey || e.altKey) return; var on = e.target && e.target.tagName;
    if (mode === "lights") { if (!e.repeat) { e.preventDefault(); hurry(); } return; }
    if (on === "INPUT" && k !== "Escape" && low !== "r") return; if (on === "BUTTON" && (k === "Enter" || k === " ")) { if (e.repeat) e.preventDefault(); return; }
    if (low === "r" && !e.repeat) { e.preventDefault(); leave(); return; }
    if (k === "Escape") { e.preventDefault(); if (e.repeat) return; if (answerOpen) { openAnswer(false); return; } if (mode === "place") rise(); else if (mode === "water" || mode === "load") leave(); else if (mode === "dive") dive.quick = true; return; }
    if (mode === "dive" && !e.repeat) { dive.quick = true; return; }
    if (mode === "place") {
      if (k === "Enter" && !e.repeat) { e.preventDefault(); if (answerOpen) openAnswer(false); else openAnswer(true); }
      else if (answerOpen && (k === "ArrowUp" || k === "ArrowDown")) { e.preventDefault(); ui.answer.scrollTop += k === "ArrowDown" ? 60 : -60; }
      else if (walkKeys[low]) { e.preventDefault(); if (e.repeat && performance.now() - wheelAt < 110) return; wheelAt = performance.now(); walk(walkKeys[low]); tell(); }
      else if (k === "Home") { e.preventDefault(); openAnswer(false); place.ts = -.85; tell(); } else if (k === "End") { e.preventDefault(); openAnswer(false); place.ts = place.n - 1; tell(); }
    } else if (mode === "water" && !e.repeat) {
      if (k === "1") other("words"); else if (k === "2") other("shelf"); else if (low === "s" && !ui.study.hidden) act("study"); else return; e.preventDefault();
    }
  }

  // ---------- the loop ----------
  var last = 0, scale = 1, ft = [], measured = 0, tried = null, slow = false, raf = 0, skip = 0, hold = false;
  function size() {
    var w0 = root.clientWidth || innerWidth, h0 = root.clientHeight || innerHeight, r = Math.min(window.devicePixelRatio || 1, Math.sqrt(2.3e6 / (w0 * h0))) * scale, w = Math.max(320, Math.round(w0 * r)), h = Math.max(200, Math.round(h0 * r));
    if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; }
  }
  function meter(ms) { // a slow machine gets a coarser picture instead of a stutter, and behind a card only stills
    ft.push(ms); if (ft.length < 60) return; var mid = ft.sort(function (a, b) { return a - b; })[30]; ft = []; measured++;
    if (measured < 2 || measured === Infinity) return;
    if (tried && mid > tried.mid * .94) { scale = tried.scale; tried = null; if (mid > 45) slow = true; measured = Infinity; return; } // coarser was no faster: the limit lies elsewhere, such as a screen held at 30
    tried = null; if (mid > 21 && scale > .5) { tried = { mid: mid, scale: scale }; scale = Math.max(.5, scale * .85); } else if (mid > 45) slow = true;
  }
  function step(dt) {
    if (!gl) return; size(); gl.viewport(0, 0, canvas.width, canvas.height);
    if (mode === "water") { var k = Math.min(1, dt * (Math.abs(water.tx - water.x) > 60 ? 2.4 : 6)); water.x += (water.tx - water.x) * k; water.z += (water.tz - water.z) * k; water.d += (water.td - water.d) * k; veil = Math.min(1, veil + dt * 1.4); hauntWater(dt); drawWater(waterCam(water), -1, 1, veil); Hush.set(0, .55); }
    else if (mode === "dive") stepDive(dt); else if (mode === "rise") stepRise(dt); else if (mode === "place") { veil = 1; stepPlace(dt, VIEWS.place); } else if (mode === "beside") stepBeside(dt); else if (mode === "lights") stepLights(dt);
  }
  // Behind a card, once everything stands still, a third of the frames is enough for a flicker and spares the battery.
  function quiet() { return mode === "beside" && side && side.ready && veil >= 1 && place && !place.v && !(side.w.lit != null); }
  function frame(t) {
    raf = 0; if (hold || mode === "off" || mode === "load" || !gl) return; raf = requestAnimationFrame(frame);
    if (window.Stage && Stage.resting && !Stage.resting()) { last = t; return; } // the magnifying glass is moving
    var q = quiet(); if (q && slow) { if (skip++ > 2) { cancelAnimationFrame(raf); raf = 0; last = 0; return; } } else if (q) { if (++skip % 3) return; } else skip = 0;
    var ms = last ? t - last : 16, dt = Math.min(q ? .1 : .05, ms / 1000); if (!q && last && ms < 400 && document.visibilityState === "visible") meter(ms); last = t; now += dt; step(dt);
  }
  function start() { skip = 0; if (!raf && !hold && mode !== "off") { last = 0; raf = requestAnimationFrame(frame); } }

  // ---------- what the game calls ----------
  function init(app) {
    A = app; if (root) return; root = document.createElement("div"); root.className = "mn behind"; root.hidden = true; root.innerHTML = '<div class="mn-hud">' + HUD + "</div>";
    var host = document.getElementById("app"); host.insertBefore(root, host.firstChild); var q = function (s) { return root.querySelector(s); };
    ui = { head: q(".mn-head"), title: q("h1"), sub: q(".mn-head p"), bar: q(".mn-bar"), seg: q(".mn-seg"), rise: q('[data-mn="rise"]'), study: q('[data-mn="study"]'), tip: q(".mn-tip"), word: q(".mn-word"), answer: q(".mn-answer"), walk: q(".mn-walk"), ahead: q(".mn-ahead"), cap: q(".mn-cap"), load: q(".mn-load") };
    var css = getComputedStyle(document.documentElement); JP = css.getPropertyValue("--font-jp") || JP; STORY = '"EB Garamond", ' + (css.getPropertyValue("--font-story") || STORY);
    root.addEventListener("pointermove", point); root.addEventListener("pointerdown", press); root.addEventListener("pointerup", release); root.addEventListener("wheel", wheel, { passive: false });
    root.addEventListener("click", function (e) { var b = e.target.closest("[data-mn]"); if (b) { b.blur(); act(b.dataset.mn); } });
    ui.ahead.querySelector("input").addEventListener("input", function () { ahead(+this.value); }); ui.ahead.querySelector("input").addEventListener("change", function () { this.blur(); });
  }
  function ahead(n) { days = n; ui.ahead.querySelector("input").value = n; ui.ahead.querySelector("b").textContent = many(n, "day"); W.forEach(function (w) { w.L = strength(w); }); P.forEach(share); waterDirty = true; heads(); tell(true); start(); }
  function options(s) {
    opt = { horror: s.horror_effects || "full", calm: !!(s.reduce_motion || s.quick_mode), volume: s.sfx_volume == null ? .5 : s.sfx_volume, ambience: s.ambience !== false }; Hush.level(opt.volume, opt.ambience);
  }
  function refresh() {
    return A.call("reflection").then(function (d) {
      var f = document.fonts; if (!f) return d; var wait = Promise.all([f.load('500 30px "EB Garamond"', "čšž a"), f.load('600 30px "EB Garamond"', "čšž a")]).catch(function () {}); // a door is painted once: its letters must be there
      return Promise.race([wait, new Promise(function (k) { setTimeout(k, 1200); })]).then(function () { return d; });
    }).then(function (d) { return accept(d); });
  }
  /** Ready before it is needed: the words, the programs, then the pictures one kind at a time. */
  function warm(all) {
    if (dead) return Promise.resolve(false);
    return (loaded ? Promise.resolve() : refresh()).then(function () {
      return W.length ? rouse() : false; }).then(function (up) { if (!up) return false; var kindsHere = {}; P.forEach(function (p) { if (all || p.region === "words") kindsHere[p.kind] = 1; });
      return Object.keys(kindsHere).reduce(function (p, k) { return p.then(function () { return loadKind(k); }); }, Promise.resolve()).then(function () { return true; });
    });
  }
  function open(reg) {
    mode = "load"; veil = 0; ui.load.textContent = "Close your eyes."; chrome(); Hush.set(0, .5);
    return refresh().then(function (n) {
      if (mode !== "load") return; if (!n) { ui.load.textContent = "No words here yet. Choose a language deck in Settings first."; return; } if (!wake()) { fail(); return; }
      region = homes[reg] ? reg : homes.words ? "words" : "shelf"; days = 0; ahead(0); toWater(); hushed = hushTo = 1; warm(true).catch(function () {}); // loaded ahead; sinking asks again and says so if it fails
    }, function (e) { if (mode === "load") fail(e && e.stack ? e : null); });
  }
  function close() { putBack(); if (mode === "off") return; mode = "off"; side = null; dive = null; end = null; mouse.down = null; if (days) { days = 0; ui.ahead.querySelector("input").value = 0; ui.ahead.querySelector("b").textContent = "0 days"; W.forEach(function (w) { w.L = strength(w); }); P.forEach(share); waterDirty = true; } chrome(); Hush.set(0, 0); }

  window.Reflection = {
    init: init, options: options, warm: warm, open: open, close: close, key: key, beside: beside, show: show, answered: answered, undone: undone, lights: lights, forget: forget,
    /** Whether a word's door can stand beside its card now. */
    can: function (reg, id) { return !dead && !!gl && !pending.length && !!(byId[reg] || {})[id]; }, stale: function () { loaded = null; }, get day() { return loaded ? loaded.day : null; },
    // for the tests: stop the clock, step it, look inside
    _look: { get W() { return W; }, get P() { return P; }, get mode() { return mode; }, get region() { return region; }, get place() { return place; }, get side() { return side; }, get end() { return end; }, get veil() { return veil; }, get scale() { return scale; }, get slow() { return slow; }, set slow(v) { slow = v; }, get dead() { return dead; }, get gl() { return gl; }, water: water, under: under, get kinds() { return kinds; }, homes: function () { return homes; }, sink: sink, rise: rise, session: function () { return session; }, project: function (w) { var c = waterCam(water), q = project(c.vp, w.x, 0, w.z); return [q[0], q[1]]; },
      hold: function (h) { hold = h; if (!h) start(); }, step: function (dt, n) { for (var i = 0; i < (n || 1); i++) { now += dt; step(dt); } if (gl) gl.finish(); } }
  };
})();
