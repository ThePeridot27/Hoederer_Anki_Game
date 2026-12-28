/* The medic's shelf: four places to study in, one a day. Every light is a picture of its own; they are added up here, so a lamp can
   be lit and a fire can move. Nothing in here knows about Anki: it is told which day it is and how far one has come. */
(function () {
  "use strict";
  var NAMES = ["sky", "garden", "wagon", "records"];

  // ---------- which one today ----------
  function rnd(n) { n = Math.imul(n ^ (n >>> 15), 0x2c1b3c6d); n = Math.imul(n ^ (n >>> 12), 0x297a2d39); return ((n ^ (n >>> 15)) >>> 0) / 4294967296; }
  function shuffled(block) { var a = NAMES.slice(); for (var i = 3; i > 0; i--) { var j = Math.floor(rnd(block * 31 + i * 7919 + 17) * (i + 1)), t = a[i]; a[i] = a[j]; a[j] = t; } return a; }
  /** Four days, four themes, in an order nobody knows; then dealt anew. Never the same two days running (the swap touches only the front of a block, so its last day stands). The day alone decides, so every session of a day agrees. */
  function themeFor(day) {
    var b = Math.floor(day / 4), a = shuffled(b), before = shuffled(b - 1);
    if (before[3] === a[0]) { var t = a[0]; a[0] = a[1]; a[1] = t; }
    return a[((day % 4) + 4) % 4];
  }

  // ---------- the places ----------
  function ss(a, b, x) { x = Math.min(1, Math.max(0, (x - a) / (b - a))); return x * x * (3 - 2 * x); }
  function n1(t, s) { var i = Math.floor(t), f = t - i; f = f * f * (3 - 2 * f); return rnd(i * 13 + s * 1009) * (1 - f) + rnd((i + 1) * 13 + s * 1009) * f; }
  function flick(t, s, k) { return 1 - k * (.55 * n1(t * 7.3, s) + .30 * n1(t * 15.1, s + 5) + .15 * n1(t * 2.1, s + 9)); }
  // gain of each layer for p (how far today, 0 to 1) and t (seconds)
  var P = {
    sky: { eye: [0, -.2, 1.22], look: [0, 10, 3.50], fov: 78, ex: 3.0, stages: 1, layers: ["night", "cold", "lantern", "fire", "tent1", "tent2", "tent3"], more: ["post"],
      gain: function (p, t) { return [.68 + .14 * p, .27, 2.3 * flick(t, 2, .10), (1.35 + 1.5 * p) * flick(t, 1, .34), 1.6 * ss(.64, .74, p) * flick(t, 3, .06), 2.4 * ss(.34, .44, p) * flick(t, 4, .07), 1.5 * ss(.10, .20, p) * flick(t, 5, .06), 2.0 * ss(.02, .08, p) * flick(t, 6, .10)]; } },
    garden: { eye: [.06, -.62, 1.62], look: [.02, 4, 1.30], fov: 76, ex: 2.2, stages: 3, layers: ["cold", "near", "deep", "dawn"], only: { dawn: 3 },
      gain: function (p, t) { var d = ss(.86, 1, p); return [[.62 + .02 * d, .62 - .04 * d, .62 - .10 * d], (1.12 - .18 * d) * flick(t, 1, .08), (ss(.06, .22, p) * .95 + .10) * (1 - .1 * d) * flick(t, 2, .09), [.50 * d, .36 * d, .32 * d]]; } },
    wagon: { eye: [0, -1.05, 1.42], look: [0, 3.4, 1.20], fov: 74, ex: 2.35, stages: 3, layers: ["out", "main", "candles"],
      gain: function (p, t, s) { return [1, (s === 3 ? .74 : .98) * flick(t, 1, .09), (s === 3 ? .70 : .95) * flick(t, 2, .13)]; } },
    records: { eye: [-.22, -1.05, 1.50], look: [2.18, 4.95, 1.43], fov: 74, ex: 3.0, stages: 1, layers: ["cold", "l1", "l2", "l3", "l4", "door"],
      gain: function (p, t) { return [.80, 1.2 * flick(t, 1, .11), (.10 + .90 * ss(.12, .22, p)) * flick(t, 2, .10), ss(.36, .46, p) * 1.2 * flick(t, 3, .10), ss(.60, .70, p) * 1.2 * flick(t, 4, .10), (.022 + ss(.84, .97, p)) * 1.05 * flick(t, 6, .03)]; } }
  };
  function stageOf(name, p) { return P[name].stages === 1 ? 1 : p < .34 ? 1 : p < .72 ? 2 : 3; }
  // where a figure can stand in the sky (points of 1280 x 680), how large, how it leans
  var SPOTS = [["fox", 172, 146, 2.10, -8], ["kettle", 408, 142, 1.56, 5], ["hare", 648, 132, 1.52, -4], ["lantern", 470, 336, 1.18, -7], ["stag", 1112, 150, 2.05, 5], ["boat", 874, 138, 1.52, -6], ["owl", 800, 330, 1.18, 5]];

  // ---------- drawing ----------
  var gl, cv, progs = {}, buf = {}, tex = {}, IX = null, FIG = null, base = "art/", dead = false;
  var now = { name: null, stage: 1, p: 0, shown: 0, old: null, mix: 1, holds: [0, 0, 0, 0, 0, 0, 0], seen: [0, 0, 0, 0, 0, 0, 0], flash: 0, clock: 0, still: false };
  var HEAD = "#version 300 es\nprecision highp float; precision highp int;\n";
  var FILM = "vec3 film(vec3 c) { c = mat3(.8424790622, .0423282422, .0423756549, .0784336, .8784686364, .0784336, .0792237451, .0791661274, .8791429737) * max(c, 0.); c = clamp((log2(max(c, 1e-10)) + 12.47393) / 16.500, 0., 1.); vec3 a = c * c, b = a * a;" +
    " c = 15.5 * b * a - 40.14 * b * c + 31.96 * b - 6.868 * a * c + .4298 * a + .1191 * c - .00232; c = max(c, 0.); float l = dot(c, vec3(.2126, .7152, .0722)); c = pow(c, vec3(1.12)); l = pow(l, 1.12); c = l + 1.12 * (c - l);" +
    " return clamp(mat3(1.1968790051, -.0528968517, -.0529716355, -.0980208811, 1.1519031299, -.0980434501, -.0990297440, -.0989611768, 1.1510736726) * c, 0., 1.); }\n";
  var CAM = "uniform vec3 uE, uF, uR, uU; uniform float uK, uAsp; vec4 at(vec3 w) { vec3 d = w - uE; float z = dot(d, uF); return vec4(dot(d, uR) / uK, dot(d, uU) / uK * uAsp, 0., z); }\n"; // z comes out as distance
  function program(key, vs, fs) {
    var p = gl.createProgram(); [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]].forEach(function (q) { var s = gl.createShader(q[0]); gl.shaderSource(s, HEAD + q[1]); gl.compileShader(s); if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(key + ": " + gl.getShaderInfoLog(s)); gl.attachShader(p, s); });
    gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(key + ": " + gl.getProgramInfoLog(p));
    var u = {}; for (var i = 0, n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i < n; i++) { var a = gl.getActiveUniform(p, i); u[a.name.replace("[0]", "")] = gl.getUniformLocation(p, a.name); } progs[key] = { p: p, u: u };
  }
  function setup() {
    var N = 8, i, pick = "", decl = ""; for (i = 0; i < N; i++) { decl += "uniform sampler2D uL" + i + "; "; pick += " if (uG[" + i + "].x + uG[" + i + "].y + uG[" + i + "].z > 0.) { v = texture(uL" + i + ", uv).rgb; c += v * v * v * uG[" + i + "]; }"; }
    program("place", "in vec2 a; out vec2 uv; void main() { uv = vec2(a.x * .5 + .5, .5 - a.y * .5); gl_Position = vec4(a, 0., 1.); }",
      "in vec2 uv; out vec4 o; uniform vec3 uG[" + N + "]; uniform float uEx, uA, uT; " + decl + FILM + "void main() { vec3 c = vec3(0.), v;" + pick + " vec2 q = uv - .5; c *= 1. - .55 * dot(q, q); c = film(c * uEx); float g = fract(52.9829189 * fract(dot(gl_FragCoord.xy + uT * 5.588, vec2(.06711056, .00583715)))) - .5; o = vec4(c + g * .012, uA); }");
    program("cloud", "in vec2 a; uniform vec4 uBox; out vec2 uv; void main() { uv = uBox.xy + a * uBox.zw; gl_Position = vec4(uv.x * 2. - 1., 1. - uv.y * 2., 0., 1.); }",
      "in vec2 uv; out vec4 o; uniform sampler2D uC, uAux; uniform vec3 uCol; uniform vec4 uBox; void main() { float v = texture(uC, uv).r; vec2 e = abs((uv - uBox.xy) / uBox.zw); v *= v * smoothstep(1., .82, max(e.x, e.y)); o = vec4(uCol * v * texture(uAux, uv).g, 0.); }");
    program("dust", "in vec4 a; in vec4 b; uniform float uT, uPx, uHold[7], uFlash[7]; out vec3 vC; out vec2 vU; void main() { int k = int(b.x + .5); float h = clamp(uHold[k] * 1.5 - b.y * .5, 0., 1.); h = h * h * (3. - 2. * h); vec2 p = mix(a.zw, a.xy, h);" +
      " float s = sin(uT * .13 + b.y * 40.) * .0012; p += vec2(s, cos(uT * .11 + b.y * 70.) * .0014) * (1. - .75 * h); vU = p; gl_Position = vec4(p.x * 2. - 1., 1. - p.y * 2., 0., 1.); float m = abs(b.z), card = step(b.z, 0.); float tw = .80 + .34 * sin(uT * (1.1 + fract(b.y * 7.) * 2.6) + b.y * 60.);" +
      " float f = uFlash[k] * exp(-pow((fract(b.y * 13.) - (1. - uFlash[k])) * 5., 2.)); float l = m * tw * (.30 + .70 * h) * (1. + 2.2 * f); vC = mix(vec3(1., .70, .42), vec3(1., .93, .80), b.w) * mix(l, l * 1.25, card); gl_PointSize = uPx * mix(2.1 + 1.6 * m, 6.4 + 3.4 * m + 5. * f, card); }",
      "in vec3 vC; in vec2 vU; out vec4 o; uniform sampler2D uAux; void main() { vec2 p = gl_PointCoord * 2. - 1.; float r = dot(p, p); float v = exp(-r * 7.) + .22 * exp(-r * 2.4) * (1. - r); o = vec4(vC * max(v, 0.) * texture(uAux, vU).g, 0.); }");
    program("flame", CAM + "in vec2 a; uniform vec3 uAt; uniform vec2 uSize; out vec2 v; void main() { v = vec2(a.x * .5 + .5, .5 - a.y * .5); gl_Position = at(uAt + uR * a.x * .5 * uSize.x + vec3(0., 0., (a.y * .5 + .5) * uSize.y)); }",
      "in vec2 v; out vec4 o; uniform sampler2D uS; uniform float uN, uGain; void main() { vec2 s = clamp(v, .004, .996) / 8.; float f0 = floor(mod(uN, 64.)), f1 = mod(f0 + 1., 64.); float t = mix(texture(uS, vec2(mod(f0, 8.), floor(f0 / 8.)) / 8. + s).r, texture(uS, vec2(mod(f1, 8.), floor(f1 / 8.)) / 8. + s).r, fract(uN));" +
      " vec2 q = v * 2. - 1.; float lo = v.y; t = max(0., t - .16 * (1. - lo)); float e = smoothstep(.03, .52, t); float h = t * (.72 + .62 * lo * lo); vec3 k = vec3(1.75 * pow(h, .95), 1.12 * pow(h, 1.55), .62 * pow(h, 2.9)) * uGain; k = k / (1. + max(0., max(k.r, k.g) - 1.) * .55);" +
      " float halo = exp(-dot(q * vec2(1.15, .95) - vec2(0., .35), q * vec2(1.15, .95) - vec2(0., .35)) * 3.6) * smoothstep(1., .72, abs(q.x)) * smoothstep(-1., -.5, q.y); o = vec4(min(k, 1.) * e + vec3(.34, .12, .025) * halo * uGain, clamp(t * 1.2, 0., .72) * e); }");
    // whatever falls, drifts or rises: b = kind (0 snow outside, 1 flakes in a shaft, 2 motes, 3 sparks, 4 steam, 5 petals)
    program("bits", CAM + "in vec4 a; uniform int uKind; uniform float uT, uPx, uAmt; uniform vec3 uAt, uBoxA, uBoxB, uCol; out vec4 vC; out vec2 vU; out float vZ; flat out float vS; void main() { vec3 w; float s = 1., al = 1.; vS = a.w; if (a.w > uAmt) { gl_Position = vec4(2., 2., 0., 1.); return; }" +
      " if (uKind == 0) { w = mix(uBoxA, uBoxB, a.xyz); float H = uBoxB.z - uBoxA.z; w.z = uBoxA.z + mod(a.z * H - uT * (.55 + .5 * a.w), H); w.x += .35 * sin(uT * .5 + a.y * 40.) + .15 * uT * 0.; s = 14. + 12. * a.w; al = .85; }" +
      " else if (uKind == 1) { float r = sqrt(a.x) * .80, q = a.y * 6.283 + .25 * sin(uT * .3 + a.w * 20.); float H = uAt.z; w = vec3(uAt.x + r * cos(q), uAt.y + r * 1.15 * sin(q), mod(a.z * H - uT * (.22 + .22 * a.w), H)); s = 9. + 9. * a.w; al = .75 * smoothstep(.05, .5, w.z); }" +
      " else if (uKind == 2) { w = mix(uBoxA, uBoxB, fract(a.xyz + vec3(sin(uT * .05 + a.w * 30.) * .05, uT * .004 * (a.w - .5), uT * .006 * (.3 + a.w)))); s = 6. + 5. * a.w; al = .5 + .5 * sin(uT * (.6 + a.w) + a.x * 50.); al *= al * .55; }" +
      " else if (uKind == 3) { float L = 1.5 + a.w * 2.2, k = fract(uT / L + a.x), t = k * L; w = uAt + vec3((a.y - .5) * .34 + .10 * sin(t * (3. + a.z * 4.) + a.y * 30.) * t, (a.z - .5) * .3, .35 + 1.05 * t - .08 * t * t); s = 7. * (1. - .5 * k); al = (1. - k) * (.6 + .4 * sin(uT * 20. + a.w * 60.)); }" +
      " else if (uKind == 4) { float k = fract(uT * .16 + a.x); w = uAt + vec3((.012 + .055 * k) * sin(k * 6. + a.y * 9. + uT * .4), 0., .30 * k); s = 60. + 170. * k; al = .16 * smoothstep(0., .18, k) * smoothstep(1., .35, k); }" +
      " else { w = mix(uBoxA, uBoxB, a.xyz); float H = uBoxB.z - uBoxA.z; w.z = uBoxA.z + mod(a.z * H - uT * (.10 + .08 * a.w), H); w.x += .16 * sin(uT * .6 + a.y * 30.); w.y += .10 * cos(uT * .5 + a.w * 30.); s = 20. + 10. * a.w; al = .9 * smoothstep(uBoxA.z, uBoxA.z + .3, w.z); }" +
      " gl_Position = at(w); vZ = gl_Position.w; if (vZ < .35) { gl_Position = vec4(2., 2., 0., 1.); return; } vU = gl_Position.xy / vZ * vec2(.5, -.5) + .5; gl_PointSize = clamp(s * uPx / vZ, 1.2 * uPx, 60. * uPx); vC = vec4(uCol, al); }",
      "in vec4 vC; in vec2 vU; in float vZ; flat in float vS; out vec4 o; uniform sampler2D uAux; uniform int uKind; uniform float uT; void main() { vec2 p = gl_PointCoord * 2. - 1.; float r = dot(p, p); if (r > 1.) discard; vec4 x = texture(uAux, vU); float far = .5 * exp2(x.r * 9.6439), k;" +
      " if (uKind == 0) k = exp(-r * 3.) * x.b; else k = step(vZ, far * 1.02 + .02) * (uKind == 4 ? (1. - r) * (1. - r) : exp(-r * 3.4)); if (uKind == 5) { float c = cos(vS * 40. + uT * .8), s = sin(vS * 40. + uT * .8); vec2 q = vec2(p.x * c - p.y * s, p.x * s + p.y * c); k = smoothstep(.42, .30, length(q * vec2(1., 1.9))) * step(vZ, far * 1.02 + .02); }" +
      " float a = k * vC.a; o = uKind == 0 || uKind == 1 || uKind == 4 || uKind == 5 ? vec4(vC.rgb * a, a) : vec4(vC.rgb * a, 0.); }");
    buf.quad = make(new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1])); var d = []; for (i = 0; i < 700 * 4; i++) d.push(rnd(i * 37 + 3)); buf.bits = make(new Float32Array(d)); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
  }
  function make(data) { var b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, data, gl.STATIC_DRAW); return b; }
  function attr(pr, name, b, size, stride, off) { var l = gl.getAttribLocation(pr.p, name); if (l < 0) return; gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.enableVertexAttribArray(l); gl.vertexAttribPointer(l, size, gl.FLOAT, false, stride || 0, off || 0); }
  function load(key) {
    if (tex[key]) return tex[key].wait;
    var o = tex[key] = { t: null }; o.wait = fetch(base + key + ".webp").then(function (r) { if (!r.ok) throw new Error(key); return r.blob(); }).then(function (b) { return createImageBitmap(b, { colorSpaceConversion: "none", premultiplyAlpha: "none" }); }).then(function (im) {
      if (dead) return; o.t = gl.createTexture(); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, o.t); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB8, gl.RGB, gl.UNSIGNED_BYTE, im); if (im.close) im.close();
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE); }, function (e) { delete tex[key]; throw e; });
    return o.wait;
  }
  function keyOf(name, stage, layer) { return name + (P[name].stages > 1 ? stage : "") + "_" + layer; }
  function needs(name, stage) { var L = P[name].layers.concat(P[name].more || []).filter(function (l) { return !(P[name].only && P[name].only[l] && P[name].only[l] !== stage); }).map(function (l) { return keyOf(name, stage, l); }); L.push(keyOf(name, stage, "aux")); if (name === "sky") L.push("sky_clouds", "fire"); return Promise.all(L.map(load)); }
  // the figures: dust along the lines of a drawing, strewn about until a topic is held
  function through(p) { var c = Math.hypot(p[0][0] - p[p.length - 1][0], p[0][1] - p[p.length - 1][1]) < .2 && p.length > 3, n = p.length, q = [c ? p[n - 2] : [2 * p[0][0] - p[1][0], 2 * p[0][1] - p[1][1]]].concat(p, [c ? p[1] : [2 * p[n - 1][0] - p[n - 2][0], 2 * p[n - 1][1] - p[n - 2][1]]]), o = [];
    for (var i = 0; i < n - 1; i++) for (var j = 0; j < 16; j++) { var t = j / 16, f = function (k) { var a = q[i][k], b = q[i + 1][k], d = q[i + 2][k], e = q[i + 3][k]; return .5 * (2 * b + (d - a) * t + (2 * a - 5 * b + 4 * d - e) * t * t + (3 * b - a - 3 * d + e) * t * t * t); }; o.push([f(0), f(1)]); } o.push(p[n - 1]); return o; }
  function dust() {
    var out = [], sd = 1, r = function () { return rnd(sd++ * 97 + 5); }, g = function () { return Math.sqrt(-2 * Math.log(r() + 1e-9)) * Math.cos(6.2831853 * r()); };
    SPOTS.forEach(function (s, k) {
      var L = FIG[s[0]].map(function (q) { var p = q[2] ? q[0] : through(q[0]), d = [0]; for (var i = 1; i < p.length; i++) d.push(d[i - 1] + Math.hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1])); return { p: p, d: d, w: q[1] }; }), tot = L.reduce(function (a, q) { return a + q.d[q.d.length - 1] * q.w; }, 0), a = s[4] * Math.PI / 180, all = [], n = 700 * Math.pow(s[3] / 1.5, .9);
      L.forEach(function (q) { var len = q.d[q.d.length - 1], m = Math.max(3, Math.round(n * len * q.w / tot)), f1 = r() * 6.28, f2 = r() * 6.28; for (var i = 0; i < m; i++) { var t = r() * len, vis = .62 + .38 * Math.sin(t / 13 + f1) * Math.sin(t / 7.3 + f2); if (r() > .35 + .75 * vis) continue; var j = 1; while (j < q.d.length - 1 && q.d[j] < t) j++; var u = (t - q.d[j - 1]) / (q.d[j] - q.d[j - 1] || 1), w = r() < .22 ? 2.7 : .75; all.push([q.p[j - 1][0] + (q.p[j][0] - q.p[j - 1][0]) * u + g() * w - 50, q.p[j - 1][1] + (q.p[j][1] - q.p[j - 1][1]) * u + g() * w - 50, Math.min(1.5, .11 * Math.pow(r() + 1e-3, -1 / 1.7)) * (.5 + .6 * q.w * vis)]); } });
      all.forEach(function (q, i) { var card = i % Math.floor(all.length / 14) === 3, x = (q[0] * Math.cos(a) - q[1] * Math.sin(a)) * s[3] + s[1], y = (q[0] * Math.sin(a) + q[1] * Math.cos(a)) * s[3] + s[2]; out.push(x / 1280, y / 680, (s[1] + g() * 104) / 1280, (s[2] + g() * 62) / 680, k, r(), card ? -(.34 + .60 * r()) : q[2] * 1.15, Math.pow(r(), .7)); });
    });
    buf.dust = make(new Float32Array(out)); buf.dustN = out.length / 8;
  }
  function bind(u, unit, key) { gl.activeTexture(gl.TEXTURE0 + unit); gl.bindTexture(gl.TEXTURE_2D, tex[key] && tex[key].t || null); gl.uniform1i(u, unit); }
  function use(k) { gl.useProgram(progs[k].p); return progs[k]; }
  function cam(pr, c) { var f = norm(sub(c.look, c.eye)), r = norm(cross(f, [0, 0, 1])), u = cross(r, f); gl.uniform3fv(pr.u.uE, c.eye); gl.uniform3fv(pr.u.uF, f); gl.uniform3fv(pr.u.uR, r); gl.uniform3fv(pr.u.uU, u); gl.uniform1f(pr.u.uK, Math.tan(c.fov * Math.PI / 360)); gl.uniform1f(pr.u.uAsp, 1600 / 850); }
  function sub(a, b) { return [a[0] - b[0], a[1] - b[1], a[2] - b[2]]; } function cross(a, b) { return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]; } function norm(a) { var l = Math.hypot(a[0], a[1], a[2]); return [a[0] / l, a[1] / l, a[2] / l]; }
  function scene(name, stage, alpha, t) {
    var c = P[name], g = c.gain(now.shown, t, stage), pr = use("place"), G = new Float32Array(24), L = c.layers.concat(c.more || []); attr(pr, "a", buf.quad, 2);
    for (var i = 0; i < 8; i++) { var l = L[i], k = l && keyOf(name, stage, l), ok = k && tex[k] && tex[k].t && IX[k]; if (ok) for (var j = 0; j < 3; j++) G[i * 3 + j] = (g[i].length ? g[i][j] : g[i]) * IX[k].top; bind(pr.u["uL" + i], i, ok ? k : keyOf(name, stage, c.layers[0])); }
    gl.uniform3fv(pr.u.uG, G); gl.uniform1f(pr.u.uEx, c.ex); gl.uniform1f(pr.u.uA, alpha); gl.uniform1f(pr.u.uT, now.still ? 1 : Math.floor(t * 12) % 64); if (alpha < 1) { gl.enable(gl.BLEND); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA); } else gl.disable(gl.BLEND); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); if (alpha < .6) return; living(name, stage, t, cv.width / 1280);
  }
  function bits(name, stage, kind, n, amt, o, t, px) { var pr = use("bits"); attr(pr, "a", buf.bits, 4); cam(pr, P[name]); bind(pr.u.uAux, 0, keyOf(name, stage, "aux")); gl.uniform1i(pr.u.uKind, kind); gl.uniform1f(pr.u.uT, t); gl.uniform1f(pr.u.uPx, px); gl.uniform1f(pr.u.uAmt, amt); gl.uniform3fv(pr.u.uAt, o.at || [0, 0, 0]); gl.uniform3fv(pr.u.uBoxA, o.a || [0, 0, 0]); gl.uniform3fv(pr.u.uBoxB, o.b || [0, 0, 0]); gl.uniform3fv(pr.u.uCol, o.col); gl.drawArrays(gl.POINTS, 0, n); }
  function living(name, stage, t, px) {
    var i, pr;
    if (name === "sky") {
      gl.blendFunc(gl.ONE, gl.ONE); pr = use("cloud"); attr(pr, "a", buf.quad, 2); bind(pr.u.uC, 0, "sky_clouds"); bind(pr.u.uAux, 1, "sky_aux");
      for (i = 0; i < 7; i++) { var h = ss(.45, 1, now.seen[i]); if (!h) continue; var s = SPOTS[i], w = s[3] * 66; gl.uniform4f(pr.u.uBox, s[1] / 1280, s[2] / 680, w / 1280, w / 680); var k = .29 * h * (1 + .05 * Math.sin(t * .4 + i * 2)); gl.uniform3f(pr.u.uCol, k * (i % 2 ? .90 : 1), k * (i % 2 ? .82 : .76), k * (i % 2 ? .76 : .50)); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); }
      if (buf.dust) { pr = use("dust"); attr(pr, "a", buf.dust, 4, 32, 0); attr(pr, "b", buf.dust, 4, 32, 16); bind(pr.u.uAux, 0, "sky_aux"); gl.uniform1f(pr.u.uT, t); gl.uniform1f(pr.u.uPx, px); gl.uniform1fv(pr.u.uHold, now.seen); gl.uniform1fv(pr.u.uFlash, now.fl); gl.drawArrays(gl.POINTS, 0, buf.dustN); }
      gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); pr = use("flame"); attr(pr, "a", buf.quad, 2); cam(pr, P.sky); bind(pr.u.uS, 0, "fire"); gl.uniform3f(pr.u.uAt, 3.70, 7.30, FIRE_Z); gl.uniform2f(pr.u.uSize, .84 + .12 * now.shown, .60 + .16 * now.shown); gl.uniform1f(pr.u.uN, t * 24); gl.uniform1f(pr.u.uGain, 1.2 + .15 * now.shown); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
      gl.blendFunc(gl.ONE, gl.ONE); bits(name, stage, 3, 60, .55 + .45 * now.shown, { at: [3.75, 7.55, FIRE_Z], col: [1, .52, .18] }, t, px); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); steam(name, stage, t, px);
    } else if (name === "garden") {
      bits(name, stage, 0, 520, 1, { a: [2.3, 1, -.2], b: [12, 16, 4.6], col: [.72, .80, .95] }, t, px); bits(name, stage, 0, 260, 1, { a: [-3, 7.6, -.2], b: [4, 16, 4.6], col: [.72, .80, .95] }, t + 40, px); gl.blendFunc(gl.ONE, gl.ONE); bits(name, stage, 2, 90, 1, { a: [-1.4, .8, .7], b: [1.7, 6, 2.5], col: [1, .80, .42] }, t, px); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
      if (stage === 3) bits(name, stage, 5, 26, 1, { a: [-1.2, 1.4, .1], b: [1.4, 5.5, 2.7], col: [.93, .90, .84] }, t, px);
    } else if (name === "wagon") {
      if (stage < 3) bits(name, stage, 0, 420, stage === 1 ? 1 : .45, { a: [-4, 4.2, -1], b: [4, 18, 4.2], col: [.66, .76, .95] }, t, px); gl.blendFunc(gl.ONE, gl.ONE); bits(name, stage, 2, 50, 1, { a: [-.9, .3, .8], b: [.9, 3, 2], col: [1, .74, .38] }, t, px); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); steam(name, stage, t, px);
    } else {
      bits(name, stage, 1, 260, 1, { at: [.12, 5.6, 3.35], col: [.78, .87, 1] }, t, px); gl.blendFunc(gl.ONE, gl.ONE); bits(name, stage, 2, 90, 1, { a: [-.9, .6, .4], b: [1, 7, 2.6], col: [.9, .74, .5] }, t, px); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); steam(name, stage, t, px);
    }
  }
  var FIRE_Z = 0, CUPS = { sky: [-1.80, 2.74, .85], wagon: [-.70, .33, 1.105], records: [-.40, 1.71, .90] };
  function steam(name, stage, t, px) { bits(name, stage, 4, 7, 1, { at: CUPS[name], col: [.80, .74, .66] }, t, px); }
  var last = 0;
  function frame(ms) {
    if (dead) return; requestAnimationFrame(frame); if (now.still || !now.name || !IX || ms - last < 30) return; var dt = Math.min(.1, (ms - last) / 1000); last = ms; step(dt); draw();
  }
  function step(dt) {
    var i; now.clock += now.calm ? 0 : dt; now.shown += (now.p - now.shown) * Math.min(1, dt * 2.2); for (i = 0; i < 7; i++) { now.seen[i] += (now.holds[i] - now.seen[i]) * Math.min(1, dt * 1.1); now.fl[i] = Math.max(0, now.fl[i] - dt * .55); } if (now.mix < 1) now.mix = Math.min(1, now.mix + dt / 2.2); else now.old = null;
    var s = stageOf(now.name, now.p); if (s !== now.stage && !now.old && !now.wait) { var n = now.name, w = now.wait = needs(n, s); w.then(function () { if (now.wait !== w) return; now.wait = null; if (now.name === n) { now.old = [n, now.stage]; now.stage = s; now.mix = 0; } }, function () { now.wait = null; }); }
  }
  function draw() { gl.viewport(0, 0, cv.width, cv.height); var t = now.clock; if (now.old && now.mix < 1) { scene(now.old[0], now.old[1], 1, t); var m = now.mix; scene(now.name, now.stage, m * m * (3 - 2 * m), t); } else scene(now.name, now.stage, 1, t); }
  now.fl = new Float32Array(7); now.seen = new Float32Array(7);
  function size() { var w = Math.min(1920, Math.round(cv.clientWidth * Math.min(2, window.devicePixelRatio || 1))); if (w && w !== cv.width) { cv.width = w; cv.height = Math.round(w * 680 / 1280); if (now.name && IX && !dead) draw(); } }
  window.Shelf = {
    names: NAMES, themeFor: themeFor, places: P, spots: SPOTS, stageOf: stageOf,
    start: function (canvas, where) {
      cv = canvas; base = where || base; gl = cv.getContext("webgl2", { alpha: false, antialias: false, preserveDrawingBuffer: false }); if (!gl) return Promise.reject(new Error("no webgl2"));
      cv.addEventListener("webglcontextlost", function (e) { e.preventDefault(); dead = true; }); setup(); size(); if (window.ResizeObserver) new ResizeObserver(size).observe(cv); now.calm = window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches;
      return Promise.all(["index", "figures"].map(function (f) { return fetch(base + f + ".json").then(function (r) { return r.json(); }); })).then(function (r) { IX = r[0]; FIG = r[1]; FIRE_Z = IX.sky.fireZ; CUPS.sky[2] = IX.sky.cupZ; dust(); requestAnimationFrame(frame); });
    },
    /** Another place: loaded first, then blended in. */
    show: function (name, p, holds) { var s = stageOf(name, p), tk = now.token = {}; return needs(name, s).then(function () { if (now.token !== tk) return; now.old = now.name ? [now.name, now.stage] : null; now.mix = now.old ? 0 : 1; now.name = name; now.stage = s; now.wait = null; now.p = now.shown = p; now.holds = holds || now.holds; for (var i = 0; i < 7; i++) now.seen[i] = now.holds[i]; }); },
    go: function (p, holds) { now.p = p; if (holds) now.holds = holds; }, flash: function (k) { now.fl[k] = 1; },
    still: function (t) { now.still = true; now.clock = t || 3; now.shown = now.p; now.mix = 1; now.old = null; for (var i = 0; i < 7; i++) now.seen[i] = now.holds[i]; draw(); gl.finish(); }, live: function () { now.still = false; }
  };
})();
