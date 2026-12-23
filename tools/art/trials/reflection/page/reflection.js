/* Reflection: the water with one light per word, and the places under it, where every lamp is one word.
 *
 * WebGL2, no libraries. The places are stretches ("bays") modelled in Blender, one per word. Their light was worked out
 * beforehand, one lamp at a time (img/*_a.webp, *_b.webp), so here it only has to be added up: each bay sums its own lamp,
 * two on either side and a soft remainder. That is why every word can be dimmed on its own at almost no cost.
 *
 * Main parts: words and their light · GL helpers · the water · the places · the camera · studying · the loop.
 */
(function () {
  "use strict";
  var $ = function (id) { return document.getElementById(id); };
  var canvas = $("view");
  var gl = canvas.getContext("webgl2", { antialias: true, alpha: false, powerPreference: "default" });
  if (!gl) { $("load").textContent = "This browser can't draw the water (WebGL 2 is off)."; return; }
  var calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
  var TAU = Math.PI * 2;
  var clamp = function (x, a, b) { return x < a ? a : x > b ? b : x; };
  var mix = function (a, b, t) { return a + (b - a) * t; };
  var smooth = function (a, b, x) { x = clamp((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); };
  var ease = function (t) { return t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2; };
  function rnd(i) { var x = Math.sin(i * 127.1 + 11.7) * 43758.5453; return x - Math.floor(x); }

  // ---------- words and their light ----------
  var W = [], P = [], META = null, days = 0;
  // Anki's own curve (FSRS): how likely a word is still there after t days, if it lasts S days
  function recall(w) { return Math.pow(1 + .6935 * (w.ago + days) / w.S, -.2); }
  // The numbers themselves fall slowly, so the light exaggerates them: 97% is full, 74% is out
  function strength(w) {
    if (w.st === "n") return .05;
    if (w.st === "c") return .15;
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
      var a = t - w.lit; if (a > 1.1) w.lit = null;
      else return a < .04 ? .2 : a < .12 ? 1.25 : a < .24 ? .05 : a < .30 ? .8 : a < .42 ? .12 : 1 + .18 * Math.exp(-(a - .42) * 5);
    }
    if (w.st === "c") return .82 + .12 * Math.sin(t * 7.3 + i) + .10 * Math.sin(t * 12.9 + i * 2.3) * Math.sin(t * 3.1);
    var L = w.L; if (w.st !== "h" || L > .72 || L < .02) return 1;
    var slot = Math.floor(t * 11 + i * 3.7), bad = (.72 - L) * .9; // the weaker, the more often it drops out
    var spell = rnd(Math.floor(t / 1.7 + i * .37) + i * 13) < bad;
    return spell && rnd(slot + i * 71) < .5 ? .18 : 1 - .06 * rnd(slot);
  }
  function relight() { W.forEach(function (w) { w.L = strength(w); }); P.forEach(function (p) { p.lit = p.words.reduce(function (a, i) { return a + (W[i].L > .3 ? 1 : 0); }, 0) / p.words.length; }); waterDirty = true; }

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
  function program(vs, fs) {
    var p = gl.createProgram();
    [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]].forEach(function (s) {
      var o = gl.createShader(s[0]); gl.shaderSource(o, "#version 300 es\nprecision highp float;\n" + s[1]); gl.compileShader(o);
      if (!gl.getShaderParameter(o, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(o)); gl.attachShader(p, o);
    });
    gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
    var u = {}, n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS);
    for (var i = 0; i < n; i++) { var nm = gl.getActiveUniform(p, i).name; u[nm.replace("[0]", "")] = gl.getUniformLocation(p, nm); }
    return { p: p, u: u };
  }
  function vao(list) { // list: [buffer, location, size, type, normalised, stride, offset, divisor]
    var v = gl.createVertexArray(); gl.bindVertexArray(v);
    list.forEach(function (a) { gl.bindBuffer(gl.ARRAY_BUFFER, a[0]); gl.enableVertexAttribArray(a[1]); gl.vertexAttribPointer(a[1], a[2], a[3], a[4], a[5], a[6]); if (a[7]) gl.vertexAttribDivisor(a[1], a[7]); });
    return v;
  }
  function buffer(data, use) { var b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, data, use || gl.STATIC_DRAW); return b; }
  var aniso = gl.getExtension("EXT_texture_filter_anisotropic");
  function texture(src, srgb, mips) {
    var t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, true); gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE);
    gl.texImage2D(gl.TEXTURE_2D, 0, srgb ? gl.SRGB8_ALPHA8 : gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, src);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, mips ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    if (mips) { gl.generateMipmap(gl.TEXTURE_2D); if (aniso) gl.texParameterf(gl.TEXTURE_2D, aniso.TEXTURE_MAX_ANISOTROPY_EXT, 4); }
    return t;
  }
  function image(url) { return new Promise(function (ok, no) { var i = new Image(); i.onload = function () { ok(i); }; i.onerror = function () { no(new Error(url)); }; i.src = url; }); }

  var FINISH = "vec3 finish(vec3 c, vec2 px) { c = c * (c * 2.51 + .03) / (c * (c * 2.43 + .59) + .14); c = pow(clamp(c, 0., 1.), vec3(1. / 2.2));" +
    " return c + (fract(52.9829189 * fract(dot(px, vec2(.06711056, .00583715)))) - .5) / 200.; }\n";
  var RIPPLE = "uniform vec4 uRip[8]; uniform float uT;\n" +
    "vec3 ripples(vec2 p) { vec2 g = vec2(0.); float h = 0.; for (int i = 0; i < 8; i++) { float age = uT - uRip[i].z; if (age < 0. || age > 7.) continue; vec2 d = p - uRip[i].xy; float r = length(d) + 1e-3, f = r - age * 4.2;" +
    " float a = uRip[i].w * exp(-age * .75) * exp(-f * f * .55) * sin(f * 3.4); h += a; g += d / r * a; } return vec3(g, h); }\n";

  // ---------- the water ----------
  var pWater = program("layout(location=0) in vec2 p; out vec2 v; void main() { v = p; gl_Position = vec4(p, 0., 1.); }", FINISH + RIPPLE +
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
  var quadVao = vao([[buffer(new Float32Array([-1, -1, 3, -1, -1, 3])), 0, 2, gl.FLOAT, false, 0, 0]]);

  var pLight = program(RIPPLE +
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

  var pGlyph = program("layout(location=0) in vec4 a; layout(location=1) in vec2 l; uniform mat4 uVP; uniform float uPick; out vec2 v; out float vA; void main() { v = a.zw; vA = uPick < -.5 ? l.x : abs(l.y - uPick) < .5 ? max(l.x, .5) + .35 : l.x * .55; gl_Position = uVP * vec4(a.x, 0., a.y, 1.); }",
    "in vec2 v; in float vA; out vec4 o; uniform sampler2D uTex; uniform float uAll; void main() { float a = texture(uTex, v).a; o = vec4(vec3(.44, .55, .62) * a * vA * uAll, 1.); }");

  // lights in flight between the water and the lamps they become
  var pFly = program("layout(location=0) in vec4 a; layout(location=1) in vec3 c; out vec3 vC; void main() { vC = c; gl_Position = vec4(a.xy, 0., 1.); gl_PointSize = a.z; }",
    "in vec3 vC; out vec4 o; void main() { vec2 p = gl_PointCoord * 2. - 1.; float r = dot(p, p); o = vec4(vC * (exp(-r * 22.) * 1.3 + exp(-r * 5.) * .22) * smoothstep(1., .5, sqrt(r)), 1.); }");
  var flyBuf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, flyBuf); gl.bufferData(gl.ARRAY_BUFFER, 28 * 80, gl.DYNAMIC_DRAW);
  var flyVao = vao([[flyBuf, 0, 4, gl.FLOAT, false, 28, 0], [flyBuf, 1, 3, gl.FLOAT, false, 28, 16]]);

  var water = { x: 0, z: 4.0, d: 63, tx: 0, tz: 4.0, td: 63, pitch: -.74 }, waterDirty = true, rips = new Float32Array(32), ripAt = 0, lightVao, lightBuf, lightData, glyphVao, glyphBuf, glyphN = 0, glyphTex, under = { x: 0, z: 0, r: 7, a: 0, from: 0, to: 0, on: false, next: 38 };
  for (var i0 = 0; i0 < 8; i0++) rips[i0 * 4 + 2] = -99;
  function ripple(x, z, a) { rips.set([x, z, now, a], ripAt * 4); ripAt = (ripAt + 1) % 8; }

  function buildWater() {
    var pos = new Float32Array(W.length * 3); lightData = new Float32Array(W.length * 2);
    P.forEach(function (p, pi) {
      p.words.forEach(function (wi, k) {
        var r = .40 * Math.sqrt(k + .6), a = k * 2.39996 + pi, w = W[wi]; w.x = p.x + r * Math.cos(a) + (rnd(wi) - .5) * .14; w.z = p.z + r * Math.sin(a) + (rnd(wi + 9) - .5) * .14;
        w.seed = rnd(wi * 3 + 1); pos.set([w.x, w.z, w.seed], wi * 3);
      });
    });
    lightBuf = buffer(lightData, gl.DYNAMIC_DRAW); lightVao = vao([[buffer(pos), 0, 3, gl.FLOAT, false, 0, 0], [lightBuf, 1, 2, gl.FLOAT, false, 0, 0]]);
    // the part each cluster shares, faint under its lights
    var S = 96, n = 16, c = document.createElement("canvas"); c.width = S * n; c.height = S * Math.ceil(P.length / n); var g = c.getContext("2d");
    g.font = "600 " + S * .74 + "px " + JP; g.textAlign = "center"; g.textBaseline = "middle"; g.fillStyle = "#fff";
    var q = []; P.forEach(function (p, i) {
      var cx = i % n, cy = Math.floor(i / n); g.fillText(p.part, (cx + .5) * S, (cy + .54) * S);
      var h = p.r * .86, u0 = cx / n, u1 = (cx + 1) / n, H = c.height / S, v0 = 1 - cy / H, v1 = 1 - (cy + 1) / H;
      [[-1, -1, u0, v0], [1, -1, u1, v0], [1, 1, u1, v1], [-1, -1, u0, v0], [1, 1, u1, v1], [-1, 1, u0, v1]].forEach(function (k) { q.push(p.x + k[0] * h, p.z + k[1] * h, k[2], k[3]); });
    });
    glyphN = P.length * 6; glyphTex = texture(c, false, true); glyphBuf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, glyphBuf); gl.bufferData(gl.ARRAY_BUFFER, glyphN * 8, gl.DYNAMIC_DRAW);
    glyphVao = vao([[buffer(new Float32Array(q)), 0, 4, gl.FLOAT, false, 0, 0], [glyphBuf, 1, 2, gl.FLOAT, false, 0, 0]]);
  }
  function fillWater() {
    W.forEach(function (w, i) { lightData[i * 2] = (w.shown != null ? w.shown : w.L) * (w.star ? 1 : hushed); lightData[i * 2 + 1] = w.place + clamp(warmth(w), 0, .99); });
    gl.bindBuffer(gl.ARRAY_BUFFER, lightBuf); gl.bufferSubData(gl.ARRAY_BUFFER, 0, lightData);
    var d = new Float32Array(glyphN * 2); P.forEach(function (p, i) { for (var k = 0; k < 6; k++) d.set([.10 + .30 * p.lit, i], (i * 6 + k) * 2); });
    gl.bindBuffer(gl.ARRAY_BUFFER, glyphBuf); gl.bufferSubData(gl.ARRAY_BUFFER, 0, d); waterDirty = false;
  }
  var hushed = 1, hushTo = 1; // while the lights of a session come on, the others hold back
  function waterCam(o) {
    var c = Math.cos(o.pitch), s = Math.sin(o.pitch), fov = .66, asp = canvas.width / canvas.height, f = asp < 1.45 ? 2 * Math.atan(Math.tan(fov / 2) * 1.45 / asp) : fov;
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
  var pBay = program("layout(location=0) in vec3 p; layout(location=1) in vec3 n; layout(location=2) in vec2 uv; uniform mat4 uVP; uniform vec4 uBay; out vec2 vUv; out vec3 vP, vN, vW; out float vT;\n" +
    "void main() { vec3 b = p / 4000.; vP = b; vN = n; vUv = uv; vT = b.y / (2. * uBay.z) + .5; vW = vec3(b.x * uBay.x, b.z, -(b.y + uBay.y)); gl_Position = uVP * vec4(vW.x, vW.y * uBay.w, vW.z, 1.); }", BAYFS);
  // glass with the word painted on it, lamps and halos share one small program each
  var pGlass = program("layout(location=0) in vec4 a; uniform mat4 uVP; uniform vec4 uG, uBay; uniform vec4 uCell; out vec2 v, vC; out vec3 vW; void main() { v = a.xy; vC = mix(uCell.xy, uCell.zw, vec2(a.x * .5 + .5, .5 - a.y * .5)); vW = vec3(uG.x * uBay.x, uG.y + a.y * uG.w, -(uBay.y - a.x * uG.z * uBay.x)); gl_Position = uVP * vec4(vW.x, vW.y * uBay.w, vW.z, 1.); }",
    FINISH + "in vec2 v, vC; in vec3 vW; out vec4 o; uniform sampler2D uTex; uniform vec3 uLit, uGlow, uCamP, uFog; uniform float uInk, uExp, uThick, uRefl; float h(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5); }\n" +
    "void main() { vec2 g = floor((v + 2.) * vec2(46., 70.)); float gr = .92 + .08 * h(g); float e = smoothstep(1., .82, abs(v.x)) * smoothstep(1., .88, abs(v.y)); vec3 c = (uLit * vec3(.72, .78, .75) + uGlow * (.45 + .55 * exp(-dot(v, v) * .9))) * gr * mix(.45, 1., e);\n" +
    " if (uInk > 0.) { float a = texture(uTex, vC).a; c = mix(c, c * .06, a * uInk); }\n" +
    " float d = length(uCamP - vW); c = mix(uFog, c, exp(-max(0., d - 1.) * uThick)); o = uRefl > .5 ? vec4(c, 1.) : vec4(finish(c * uExp, gl_FragCoord.xy), 1.); }");
  var glassVao = vao([[buffer(new Float32Array([-1, -1, 0, 0, 1, -1, 0, 0, 1, 1, 0, 0, -1, -1, 0, 0, 1, 1, 0, 0, -1, 1, 0, 0])), 0, 4, gl.FLOAT, false, 0, 0]]);
  var pLamp = program("layout(location=0) in vec4 a; uniform mat4 uVP; uniform vec4 uAt; uniform vec3 uCamP; out float vK; out vec3 vN, vW; void main() { vK = a.w; vW = a.xyz + uAt.xyz; vN = normalize(a.xyz * vec3(1., 1.2, 1.) + vec3(0., 1e-4, 0.)); gl_Position = uVP * vec4(vW.x, vW.y * uAt.w, vW.z, 1.); }",
    FINISH + "in float vK; in vec3 vN, vW; out vec4 o; uniform vec3 uOn, uAmb, uCamP, uFog; uniform float uExp, uThick, uRefl; void main() { vec3 v = normalize(uCamP - vW); float f = abs(dot(v, vN)); vec3 c = vK > .5 ? uOn * mix(vec3(.34, .27, .20), vec3(1.), pow(f, .85)) + uAmb * vec3(.34, .34, .32) * (.25 + .75 * f) : uAmb * .12;\n" +
    " float d = length(uCamP - vW); c = mix(uFog, c, exp(-max(0., d - 1.) * uThick * .8)); o = uRefl > .5 ? vec4(c, 1.) : vec4(finish(c * uExp, gl_FragCoord.xy), 1.); }");
  var pHalo = program("layout(location=0) in vec4 a; uniform mat4 uVP; uniform vec4 uAt; uniform vec3 uR, uU; uniform float uSize; out vec2 v; void main() { v = a.xy; vec3 w = uAt.xyz + (uR * a.x + uU * a.y) * uSize; gl_Position = uVP * vec4(w.x, w.y * uAt.w, w.z, 1.); gl_Position.z -= .9 * (gl_Position.w > 1.5 ? 1. : 0.) * .02; }",
    "in vec2 v; out vec4 o; uniform vec3 uOn; void main() { float r = dot(v, v); if (r > 1.) discard; o = vec4(uOn * (exp(-r * 9.) * .55 + pow(1. - sqrt(r), 2.) * .20), 1.); }");
  function lampMesh(kind) { // the fixture: a rod, a cap and an opal globe (or a flat opal dish in the office)
    var t = [], dish = kind === "office", R = kind === "station" ? .21 : .155, top = kind === "station" ? 1.25 : kind === "office" ? .5 : .58;
    function ring(r0, y0, r1, y1, k) { for (var i = 0; i < 18; i++) { var a = i / 18 * TAU, b = (i + 1) / 18 * TAU, p = [[r0, y0, a], [r0, y0, b], [r1, y1, b], [r0, y0, a], [r1, y1, b], [r1, y1, a]]; p.forEach(function (q) { t.push(q[0] * Math.cos(q[2]), q[1], q[0] * Math.sin(q[2]), k); }); } }
    var n = 9; for (var j = 0; j < n; j++) { var a = -Math.PI / 2 + Math.PI * j / n, b = -Math.PI / 2 + Math.PI * (j + 1) / n; ring((dish ? .27 : R) * Math.cos(a), (dish ? .085 : R) * Math.sin(a), (dish ? .27 : R) * Math.cos(b), (dish ? .085 : R) * Math.sin(b), 1); }
    var h = dish ? .085 : R; ring(.07, h - .02, .05, h + .06, 0); ring(.014, h + .05, .014, top, 0); ring(.09, top - .03, .09, top, 0);
    return { v: vao([[buffer(new Float32Array(t)), 0, 4, gl.FLOAT, false, 0, 0]]), n: t.length / 4 };
  }

  var LOOK = { // how each kind is lit and seen
    hall: { gain: .62, fov: .98, back: 1.75, eye: 1.60, thick: .040, gloss: .30, far: 15, amb: 1.15 },
    station: { gain: .60, fov: .96, back: 2.7, eye: 1.62, thick: .026, gloss: .42, far: 12, amb: 3.6 },
    office: { gain: .62, fov: .98, back: 2.5, eye: 1.60, thick: .034, gloss: .16, far: 12, amb: 2.1 }
  };
  var FOG = [.0016, .0022, .0028], kinds = {}, refl = null;
  function loadKind(kind) {
    if (kinds[kind]) return kinds[kind];
    var all = [0, 1, 2].map(function (v) {
      var n = kind + v, m = META[n];
      return Promise.all([image("img/" + n + "_c.webp"), image("img/" + n + "_a.webp"), image("img/" + n + "_b.webp"), fetch("img/" + n + ".bin").then(function (r) { if (!r.ok) throw new Error(n); return r.arrayBuffer(); })]).then(function (r) {
        var vb = buffer(new Uint8Array(r[3], 0, m.verts * 16)), va = vao([[vb, 0, 3, gl.SHORT, false, 16, 0], [vb, 1, 3, gl.SHORT, true, 16, 6], [vb, 2, 2, gl.SHORT, true, 16, 12]]), ib = gl.createBuffer();
        gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ib); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint8Array(r[3], m.verts * 16, m.idx * 2), gl.STATIC_DRAW); gl.bindVertexArray(null);
        return { m: m, vao: va, c: texture(r[0], true, true), a: texture(r[1], false, false), b: texture(r[2], false, false) };
      });
    });
    var k = kinds[kind] = Promise.all(all).then(function (v) { k.ready = { v: v, lamp: lampMesh(kind), look: LOOK[kind], m: v[1].m }; return k.ready; });
    k.catch(function () { delete kinds[kind]; }); return k;
  }

  var JP = getComputedStyle(document.documentElement).getPropertyValue("--jp");
  var CELL = [160, 250], COLS = 12;
  function paintWords(p) { // the names on the doors, written downwards
    var n = p.words.length, c = document.createElement("canvas"); c.width = CELL[0] * COLS; c.height = CELL[1] * Math.ceil(n / COLS); var g = c.getContext("2d");
    g.textAlign = "center"; g.textBaseline = "middle"; g.fillStyle = "#000";
    p.words.forEach(function (wi, k) {
      var s = Array.from(W[wi].w), z = Math.min(104, (CELL[1] - 26) / s.length), x = (k % COLS + .5) * CELL[0], y0 = (Math.floor(k / COLS) + .5) * CELL[1] - (s.length - 1) * z / 2; g.font = "600 " + z * .94 + "px " + JP;
      s.forEach(function (ch, i) {
        var y = y0 + i * z; g.save(); g.translate(x, y);
        if ("ー〜~-…".indexOf(ch) >= 0) g.rotate(Math.PI / 2); else if ("っゃゅょぁぃぅぇぉッャュョァィゥェォ".indexOf(ch) >= 0) g.translate(z * .13, -z * .13);
        g.fillText(ch, 0, z * .03); g.restore();
      });
    });
    return { tex: texture(c, false, true), rows: Math.ceil(n / COLS) };
  }

  var place = null; // {p, pi, k (kind data), n, ink, s, ts, v, settle, idle}
  function enter(pi, at) {
    var p = P[pi]; return Promise.all([loadKind(p.kind), document.fonts ? Promise.race([document.fonts.load("600 40px " + JP, p.words.map(function (i) { return W[i].w; }).join("")).catch(function () {}), new Promise(function (k) { setTimeout(k, 1200); })]) : 0]).then(function (r) {
      if (place && place.ink) gl.deleteTexture(place.ink.tex);
      place = { p: p, pi: pi, k: r[0], n: p.words.length, ink: paintWords(p), s: at, ts: at, v: 0, idle: 0, ghost: null, exp: 1, mx: 0, my: 0 }; place.exp = wantExposure(place, at); return place;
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
        gl.uniform4f(u.uG, gl4[0], gl4[2], gl4[3], gl4[4]); gl.uniform1f(u.uInk, gl4[5] ? (w.st === "l" ? .42 : .93) : 0); var cx = i % COLS, cy = Math.floor(i / COLS), rw = pl.ink.rows; gl.uniform4f(u.uCell, cx / COLS, 1 - cy / rw, (cx + 1) / COLS, 1 - (cy + 1) / rw); gl.drawArrays(gl.TRIANGLES, 0, 6);
      });
    }
    // the lamps, then their glow
    var at = K.m.lamp; gl.useProgram(pLamp.p); u = pLamp.u; gl.uniformMatrix4fv(u.uVP, false, vp); gl.uniform3fv(u.uCamP, eye); gl.uniform3fv(u.uFog, FOG); gl.uniform1f(u.uExp, exp); gl.uniform1f(u.uThick, K.look.thick); gl.uniform1f(u.uRefl, dry ? 1 : 0); gl.bindVertexArray(K.lamp.v);
    for (i = i0; i <= i1; i++) { if (!wordAt(pl, i)) continue; var c = LM[i - LM.i0], a = LM.far[i - i0], n1 = LM[i + 1 - LM.i0], n2 = LM[i - 1 - LM.i0]; gl.uniform3f(u.uOn, c[0] * 1.35, c[1] * 1.35, c[2] * 1.35); gl.uniform3f(u.uAmb, a[0] * 1.5 + (n1[0] + n2[0]) * .09, a[1] * 1.5 + (n1[1] + n2[1]) * .09, a[2] * 1.5 + (n1[2] + n2[2]) * .09); gl.uniform4f(u.uAt, at[0], at[2], -(i * L + at[1]), flip); gl.drawArrays(gl.TRIANGLES, 0, K.lamp.n); }
    gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE); gl.depthMask(false); gl.useProgram(pHalo.p); u = pHalo.u; gl.uniformMatrix4fv(u.uVP, false, vp); gl.uniform3fv(u.uR, camR); gl.uniform3f(u.uU, camU[0], camU[1] * flip, camU[2]); gl.bindVertexArray(glassVao);
    for (i = i1; i >= i0; i--) { c = LM[i - LM.i0]; if (c[0] < .01) continue; var z = -(i * L + at[1]), d = Math.hypot(eye[0], eye[1] - at[2], eye[2] - z), h = .30 * Math.min(1.35, Math.sqrt(exp)) * smooth(.4, 2.2, d) * Math.exp(-d * K.look.thick * .7); gl.uniform1f(u.uSize, pl.p.kind === "station" ? 1.5 : 1.05); gl.uniform4f(u.uAt, at[0], at[2], z, flip); gl.uniform3f(u.uOn, c[0] * h, c[1] * h, c[2] * h); gl.drawArrays(gl.TRIANGLES, 0, 6); }
    gl.depthMask(true); gl.disable(gl.BLEND);
  }
  var blank = texture(new ImageData(new Uint8ClampedArray([0, 0, 0, 255]), 1, 1), false, false), camR = [1, 0, 0], camU = [0, 1, 0];

  function placeCam(pl, mode) {
    var K = pl.k.look, L = pl.k.m.dim[1], s = pl.s, asp = canvas.width / canvas.height, i = Math.round(s), side = i & 1 ? -1 : 1, near = Math.cos(clamp((s - i) * Math.PI, -1.5708, 1.5708)), settle = smooth(2.4, .25, Math.abs(pl.v));
    var narrow = asp < 1.1, turn = (i >= 0 ? 1 : 0) * near * near * settle * (mode.turn || 0), door = pl.k.v[1].m.glass[0], back = K.back * (mode.close || 1);
    var ex = -side * turn * pl.k.m.dim[0] * .13 * near, ez = -(s * L - back), dx = door[0] * side - ex, yaw = Math.atan2(dx, back) * turn * (mode.face || .62);
    yaw += pl.mx * .16 * (calm ? 0 : 1); var pitch = -.015 + pl.my * .07 * (calm ? 0 : 1) + turn * .01, bob = calm ? 0 : Math.sin(now * .8) * .006;
    var eye = [ex, K.eye + bob, ez], f = K.fov * (narrow ? 1.25 : 1), sh = (mode.shift || 0) * (narrow ? 0 : 1);
    camR = [Math.cos(yaw), 0, Math.sin(yaw)]; camU = [-Math.sin(yaw) * Math.sin(pitch), Math.cos(pitch), Math.cos(yaw) * Math.sin(pitch)];
    var Pm = persp(f, asp, .06, 120, sh), V = look(eye, yaw, pitch); return { vp: mul(Pm, V), eye: eye };
  }
  // what the floor shows is drawn first, at half size, with its own lamps
  function drawPlace(pl, mode, dim) {
    var cam = placeCam(pl, mode), i0 = Math.floor(pl.s - .9), i1 = i0 + pl.k.look.far, exp = pl.exp * dim;
    if (!refl || refl.w !== canvas.width >> 1 || refl.h !== canvas.height >> 1) sizeRefl();
    gather(pl, i0, i1, now, ghostLight(pl)); gl.bindFramebuffer(gl.FRAMEBUFFER, refl.f); gl.viewport(0, 0, refl.w, refl.h); gl.clearColor(FOG[0], FOG[1], FOG[2], 1); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT); drawBays(pl, cam.vp, cam.eye, 1, i0, i1, -1);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, canvas.width, canvas.height); var far = FOG.map(function (x) { x *= exp; return Math.pow(clamp(x * (x * 2.51 + .03) / (x * (x * 2.43 + .59) + .14), 0, 1), 1 / 2.2); }); gl.clearColor(far[0], far[1], far[2], 1); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    gather(pl, i0, i1, now); drawBays(pl, cam.vp, cam.eye, exp, i0, i1, 1); return cam;
  }
  var half = gl.getExtension("EXT_color_buffer_float") || gl.getExtension("EXT_color_buffer_half_float");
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
  function haunt(pl, dt) {
    var i = Math.round(pl.s), dark = 0; for (var k = -1; k <= 3; k++) { var w = wordAt(pl, i + k); dark += !w || w.L < .2 ? 1 : 0; }
    pl.idle = Math.abs(pl.v) > .02 || mode !== "place" || !$("horror").checked || dark < 4 ? 0 : pl.idle + dt;
    if (!pl.idle) { pl.ghost = null; return; }
    if (!pl.ghost && pl.idle > 7) { pl.ghost = { far: 9, t: 0, out: 0 }; Hush.lamp(.10); }
    var g = pl.ghost; if (!g) return; g.t += dt;
    if (g.out) { if (g.t > 1.5) { pl.ghost = null; pl.idle = -26; } return; }
    if (g.t > 2.3 - (9 - g.far) * .13) { g.t = 0; g.far--; Hush.lamp(.10 + (9 - g.far) * .035); if (g.far < 1) { g.out = 1; Hush.out(.9); } }
  }
  function hauntWater(dt) { // something large goes by below, and the lights over it dim
    var u = under; if (mode !== "water" || !$("horror").checked) { u.a = Math.max(0, u.a - dt); u.on = u.on && u.a > 0; return; }
    if (!u.on) { u.next -= dt; if (u.next < 0) { u.on = true; u.t = 0; var a = Math.random() * TAU; u.sx = water.x - Math.cos(a) * 62; u.sz = water.z - Math.sin(a) * 40; u.ex = water.x + Math.cos(a + .5) * 62; u.ez = water.z + Math.sin(a + .5) * 40; } return; }
    u.t += dt / 26; var k = u.t; u.x = mix(u.sx, u.ex, k) + Math.sin(k * 7) * 4; u.z = mix(u.sz, u.ez, k) + Math.cos(k * 6) * 3; u.r = 6.5; u.a = .86 * smooth(0, .15, k) * smooth(1, .85, k); if (k >= 1) { u.on = false; u.a = 0; u.next = 60 + Math.random() * 50; }
  }

  // ---------- moving between them ----------
  var mode = "load", now = 0, hover = -1, dive = null, study = null, mouse = { x: 0, y: 0, down: null }, veil = 0;
  function show(id, on) { $(id).hidden = !on; }
  function chrome() {
    var w = mode === "water", p = mode === "place"; show("head", w || p); show("rise", p || mode === "study"); show("study", w); show("walk", p); show("word", p); show("card", mode === "study"); show("test", w || p); show("tip", false); canvas.classList.remove("can");
    $("title").textContent = w ? "Reflection" : place ? place.p.part + "  " + kindName(place.p) : ""; $("title").style.fontFamily = w ? "" : "var(--story),var(--jp)";
    if (w) $("sub").textContent = done || "Every light on the water is a word. Click a cluster to sink into it.";
    if (p) $("sub").textContent = summary(place.p);
  }
  var done = "";
  function kindName(p) { return p.kana ? "waiting hall" : { hall: "hallway", station: "waiting hall", office: "office after hours" }[p.kind]; }
  function summary(p) {
    var c = { h: 0, n: 0, l: 0, u: 0, c: 0 }; p.words.forEach(function (i) { c[W[i].st]++; }); var s = [c.h + c.c + " of " + p.words.length + " words held"]; if (c.l) s.push(c.l + " lost"); if (c.u) s.push(c.u + " not checked"); if (c.n) s.push(c.n + " not met yet"); return s.join(", ") + ".";
  }
  function about(p) { return p.kana ? "words that begin in the " + p.part + " row" : p.part === "他" ? "words that share no part with others" : "words with " + p.part + " in them"; }

  function sink(pi, at, then) {
    var c = P[pi]; dive = { pi: pi, t: 0, from: { x: water.x, z: water.z, d: water.d, pitch: water.pitch }, ready: false, then: then, at: at == null ? -.85 : at }; mode = "dive"; chrome(); Hush.plunge(false); ripple(c.x, c.z, 1.3);
    enter(pi, dive.at).then(function () { if (dive && dive.pi === pi) dive.ready = true; }, fail);
  }
  function rise() {
    if (mode !== "place" && mode !== "study") return; var c = place.p; study = null; mode = "rise"; dive = { t: 0, to: { x: 0, z: 4.0, d: 63, pitch: -.74 }, from: { x: c.x, z: c.z, d: 7, pitch: -.8 } }; chrome(); Hush.plunge(true); Hush.set(0, .5);
  }
  function fail(e) { $("load").classList.remove("gone"); $("load").textContent = "Something didn't load (" + e.message + "). Reload the page to try again."; }

  function stepDive(dt) {
    var d = dive, c = P[d.pi], a = calm ? 1.2 : 1.9; if (d.quick) dt *= 4; d.t += dt; var k = clamp(d.t / a, 0, 1), e = ease(k), o = { x: mix(d.from.x, c.x, Math.min(1, e * 1.25)), z: mix(d.from.z, c.z, Math.min(1, e * 1.25)), d: d.from.d * Math.pow(6 / d.from.d, e), pitch: mix(d.from.pitch, -1.25, e) };
    if (!d.fly) {
      var cam = waterCam(o); drawWater(cam, d.pi, 1 - smooth(.15, .75, k), 1 - .85 * smooth(.55, 1, k)); if (k < 1 || !d.ready) return;
      d.fly = c.words.map(function (wi) { var w = W[wi], q = project(cam.vp, w.x, 0, w.z); return [q[0], q[1], cam.px * .42 / q[2]]; }); d.t2 = 0;
    }
    // the lights of the cluster fall into line and become the lamps
    d.t2 += dt; var f = clamp(d.t2 / (calm ? .6 : 1.5), 0, 1), pl = place; pl.exp = wantExposure(pl, pl.s); var bright = smooth(.45, 1, f), pc = drawPlace(pl, MODES.place, bright * bright), K = pl.k, L = K.m.dim[1], at = K.m.lamp, buf = new Float32Array(c.words.length * 7), n = 0;
    c.words.forEach(function (wi, i) {
      var w = W[wi], q = project(pc.vp, at[0], at[2], -(i * L + at[1])), s = d.fly[i], g = ease(clamp(f * 1.35 - Math.min(i, 14) * .022, 0, 1)), col = lampColor(w), b = Math.max(w.L, .10) * (1 - smooth(.72, 1, f)) * (i > 14 ? 1 - f : 1), hid = q[2] < .1;
      if (hid) q = [s[0], 1.4, 4]; var size = mix(s[2] * 1.2, canvas.height * .30 / Math.max(.8, q[2]), g); buf.set([mix(s[0], q[0], g), mix(s[1], q[1], g) + Math.sin(g * Math.PI) * .05 * (i % 2 ? 1 : -1), clamp(size, 4, 160), 0, col[0] * b, col[1] * b, col[2] * b], 7 * n++);
    });
    gl.bindBuffer(gl.ARRAY_BUFFER, flyBuf); if (buf.byteLength > 2240) gl.bufferData(gl.ARRAY_BUFFER, buf, gl.DYNAMIC_DRAW); else gl.bufferSubData(gl.ARRAY_BUFFER, 0, buf); gl.disable(gl.DEPTH_TEST); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE); gl.useProgram(pFly.p); gl.bindVertexArray(flyVao); gl.drawArrays(gl.POINTS, 0, n); gl.disable(gl.BLEND);
    if (f >= 1) { mode = "place"; var th = d.then; dive = null; if (th) th(); else { chrome(); tell(true); } }
  }
  function stepRise(dt) {
    var d = dive; d.t += dt; if (d.t < .45) { drawPlace(place, MODES.place, Math.pow(1 - d.t / .45, 2)); return; }
    var k = clamp((d.t - .45) / (calm ? .7 : 1.7), 0, 1), e = 1 - Math.pow(1 - k, 3); ["x", "z", "pitch"].forEach(function (q) { water[q] = mix(d.from[q], d.to[q], e); }); water.d = d.from.d * Math.pow(d.to.d / d.from.d, e); water.tx = d.to.x; water.tz = d.to.z; water.td = d.to.d;
    if (!d.rip) { d.rip = 1; ripple(place.p.x, place.p.z, 1.1); } drawWater(waterCam(water), -1, 1, smooth(0, .5, k)); if (k >= 1) { dive = null; mode = "water"; chrome(); if (after) { var a = after; after = null; a(); } }
  }
  var after = null;

  // ---------- walking ----------
  var MODES = { place: { turn: 1, face: .62 }, study: { turn: 1, face: .80, shift: .42, close: .92 } };
  function walk(n) { if (mode !== "place") return; var t = place.ts < 0 ? (n > 0 ? 0 : -.85) : place.ts + n; place.ts = clamp(Math.round(t * 100) / 100, -.85, place.n - 1); if (place.ts > -.85 && place.ts < 0) place.ts = -.85; if (place.ts >= 0) place.ts = Math.round(place.ts); }
  function stepPlace(dt, md) {
    var pl = place, a = pl.ts - pl.s, want = clamp(a * 2.6, -3.4, 3.4); pl.v += (want - pl.v) * Math.min(1, dt * 5); pl.s += pl.v * dt; if (Math.abs(a) < .002 && Math.abs(pl.v) < .01) { pl.s = pl.ts; pl.v = 0; }
    pl.mx += ((mode === "place" ? mouse.x : 0) - pl.mx) * Math.min(1, dt * 3); pl.my += ((mode === "place" ? mouse.y : 0) - pl.my) * Math.min(1, dt * 3);
    pl.exp += (wantExposure(pl, pl.s) - pl.exp) * Math.min(1, dt * .9); haunt(pl, dt); drawPlace(pl, md, veil); var c = lampAt(pl, Math.round(pl.s), now), d = lampAt(pl, Math.round(pl.s) + 1, now); Hush.set(c[1] + d[1] * .3, 1); drip(pl, dt);
  }
  var dripIn = 3; function drip(pl, dt) { dripIn -= dt; if (dripIn > 0) return; var w = wordAt(pl, Math.round(pl.s)); dripIn = 2 + Math.random() * 7; if (!w || w.L < .3) Hush.drop(.5 + Math.random() * .5); }
  var told = null;
  function tell(force) { // the word whose door you stand at
    if (mode !== "place") return; var i = Math.round(place.ts), w = place.ts < 0 ? null : wordAt(place, i), key = place.pi + ":" + i + ":" + days + ":" + (w && w.st); if (!force && told === key) return; told = key; var el = $("word").children;
    if (!w) { el[0].textContent = ""; el[1].textContent = ""; el[2].textContent = place.p.words.length + " " + about(place.p); el[3].textContent = "One lamp and one door for each. Use the arrow keys or the wheel."; el[3].className = "s off"; return; }
    if (w.st === "n") { el[0].textContent = ""; el[1].textContent = ""; el[2].textContent = "A door with no name yet"; el[3].textContent = "A word you haven't met. Nobody has finished this part."; el[3].className = "s off"; return; }
    el[0].textContent = w.w; el[1].textContent = w.r === w.w ? "" : w.r; el[2].textContent = w.m; var r = Math.round(recall(w) * 100);
    el[3].textContent = w.st === "l" ? "Lost. The lamp is out and the water came in." : w.st === "u" ? "Not checked since the long pause. The lamp is off." : w.st === "c" ? "Missed just now. A candle is left burning." : (w.L > .72 ? "Steady. " + r + "% likely to be there" + (w.S >= 60 ? ", and held long enough to live in." : ".") : (w.L > .3 ? "Fading. " : "Left too long, the lamp is failing. ") + r + "% by Anki's measure, and falling.");
    el[3].className = "s" + (w.L > .3 || w.st === "c" ? "" : " off");
  }

  // ---------- studying ----------
  function pickTen() {
    var pool = []; W.forEach(function (w, i) { if (!P[w.place].kana && /[一-龯]/.test(w.w) && w.r.length < 9) { if (w.st === "u") pool.push([i, 1.6]); else if (w.st === "l") pool.push([i, 1]); else if (w.st === "h" && w.L < .75) pool.push([i, 1.3]); } });
    var out = [], seen = {}; while (out.length < 10 && pool.length) { var k = Math.floor(Math.random() * pool.length), p = pool.splice(k, 1)[0]; if (Math.random() > p[1] / 1.6 || seen[W[p[0]].place] || seen[W[p[0]].w]) continue; seen[W[p[0]].place] = seen[W[p[0]].w] = 1; out.push(p[0]); } return out;
  }
  function begin() {
    if (mode !== "water") return; done = ""; var list = pickTen(); if (!list.length) return; study = { list: list, at: 0, right: 0, was: {}, busy: false }; list.forEach(function (i) { study.was[i] = W[i].L; ["hall", "office", "station"].indexOf(P[W[i].place].kind) >= 0 && loadKind(P[W[i].place].kind); });
    var w = W[list[0]]; sink(w.place, P[w.place].words.indexOf(list[0]), function () { mode = "study"; chrome(); ask(); });
  }
  function ask() {
    var s = study, w = W[s.list[s.at]]; s.phase = "ask"; var c = $("card"); c.querySelector(".n").textContent = (s.at + 1) + " of " + s.list.length; c.querySelector(".q").textContent = w.w; c.querySelector(".a").replaceChildren(); $("typed").value = ""; $("typed").hidden = false; $("skip").hidden = false; $("go").firstChild.textContent = "Answer "; $("typed").focus({ preventScroll: true });
  }
  function line(cls, text) { var d = document.createElement("div"); d.className = cls; d.textContent = text; return d; }
  function answer(give) {
    var s = study; if (!s || s.busy) return; var id = s.list[s.at], w = W[id];
    if (s.phase === "told") { next(); return; }
    var v = $("typed").value, r = give ? { verdict: "wrong" } : Checker.check(v, [w.r], []), a = $("card").querySelector(".a");
    if (r.verdict === "empty") { $("typed").focus(); return; }
    if (r.verdict === "kanji") { a.replaceChildren(line("m", "That's the word itself. Type how it's read.")); return; }
    if (r.verdict === "typo" && !s.slip) { s.slip = true; a.replaceChildren(line("m", "One letter off. Try again.")); $("typed").select(); return; }
    s.slip = false; s.phase = "told"; var ok = r.verdict === "right"; w.ago = 0;
    if (ok) { w.S = w.st === "h" ? w.S * 2.2 : Math.max(8, w.S * 1.6); w.st = "h"; s.right++; w.L = 1; w.lit = now; Hush.lamp(1); } else { w.st = "c"; w.S = Math.max(1, w.S * .3); w.L = .15; Hush.out(.5); }
    a.replaceChildren(line("v" + (ok ? "" : " no"), ok ? "Held" : "Lost for now"), line("r", w.r), line("m", w.m)); $("typed").hidden = true; $("skip").hidden = true; $("go").firstChild.textContent = s.at + 1 < s.list.length ? "Next " : "Finish "; $("go").focus({ preventScroll: true }); waterDirty = true;
  }
  function next() {
    var s = study; s.at++; if (s.at >= s.list.length) { finish(); return; }
    var id = s.list[s.at], w = W[id]; s.busy = true; ask(); s.busy = "cut"; s.cut = 0; s.to = [w.place, P[w.place].words.indexOf(id)]; s.loaded = false;
    // the next card is there at once; the place behind it follows
    setTimeout(function () { enter(s.to[0], s.to[1]).then(function (p) { p.mx = p.my = 0; s.loaded = true; }, fail); }, 130); s.busy = false; s.cutting = true;
  }
  function finish() {
    var s = study, list = s.list; list.forEach(function (i) { W[i].shown = s.was[i]; W[i].star = true; }); relight(); hushed = hushTo = .10;
    after = function () {
      list.forEach(function (i, k) { setTimeout(function () { var w = W[i]; w.shown = null; waterDirty = true; ripple(w.x, w.z, w.st === "h" ? 1.6 : .7); if (w.st === "h") Hush.note(k); else Hush.drop(1); }, 500 + k * 330); });
      var miss = list.length - s.right; setTimeout(function () { done = s.right + (s.right === 1 ? " lamp" : " lamps") + " came on." + (miss ? " " + miss + (miss === 1 ? " candle is" : " candles are") + " left burning." : ""); if (mode === "water") chrome(); hushTo = 1; }, 900 + list.length * 330); setTimeout(function () { list.forEach(function (i) { W[i].star = false; }); waterDirty = true; }, 7000 + list.length * 330);
    };
    list.forEach(function (i) { P[W[i].place].lit = P[W[i].place].words.reduce(function (a, j) { return a + (W[j].L > .3 ? 1 : 0); }, 0) / P[W[i].place].words.length; }); rise();
  }
  function stepStudy(dt) {
    var s = study; if (s.cutting) { s.cut += dt; veil = s.loaded ? Math.min(1, veil + dt * 4.5) : Math.max(0, veil - dt * 8); if (s.loaded && veil >= 1) s.cutting = false; } else veil = Math.min(1, veil + dt * 4);
    stepPlace(dt, MODES.study);
  }

  // ---------- pointing, keys ----------
  function under_(x, y) { // the cluster under the pointer
    var cam = waterCam(water), r = canvas.getBoundingClientRect(), nx = (x - r.left) / r.width * 2 - 1, ny = 1 - (y - r.top) / r.height * 2, d = [nx * cam.tan[0], cam.f[1] + ny * cam.tan[1] * cam.u[1], cam.f[2] + ny * cam.tan[1] * cam.u[2]]; if (d[1] > -.01) return { hit: -1 };
    var t = -cam.eye[1] / d[1], px = cam.eye[0] + d[0] * t, pz = cam.eye[2] + d[2] * t, best = -1, bd = 1e9; P.forEach(function (p, i) { var q = Math.hypot(p.x - px, p.z - pz) - p.r; if (q < bd) { bd = q; best = i; } }); return { hit: bd < .45 ? best : -1, x: px, z: pz };
  }
  var tipAt = -2;
  function point(e) {
    mouse.x = e.clientX / innerWidth * 2 - 1; mouse.y = -(e.clientY / innerHeight * 2 - 1);
    if (mode !== "water") return; var u = under_(e.clientX, e.clientY); hover = u.hit;
    if (mouse.down && e.buttons) { var k = water.d * 1.05 / innerHeight; water.tx = clamp(mouse.down.x - (e.clientX - mouse.down.px) * k * .53, -42, 42); water.tz = clamp(mouse.down.z - (e.clientY - mouse.down.py) * k * .64, -26, 26); if (Math.hypot(e.clientX - mouse.down.px, e.clientY - mouse.down.py) > 6) mouse.down.moved = true; }
    canvas.classList.toggle("can", hover >= 0); show("tip", hover >= 0 && !(mouse.down && mouse.down.moved)); if (hover < 0) { tipAt = -2; return; }
    var p = P[hover]; if (tipAt !== hover) { tipAt = hover; var b = document.createElement("b"), s = document.createElement("span"), ex = document.createElement("i"); b.textContent = p.part; s.textContent = summary(p).replace(/\.$/, ""); ex.textContent = p.words.filter(function (i) { return W[i].st !== "n"; }).slice(0, 5).map(function (i) { return W[i].w; }).join("　"); $("tip").replaceChildren(b, s, ex); }
    var tw = $("tip").offsetWidth, th = $("tip").offsetHeight; $("tip").style.transform = "translate(" + clamp(e.clientX + 18, 8, innerWidth - tw - 8) + "px," + clamp(e.clientY - th - 14, 8, innerHeight - th - 8) + "px)";
  }
  canvas.addEventListener("pointermove", point);
  canvas.addEventListener("pointerdown", function (e) { Hush.start(); if (mode === "dive") dive.quick = true; mouse.down = { px: e.clientX, py: e.clientY, x: water.tx, z: water.tz, s: place ? place.ts : 0 }; if (mode === "water") { var u = under_(e.clientX, e.clientY); if (u.x != null) { ripple(u.x, u.z, .8); Hush.drop(.6); } } });
  addEventListener("pointerup", function (e) {
    var d = mouse.down; mouse.down = null; if (!d || e.target !== canvas) return;
    if (mode === "water" && !d.moved) { var u = under_(e.clientX, e.clientY); if (u.hit >= 0) sink(u.hit); }
    else if (mode === "place" && Math.hypot(e.clientX - d.px, e.clientY - d.py) < 8) { // go to the door that was clicked
      var c = placeCam(place, MODES.place), x = e.clientX / innerWidth * 2 - 1, y = 1 - e.clientY / innerHeight * 2, best = null, bd = .22, g = place.k.v[1].m.glass[0], L = place.k.m.dim[1]; for (var i = 0; i < place.n; i++) { var q = project(c.vp, g[0] * (i & 1 ? -1 : 1), g[2], -i * L); if (q[2] < .3 || q[2] > 40) continue; var a = Math.hypot((q[0] - x) * 1.6, q[1] - y); if (a < bd) { bd = a; best = i; } } if (best != null) { place.ts = best; tell(); } else { walk(1); tell(); }
    } else if (mode === "place") { walk(e.clientY < d.py || e.clientX < d.px ? 1 : -1); tell(); }
  });
  var wheelAt = 0;
  canvas.addEventListener("wheel", function (e) { e.preventDefault(); if (mode === "water") { water.td = clamp(water.td * Math.exp(e.deltaY * .0012), 18, 65); if (water.td > 61) { water.tx = 0; water.tz = 4.0; } else if (e.deltaY < 0) { var u = under_(e.clientX, e.clientY); if (u.x != null) { water.tx = clamp(mix(water.tx, u.x, .22), -42, 42); water.tz = clamp(mix(water.tz, u.z, .22), -26, 26); } } } else if (mode === "place" && performance.now() - wheelAt > 130) { wheelAt = performance.now(); walk(e.deltaY > 0 ? 1 : -1); tell(); } }, { passive: false });
  addEventListener("keydown", function (e) {
    Hush.start(); var k = e.key; if (mode === "dive" && !e.repeat) dive.quick = true; if (e.ctrlKey || e.metaKey || e.altKey) return;
    if (k === "Escape") { if (mode === "place" || mode === "study") { e.preventDefault(); if (study) study.list.forEach(function (i) { W[i].shown = null; }); rise(); } return; }
    if (mode === "study") { if (k === "Enter") { e.preventDefault(); if (e.repeat || study.cutting && veil < .05 && !study.loaded && study.phase === "told") return; answer(e.shiftKey && study.phase === "ask"); } return; }
    if (e.target.tagName === "INPUT" && e.target.type === "range") return;
    if (mode === "place") { if (k === "ArrowRight" || k === "ArrowUp" || k === " " || k === "w" || k === "d") { e.preventDefault(); walk(1); tell(); } else if (k === "ArrowLeft" || k === "ArrowDown" || k === "a" || k === "s") { e.preventDefault(); walk(-1); tell(); } else if (k === "Home") { place.ts = -.85; tell(); } else if (k === "End") { place.ts = place.n - 1; tell(); } }
    else if (mode === "water" && (k === "s" || k === "S")) { e.preventDefault(); begin(); }
  });
  $("card").addEventListener("submit", function (e) { e.preventDefault(); });
  $("go").addEventListener("click", function (e) { if (e.detail) answer(false); });
  $("skip").addEventListener("click", function () { answer(true); });
  $("rise").addEventListener("click", function () { if (study) study.list.forEach(function (i) { W[i].shown = null; }); rise(); });
  $("study").addEventListener("click", function () { Hush.start(); begin(); });
  $("next").addEventListener("click", function () { walk(1); tell(); }); $("prev").addEventListener("click", function () { walk(-1); tell(); });
  $("full").addEventListener("click", function () { var d = document; if (d.fullscreenElement) d.exitFullscreen(); else if (d.documentElement.requestFullscreen) d.documentElement.requestFullscreen().catch(function () {}); });
  $("days").addEventListener("input", function () { days = +this.value; $("dayn").textContent = days; relight(); tell(); });
  $("sound").addEventListener("change", function () { Hush.start(); Hush.mute(!this.checked); });

  // ---------- the loop ----------
  var last = 0, scale = 1, ft = [], measured = 0;
  function size() { var r = Math.min(devicePixelRatio || 1, 1.5) * scale, w = Math.max(320, Math.round(innerWidth * r)), h = Math.max(200, Math.round(innerHeight * r)); if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; } }
  function meter(ms) { // counts frames; a slow machine gets a coarser picture instead of a stutter
    ft.push(ms); if (ft.length < 90) return; var s = ft.slice().sort(function (a, b) { return a - b; }), mid = s[45], bad = s[85]; ft = []; measured++;
    if (measured > 1 && mid > 21 && scale > .5) { scale = Math.max(.5, scale * .85); size(); } $("speed").textContent = "Speed: " + Math.round(1000 / mid) + " frames a second, slowest " + Math.round(bad) + " ms" + (scale < 1 ? ", picture at " + Math.round(scale * 100) + "%" : "");
  }
  function step(dt) {
    size(); gl.viewport(0, 0, canvas.width, canvas.height);
    if (mode === "water") { var k = Math.min(1, dt * 6); water.x += (water.tx - water.x) * k; water.z += (water.tz - water.z) * k; water.d += (water.td - water.d) * k; hauntWater(dt); drawWater(waterCam(water), -1, 1, 1); Hush.set(0, .55); }
    else if (mode === "dive") stepDive(dt); else if (mode === "rise") stepRise(dt); else if (mode === "place") { veil = 1; stepPlace(dt, MODES.place); } else if (mode === "study") stepStudy(dt);
  }
  function frame(t) { if (hold) return; var dt = Math.min(.05, (t - last) / 1000 || .016); if (last && document.visibilityState === "visible" && t - last < 400) meter(t - last); last = t; now += dt; step(dt); requestAnimationFrame(frame); }
  var hold = false;

  Promise.all(["deck.json", "places.json"].map(function (u) { return fetch(u).then(function (r) { if (!r.ok) throw new Error(u); return r.json(); }); })).then(function (r) {
    r[0].words.forEach(function (a) { W.push({ w: a[0], r: a[1], m: a[2], place: a[3], st: a[4], S: a[5] || 4, ago: a[6], L: 0, lit: null, shown: null }); }); P = r[0].places; META = r[1];
    return document.fonts ? Promise.race([document.fonts.load("600 40px " + JP, P.map(function (p) { return p.part; }).join("")).catch(function () {}), new Promise(function (k) { setTimeout(k, 2500); })]) : 0;
  }).then(function () {
    relight(); buildWater(); var x = gl.getExtension("WEBGL_debug_renderer_info"); if (x) $("speed").title = gl.getParameter(x.UNMASKED_RENDERER_WEBGL); mode = "water"; chrome(); $("load").classList.add("gone"); requestAnimationFrame(frame); ["hall", "office", "station"].reduce(function (p, k) { return p.then(function () { return loadKind(k); }); }, Promise.resolve()).catch(function () {}); // loaded ahead; sinking asks again and says so if it fails
  }).catch(fail);

  // for the tests: stop the clock, step it, look inside
  window.Reflection = { W: W, get P() { return P; }, get mode() { return mode; }, get place() { return place; }, get study() { return study; }, get veil() { return veil; }, get scale() { return scale; }, water: water, sink: sink, rise: rise, begin: begin, hold: function (h) { hold = h; if (!h) { last = 0; requestAnimationFrame(frame); } }, step: function (dt, n) { for (var i = 0; i < (n || 1); i++) { now += dt; step(dt); } gl.finish(); }, kinds: kinds, under: under };
})();
