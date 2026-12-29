/* The medic's shelf: four places to study in, one a day (D120). Every light is a picture of its own; they are added up here, so a lamp can
   be lit and a fire can move. Nothing in here knows about Anki or the cards: shelf_page.js tells it which day it is and how far that day has come.
   shelf_sky.js deals the constellations, shelf_room.js looks after the records room. The pictures: tools/art/trials/shelf/four/README.md.
   It draws at most 30 pictures a second, fewer when nobody has touched anything for a while, none while something lies over it (held), and lets
   go of every picture when one leaves (leave). */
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
  // gain of each layer for p (how far today, 0 to 1), t (seconds) and the stage
  var P = {
    sky: { eye: [0, -.2, 1.22], look: [0, 10, 3.50], fov: 78, ex: 3.0, layers: ["night", "cold", "lantern", "fire", "tent1", "tent2", "tent3"], more: ["post"],
      gain: function (p, t) { return [.66 + .12 * p, .27, 2.3 * flick(t, 2, .10), (1.35 + 1.5 * p) * flick(t, 1, .34), 1.6 * ss(.64, .74, p) * flick(t, 3, .06), 2.4 * ss(.34, .44, p) * flick(t, 4, .07), 1.5 * ss(.10, .20, p) * flick(t, 5, .06), 2.0 * ss(.02, .08, p) * flick(t, 6, .10)]; } },
    garden: { eye: [.06, -.62, 1.62], look: [.02, 4, 1.30], fov: 76, ex: 2.2, steps: [.25, .5, .75, .92], layers: ["cold", "near", "deep", "dawn"], from: { dawn: 4 },
      gain: function (p, t, s) { var d = s === 5 ? .72 + .28 * ss(.92, 1, p) : s === 4 ? .42 * ss(.80, .92, p) : 0, n = ss(0, .8, p); return s === 5 ? [[.42 - .22 * d, .42 - .22 * d, .42 - .21 * d], (.80 - .46 * d) * flick(t, 1, .08), (.74 - .42 * d) * flick(t, 2, .09), d] : [[.15 + .47 * n, .17 + .41 * n, .24 + .28 * n], (.92 + .20 * n) * flick(t, 1, .08), (s === 1 ? ss(.12, .24, p) * .35 : .45 + .60 * ss(.25, .55, p)) * flick(t, 2, .09), d]; } },
    wagon: { eye: [0, -1.05, 1.42], look: [0, 3.4, .88], fov: 74, ex: 2.15, layers: ["day", "main", "board", "shelf0", "shelf1", "chest"], own: "inside",
      gain: function (p, t) { var h = hourNow(), d = h.day, k = 1 - .46 * Math.min(1, (d[0] + d[1] + d[2]) / 2.2), q = function (a) { return ss(a - .012, a + .012, p); }; return [d.map(function (v) { return v * 1.05; }), .80 * k * flick(t, 1, .09), .80 * k * flick(t, 2, .13), .90 * k * q(.25) * flick(t, 3, .10), .85 * k * q(.75) * flick(t, 4, .10), .95 * k * q(.5) * flick(t, 5, .13)]; } },
    records: { eye: [-.22, -1.05, 1.50], look: [2.18, 4.95, 1.43], fov: 74, ex: 3.0, steps: [.75], layers: ["cold", "l1", "l2", "l3", "l4", "door"], more: ["stove"], only: { stove: 2 },
      gain: function (p, t, s) { return window.Room.gain(p, t, s, flick, ss); } }
  };
  var LOOSE = "ABC", ROADS = { hours: null };
  function stageOf(name, p) { var s = P[name].steps, n = 1; if (s) for (var i = 0; i < s.length; i++) if (p >= s[i] - 1e-6) n = i + 2; return n; }
  // how a picture's files are called: the room as found is three pictures in one, its end is a fourth
  function fileOf(name, stage, cut) { return name === "garden" ? "garden" + stage : name === "records" ? "records" + (stage === 2 ? "E" : cut || "A") : P[name].own || name; }

  // ---------- the road ----------
  // four quarters, one place in each, one hour for each place: the day decides, so it is the same journey when one comes back to it
  var rd = { seed: 0, plan: null, at: null, from: null, roll: null, wait: null };
  function planRoad(seed) { rd.seed = seed; rd.plan = ROADS.quarters.map(function (q, i) { var n = q[Math.floor(rnd(seed * 71 + i * 13 + 5) * 4)]; return { name: n, hour: Math.floor(rnd(seed * 53 + i * 29 + 11) * 3), q: i }; }); }
  function placeFor(p) { return rd.plan[Math.min(3, Math.floor(p * 4 + 1e-6))]; }
  function same(a, b) { return a && b && a.name === b.name && a.hour === b.hour; }
  function hourOf(a) { return ROADS.hours[a.name][a.hour]; }
  function mixed(a, b, k) { var o = {}; ["amb", "sun", "fog", "day"].forEach(function (q) { o[q] = [0, 1, 2].map(function (i) { return a[q][i] + (b[q][i] - a[q][i]) * k; }); }); ["lamps", "haze", "fall", "ash"].forEach(function (q) { o[q] = a[q] + (b[q] - a[q]) * k; }); return o; }
  function hourNow() { var h = hourOf(rd.at); return rd.from ? mixed(hourOf(rd.from), h, ss(2.4, 5, rd.roll ? rd.roll.t : 9)) : h; }
  /** Where the wagon is on its way: d metres rolled (the things behind it move off), how thick the white between two places is, how it sways. */
  function rolling() {
    var r = rd.roll; if (!r) return { d: 0, veil: 0, env: 0, sway: [0, 0, 0] };
    if (now.calm) return { d: 0, veil: r.t < 3.1 ? ss(1.4, 3, r.t) : 1 - ss(3.2, 5, r.t), env: 0, sway: [0, 0, 0] };
    var t = r.t, k = Math.max(0, 1 - (t - 3.1) / 4.1), env = ss(0, .8, t) * (1 - ss(6.2, 7.4, t));
    return { d: t < 3.1 ? 3.3 * Math.pow(t / 3.1, 2) : -8.5 * k * k * k, veil: t < 3.1 ? ss(.9, 2.9, t) : 1 - ss(3.2, 5.8, t), env: env, sway: [(Math.sin(t * 2.1) * .006 + (n1(t * 1.7, 4) - .5) * .010) * env, (Math.sin(t * 4.6) * .0035 + (n1(t * 3.1, 8) - .5) * .010) * env, (Math.sin(t * 1.6) * .011 + (n1(t * 1.3, 6) - .5) * .012) * env] };
  }
  function roadNeeds(a) { var k = "road_" + a.name + "_", L = [k + "amb", k + "sun", k + "aux", "air_" + hourOf(a).sky]; if (IX[k + "lamps"]) L.push(k + "lamps"); return Promise.all(L.map(load)); }
  function roadStep(dt) {
    if (rd.roll) { var r = rd.roll; r.t += dt; if (!r.over && r.t >= 3.1) { r.over = true; rd.from = rd.at; rd.at = r.to; tell("road", rd.at); } if (r.t > 7.5) { rd.roll = rd.from = null; sweep(); } return; }
    var to = placeFor(now.p); if (same(to, rd.at) || rd.wait) return; var w = rd.wait = roadNeeds(to); w.then(function () { if (rd.wait !== w) return; rd.wait = null; if (now.name === "wagon" && !now.old) { rd.roll = { t: 0, to: to }; tell("roll"); } }, function () { rd.wait = null; });
  }

  // ---------- drawing ----------
  var gl, cv, over, progs = {}, buf = {}, tex = {}, IX = null, topics = [], figs = [], ears = [], glow = [], seen_ = [0, 1280], base = "art/", dead = false, held = null;
  var now = { name: null, stage: 1, p: 0, shown: 0, old: null, mix: 1, clock: 0, still: false, seed: 1, day: 0, holds: new Float32Array(16), seen: new Float32Array(16), fl: new Float32Array(16) };
  function tell(k, v) { ears.forEach(function (f) { f(k, v); }); }
  var HEAD = "#version 300 es\nprecision highp float; precision highp int;\n";
  var FILM = "vec3 film(vec3 c) { c = mat3(.8424790622, .0423282422, .0423756549, .0784336, .8784686364, .0784336, .0792237451, .0791661274, .8791429737) * max(c, 0.); c = clamp((log2(max(c, 1e-10)) + 12.47393) / 16.500, 0., 1.); vec3 a = c * c, b = a * a;" +
    " c = 15.5 * b * a - 40.14 * b * c + 31.96 * b - 6.868 * a * c + .4298 * a + .1191 * c - .00232; c = max(c, 0.); float l = dot(c, vec3(.2126, .7152, .0722)); c = pow(c, vec3(1.12)); l = pow(l, 1.12); c = l + 1.12 * (c - l);" +
    " return clamp(mat3(1.1968790051, -.0528968517, -.0529716355, -.0980208811, 1.1519031299, -.0980434501, -.0990297440, -.0989611768, 1.1510736726) * c, 0., 1.); }\n";
  var CAM = "uniform vec3 uE, uF, uR, uU; uniform float uK, uAsp; vec4 at(vec3 w) { vec3 d = w - uE; float z = dot(d, uF); return vec4(dot(d, uR) / uK, dot(d, uU) / uK * uAsp, 0., z); }\n"; // z comes out as distance
  var NOISE = "float h2(vec2 p) { p = fract(p * vec2(.1031, .1030)); p += dot(p, p.yx + 33.33); return fract((p.x + p.y) * p.x); } float ns(vec2 p) { vec2 i = floor(p), f = p - i; f = f * f * (3. - 2. * f); return mix(mix(h2(i), h2(i + vec2(1, 0)), f.x), mix(h2(i + vec2(0, 1)), h2(i + vec2(1, 1)), f.x), f.y); } float fb(vec2 p) { return .52 * ns(p) + .28 * ns(p * 2.03 + 7.1) + .20 * ns(p * 4.1 + 3.7); }\n";
  function program(key, vs, fs) {
    var p = gl.createProgram(); [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]].forEach(function (q) { var s = gl.createShader(q[0]); gl.shaderSource(s, HEAD + q[1]); gl.compileShader(s); if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(key + ": " + gl.getShaderInfoLog(s)); gl.attachShader(p, s); });
    gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(key + ": " + gl.getProgramInfoLog(p));
    var u = {}; for (var i = 0, n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i < n; i++) { var a = gl.getActiveUniform(p, i); u[a.name.replace("[0]", "")] = gl.getUniformLocation(p, a.name); } progs[key] = { p: p, u: u };
  }
  function setup() {
    var N = 8, i, pick = "", decl = "", pick6 = "", decl6 = ""; for (i = 0; i < N; i++) { decl += "uniform sampler2D uL" + i + "; "; pick += " if (uG[" + i + "].x + uG[" + i + "].y + uG[" + i + "].z > 0.) { v = texture(uL" + i + ", uv).rgb; c += v * v * v * uG[" + i + "]; }"; if (i === 5) { pick6 = pick; decl6 = decl; } }
    program("place", "in vec2 a; out vec2 uv; void main() { uv = vec2(a.x * .5 + .5, .5 - a.y * .5); gl_Position = vec4(a, 0., 1.); }",
      "in vec2 uv; out vec4 o; uniform vec3 uG[" + N + "], uCol, uPass; uniform vec4 uDark; uniform float uEx, uA, uT; uniform sampler2D uZ; " + decl + FILM + "void main() { float ed = mix(uCol.x, uCol.y, smoothstep(.61, .65, uv.y)); float al = uA * smoothstep(ed - uCol.z, ed + uCol.z, uv.x); if (al < .003) discard; vec3 c = vec3(0.), v;" + pick +
      " if (uPass.z > 0.) { v = texture(uL5, uv).rgb; float y = (uv.y - .428) / .204, sd = sign(uv.x - uPass.x), hx = abs(uv.x - uPass.x + .0012 * smoothstep(.0, .2, y)) / uPass.y; float w = y < 0. ? 0. : y < .11 ? .47 * sqrt(max(0., 1. - pow((y - .085) / .088, 2.))) : mix(mix(.46, .40, smoothstep(.11, .135, y)), .96 + .07 * sd, smoothstep(.130, .205 + .018 * sd, y)) * (1. - .10 * smoothstep(.25, .45, y) + .16 * smoothstep(.50, .80, y)) - .22 * smoothstep(.80, .86, y) + max(0., y - 1.) * 1.4; float s = w > 0. ? smoothstep(uPass.y * w + .0022, uPass.y * w - .0016 - .010 * max(0., y - 1.), abs(uv.x + max(0., y - 1.) * .030 - uPass.x)) * smoothstep(2.4, 1.2, y) * (1. - smoothstep(.13, .05, hx) * smoothstep(.84, .90, y) * smoothstep(1.03, .99, y)) * (y > 1. ? 1. : smoothstep(9.3, 10., .5 * exp2(texture(uZ, uv).r * 9.6439))) : 0.; c -= v * v * v * uG[5] * s * uPass.z; } if (uDark.w > 0.) { float s = smoothstep(uDark.z, uDark.z * .55, length((uv - uDark.xy) * vec2(1.8824, 1.))); c *= 1. - s * uDark.w; }" +
      " vec2 q = uv - .5; c *= 1. - .55 * dot(q, q); c = film(max(c, 0.) * uEx); float g = fract(52.9829189 * fract(dot(gl_FragCoord.xy + uT * 5.588, vec2(.06711056, .00583715)))) - .5; o = vec4(c + g * .012, al); }");
    // the wagon: its inside, and through the open back the road, a picture with its depth: rolling moves every thing by how far away it is
    program("wagon", "in vec2 a; out vec2 uv; void main() { uv = vec2(a.x * .5 + .5, .5 - a.y * .5); gl_Position = vec4(a, 0., 1.); }",
      "in vec2 uv; out vec4 o; uniform vec3 uG[" + N + "], uAmb, uSun, uLamp, uFog, uAir, uSway; uniform vec4 uWin; uniform vec2 uRoll; uniform vec4 uWind; uniform float uEx, uExO, uA, uT, uTime, uHaze, uMist; uniform sampler2D uAux, uR0, uR1, uR2, uRA, uS; " + decl6 + NOISE + FILM +
      "vec3 cu(sampler2D s, vec2 p) { vec3 v = texture(s, p).rgb; return v * v * v; } float far(vec2 p) { return .5 * exp2(texture(uRA, p).r * 9.6439); }" +
      "void main() { vec3 c = vec3(0.), v; vec2 scr = uv; float fw = texture(uAux, scr).b, sh = 0.; vec2 at = scr; if (fw > .01 && uWind.x > 0.) { float t = uWind.y, s = scr.x < .5 ? -1. : 1., q = scr.y * 21. + scr.x * s * 9.; float a = sin(q - t * 3.1 + 1.7 * sin(t * .53 + s)), b = sin(q * 1.9 - t * 4.7 + s * 2.), e = sin(q * 3.1 - t * 10.6) * uWind.x * fw * fw; vec2 d = vec2((.55 * a + .28 * b + .20 * e) * .0098 + uWind.z * s * .0045, (.55 * b - .40 * a + .30 * e) * .0078 - uWind.z * .0030 * step(.42, scr.y)); at = scr + d * fw * uWind.x; sh = (cos(q - t * 3.1 + 1.7 * sin(t * .53 + s)) * .30 + .16 * b) * fw * uWind.x; }" +
      "{ vec2 uv = at;" + pick6 + " } c *= 1. + sh; float open = texture(uAux, at).g; if (open > .004) { vec2 q = (uv - uWin.xy) / (uWin.zw - uWin.xy), hor = vec2(.5, .48); float cs = cos(uSway.z), sn = sin(uSway.z); vec2 r = q - hor; r = vec2(r.x * cs - r.y * sn * .757, r.x * sn / .757 + r.y * cs) + uSway.xy; vec2 s = r;" +
      " if (uRoll.x != 0.) for (int i = 0; i < 4; i++) { float z = far(clamp(hor + s, .002, .998)); s = r * clamp((z + uRoll.x) / z, .30, 1.6); } vec2 p = clamp(hor + s, .002, .998); vec4 x = texture(uRA, p); float z = .5 * exp2(x.r * 9.6439);" +
      " vec3 w = cu(uR0, p) * uAmb + cu(uR1, p) * uSun + cu(uR2, p) * uLamp; float land = 1. - x.g, nz = uMist > 0. ? fb(vec2(p.x * 3.4 + uTime * .016, p.y * 7. - uTime * .003)) : .5; float f = 1. - exp(-max(z - 12., 0.) * uHaze * (1. + uMist * (nz - .5) * 2.6) / 100.); w = w * (1. - f) + uFog * f * land; float hz = clamp(uHaze / 4., 0., .8); vec2 k = p + vec2(uTime * .0004, 0.); w += mix(cu(uS, clamp(k, .002, .998)) * uAir, uFog, hz) * x.g;" +
      " if (uRoll.y > 0.) { float l = length(r), a = atan(r.y, r.x); vec2 u = vec2(cos(a), sin(a)); float st = fb(u * 2.3 + vec2(0., log(l + .05) * 1.5 + uTime * .9)) * .6 + fb(r * 5. + vec2(uTime * .5, -uTime * .3)) * .4; float veil = clamp(uRoll.y * (1.02 + 1.1 * (st - .5) * (1. - uRoll.y)), 0., 1.); vec3 wt = uFog * (1.08 + .62 * (st - .5)) + .006; float go = uRoll.y; for (int i = 0; i < 9; i++) { float fi = float(i), z = mod(uTime * 4.0 + fi * 2.9, 26.) + 1.6, X = (mod(fi, 2.) < .5 ? -1. : 1.) * (1.6 + 2.0 * h2(vec2(fi, 3.))), k = .42 * .7536 * 2. * z; float cx = X / k, hw = (.15 + .12 * h2(vec2(fi, 9.))) / k; float t = smoothstep(hw * 1.25 + .004, hw * .8, abs(r.x - cx - .02 * sin(r.y * 6. + fi) / z)) * smoothstep(1.55 / (k * .757) + .02, 1.40 / (k * .757), r.y) * exp(-z * .060) * smoothstep(1.6, 3., z) * smoothstep(28., 20., z); wt = mix(wt, uFog * .30, t * .8 * go); } w = mix(w, wt, veil); }" +
      " float l = dot(w, vec3(.2126, .7152, .0722)); w = max(l + 1.14 * (w - l), 0.); c += w * open * uExO / uEx; } vec2 e = uv - .5; c *= 1. - .55 * dot(e, e); c = film(c * uEx); float g = fract(52.9829189 * fract(dot(gl_FragCoord.xy + uT * 5.588, vec2(.06711056, .00583715)))) - .5; o = vec4(c + g * .012, uA); }");
    // the stars of tonight's constellations: a is where, b how bright, which one, when it wakes, its own beat, c its colour
    program("star", "in vec4 a; in vec2 b; in vec3 c; uniform float uT, uPx, uHold[16], uFlash[16]; out vec3 vC; out vec2 vU; out vec2 vR; void main() { int k = int(a.w + .5); float h = clamp(uHold[k] * 1.35 - b.x * .35, 0., 1.); h = h * h * (3. - 2. * h); vU = a.xy; gl_Position = vec4(a.x * 2. - 1., 1. - a.y * 2., 0., 1.);" +
      " float tw = 1. + (.05 + .05 * h) * (sin(uT * (1.3 + b.y * 2.7) + b.y * 60.) + sin(uT * (2.9 + b.x * 3.1) + b.x * 40.)); float f = uFlash[k] * exp(-pow((b.x - (1. - uFlash[k]) * 1.3 + .15) * 4.5, 2.)); float m = a.z * tw * (.30 + .82 * h) * (1. + 2.4 * f); vC = mix(vec3(dot(c, vec3(.33))), c, .55 + .55 * h) * m; vR = vec2(.66 + .86 * sqrt(a.z) * (.85 + .15 * h), (.10 + .16 * h + .9 * f) * smoothstep(.35, 1.3, a.z)); gl_PointSize = uPx * (9. + 26. * smoothstep(.45, 1.7, a.z)); }",
      "in vec3 vC; in vec2 vU, vR; out vec4 o; uniform float uPx; uniform sampler2D uAux; uniform float uSize; void main() { vec2 p = gl_PointCoord * 2. - 1.; float r2 = dot(p, p); if (r2 > 1.) discard; float r = sqrt(r2) * .5 / fwidth(gl_PointCoord.x) / uPx; float core = exp(-r * r / (vR.x * vR.x)), halo = vR.y * (.55 * exp(-r * .62) + .16 * exp(-r * .22)) * (1. - r2) * (1. - r2); vec3 q = vC * (core * 1.25 + halo); q += max(vec3(0.), vec3(max(q.r, max(q.g, q.b)) - 1.)) * .5; o = vec4(min(q, 1.2) * texture(uAux, vU).g, 0.); }");
    // the breath of light between them: wide, uneven, never a line
    program("haze", "in vec4 a; in vec4 b; uniform float uHold[16]; out vec2 v; out vec2 vU; flat out float vL, vH; void main() { vec2 A = a.xy, d = a.zw - a.xy; float l = length(d); d /= max(l, .001); vec2 n = vec2(-d.y, d.x); float w = 30.; v = vec2(b.x * (l + 2. * w) - w, b.y * w); vec2 p = A + d * v.x + n * v.y; vL = l; vH = clamp(uHold[int(b.z + .5)] * 1.15 - b.w * .15, 0., 1.); vU = p / vec2(1280., 680.); gl_Position = vec4(vU.x * 2. - 1., 1. - vU.y * 2., 0., 1.); }",
      "in vec2 v; in vec2 vU; flat in float vL, vH; out vec4 o; uniform sampler2D uAux; uniform float uT; " + NOISE + "void main() { float dx = max(max(-v.x, v.x - vL), 0.), d = length(vec2(dx, v.y)); float g = exp(-d * d / 150.) * smoothstep(30., 18., d); float n = fb(vU * vec2(36., 19.) + 3.); float k = g * smoothstep(.22, .80, n) * (.5 + .5 * smoothstep(.2, .8, fb(vU * vec2(90., 48.)))); o = vec4(vec3(.56, .65, .90) * k * .070 * vH * texture(uAux, vU).g, 0.); }");
    // a shooting star: head at b, its tail back to a
    program("meteor", "in vec2 a; uniform vec4 uP; uniform float uW; out vec2 v; out vec2 vU; void main() { vec2 d = uP.zw - uP.xy; float l = length(d); d /= max(l, .001); vec2 n = vec2(-d.y, d.x); v = vec2((a.x * .5 + .5) * (l + 12.) / max(l, 1.), a.y); vec2 p = uP.xy + d * v.x * l + n * a.y * 7.; vU = p / vec2(1280., 680.); gl_Position = vec4(vU.x * 2. - 1., 1. - vU.y * 2., 0., 1.); }",
      "in vec2 v; in vec2 vU; out vec4 o; uniform vec2 uGlow; uniform float uW; uniform sampler2D uAux; void main() { float t = clamp(v.x, 0., 1.), y = v.y * 7.; float w = mix(.35, uW, t * t); float tail = pow(t, 2.4) * exp(-y * y / (w * w)); float h = max(v.x - 1., 0.) * 60.; tail *= exp(-h * h); float r = length(vec2((v.x - 1.) * 90., y)); float head = exp(-r * r / (uW * uW * 1.5)) * .9 + .15 * exp(-r * .7); vec3 c = mix(vec3(1., .80, .55), vec3(.82, .94, 1.), smoothstep(.1, .85, t)); o = vec4((c * tail + vec3(.95, .98, 1.) * head * uGlow.y) * uGlow.x * texture(uAux, vU).g, 0.); }");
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
    // what lives out there: k = 0 snow, 1 ash, 2 smoke, 3 birds, 4 lights over the marsh, 5 embers, 6 light on the water, 7 snow along the ground, 8 something, 9 sails
    program("road", CAM + "float hn(float x, float y) { float i = floor(x), f = fract(x); f = f * f * (3. - 2. * f); return mix(fract(sin(i * 12.9898 + floor(y) * 78.233) * 43758.5453), fract(sin((i + 1.) * 12.9898 + floor(y) * 78.233) * 43758.5453), f); } in vec4 a; uniform int uKind; uniform float uT, uPx, uAmt, uLen; uniform vec3 uAt, uBoxA, uBoxB, uWind; out vec2 vU; out float vZ, vA, vK; flat out vec2 vS; void main() { vS = a.xy; vK = 0.; vec3 w = uAt; float m = .1, al = 1.; if (a.w > uAmt) { gl_Position = vec4(2., 2., 0., 1.); return; }" +
      " if (uKind <= 1) { w = mix(uBoxA, uBoxB, a.xyz); float H = uBoxB.z - uBoxA.z, v = uKind == 0 ? .9 + .7 * a.w : .35 + .35 * a.w; w.z = uBoxA.z + mod(a.z * H - uT * v, H); float L = uBoxB.x - uBoxA.x; w.x = uBoxA.x + mod(a.x * L + uT * uWind.x * (.6 + .8 * a.w) + .5 * sin(uT * (.4 + a.w) + a.y * 40.), L); m = uKind == 0 ? .030 + .030 * a.w : .035 + .05 * a.w * a.w; al = .85; vK = uT * (1. + a.x * 2.) + a.y * 40.; }" +
      " else if (uKind == 2) { float k = fract(uT * uWind.z * (.8 + .4 * a.y) + a.x); vK = k; w += vec3(uWind.x * (k * k * .7 + k * .3) + (a.y - .5) * uLen * .10 * k, 0., uLen * pow(k, .85)) + vec3(sin(k * 7. + a.z * 9.) * .05 * uLen * k, 0., 0.); m = uWind.y * (.35 + 1.9 * k); al = smoothstep(0., .10, k) * pow(1. - k, 1.4); }" +
      " else if (uKind == 3) { float s = uT * (.20 + .13 * a.w) * (a.y > .5 ? 1. : -1.) + a.x * 6.283, R = uLen * (.5 + .7 * a.z); w += vec3(cos(s) * R, sin(s) * R * .5, (a.w - .35) * uLen * .5 + sin(s * 1.7 + a.x * 9.) * uLen * .10); m = uWind.y; vK = uT * (5. + 3. * a.x) + a.z * 9.; float gl = smoothstep(.1, .6, sin(uT * .37 + a.w * 20.)); vS = vec2(mix(.34 + .46 * sin(vK), .46, gl), a.y > .5 ? 1. : -1.); }" +
      " else if (uKind == 4) { w += vec3(sin(uT * .23 + a.x * 9.) * 1.3, 0., .55 + .3 * sin(uT * .31 + a.y * 9.)); m = 4.6; al = .35 + .65 * pow(.5 + .5 * sin(uT * .41 + a.z * 20.), 2.); }" +
      " else if (uKind == 5) { float L = 2.4 + a.w * 4., k = fract(uT / L + a.x); w += vec3((a.y - .5) * 3. + uWind.x * .5 * k + sin(k * 9. + a.z * 20.) * .5, 0., k * uLen); m = .12; al = (1. - k) * (.6 + .4 * sin(uT * 9. + a.w * 60.)); }" +
      " else if (uKind == 6) { w = mix(uBoxA, uBoxB, a.xyz); m = .10 + .0024 * w.y; float q = sin(uT * (.9 + 2.2 * a.w) + a.x * 60.) * sin(uT * (.7 + a.y) + a.w * 30.); al = smoothstep(.45, .95, q); }" +
      " else if (uKind == 7) { w = mix(uBoxA, uBoxB, a.xyz); float L = uBoxB.x - uBoxA.x; w.x = uBoxA.x + mod(a.x * L + uT * uWind.x * (.7 + .6 * a.w), L); float g = hn(w.x * .22 - uT * .5, a.y * 5.); m = .5 + .9 * a.w; al = smoothstep(.52, .8, g) * .16; }" +
      " else if (uKind == 8) { w += vec3(0., 0., 1.25); m = 2.7; }" +
      " else { m = uLen * 2.; vK = uT * .22; }" +
      " gl_Position = at(w); vZ = gl_Position.w; if (vZ < .8) { gl_Position = vec4(2., 2., 0., 1.); return; } vU = gl_Position.xy / vZ * vec2(.5, -.5) + .5; gl_PointSize = clamp(m / (vZ * uK) * 640. * uPx, (uKind == 3 ? 5. : 1.5) * uPx, 260. * uPx); vA = al; }",
      "in vec2 vU; in float vZ, vA, vK; flat in vec2 vS; out vec4 o; uniform vec2 uRes; uniform sampler2D uAux, uRA; uniform vec4 uWin, uTone; uniform int uKind; uniform float uT, uVeil; " + NOISE + "void main() { vec2 p = gl_PointCoord * 2. - 1.; float r = dot(p, p), k; vec2 f = vec2(gl_FragCoord.x, uRes.y - gl_FragCoord.y) / uRes; float open = texture(uAux, f).g; vec2 q = (f - uWin.xy) / (uWin.zw - uWin.xy); if (open < .01 || min(q.x, q.y) < 0. || max(q.x, q.y) > 1.) discard; float far = .5 * exp2(texture(uRA, q).r * 9.6439);" +
      " float vis = open * uVeil * smoothstep(1.06, 1.0, vZ / (far * 1.02 + .3)); if (vis <= 0.) discard; vec3 c = uTone.rgb;" +
      " if (uKind == 0 || uKind == 7) k = exp(-r * 3.) * step(r, 1.); else if (uKind == 1) { float a = vK; vec2 s = vec2(p.x * cos(a) - p.y * sin(a), p.x * sin(a) + p.y * cos(a)); k = smoothstep(.9, .5, length(s * vec2(1., 1.7 + sin(a * .7)))); }" +
      " else if (uKind == 2) { float n = fb(p * 1.6 + vS * 40. + vec2(0., vK * 2.)); k = smoothstep(1., .1, r + (n - .5) * 1.1) * (.55 + .45 * n); c *= .72 + .7 * n - .22 * p.y; }" +
      " else if (uKind == 3) { float x = abs(p.x), y = p.y + vS.x * (x - .75 * x * x) * 1.25 - .05; float th = .115 * (1. - x) + .035, wing = smoothstep(th + .05, th - .02, abs(y)) * step(x, .96), body = smoothstep(.17, .11, length((p - vec2(0., .05)) * vec2(1., 1.5))); k = max(wing, body); }" +
      " else if (uKind == 4) { k = (.62 * exp(-r * 26.) + .40 * exp(-r * 5.) + .10 * exp(-r * 1.6)) * (1. - min(r, 1.)); } else if (uKind == 5 || uKind == 6) k = exp(-r * 3.);" +
      " else if (uKind == 8) { float w = .16 + .13 * smoothstep(-.72, -.25, p.y) - .06 * smoothstep(.2, 1., p.y) + .04 * sin(p.y * 9. + uT * 2.); k = smoothstep(w + .10, w - .06, abs(p.x + .06 * sin(p.y * 3. + uT))) * smoothstep(-.96, -.72, p.y) * smoothstep(1., .5, p.y); }" +
      " else { float a = vK, best = 0.; for (int i = 0; i < 4; i++) { vec2 e = vec2(cos(a), sin(a)); float u = dot(p, e), v = dot(p, vec2(-e.y, e.x)); if (u > 0. && u < .97) { best = max(best, smoothstep(.022, .010, abs(v))); if (u > .22 && v > 0. && v < .20) { float g = min(abs(fract(u * 11.) - .5), .5), h = min(abs(v - .19), abs(v - .10)); best = max(best, max(smoothstep(.13, .05, .5 - g) * .85, smoothstep(.016, .006, h))); } } a += 1.5707963; } best = max(best, smoothstep(.07, .05, length(p))); k = best; }" +
      " float a = k * vA * uTone.a * vis; o = uKind == 4 || uKind == 5 || uKind == 6 ? vec4(c * a, 0.) : vec4(c * a, a); }");
    // things in the records room: 0 dust from the ceiling, 1 a sheet of paper, 2 a breath, 3 two small lights
    program("odd", CAM + "in vec4 a; uniform int uKind; uniform float uT, uK2, uPx; uniform vec3 uAt; out vec4 vC; out vec2 vU; out float vZ, vR; void main() { vec3 w = uAt; float m = .02, al = 1.; vR = 0.; if (uKind == 0) { float t = uK2 * 5. - a.x * 2.6, z = max(0., t); w += vec3((a.y - .5) * .5 + .03 * sin(uT + a.w * 20.) * z, (a.z - .5) * .7, 0.); w.z -= min(z * (.35 + .5 * a.w) + z * z * .25, uAt.z - .05); m = .012 + .02 * a.w * a.w; al = step(0., t) * smoothstep(3.2, 1.4, t) * .8; }" +
      " else if (uKind == 1) { float t = uK2; w += vec3(.34 * sin(t * 9.) * (1. - t), -.2 * t, -uAt.z * t + .03); m = .23; vR = t * 9.; al = smoothstep(0., .04, t) * smoothstep(1., .94, t); } else if (uKind == 2) { float k = fract(a.x + uK2 * 1.4); w += vec3((a.y - .5) * .10 - .34 * k, -.5 * k, .02 + .16 * k); m = .10 + .34 * k; al = sin(3.1416 * clamp(uK2, 0., 1.)) * smoothstep(0., .2, k) * smoothstep(1., .3, k) * .10; vR = a.z * 40.; }" +
      " else { w.x += (gl_VertexID == 0 ? 1. : -1.) * .034; m = .050 * uK2; } gl_Position = at(w); vZ = gl_Position.w; vU = gl_Position.xy / vZ * vec2(.5, -.5) + .5; gl_PointSize = max(m / (vZ * uK) * 640., uKind == 0 ? .9 : 1.6) * uPx; vC = vec4(1., 1., 1., al); }",
      "in vec4 vC; in vec2 vU; in float vZ, vR; out vec4 o; uniform sampler2D uAux; uniform int uKind; uniform vec4 uTone; " + NOISE + "void main() { vec2 p = gl_PointCoord * 2. - 1.; float r = dot(p, p), k = 0., far = .5 * exp2(texture(uAux, vU).r * 9.6439); vec3 c = uTone.rgb; if (uKind == 0) k = exp(-r * 3.); else if (uKind == 1) { float a = sin(vR) * .6, h = .22 + .5 * abs(cos(vR * 1.3)); vec2 s = vec2(p.x * cos(a) - p.y * sin(a), p.x * sin(a) + p.y * cos(a)); k = smoothstep(.04, 0., max(abs(s.x) - .62, abs(s.y + .14 * s.x * s.x) - h)); c *= .7 + .5 * abs(cos(vR * 1.3)); } else if (uKind == 2) k = (1. - min(r, 1.)) * fb(p * 2. + vR); else k = exp(-r * 4.);" +
      " float a = k * vC.a * uTone.a * step(vZ, far * 1.03 + .06); o = uKind == 3 ? vec4(c * a, 0.) : vec4(c * a, a); }");
    buf.quad = make(new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1])); var d = []; for (i = 0; i < 700 * 4; i++) d.push(rnd(i * 37 + 3)); buf.bits = make(new Float32Array(d)); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
  }
  function make(data) { var b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, data, gl.STATIC_DRAW); return b; }
  function attr(pr, name, b, size, stride, off) { var l = gl.getAttribLocation(pr.p, name); if (l < 0) return; gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.enableVertexAttribArray(l); gl.vertexAttribPointer(l, size, gl.FLOAT, false, stride || 0, off || 0); }
  function load(key) {
    if (tex[key]) return tex[key].wait;
    var o = tex[key] = { t: null }; o.wait = fetch(base + key + ".webp").then(function (r) { if (!r.ok) throw new Error(key); return r.blob(); }).then(function (b) { return createImageBitmap(b, { colorSpaceConversion: "none", premultiplyAlpha: "none" }); }).then(function (im) {
      if (dead || !playing || tex[key] !== o) { if (im.close) im.close(); if (tex[key] === o) delete tex[key]; return; } o.t = gl.createTexture(); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, o.t); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB8, gl.RGB, gl.UNSIGNED_BYTE, im); if (im.close) im.close();
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE); }, function (e) { delete tex[key]; throw e; });
    return o.wait;
  }
  function keyOf(name, stage, layer, cut) { return fileOf(name, stage, cut) + "_" + layer; }
  function layersOf(name, stage) { return P[name].layers.concat(P[name].more || []).map(function (l) { return (P[name].only && P[name].only[l] && P[name].only[l] !== stage) || (P[name].from && stage < P[name].from[l]) ? null : l; }); }
  function needs(name, stage) {
    var L = [], cuts = name === "records" && stage === 1 ? window.Room.cut : ["A"];
    cuts.forEach(function (c) { layersOf(name, stage).concat("aux").forEach(function (l) { if (l) { var k = keyOf(name, stage, l, c); if (L.indexOf(k) < 0) L.push(k); } }); });
    if (name === "sky") L.push("fire"); var w = L.map(load); if (name === "wagon") w.push(roadNeeds(placeFor(now.p))); return Promise.all(w);
  }
  /** Lets go of every picture that nothing on the screen uses any more. */
  function sweep() {
    var keep = {}; [[now.name, now.stage]].concat(now.old ? [now.old] : []).forEach(function (q) { if (!q[0]) return; (q[0] === "records" && q[1] === 1 ? window.Room.cut.concat([window.Room.next, window.Room.ready].filter(Boolean).map(function (n) { return n[1]; })) : ["A"]).forEach(function (c) { layersOf(q[0], q[1]).concat("aux").forEach(function (l) { if (l) keep[keyOf(q[0], q[1], l, c)] = 1; }); }); if (q[0] === "sky") keep.fire = 1;
      if (q[0] === "wagon") [rd.at, rd.from, placeFor(now.p)].forEach(function (a) { if (a) { ["amb", "sun", "lamps", "aux"].forEach(function (l) { keep["road_" + a.name + "_" + l] = 1; }); keep["air_" + hourOf(a).sky] = 1; } }); });
    Object.keys(tex).forEach(function (k) { if (!keep[k] && tex[k].t) { gl.deleteTexture(tex[k].t); delete tex[k]; } });
  }
  function bind(u, unit, key) { gl.activeTexture(gl.TEXTURE0 + unit); gl.bindTexture(gl.TEXTURE_2D, tex[key] && tex[key].t || null); if (u) gl.uniform1i(u, unit); }
  function use(k) { gl.useProgram(progs[k].p); return progs[k]; }
  function sub(a, b) { return [a[0] - b[0], a[1] - b[1], a[2] - b[2]]; } function cross(a, b) { return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]; } function norm(a) { var l = Math.hypot(a[0], a[1], a[2]); return [a[0] / l, a[1] / l, a[2] / l]; }
  function axes(c) { if (!c.ax) { var f = norm(sub(c.look, c.eye)), r = norm(cross(f, [0, 0, 1])); c.ax = [f, r, cross(r, f), Math.tan(c.fov * Math.PI / 360)]; } return c.ax; }
  function cam(pr, c) { var a = axes(c); gl.uniform3fv(pr.u.uE, c.eye); gl.uniform3fv(pr.u.uF, a[0]); gl.uniform3fv(pr.u.uR, a[1]); gl.uniform3fv(pr.u.uU, a[2]); gl.uniform1f(pr.u.uK, a[3]); gl.uniform1f(pr.u.uAsp, 1600 / 850); }
  /** A point of the picture (0 to 1, from the top left) and how deep it lies, as a place in the room. */
  function world(c, m) { var a = axes(c), x = (m[0] * 2 - 1) * a[3] * m[2], y = (1 - m[1] * 2) * a[3] / (1600 / 850) * m[2]; return [0, 1, 2].map(function (i) { return c.eye[i] + a[0][i] * m[2] + a[1][i] * x + a[2][i] * y; }); }
  function lights(pr, name, stage, cut, g) {
    var G = new Float32Array(24), L = layersOf(name, stage), first = keyOf(name, stage, P[name].layers[0], cut);
    for (var i = 0; i < 8; i++) { var l = L[i], k = l && keyOf(name, stage, l, cut), ok = k && tex[k] && tex[k].t && IX[k]; if (ok) for (var j = 0; j < 3; j++) G[i * 3 + j] = (g[i].length ? g[i][j] : g[i]) * IX[k].top; if (pr.u["uL" + i]) bind(pr.u["uL" + i], i, ok ? k : first); }
    gl.uniform3fv(pr.u.uG, G);
  }
  function blend(alpha) { if (alpha < 1) { gl.enable(gl.BLEND); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA); } else gl.disable(gl.BLEND); }
  function scene(name, stage, alpha, t) {
    var c = P[name], g = c.gain(now.shown, t, stage), tick = now.still ? 1 : Math.floor(t * 12) % 64;
    if (name === "wagon") wagon(g, alpha, t, tick); else {
      var pr = use("place"), R = window.Room, rec = name === "records", ev = rec ? R.now : null; attr(pr, "a", buf.quad, 2); gl.uniform1f(pr.u.uEx, c.ex); gl.uniform1f(pr.u.uT, tick); gl.uniform3fv(pr.u.uPass, ev ? ev.pass : [0, .1, 0]); gl.uniform4fv(pr.u.uDark, ev ? ev.dark : [0, 0, .1, 0]);
      var draws = !rec || stage === 2 ? [["A", [-1, -1], 1]] : [[R.cut[0], [-1, -1], 1]]; if (rec && stage === 1) { [1, 2].forEach(function (i) { if (R.cut[i] !== R.cut[i - 1]) draws.push([R.cut[i], R.edge[i], 1]); }); if (R.next) draws = after(draws, R); }
      draws.forEach(function (d, i) { gl.uniform3f(pr.u.uCol, d[1][0], d[1][1], d[1][0] < 0 ? .5 : .0035); gl.uniform1f(pr.u.uA, alpha * d[2]); blend(d[1][0] < 0 ? alpha * d[2] : .5); lights(pr, name, stage, d[0], g); bind(pr.u.uZ, 8, keyOf(name, stage, "aux", d[0])); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); });
    }
    gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); if (alpha < .6) return; living(name, stage, t, cv.width / 1280);
  }
  // while something in the room is being moved: the columns as they were, and over them, coming through, the columns as they will be
  function after(draws, R) { var n = R.cut.slice(), k = R.next; n[k[0]] = k[1]; for (var i = k[0]; i < 3; i++) draws.push([n[i], i ? R.edge[i] : [-1, -1], k[2]]); return draws; }
  function wagon(g, alpha, t, tick) {
    var pr = use("wagon"), h = hourNow(), a = rd.at, q = "road_" + a.name + "_", r = rolling(), w = IX.window, o = hourOf(a), f = rd.from ? ROADS.expose[rd.from.q] : 0, k = ss(2.4, 5, rd.roll ? rd.roll.t : 9), T = function (n) { return IX[n] ? IX[n].top : 0; }, mul = function (v, m) { return v.map(function (x) { return x * m; }); };
    attr(pr, "a", buf.quad, 2); blend(alpha); lights(pr, "wagon", 1, "A", g); bind(pr.u.uAux, 6, "inside_aux"); bind(pr.u.uR0, 7, q + "amb"); bind(pr.u.uR1, 8, q + "sun"); bind(pr.u.uR2, 9, IX[q + "lamps"] ? q + "lamps" : q + "sun"); bind(pr.u.uRA, 10, q + "aux"); bind(pr.u.uS, 11, "air_" + o.sky);
    gl.uniform3fv(pr.u.uAmb, mul(o.amb, T(q + "amb"))); gl.uniform3fv(pr.u.uSun, mul(o.sun, T(q + "sun"))); var lamp = IX[q + "lamps"] ? o.lamps * T(q + "lamps") * lampLife(a, t) : 0; gl.uniform3f(pr.u.uLamp, lamp, lamp, lamp); gl.uniform3fv(pr.u.uFog, h.fog); gl.uniform3f(pr.u.uAir, T("air_" + o.sky), T("air_" + o.sky), T("air_" + o.sky));
    gl.uniform4f(pr.u.uWin, w[0], w[1], w[2], w[3]); gl.uniform2f(pr.u.uRoll, r.d, r.veil); var gu = gustNow(t); gl.uniform4f(pr.u.uWind, gu, t, .4 + .6 * gu, 0); gl.uniform3fv(pr.u.uSway, r.sway); gl.uniform1f(pr.u.uHaze, o.haze); gl.uniform1f(pr.u.uMist, (LIFE[a.name] || {}).mist || 0); gl.uniform1f(pr.u.uTime, t); gl.uniform1f(pr.u.uT, tick); gl.uniform1f(pr.u.uEx, P.wagon.ex); gl.uniform1f(pr.u.uExO, f ? f + (ROADS.expose[a.q] - f) * k : ROADS.expose[a.q]); gl.uniform1f(pr.u.uA, alpha); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
  }

  // ---------- what lives on the road ----------
  var LIFE = {
    burnt: { smoke: [8, 13, 3.4, .60, .055], dark: 1, ember: 1 }, field: { mist: .5, birds: ["crows", 9, 8, 1.25, -5.5] }, wood: { mist: 1, pace: 1 }, graves: { mist: 1 },
    farm: { lone: 1 }, bridge: { mist: .9 }, marsh: { mist: .8, wisp: 4 }, tower: { birds: ["crows", 9, 17, 2.3, -14] },
    forest: {}, lake: { gust: 1 }, pass: { gust: 1 }, mill: { smoke: [2, 9, 2.6, .34, .05], sails: 6.2 },
    village: { smoke: [34, 8, 2.2, .30, .05] }, meadow: { smoke: [1, 9, 2.4, .32, .05] }, sea: { smoke: [6, 6, 1.9, .28, .05], glint: 1, birds: ["gulls", 7, 16, 2.6, 3], pale: 1 }, feast: { smoke: [20, 5, 1.6, .26, .055], spark: 1 }
  };
  // how much the wind takes the canvas at the back: it comes in gusts and lets go again
  var WIND = { burnt: .65, field: .85, wood: .30, graves: .45, farm: .70, bridge: .85, marsh: .45, tower: 1.05, forest: .30, lake: .60, pass: 1.10, mill: .60, village: .35, meadow: .45, sea: .85, feast: .30 };
  function gustNow(t) { var a = WIND[rd.at.name] || .5, r = rolling(), k = ss(.34, .80, n1(t * .16, 41)) * .80 + .20 * n1(t * .5, 43); if (rd.from) a += ((WIND[rd.from.name] || .5) - a) * (1 - ss(2.4, 5, rd.roll ? rd.roll.t : 9)); return now.calm ? 0 : a * (.16 + .84 * k) + .75 * r.env; }
  // a lamp in an empty house does not burn like others
  function lampLife(a, t) { if (a.name === "farm") { if (!now.odd) return flick(t, 21, .12); var q = (t * .031 + .4) % 1; return flick(t, 21, .22) * (q > .90 && q < .955 ? .05 + .95 * Math.min(1, Math.abs(q - .9275) / .0275) * .5 : 1); } return a.name === "burnt" ? flick(t, 21, .30) : flick(t, 21, .07); }
  function outside(t, px) {
    var a = rd.at, L = LIFE[a.name] || {}, h = hourOf(a), m = IX["road_" + a.name] || {}, c = P.wagon, r = rd.roll, go = r ? (r.over ? ss(5.2, 7, r.t) : 1 - ss(.2, 1.5, r.t)) : 1, ex = ROADS.expose[a.q], w = IX.window; if (go < .01) return;
    var pr = use("road"); attr(pr, "a", buf.bits, 4); cam(pr, c); bind(pr.u.uAux, 0, "inside_aux"); bind(pr.u.uRA, 1, "road_" + a.name + "_aux"); gl.uniform4f(pr.u.uWin, w[0], w[1], w[2], w[3]); gl.uniform1f(pr.u.uT, t); gl.uniform1f(pr.u.uPx, px); gl.uniform1f(pr.u.uVeil, go); gl.uniform2f(pr.u.uRes, cv.width, cv.height);
    var lit = function (A, S, F) { return [0, 1, 2].map(function (i) { var x = (h.amb[i] * A + h.sun[i] * S + h.fog[i] * F) * ex; return Math.pow(x / (x + .6), .62) * 1.02; }); }; // near enough to what the film makes of it
    var put = function (kind, first, n, amt, o) { gl.uniform1i(pr.u.uKind, kind); gl.uniform1f(pr.u.uAmt, amt); gl.uniform1f(pr.u.uLen, o.len || 1); gl.uniform3fv(pr.u.uAt, o.at || [0, 0, 0]); gl.uniform3fv(pr.u.uBoxA, o.a || [0, 0, 0]); gl.uniform3fv(pr.u.uBoxB, o.b || [0, 0, 0]); gl.uniform3fv(pr.u.uWind, o.wind || [0, 0, 0]); gl.uniform4f(pr.u.uTone, o.col[0], o.col[1], o.col[2], o.al == null ? 1 : o.al); gl.drawArrays(gl.POINTS, first, n); };
    var i, keys = Object.keys(m), gust = now.calm ? 0 : .5 + .5 * n1(t * .21, 31);
    if (L.sails && m.sails) put(9, 0, 1, 1, { at: world(c, m.sails), len: L.sails, col: lit(.10, .10, .22), al: 1 });
    if (L.pace && now.odd) { var leg = Math.floor(t / 23), u = (t % 23) / 5.6; if (u < 1 && rnd(leg * 7 + 3) < .72) { var A = world(c, [leg % 2 ? .405 : .600, .468, 24.4]), B = world(c, [leg % 2 ? .600 : .405, .468, 24.4]), e = u * u * (3 - 2 * u); put(8, 0, 1, 1, { at: [A[0] + (B[0] - A[0]) * e, A[1] + (B[1] - A[1]) * e, A[2] + (B[2] - A[2]) * e], col: lit(.02, 0, .30), al: .9 }); } }
    if (L.smoke) { var n = 0, col = L.dark ? lit(.10, .06, .34) : lit(.62, .30, .30); keys.forEach(function (k) { if (k.indexOf("smoke") || n >= L.smoke[0]) return; n++; put(2, (n * 37) % 600, 11, 1, { at: world(c, m[k]), len: L.smoke[1], wind: [L.smoke[1] * (.42 + .25 * gust), L.smoke[2], L.smoke[4]], col: col, al: L.smoke[3] }); }); }
    if (L.gust) put(7, 60, 200, 1, { a: [-22, 6, .1], b: [22, 60, .5], wind: [2.6 + 2.4 * gust, 0, 0], col: lit(.9, .5, .3), al: 1 });
    if (L.birds && m[L.birds[0]]) put(3, 20, L.birds[1], 1, { at: world(c, m[L.birds[0]]).map(function (v, i) { return i === 2 ? v + L.birds[4] : v; }), len: L.birds[2], wind: [0, L.birds[3], 0], col: L.pale ? lit(1.1, .5, .2) : lit(.05, .02, .10), al: .95 });
    if (h.fall) put(0, 0, 420, h.fall, { a: [-7, 2.2, -1.5], b: [7, 17, 4.6], wind: [.5 + gust, 0, 0], col: lit(1.3, .6, .4), al: .9 });
    if (h.ash) put(1, 100, 300, h.ash * .8, { a: [-7, 2.2, -1.5], b: [7, 15, 4.6], wind: [.3 + .7 * gust, 0, 0], col: lit(.9, .2, .5), al: .75 });
    gl.blendFunc(gl.ONE, gl.ONE);
    if (L.ember) for (i = 0; i < 4; i++) if (m["smoke" + i]) put(5, i * 40, 16, 1, { at: world(c, m["smoke" + i]), len: 9, wind: [6, 0, 0], col: [1, .46, .14], al: .85 });
    if (L.spark && m.door) put(5, 90, 10, 1, { at: world(c, m.door), len: 10, wind: [3, 0, 0], col: [1, .62, .28], al: .7 });
    if (L.wisp) for (i = 0; i < L.wisp; i++) if (m["wisp" + i]) put(4, i * 9 + 2, 1, 1, { at: world(c, m["wisp" + i]), col: [.38, .84, .74], al: h.sky === "grey" ? .45 : .85 });
    if (L.glint && m.glitter) { var gq = world(c, m.glitter), warm = h.sky === "clear" ? [1, .97, .90] : [1, .84, .56]; put(6, 200, 220, 1, { a: [gq[0] - 34, 95, gq[2]], b: [gq[0] + 46, 290, gq[2]], col: warm, al: .9 }); }
    gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
  }

  // ---------- the sky ----------
  function dealSky(seed) {
    if (!topics.length) return; figs = window.Night.deal(topics, seed, IX.sky.line, seen_[0], seen_[1]).slice(0, 16); var S = [], H = [], r = window.Night.rng(seed + 77);
    figs.forEach(function (o, k) {
      var add = function (p, dim) { var m = p[2], a = Math.min(1.75, Math.pow(10, -.4 * (m - 2.2) * .62)) * dim; if (a < .10) return; S.push(p[0] / 1280, p[1] / 680, a, k, r(), r(), p[3][0], p[3][1], p[3][2]); }; o.stars.forEach(function (p) { add(p, 1); }); o.extra.forEach(function (p) { add(p, .8); });
      o.L.forEach(function (l) { var A = o.P[l[0]], B = o.P[l[1]], w = r(); [[0, -1], [1, -1], [0, 1], [0, 1], [1, -1], [1, 1]].forEach(function (q) { H.push(A[0], A[1], B[0], B[1], q[0], q[1], k, w); }); });
    });
    glow = window.Night.lights(figs, topics, now.p); buf.star = make(new Float32Array(S)); buf.starN = S.length / 9; buf.haze = make(new Float32Array(H)); buf.hazeN = H.length / 8; full.length = 0; full.due = 0; full.on = false; if (over) { over.show(null); over.hover(null); over.forms(figs); }
  }
  var falls = { list: [], next: 40, seed: 1 };
  /** One, two or three, one shortly after the other: 60, 30 and 10 in a hundred. Each somewhere else, its own way. */
  function shower(n) {
    var r = Math.random, u = r(), at = now.clock + .1; n = n || (u < .6 ? 1 : u < .9 ? 2 : 3);
    for (var i = 0; i < n; i++) {
      for (var go = 0; go < 40; go++) { var x = 50 + r() * 1180, y = 46 + r() * 210, a = (r() < .5 ? 1 : -1) * (.35 + r() * .95), l = 130 + r() * r() * 260, bx = x + Math.sin(a) * l, by = y + Math.cos(a) * l * .82, mx = (x + bx) / 2, my = (y + by) / 2; if (bx > 20 && bx < 1260 && by < 400 && !(mx > 290 && mx < 990 && my > 190)) break; }
      falls.list.push({ t: at, d: .42 + l / 520 + r() * .25, a: [x, y], b: [bx, by], l: l, m: .45 + .65 * r() * r() + (i ? 0 : .1) }); tell("fall", at - now.clock); at += .9 + r() * 3.2;
    }
    return n;
  }
  function meteors(px) {
    var pr = use("meteor"); attr(pr, "a", buf.quad, 2); bind(pr.u.uAux, 0, "sky_aux");
    falls.list = falls.list.filter(function (q) {
      var k = (now.clock - q.t) / q.d; if (k < 0) return true; if (k > 1 + 1.3 / q.d) return false; var e = Math.min(1, k), h = e * (1.12 - .12 * e), tail = Math.max(0, h - Math.min(.62, 150 / q.l)), P = function (u) { return [q.a[0] + (q.b[0] - q.a[0]) * u, q.a[1] + (q.b[1] - q.a[1]) * u]; };
      var g = q.m * ss(0, .18, k) * (1 - ss(.80, 1, k)) * (.7 + .5 * Math.exp(-Math.pow((k - .7) * 6, 2))); if (g > .004) { var A = P(tail), B = P(h); gl.uniform4f(pr.u.uP, A[0], A[1], B[0], B[1]); gl.uniform1f(pr.u.uW, .72 + .38 * q.m); gl.uniform2f(pr.u.uGlow, g * 1.25, 1); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); }
      if (q.m > .62) { var z = q.m * .15 * ss(.25, .8, k) * (1 - ss(1, 1 + 1.3 / q.d, k)); if (z > .004) { A = P(.12); B = P(Math.min(h, .92)); gl.uniform4f(pr.u.uP, A[0], A[1], B[0], B[1]); gl.uniform1f(pr.u.uW, 1.3); gl.uniform2f(pr.u.uGlow, z, 0); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); } } return true;
    });
  }

  function bits(name, stage, kind, n, amt, o, t, px) { var pr = use("bits"); attr(pr, "a", buf.bits, 4); cam(pr, P[name]); bind(pr.u.uAux, 0, keyOf(name, stage, "aux", "A")); gl.uniform1i(pr.u.uKind, kind); gl.uniform1f(pr.u.uT, t); gl.uniform1f(pr.u.uPx, px); gl.uniform1f(pr.u.uAmt, amt); gl.uniform3fv(pr.u.uAt, o.at || [0, 0, 0]); gl.uniform3fv(pr.u.uBoxA, o.a || [0, 0, 0]); gl.uniform3fv(pr.u.uBoxB, o.b || [0, 0, 0]); gl.uniform3fv(pr.u.uCol, o.col); gl.drawArrays(gl.POINTS, 0, n); }
  function odd(kind, n, k, at, col, al, t, px, stage) { var pr = use("odd"); attr(pr, "a", buf.bits, 4); cam(pr, P.records); bind(pr.u.uAux, 0, keyOf("records", stage, "aux", window.Room.cut[1])); gl.uniform1i(pr.u.uKind, kind); gl.uniform1f(pr.u.uT, t); gl.uniform1f(pr.u.uK2, k); gl.uniform1f(pr.u.uPx, px); gl.uniform3fv(pr.u.uAt, at); gl.uniform4f(pr.u.uTone, col[0], col[1], col[2], al); gl.drawArrays(gl.POINTS, 0, n); }
  function living(name, stage, t, px) {
    var pr, p = now.shown, A = function () { gl.blendFunc(gl.ONE, gl.ONE); }, N = function () { gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); };
    if (name === "sky") {
      A();
      if (buf.hazeN) { pr = use("haze"); attr(pr, "a", buf.haze, 4, 32, 0); attr(pr, "b", buf.haze, 4, 32, 16); bind(pr.u.uAux, 0, "sky_aux"); gl.uniform1f(pr.u.uT, t); gl.uniform1fv(pr.u.uHold, now.seen); gl.drawArrays(gl.TRIANGLES, 0, buf.hazeN); }
      if (buf.starN) { pr = use("star"); attr(pr, "a", buf.star, 4, 36, 0); attr(pr, "b", buf.star, 2, 36, 16); attr(pr, "c", buf.star, 3, 36, 24); bind(pr.u.uAux, 0, "sky_aux"); gl.uniform1f(pr.u.uT, t); gl.uniform1f(pr.u.uPx, px); gl.uniform1fv(pr.u.uHold, now.seen); gl.uniform1fv(pr.u.uFlash, now.fl); gl.drawArrays(gl.POINTS, 0, buf.starN); }
      if (falls.list.length) meteors(px);
      N(); pr = use("flame"); attr(pr, "a", buf.quad, 2); cam(pr, P.sky); bind(pr.u.uS, 0, "fire"); gl.uniform3f(pr.u.uAt, 3.70, 7.30, FIRE_Z); gl.uniform2f(pr.u.uSize, .84 + .12 * p, .60 + .16 * p); gl.uniform1f(pr.u.uN, t * 24); gl.uniform1f(pr.u.uGain, 1.2 + .15 * p); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
      A(); bits(name, stage, 3, 60, .55 + .45 * p, { at: [3.75, 7.55, FIRE_Z], col: [1, .52, .18] }, t, px); N(); steam(name, stage, t, px);
    } else if (name === "garden") {
      var out = [1, .85, .6, .45, .16][stage - 1], sc = stage === 5 ? [.98, .92, .88] : [.62, .72, .92]; bits(name, stage, 0, 520, out, { a: [2.3, 1, -.2], b: [12, 16, 4.6], col: sc }, t, px); bits(name, stage, 0, 260, out, { a: [-3, 7.6, -.2], b: [4, 16, 4.6], col: sc }, t + 40, px);
      if (stage === 1) bits(name, stage, 1, 150, 1, { at: [.34, 2.75, 2.55], col: [.62, .72, .92] }, t * .8, px);
      else { A(); bits(name, stage, 2, 90, [0, .5, .8, 1, 1][stage - 1], { a: [-1.4, .8, .7], b: [1.7, 6, 2.5], col: [1, .80, .42] }, t, px); N(); }
      if (stage === 5) bits(name, stage, 5, 26, 1, { a: [-1.2, 1.4, .1], b: [1.4, 5.5, 2.7], col: [.93, .90, .84] }, t, px);
    } else if (name === "wagon") {
      outside(t, px); var hh = hourNow(), fl = Math.min(1, hh.fall + hh.ash * .7); if (fl > .05) bits(name, stage, 1, Math.round(16 + 34 * fl), 1, { at: [0, 3.02, 2.0], col: hh.ash > hh.fall ? [.36, .32, .30] : [.80, .78, .78] }, t * .8, px); A(); bits(name, stage, 2, 50, 1, { a: [-.9, .3, .8], b: [.9, 3, 2], col: [1, .74, .38] }, t, px); N(); steam(name, stage, t, px);
    } else {
      var R = window.Room, e = R.now, c = P.records;
      if (stage === 1) bits(name, stage, 1, 260, 1 - .35 * ss(.3, .75, p), { at: [.12, 5.6, 3.35], col: [.72, .82, 1] }, R.air, px); A(); bits(name, stage, 2, 90, 1, { a: [-.9, .6, .4], b: [1, 7, 2.6], col: [.9, .74, .5] }, t, px); if (e.eyes) odd(3, 2, e.eyes.m || 1, world(c, e.eyes.at), e.eyes.col || [.62, .70, .34], e.eyes.k, t, px, stage); N();
      if (e.dust) odd(0, 220, e.dust.k, e.dust.at, [.78, .66, .48], .9, t, px, stage); if (e.paper) odd(1, 1, e.paper.k, e.paper.at, [.40, .33, .22], 1, t, px, stage); if (e.breath) odd(2, 14, e.breath.k, e.breath.at, [.74, .82, .95], 1, t, px, stage);
      steam(name, stage, t, px); if (stage === 2 && IX.recordsE && IX.recordsE.kettle) bits(name, stage, 4, 6, 1, { at: world(c, IX.recordsE.kettle), col: [.74, .66, .56] }, t + 9, px);
    }
  }
  var FIRE_Z = 0, CUPS = { sky: [-1.80, 2.74, .85], wagon: [-.70, .33, 1.105], records: [-.40, 1.71, .90] };
  function steam(name, stage, t, px) { bits(name, stage, 4, 7, 1, { at: CUPS[name], col: name === "sky" ? [.62, .58, .56] : [.80, .74, .66] }, t, px); }

  // ---------- over the picture: a name in the sky, the way on the map ----------
  function form(o) { return o.L.map(function (l) { var A = o.P[l[0]], B = o.P[l[1]], dx = B[0] - A[0], dy = B[1] - A[1], n = Math.hypot(dx, dy), g = Math.min(7, n * .28); return n < 4 ? "" : "M" + (A[0] + dx / n * g).toFixed(1) + " " + (A[1] + dy / n * g).toFixed(1) + "L" + (B[0] - dx / n * g).toFixed(1) + " " + (B[1] - dy / n * g).toFixed(1); }).join(""); }
  function overlay(svg) {
    var NS = "http://www.w3.org/2000/svg", mk = function (n, a, to) { var e = document.createElementNS(NS, n); for (var k in a) e.setAttribute(k, a[k]); (to || svg).appendChild(e); return e; }, stay = mk("g", { "class": "stay" }), hov = mk("g", { "class": "hov" }), way = mk("g", { "class": "way" }), lines = mk("path", { "class": "form" }, hov), t1 = mk("text", { "class": "nm" }, hov), t2 = mk("text", { "class": "tp" }, hov), done, head, pins = [], pts = null, cum = [0], on = null, self = false;
    return {
      forms: function (F) { while (stay.firstChild) stay.removeChild(stay.firstChild); F.forEach(function (o) { mk("path", { "class": "form", d: form(o) }, stay); }); }, form: function (i, lit) { if (stay.children[i]) stay.children[i].classList.toggle("on", lit); }, finish: function (how) { stay.classList.toggle("off", how !== "stay"); },
      /** By itself: a constellation that has just been filled. Pointing at another one comes first. */
      show: function (o) { if (o) { if (on) return; self = true; this.hover(o); self = true; } else if (self) { self = false; this.hover(null); } },
      hover: function (o) {
        if (!o && self) return; if (o) self = false; if (o === on) return; on = o; if (!o) { hov.classList.remove("on"); return; }
        lines.setAttribute("d", form(o));
        var xs = o.P.map(function (p) { return p[0]; }), ys = o.P.map(function (p) { return p[1]; }), x = (Math.min.apply(null, xs) + Math.max.apply(null, xs)) / 2, top = Math.min.apply(null, ys), low = Math.max.apply(null, ys), T = topics[o.topic]; t1.textContent = o.name; t2.textContent = (T.name ? T.name + " · " : "") + T.have + " of " + T.all + " learned";
        var half = Math.max(t1.getComputedTextLength(), t2.getComputedTextLength()) / 2 + 16; x = Math.min(1280 - half, Math.max(half, x)); var y = low + 26; if (y > 400 || (y > 190 && x > 270 && x < 1010)) y = top - 32; if (y < 58) y = low + 26; t1.setAttribute("x", x); t1.setAttribute("y", y); t2.setAttribute("x", x); t2.setAttribute("y", y + 18); hov.classList.add("on");
      },
      map: function (m) { pts = []; for (var i = 0; m["way" + (i < 10 ? "0" : "") + i]; i++) { var q = m["way" + (i < 10 ? "0" : "") + i]; pts.push([q[0] * 1280, q[1] * 680]); } var d = "M" + pts.map(function (p) { return p[0].toFixed(1) + " " + p[1].toFixed(1); }).join("L"); cum = [0]; for (i = 1; i < pts.length; i++) cum.push(cum[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1])); done = mk("path", { d: d, "class": "thread" }, way); [.25, .5, .75, 1].forEach(function (k) { var p = pts[Math.round(k * (pts.length - 1))]; pins.push([k, mk("circle", { cx: p[0], cy: p[1], r: 3.1, "class": "stop" }, way)]); }); head = mk("g", { "class": "head" }, way); mk("ellipse", { cx: 1.6, cy: 2.4, rx: 4.4, ry: 2.6, "class": "sh" }, head); mk("circle", { r: 4.6, "class": "pin" }, head); mk("circle", { cx: -1.4, cy: -1.5, r: 1.3, "class": "gl" }, head); },
      go: function (p) { if (!pts) return; var u = p * (pts.length - 1), i = Math.min(pts.length - 2, Math.floor(u)), k = u - i, x = pts[i][0] + (pts[i + 1][0] - pts[i][0]) * k, y = pts[i][1] + (pts[i + 1][1] - pts[i][1]) * k; done.setAttribute("stroke-dasharray", (cum[i] + (cum[i + 1] - cum[i]) * k).toFixed(2) + " 2000"); head.setAttribute("transform", "translate(" + x.toFixed(2) + " " + y.toFixed(2) + ")"); pins.forEach(function (q) { q[1].classList.toggle("on", p >= q[0] - .001); }); },
      theme: function (n) { svg.setAttribute("data-theme", n); }
    };
  }

  // ---------- the clock ----------
  var last = 0, raf = 0, timer = 0, playing = false, touched = 0, sparing = false, fine = 1, slow = [], was = 0, settled = false;
  /** Milliseconds from one picture to the next: flames and snow at 30 a second, 20 after a while without a key or the mouse, 10 after four minutes. */
  function pace(ms) { if (now.mix < 1 || now.old || rd.roll || falls.list.length || Math.abs(now.p - now.shown) > .002) return sparing ? 48 : 32; var idle = ms - touched; return (idle < 60000 ? 32 : idle < 240000 ? 50 : 100) * (sparing ? 1.5 : 1); }
  function again(gap) { clearTimeout(timer); timer = 0; if (!playing || dead) return; var go = function () { raf = requestAnimationFrame(frame); }; if (gap > 24) timer = setTimeout(go, gap - 14); else go(); }
  function frame(ms) {
    if (dead || !playing) return; if (now.still || !now.name || !IX) return again(100); if (held && held()) { last = 0; return again(120); }
    var gap = pace(ms), since = ms - last; if (last && since < gap - 5) return again(gap - since); var dt = last ? Math.min(.12, since / 1000) : .033; meter(since, gap); last = ms; step(dt); draw(); again(gap);
  }
  /** A small graphics card that can't keep up gets a coarser picture, a little at a time. If that doesn't help, it isn't the picture that is slow, and it gets its sharpness back. */
  function meter(since, gap) {
    if (gap > 34 || since > 400) { slow.length = 0; return; } slow.push(since); if (slow.length < 40) return; var a = slow.sort(function (x, y) { return x - y; })[20]; slow = []; if (settled) return;
    if (was && a > was * .94) { settled = true; fine = 1; size(); return; } if (a > 47 && fine > .5) { was = a; fine = Math.max(.5, fine * .82); size(); } else was = 0;
  }
  function play() { if (playing || dead) return; playing = true; last = 0; touched = performance.now(); again(0); }
  function leave() { playing = false; cancelAnimationFrame(raf); clearTimeout(timer); now.token = {}; now.name = now.old = now.wait = null; falls.list.length = 0; rd.roll = rd.from = rd.wait = rd.at = null; if (over) { over.hover(null); over.theme(""); } if (!dead && gl) Object.keys(tex).forEach(function (k) { if (tex[k].t) { gl.deleteTexture(tex[k].t); delete tex[k]; } }); }
  function step(dt) {
    var i, h; now.clock += now.calm ? 0 : dt; now.shown += (now.p - now.shown) * Math.min(1, dt * 2.2); if (Math.abs(now.p - now.shown) < .0004) now.shown = now.p; holdsNow(); for (i = 0; i < 16; i++) { now.seen[i] += (now.holds[i] - now.seen[i]) * Math.min(1, dt * 1.1); now.fl[i] = Math.max(0, now.fl[i] - dt * .42); }
    if (now.mix < 1) now.mix = Math.min(1, now.mix + dt / 2.4); else if (now.old) { now.old = null; sweep(); }
    if (now.name === "sky" && !now.calm) { if (now.clock > falls.next) { falls.next = now.clock + 60 + Math.random() * 60; if (!now.old) shower(); } } else falls.list.length = 0;
    if (now.name === "wagon") roadStep(dt); if (now.name === "records") window.Room.step(dt, now, { load: load, sweep: sweep, tell: tell, calm: now.calm, layers: function (c) { return Promise.all(layersOf("records", 1).concat("aux").filter(Boolean).map(function (l) { return load(keyOf("records", 1, l, c)); })); } });
    var s = stageOf(now.name, now.p); if (s !== now.stage && !now.old && !now.wait) { var n = now.name, w = now.wait = needs(n, s); w.then(function () { if (now.wait !== w) return; now.wait = null; if (now.name === n && !now.old) { now.old = [n, now.stage]; now.stage = s; now.mix = 0; tell("stage", s); } }, function () { now.wait = null; }); }
    if (over && now.name === "wagon") over.go(now.shown);
  }
  /** What a constellation does once all of its topic is held. "stay": its outline comes and stays, without a name; "once": outline and name show for a few breaths; "none": only its stars. */
  var finish = "stay", full = []; full.due = 0;
  function holdsNow() {
    for (var i = 0; i < 16; i++) { var was = now.holds[i], o = figs[i]; now.holds[i] = o ? glow[i] || 0 : 0; if (!o) continue; var lit = now.holds[i] >= .999; if (finish === "once" && now.name === "sky" && !now.old && was < .999 && lit && o.lit === false) full.push(o); if (o.lit !== lit) { o.lit = lit; if (over) over.form(i, lit); } }
    if (full.length && !full.due) full.due = now.clock + 1.6; if (full.due && now.clock > full.due && over) { if (full.on) { over.show(null); full.on = false; full.shift(); full.due = full.length ? now.clock + 1.2 : 0; } else if (full.length) { over.show(full[0]); full.on = true; full.due = now.clock + 5.5; } else full.due = 0; }
  }
  function draw() { gl.viewport(0, 0, cv.width, cv.height); var t = now.clock; if (now.old && now.mix < 1) { scene(now.old[0], now.old[1], 1, t); var m = now.mix; scene(now.name, now.stage, m * m * (3 - 2 * m), t); } else scene(now.name, now.stage, 1, t); }
  function size() { var w = Math.round(Math.min(sparing ? 1280 : 1920, cv.clientWidth * Math.min(2, window.devicePixelRatio || 1)) * fine); if (w && w !== cv.width) { cv.width = w; cv.height = Math.round(w * 680 / 1280); if (now.name && IX && !dead) draw(); } }
  function arrive(name) { if (over) { over.theme(name); over.hover(null); if (name === "wagon") over.go(now.shown); } holdsNow(); for (var i = 0; i < 16; i++) { now.seen[i] = now.holds[i]; now.fl[i] = 0; } }
  window.Shelf = {
    play: play, leave: leave, get playing() { return playing; }, get fine() { return fine; }, get dead() { return dead; }, get pictures() { return Object.keys(tex).filter(function (k) { return tex[k].t; }).length; },
    /** Somebody is there: a key, the mouse. */
    touch: function () { touched = performance.now(); }, calm: function (on) { now.calm = !!on; }, /** How much of the picture the window shows, from left to right: no constellation is dealt outside of it. */
    sees: function (a, b) { seen_ = [Math.max(0, a), Math.min(1280, b)]; }, spare: function (on) { sparing = !!on; if (cv) size(); }, held: function (f) { held = f; },
    names: NAMES, themeFor: themeFor, places: P, stageOf: stageOf, stars: function () { return figs; }, road: function () { return rd; }, state: now, falls: falls,
    on: function (f) { ears.push(f); },
    start: function (canvas, svg, where) {
      cv = canvas; base = where || base; dead = false; progs = {}; buf = {}; tex = {}; figs = []; glow = []; now.name = now.old = null; if (svg) while (svg.firstChild) svg.removeChild(svg.firstChild); gl = cv.getContext("webgl2", { alpha: false, antialias: false, preserveDrawingBuffer: false }); if (!gl) return Promise.reject(new Error("no webgl2"));
      cv.addEventListener("webglcontextlost", function (e) { e.preventDefault(); if (cv !== canvas) return; dead = true; playing = false; tell("lost"); }); setup(); size(); if (window.ResizeObserver) new ResizeObserver(function () { if (cv === canvas) size(); }).observe(cv);
      return Promise.all([fetch(base + "index.json").then(function (r) { return r.json(); }), fetch(base + "road.json").then(function (r) { return r.json(); }), window.Night.load(base + "stars.json")]).then(function (r) { IX = r[0]; ROADS = r[1]; FIRE_Z = IX.sky.fireZ; CUPS.sky[2] = IX.sky.cupZ; if (IX.recordsE) window.Room.cat = IX.recordsE.cat; if (svg) { over = overlay(svg); over.map(IX.inside); over.finish(finish); } });
    },
    /** Another place, or the same one entered anew: loaded first, then blended in. o: day (the road and the order of things keep to it), seed (this sitting: the sky and the room), topics. */
    show: function (name, p, o) {
      var s = stageOf(name, p), tk = now.token = {}, fresh = function () { topics = o.topics || topics; now.day = o.day == null ? now.day : o.day; now.seed = o.seed || 1 + Math.floor(Math.random() * 1e6); };
      if (name === "wagon") planRoad((o.day == null ? now.day : o.day) + (o.turn || 0) * 1000); if (name === "records") window.Room.begin(p); now.p = p; now.odd = window.Room.level > 0;
      return needs(name, s).then(function () { if (now.token !== tk) return; fresh(); if (name === "wagon") { rd.at = placeFor(p); rd.from = rd.roll = rd.wait = null; } now.old = now.name && now.name !== name ? [now.name, now.stage] : null; now.mix = now.old ? 0 : 1; now.name = name; now.stage = s; now.wait = null; now.p = now.shown = p; if (name === "sky") { dealSky(now.seed); falls.list = []; falls.next = now.clock + 25 + Math.random() * 45; } arrive(name); if (!now.old) sweep(); tell("show", name); });
    },
    /** How far the day has come now. right: the last card was, so the stars it lit answer; a constellation that is complete stays calm. */
    go: function (p, t, right) {
      now.p = p; if (t) topics = t; var was = glow; glow = window.Night.lights(figs, topics, p); if (right) figs.forEach(function (o, i) { if (i < 16 && glow[i] > (was[i] || 0) + 1e-6 && (finish === "once" || glow[i] < .999)) now.fl[i] = 1; });
    },
    finished: function (how) { finish = how; full.length = 0; full.due = 0; full.on = false; if (over) { over.show(null); over.finish(how); } },
    /** For looking at one place on the road, whatever the day says. */
    visit: function (name, hour) { var q = ROADS.quarters.map(function (l) { return l.indexOf(name) >= 0; }).indexOf(true), a = { name: name, hour: hour || 0, q: q }; rd.plan[q] = a; now.p = now.shown = q * .25 + .12; return roadNeeds(a).then(function () { rd.at = a; rd.from = rd.roll = rd.wait = null; tell("road", a); draw(); }); },
    /** A card has just changed: the only moment at which something in the records room may stand elsewhere. */
    turn: function () { if (now.name === "records" && now.stage === 1) window.Room.turn(now.p); }, missed: function () { window.Room.quiet(7); }, strange: function (k) { window.Room.level = k; now.odd = k > 0; },
    at: function (x, y) { return now.name === "sky" ? window.Night.at(figs, x, y) : null; }, hover: function (o) { if (over) over.hover(o); }, shower: shower, newSky: function (seed) { dealSky(seed || 1 + Math.floor(Math.random() * 1e6)); arrive("sky"); for (var i = 0; i < 16; i++) now.seen[i] = 0; },
    still: function (t) { now.still = true; now.clock = t || 3; window.Room.air = now.clock; now.shown = now.p; now.mix = 1; now.old = null; holdsNow(); for (var i = 0; i < 16; i++) now.seen[i] = now.holds[i]; if (over) over.go(now.shown); draw(); gl.finish(); }, live: function () { now.still = false; }, tick: function (dt) { step(dt); draw(); }, fault: function () { return gl.getError(); }, filled: full
  };
})();
