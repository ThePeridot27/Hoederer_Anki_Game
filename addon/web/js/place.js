/* A place of the camp, drawn live (D101).
 *
 * Each place was modelled in 3D and photographed once with every light on its own (tools/art/camp): the open sky, the sun
 * morning, noon and evening, the moon, the fire from three sides, each lantern. Here they are added up for the hour, the
 * weather and what burns, so one picture is every hour of the day, and the fire throws real shadows that move. Distance is
 * kept for every point: mist, snow, smoke and the small movements of the eye go by it.
 *
 * WebGL2, no libraries. Three steps, each as seldom as it can be:
 *   compose()  when what stands or lies there changes: snow, tracks, logs on the fire, things on a crate
 *   steady()   when the light changes slowly: sky, sun, moon, windows (about once a second at most)
 *   frame()    every frame: flames, canvas, snow, smoke, the eye
 * Without WebGL2, still.js works the same picture out once a minute on the processor.
 *
 * Place.show(key, world) shows one; Place.set(world) changes the hour, the weather, how much was studied, days away.
 */
(function () {
  "use strict";
  var ART = window.CAMP_ART || { places: {} }, BASE = (function () { var s = document.currentScript && document.currentScript.src; return s ? s.replace(/js\/place\.js.*$/, "img/camp/") : "img/camp/"; })();
  var clamp = function (x, a, b) { return x < a ? a : x > b ? b : x; }, mix = function (a, b, t) { return a + (b - a) * t; }, TAU = Math.PI * 2;
  var smooth = function (a, b, x) { x = clamp((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); };
  var wander = Sky.wander, hash = Sky.hash;
  var A = {}, canvas = null, gl = null, dead = false, P = null, half = null; // P: the place on show
  // the world as it is: at (a Date), sign (weather), study 0..1, away 0..1, lamps 0..1, horror, calm, things
  var world = { at: null, sign: "lantern", study: .4, away: 0, things: 0, calm: false, people: true, kit: [], out: false, cold: 0, dim: 0, horror: "off", tier: 0 };
  var now = 0, eye = { x: 0, y: 0, tx: 0, ty: 0, z: 1, tz: 1, cx: .5, cy: .5, tcx: .5, tcy: .5 }, veil = 0, veilTo = 1, gust = 0;

  // ---------- GL ----------
  var pending = [], progs = {}, quad = null, noiseTex = null, blank = null;
  function program(name, vs, fs) {
    var p = gl.createProgram(), o = { p: p, u: {}, s: [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]].map(function (s) { var x = gl.createShader(s[0]); gl.shaderSource(x, "#version 300 es\nprecision highp float; precision highp sampler2D;\n" + s[1]); gl.compileShader(x); gl.attachShader(p, x); return x; }) };
    gl.linkProgram(p); o.name = name; pending.push(o); progs[name] = o; return o;
  }
  function collect() {
    pending.splice(0).forEach(function (o) {
      if (!gl.getProgramParameter(o.p, gl.LINK_STATUS)) throw new Error("shader " + o.name + ": " + (gl.getShaderInfoLog(o.s[0]) || gl.getShaderInfoLog(o.s[1]) || gl.getProgramInfoLog(o.p)));
      for (var i = 0, n = gl.getProgramParameter(o.p, gl.ACTIVE_UNIFORMS); i < n; i++) { var nm = gl.getActiveUniform(o.p, i).name; o.u[nm.replace("[0]", "")] = gl.getUniformLocation(o.p, nm); }
    });
  }
  function tex(w, h, inner, fmt, type, src, filter, wrap) {
    var t = gl.createTexture(); gl.activeTexture(gl.TEXTURE15); gl.bindTexture(gl.TEXTURE_2D, t); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false); // a unit nobody reads from
    gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE);
    if (src && !src.buffer) gl.texImage2D(gl.TEXTURE_2D, 0, inner, fmt, type, src); else gl.texImage2D(gl.TEXTURE_2D, 0, inner, w, h, 0, fmt, type, src || null);
    [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER].forEach(function (k) { gl.texParameteri(gl.TEXTURE_2D, k, filter || gl.LINEAR); }); [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T].forEach(function (k) { gl.texParameteri(gl.TEXTURE_2D, k, wrap || gl.CLAMP_TO_EDGE); });
    return t;
  }
  function greyTex(im) { return tex(0, 0, gl.LUMINANCE, gl.LUMINANCE, gl.UNSIGNED_BYTE, im); } // the same in every colour, so a mask can put it in any channel
  function target(w, h, inner, fmt, type) { var o = { w: w, h: h, t: tex(w, h, inner, fmt, type, null), f: gl.createFramebuffer() }; gl.bindFramebuffer(gl.FRAMEBUFFER, o.f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, o.t, 0); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT); gl.bindFramebuffer(gl.FRAMEBUFFER, null); return o; }
  function free(o) { if (o) { gl.deleteTexture(o.t); gl.deleteFramebuffer(o.f); } }
  function use(name) { var o = progs[name]; gl.useProgram(o.p); return o.u; }
  function bind(u, unit, t) { gl.activeTexture(gl.TEXTURE0 + unit); gl.bindTexture(gl.TEXTURE_2D, t); gl.uniform1i(u, unit); }
  function image(url) { var i = new Image(); i.src = url; return i.decode().then(function () { return i; }, function () { throw new Error("no picture: " + url); }); }

  // What every shader that draws into the window shares: how a point of the picture, or of the scene, gets there.
  // uWin: the part of the picture that shows (left, top, width, height) · uLens: focal length in picture widths and heights, horizon · uMove: the eye's step aside, in metres
  var SHARE = "uniform vec4 uWin; uniform vec3 uLens; uniform vec3 uMove; uniform float uT;\n" +
    "vec2 aside(float d) { return uMove.xy * uLens.xy * (1. / max(d, 1.) - uMove.z); }\n" + // things nearer than the pivot slide against the step, things behind it with it
    "vec4 toWindow(vec2 q) { vec2 p = (q - uWin.xy) / uWin.zw; return vec4(p.x * 2. - 1., 1. - p.y * 2., 0., 1.); }\n" +
    "vec2 onPicture(vec3 w) { return vec2(.5 + uLens.x * w.x / w.y, uLens.z - uLens.y * w.z / w.y) - aside(w.y); }\n";
  var FAR = "float far(float c) { return uFar.x * exp2(c * uFar.y); }\n";
  var FINISH = "vec3 finish(vec3 c) { c = max(c, 0.); c = c * (c * 2.51 + .03) / (c * (c * 2.43 + .59) + .14); return pow(clamp(c, 0., 1.), vec3(1. / 2.2)); }\n";

  function build() {
    pending = []; half = gl.getExtension("EXT_color_buffer_float") || gl.getExtension("EXT_color_buffer_half_float");
    var FULL = "in vec2 a; out vec2 v; void main() { v = a * .5 + .5; gl_Position = vec4(a, 0., 1.); }";
    // lays one layer of a picture over another: uA how much of it, uFill the order in which snow covers things
    program("lay", "in vec2 a; uniform vec4 uTo, uFrom; out vec2 v, vP; void main() { vec2 q = a * .5 + .5; vP = uTo.xy + q * uTo.zw; v = uFrom.xy + q * uFrom.zw; gl_Position = vec4(vP * 2. - 1., 0., 1.); }",
      "in vec2 v, vP; out vec4 o; uniform sampler2D uS, uN; uniform float uK, uA, uFill, uSoft, uCut, uSnow; uniform vec4 uTo;\n" +
      "float snowed(float k) { return smoothstep(-.07, .07, k - texture(uN, vP).r); }\n" +
      "void main() { vec4 c = texture(uS, v); float a = uA; if (uFill > .5) a = snowed(uA); if (uSnow > 0.) a *= 1. - snowed(uSnow);\n" +
      " if (uSoft > 0.) { vec2 e = min(vP - uTo.xy, uTo.xy + uTo.zw - vP) / uSoft; a *= smoothstep(0., 1., e.x) * smoothstep(0., 1., e.y); } if (uCut > .5) { if (a < .5) discard; o = vec4(c.r * uK); } else o = vec4(c.rgb * uK, a); }");
    // slow light, one kind at a time, added up
    program("add", FULL, "in vec2 v; out vec4 o; uniform sampler2D uS; uniform vec3 uC; void main() { float c = texture(uS, v).r; o = vec4(uC * c * c * c, 1.); }");
    program("scene", FULL, SHARE + FAR.replace("float far", "uniform vec2 uFar; float far") + FINISH +
      "in vec2 v; out vec4 o; uniform sampler2D uStill, uCol, uAux, uDynA, uDynB, uN, uShadow; uniform vec3 uFire[3], uTent, uPost, uWall, uTorch, uGlow, uZen, uHor, uSide, uFogC, uLampC, uFireC; uniform vec4 uKa, uKb, uShAt, uShF, uMoon, uFireAt; uniform vec3 uFlow; uniform float uFog, uOut, uEx, uCover, uSunX, uSunD, uVeil, uGrain, uShOn, uSwayT, uMoonL, uSpark, uDim, uLying; uniform vec2 uPx, uMoonP, uSunP, uMood; uniform vec3 uRoom; uniform vec3 uSunC;\n" +
      "float h1(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }\n" +
      "vec3 sky(vec2 q) { float up = clamp((uLens.z - .30 - q.y) / uLens.z * 1.5, 0., 1.), s = exp(-pow((q.x - uSunX) * 1.7, 2.)); vec3 c = mix(mix(uHor, uSide, s), uZen, pow(up, .62));\n" +
      " vec2 m = (q - uMoonP) * vec2(uPx.x / uPx.y, 1.); float r = length(m) / uMoon.x; if (uMoonL > 0.) { float disc = smoothstep(1.03, .97, r); vec3 n = vec3(m / uMoon.x, sqrt(max(0., 1. - r * r))); float lit = smoothstep(-.05, .12, dot(n, vec3(sin(uMoon.y), 0., -cos(uMoon.y)))); vec2 mq = m / uMoon.x; float sea = 1. - .52 * smoothstep(.40, .66, texture(uN, mq * vec2(.085, .10) + vec2(.21, .63)).r) - .16 * texture(uN, mq * .31).g + .10 * texture(uN, mq * .8 + .4).b;\n" +
      "  c += (disc * (lit * sea * vec3(1.05, 1., .88) * .62 + .010) + vec3(.55, .70, 1.) * (.034 * exp(-r * .24) + .10 * exp(-r * .95))) * uMoonL; }\n" +
      " vec2 su = (q - uSunP) * vec2(uPx.x / uPx.y, 1.); float sr = length(su); vec3 near = uSunC * uSunD * (exp(-sr * 58.) * 9. + exp(-sr * 17.) * 1.1 + exp(-sr * 4.2) * .24); c += near + uSunC * uSunD * smoothstep(.0225, .0150, sr) * 22.;\n" +
      " if (uCover > .02) { float hh = max(0., uLens.z - q.y) + .16; vec2 g = vec2((q.x - .5) * .62 / hh, .34 / hh) + uFlow.xy; float n = texture(uN, g * .33).r * .58 + texture(uN, g * .81 + .3).g * .30 + texture(uN, g * 1.9).b * .12; float k = smoothstep(.80 - uCover * .72, 1.02 - uCover * .50, n); vec3 cl = mix(uHor, uSide, s * .8) * (.70 + .60 * n) * mix(vec3(1.), uZen / max(uHor, vec3(1e-4)), up * .55) + uMoonL * .02 * exp(-r * .10) + uSunC * uSunD * .18 * exp(-sr * 5.); c = mix(c, cl, k * min(1., uCover * 1.25)); }\n" +
      " return c; }\n" +
      "void main() { vec2 p = vec2(v.x, 1. - v.y), q0 = uWin.xy + p * uWin.zw, q = q0; float d = 9.;\n" +
      " for (int i = 0; i < 3; i++) { d = far(texture(uAux, q).r); q = q0 + aside(d); }\n" +
      // cloth: the canvas breathes, the pennant flies, wet things on the line swing
      " vec4 x = texture(uAux, q); vec2 w = vec2(texture(uN, q * vec2(2.3, 1.7) + vec2(uSwayT * .11, uSwayT * .03)).r, texture(uN, q * vec2(3.1, 1.3) - vec2(uSwayT * .16, 0.)).g) - .5; float shade = 1.;\n" +
      " float cl = max(0., x.b * 2. - 1.), fl = max(0., 1. - x.b * 2.); fl = x.b < .5 ? fl : 0.;\n" +
      " if (cl > .01) { float g = min(uFlow.z, 1.7); q += w * cl * g * vec2(.0036, .0050); shade += clamp((w.x + w.y) * g * .34, -.20, .20) * cl; }\n" +
      " if (fl > .01) { float a = q.x * 150. - uSwayT * 5.2, b = sin(a) + .5 * sin(a * 1.7 + 1.3 + q.y * 90.); q += vec2(.0010 * b, .0050 * sin(a * .72 + q.y * 40.) + .0022 * b) * fl * uFlow.z; shade += cos(a) * .22 * min(1., fl * 1.5) * uFlow.z; }\n" +
      " x = texture(uAux, q); d = far(x.r); float solid = x.g;\n" +
      " vec3 col = texture(uCol, q).rgb; col *= col * (col * .305306011 + .682171111) + .012522878; vec3 da = texture(uDynA, q).rgb, db = texture(uDynB, q).rgb; da *= da * da * uKa.xyz; db *= db * db * uKb.xyz;\n" +
      " if (uShOn > .001) { vec2 s = (q - uShAt.xy) / (uShAt.zw - uShAt.xy); if (s.x > 0. && s.x < 1. && s.y > 0. && s.y < 1.) { vec2 c = 1. / uShF.xy; float f0 = floor(uShF.z), f1 = mod(f0 + 1., uShF.w); s = clamp(s, .004, .996);\n" +
      "   float a = texture(uShadow, (vec2(mod(f0, uShF.x), floor(f0 / uShF.x)) + s) * c).r, b = texture(uShadow, (vec2(mod(f1, uShF.x), floor(f1 / uShF.x)) + s) * c).r; db.x *= mix(1., mix(a, b, fract(uShF.z)), uShOn); } }\n" +
      " vec3 fire = uFire[0] * da.x + uFire[1] * da.y + uFire[2] * da.z; fire *= mix(vec3(1.), vec3(1.0, 1.28, 1.9), smoothstep(.4, 5., da.x + da.y + da.z)); float dn = d; vec2 away = vec2(0.); if (uRoom.x > 0.) { vec2 e = 1.7 / uPx; vec4 n = vec4(far(texture(uAux, q + vec2(e.x, 0.)).r), far(texture(uAux, q - vec2(e.x, 0.)).r), far(texture(uAux, q + vec2(0., e.y)).r), far(texture(uAux, q - vec2(0., e.y)).r)); dn = min(dn, min(min(n.x, n.y), min(n.z, n.w))); n = step(vec4(uRoom.x), n); away = vec2(n.x - n.y, n.z - n.w) * e * 2.2; } float room = step(d, uRoom.x); vec3 L = texture(uStill, q).rgb * uEx; L = room < .5 && dn <= uRoom.x ? (texture(uAux, q + away).g < .5 ? max(L * uOut, min(L * uRoom.y, uFogC * 1.9)) : max(L, texture(uStill, q + away).rgb * uEx) * uOut) : L * mix(uOut, uRoom.y, room); L /= 1. + room * uRoom.z * dot(L, vec3(.21, .72, .07)); L += fire + uTent * db.x + uPost * db.y + uTorch * db.z;\n" +
      " float glow = x.a; vec3 c = col * L * shade;\n" +
      // new snow glitters where a light catches it
      " if (uSpark > 0. && col.b > .62 && d < 14.) { vec2 g = q * vec2(uPx.x, uPx.y) * .5; float s = h1(floor(g)), tw = fract(s * 37. + uMove.x * 9. + (q0.x - uWin.x) * .0 + floor(uT * .8 + s * 9.) * .13); c += L * step(.9965, s) * smoothstep(.80, 1., tw) * uSpark * 2.6 * smoothstep(14., 5., d); }\n" +
      " if (glow > .05 && dot(q - uFireAt.xy, q - uFireAt.xy) > .02) { float pane = texture(uN, q * vec2(31., 23.)).r * .7 + texture(uN, q * vec2(9., 7.) + .3).g * .6; c = mix(c, uGlow * (.18 + 1.15 * pane * pane) * mix(vec3(1.), vec3(1.05, .78, .50), smoothstep(.75, .30, pane)), smoothstep(.12, .88, glow)); } vec2 fe = (q - uFireAt.xy) * vec2(uPx.x / uPx.y, 1.); if (glow > .2 && glow < .62 && dot(fe, fe) < .02) { float e = texture(uN, q * vec2(46., 34.) + vec2(0., uT * .010)).r * .6 + texture(uN, q * 120. - uT * .02).g * .4; c += uFireC * pow(smoothstep(.40, .80, e), 1.6) * smoothstep(.22, .5, glow) * uLying; }\n" +
      // mist lies low and thickens with distance; lamps and fire light it from inside
      " float mistN = texture(uN, q * vec2(1.4, 2.4) + uFlow.xy * .7).r * .7 + texture(uN, q * vec2(3.7, 5.) - uFlow.xy * 1.1).g * .3; float low = smoothstep(-.10, .34, q.y - uLens.z + .16);\n" +
      " float mist = mix(uFog, .0014, room); float thick = uFog * (1. - room) * (.45 + 1.1 * mistN) * (.55 + .75 * low), fog = 1. - exp(-max(0., d - 2.5) * thick);" +
      " if (uRoom.x <= 0.) { vec2 e = .8 / uPx; vec4 n = vec4(far(texture(uAux, q + e).r), far(texture(uAux, q - e).r), far(texture(uAux, q + vec2(e.x, -e.y)).r), far(texture(uAux, q - vec2(e.x, -e.y)).r)); fog = max(fog, .34 * fog + .165 * dot(1. - exp(-max(vec4(0.), n - 2.5) * thick), vec4(1.))); }" + // where something near ends before the mist its edge is half in it: no dark rim
      " vec2 fd = (q0 - uFireAt.xy) * vec2(uPx.x / uPx.y, 1.); c = mix(c, uFogC, clamp(fog, 0., 1.));\n" +
      " if (solid < .999) { vec3 s = sky(q0 + (q - q0) * .0); s = mix(s, uFogC, clamp(uFog * 9. * smoothstep(-.34, .10, q0.y - uLens.z), 0., .96)); c = mix(s, c, smoothstep(.06, .94, solid)); }\n" +
      " float fr = dot(fd, fd); c += uFireC * uFireAt.z * (uFireAt.w * (exp(-fr * 70.) * .10 + exp(-fr * 12.) * .014) + (1. - exp(-min(d, 11.) * mist * (.6 + .8 * mistN))) * (exp(-fr * 11.) * .17 + exp(-fr * 3.) * .035));\n" +
      " vec2 gs = (q0 - uSunP) * vec2(uPx.x / uPx.y, 1.); c += uSunC * uSunD * exp(-length(gs) * 3.4) * .16 * (1. - room);\n" +
      " vec2 k = p - .5; c *= 1. - dot(k, k) * uDim; c *= uVeil * (1. - uMood.y * .55); c = mix(c, dot(c, vec3(.25, .55, .20)) * vec3(.74, .96, 1.30), uMood.x * .55); c = finish(c); float g = fract(52.9829189 * fract(dot(gl_FragCoord.xy + uGrain * 5.588238, vec2(.06711056, .00583715)))) - .5; o = vec4(c + g * (.012 + .010 * (1. - c)), 1.); }");
    program("stars", SHARE + "in vec4 a; uniform float uK, uPxl, uWarm; out float vA; out vec3 vC; void main() { vec2 q = a.xy; gl_Position = toWindow(q); float tw = .78 + .30 * sin(uT * (2.2 + fract(a.w * 7.) * 4.) + a.w * 40.); vA = uK * tw * clamp(pow(2.512, 1.5 - a.z * .50) * .95, .05, 3.2); gl_PointSize = clamp(uPxl * (6.4 - a.z * .70), 2.6, 12.); vC = mix(mix(vec3(.70, .82, 1.), vec3(1., .84, .64), fract(a.w * 13.) * .8), vec3(1., .46, .13), uWarm); }",
      SHARE.split("\n")[0] + "\n" + "in float vA; in vec3 vC; out vec4 o; uniform sampler2D uAux; uniform vec2 uRes, uFar; uniform float uBehind; void main() { vec2 q = uWin.xy + vec2(gl_FragCoord.x, uRes.y - gl_FragCoord.y) / uRes * uWin.zw; vec2 x = texture(uAux, q).rg; float s = uBehind > 0. ? step(uFar.x * exp2(x.r * uFar.y), uBehind) : x.g; vec2 p = gl_PointCoord * 2. - 1.; float r = dot(p, p); o = vec4(vC * vA * (exp(-r * 9.) + .06 * exp(-r * 2.4) * (1. - r)) * (1. - s), 1.); }");
    // flames from the strip; sparks; snow; smoke: each knows how far off it is and hides behind what is nearer
    var HIDE = "uniform sampler2D uAux; uniform vec2 uFar, uRes; float far(float c) { return uFar.x * exp2(c * uFar.y); }\n";
    var ATQ = "vec2 atQ() { return uWin.xy + vec2(gl_FragCoord.x, uRes.y - gl_FragCoord.y) / uRes * uWin.zw; }\n";
    program("flame", SHARE + "in vec2 a; uniform vec3 uAt; uniform vec4 uSize; out vec2 v; out float vD; void main() { v = vec2(a.x * .5 + .5, .5 - a.y * .5); float y = a.y * .5 + .5; vec3 w = uAt + vec3(a.x * .5 * uSize.x + uSize.z * y * y, 0., y * uSize.y - uSize.w * uSize.y); vD = w.y; gl_Position = toWindow(onPicture(w)); }",
      "uniform vec4 uWin; uniform float uT;\n" + HIDE + ATQ + FINISH + "in vec2 v; in float vD; out vec4 o; uniform sampler2D uS, uFront; uniform vec4 uF, uBox; uniform float uGain, uCut, uEx; void main() { vec2 c = 1. / uF.xy, s = clamp(v, .004, .996); float f0 = floor(uF.z), f1 = mod(f0 + 1., uF.w); float a = texture(uS, (vec2(mod(f0, uF.x), floor(f0 / uF.x)) + s) * c).r, b = texture(uS, (vec2(mod(f1, uF.x), floor(f1 / uF.x)) + s) * c).r; float t = mix(a * a, b * b, fract(uF.z)) * 1.4;\n" +
      " t = max(0., t - uCut * (1. - v.y)) ; float vis = 1.; vec2 fq = (atQ() - uBox.xy) / uBox.zw; if (uBox.z > 0. && fq.x > 0. && fq.x < 1. && fq.y > 0. && fq.y < 1.) vis = 1. - texture(uFront, fq).r; float e = smoothstep(.02, .30, t); vec3 k = vec3(1.55 * pow(t, 1.15), .76 * pow(t, 1.40), .36 * pow(t, 2.2)) * uGain * vis; k = finish(k); k *= k; o = vec4(k * e, clamp(t * 1.4, 0., .82) * e * vis * min(1., uGain * 1.5)); }");
    program("glow", SHARE + "uniform sampler2D uAux; uniform vec2 uFar; in vec2 a; uniform vec3 uAt; uniform float uSize; out vec2 v; void main() { v = a; vec2 q = onPicture(uAt); float d = uFar.x * exp2(textureLod(uAux, vec2(.5 + uLens.x * uAt.x / uAt.y, uLens.z - uLens.y * uAt.z / uAt.y), 0.).r * uFar.y); gl_Position = d < uAt.y * .955 - .1 ? vec4(2., 2., 0., 1.) : toWindow(q + a * uSize / uAt.y * uLens.xy); }",
      "in vec2 v; out vec4 o; uniform vec3 uC; uniform float uCore, uBreath, uT; void main() { float r = dot(v, v); vec2 f = v * vec2(uCore * 1.25, uCore); f.y -= .32; f.x += sin(uT * 7. + v.y * 9.) * .05 * max(0., f.y + .5); float w = .50 * (1. - .55 * smoothstep(-.6, 1.2, f.y)); float fl = smoothstep(1., .25, length(vec2(f.x / w, f.y * (f.y > 0. ? .82 : 1.5)))); vec3 c = uC * (exp(-r * 7.) * .34 + pow(max(0., 1. - sqrt(r)), 2.) * .17) * uBreath + mix(vec3(1., .50, .14), vec3(1., .90, .62), fl) * fl * step(.5, uCore) * min(1., uBreath * 1.4); o = vec4(c, 1.); }");
    program("sparks", SHARE + "in vec4 a; uniform vec3 uAt, uWind; uniform float uRise, uPxl; out float vA, vD; void main() { float life = 1.6 + a.w * 2.4, k = fract(uT / life + a.x), t = k * life; vec3 w = uAt + vec3((a.y - .5) * .34, (a.z - .5) * .28, .15); float up = uRise * (1.05 * t - .10 * t * t); w.z += up; w.x += uWind.x * t * .55 + sin(t * (3. + a.z * 4.) + a.y * 30.) * .10 * t + sin(t * 1.3 + a.w * 20.) * .13 * t; vD = w.y; vA = smoothstep(0., .06, k) * pow(1. - k, 1.5) * (.55 + .45 * sin(uT * 30. * a.z + a.x * 99.)); gl_Position = toWindow(onPicture(w)); gl_PointSize = clamp(uPxl * (.8 + a.w) * 7.5 / w.y, 1.3, 7.); }",
      "uniform vec4 uWin;\n" + HIDE + ATQ + "in float vA, vD; out vec4 o; uniform float uK; void main() { vec2 p = gl_PointCoord * 2. - 1.; float r = dot(p, p); o = vec4(vec3(1.6, .62, .16) * vA * uK * exp(-r * 3.) * step(vD, far(texture(uAux, atQ()).r) + .3), 1.); }");
    program("snow", SHARE + "in vec4 a; uniform vec3 uWind, uAmb, uFireAt, uFireC; uniform float uPxl, uMany, uWet; out vec4 vC; out float vD; flat out vec3 vGo; void main() { float fall = mix(.65, 1.35, a.w) * mix(1., 5.5, uWet), y = mix(1.5, 17., pow(a.y, 1.7)); vec3 w = vec3(0., y, 0.); float sp = 1.3 + y * .98, hi = 2.6 + y * .62, lo = 1.75, z = mod(a.z * (hi + lo) - uT * fall, hi + lo) - lo; float dr = uT * uWind.x * (1.1 + a.w * .8) + sin(uT * (.7 + a.w) + a.x * 40.) * .22 + (z * -.35) * uWind.x; w.x = mod(a.x * 2. * sp + dr, 2. * sp) - sp; w.z = z; vD = y;\n" +
      " vec3 f = w - uFireAt; float e = 1. / (.35 + dot(f, f)); vC = vec4(uAmb + uFireC * e, step(fract(a.x * 97.3 + a.w * 31.), uMany) * mix(.35, .92, smoothstep(1.5, 4., y)) * mix(1., .62, uWet)); gl_Position = toWindow(onPicture(w)); if (vC.a <= 0.) gl_Position = vec4(2., 2., 0., 1.); vec2 go = vec2(uWind.x * (1.1 + a.w * .8), fall); vGo = vec3(normalize(go), clamp((length(go) - .8) * .22, .0, 1.1) * smoothstep(6., 2., y)); gl_PointSize = clamp(uPxl * mix(12., 38., a.w * a.w * a.w) / y * (1. + vGo.z * .8), 1.8, 22.); }",
      "uniform vec4 uWin;\n" + HIDE + ATQ + FINISH + "in vec4 vC; in float vD; flat in vec3 vGo; out vec4 o; uniform float uWet, uEx, uVeil, uOut; void main() { vec2 p = gl_PointCoord * 2. - 1.; float along = dot(p, vGo.xy), across = (p.x * vGo.y - p.y * vGo.x) * (1. + vGo.z * 2.2), r = along * along + across * across, k = uWet > .5 ? smoothstep(.30, .05, abs(p.x)) * smoothstep(1., .2, abs(p.y)) : exp(-r * 3.4) * smoothstep(1., .55, dot(p, p)) * 1.12; float sd = far(texture(uAux, atQ()).r); if (sd < vD || sd < uOut || (uOut > 0. && vD < 4.)) discard; o = vec4(finish(vC.rgb * uEx * uVeil) * vC.a * k * uVeil, 1.); }");
    program("smoke", SHARE + "in vec2 a; in vec4 i; uniform vec3 uAt, uWind; uniform vec4 uSm; out vec2 v; out vec4 vC; out float vD; flat out vec2 vS; uniform vec3 uAmb, uFireC; void main() { vS = i.yz * 5.; float k = fract(uT * uSm.x + i.x), h = uSm.y * pow(k, .80) * (1. - uWind.y * .75); vec3 w = uAt + vec3(uWind.x * (k * k * 5.5 + k * .9) + sin(k * 7. + i.y * 20. + uT * .3) * .22 * k * (1. + uSm.z) + (i.y - .5) * .22, 0., h + (i.z - .5) * .3);\n" +
      " float s = uSm.z * mix(.30, 1.75, k) * mix(.7, 1.35, i.w), t = i.y * 6.283 + (i.z - .5) * 1.6 * k * 3.; vec2 c = vec2(cos(t), sin(t)); vec2 e = vec2(a.x * c.x - a.y * c.y, a.x * c.y + a.y * c.x); v = a * .5 + .5; vD = w.y; vec2 q = onPicture(w) + e * vec2(1., -1.) * s * .5 / w.y * uLens.xy * vec2(1., .92); gl_Position = toWindow(q); float dz = h + .25; vC = vec4(uAmb * .80 + uFireC * .30 / (.55 + dz * dz * .8), uSm.w * smoothstep(0., .13, k) * pow(1. - k, 1.3) * mix(.55, 1.25, i.w)); }",
      "uniform vec4 uWin; uniform float uT;\n" + HIDE + ATQ + FINISH + "in vec2 v; in vec4 vC; in float vD; flat in vec2 vS; out vec4 o; uniform sampler2D uN; uniform float uEx, uVeil; void main() { vec2 p = v * 2. - 1.; float r = length(p), n = texture(uN, v * .36 + vS + vec2(0., uT * .02)).r * .55 + texture(uN, v * .95 + vS * 2. - uT * .02).g * .45; float a = vC.a * smoothstep(1., .0, r + (n - .5) * .9) * smoothstep(.22, .74, n); a *= smoothstep(-.2, .9, far(texture(uAux, atQ()).r) - vD + .4); o = vec4(finish(vC.rgb * uEx * uVeil) * a, a); }");
    collectSoon();
    quad = shape([-1, -1, 1, -1, 1, 1, -1, -1, 1, 1, -1, 1], 2);
    noiseTex = tex(256, 256, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, clouds(256), gl.LINEAR, gl.REPEAT); blank = tex(1, 1, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array([255, 255, 255, 255]));
    seeds();
  }
  var ready = false, async_ = null;
  function collectSoon() { ready = false; async_ = gl.getExtension("KHR_parallel_shader_compile"); }
  function isReady() { if (ready) return true; if (async_ && !pending.every(function (o) { return gl.getProgramParameter(o.p, async_.COMPLETION_STATUS_KHR); })) return false; collect(); wire(); return ready = true; }
  function shape(data, size) { var b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(data), gl.STATIC_DRAW); return { b: b, n: data.length / size, size: size }; }
  var vaos = {};
  function wire() { // which numbers go where, once the programs are known
    function v(name, prog, list) { var a = gl.createVertexArray(); gl.bindVertexArray(a); list.forEach(function (l) { var at = gl.getAttribLocation(progs[prog].p, l[0]); if (at < 0) return; gl.bindBuffer(gl.ARRAY_BUFFER, l[1].b); gl.enableVertexAttribArray(at); gl.vertexAttribPointer(at, l[1].size, gl.FLOAT, false, 0, 0); if (l[2]) gl.vertexAttribDivisor(at, 1); }); vaos[name] = a; }
    ["lay", "add", "scene", "flame", "glow"].forEach(function (n) { v(n, n, [["a", quad]]); }); v("sparks", "sparks", [["a", bufs.sparks]]); v("snow", "snow", [["a", bufs.snow]]); v("smoke", "smoke", [["a", quad], ["i", bufs.smoke, 1]]); gl.bindVertexArray(null);
  }
  var bufs = {}, SNOW = 2600, SPARKS = 64;
  function seeds() { var i, d = []; for (i = 0; i < SNOW * 4; i++) d.push(hash(i * 1.37 + 3)); bufs.snow = shape(d, 4); d = []; for (i = 0; i < SPARKS * 4; i++) d.push(hash(i * 2.11 + 77)); bufs.sparks = shape(d, 4); d = []; for (i = 0; i < 40; i++) d.push((i * .6180339887) % 1, hash(i + 200), hash(i + 300), hash(i + 400)); bufs.smoke = shape(d, 4); }
  /** Soft noise that repeats without a seam, three kinds in one picture. */
  function clouds(n) {
    var out = new Uint8Array(n * n * 4), ch = [[4, 5, 1], [7, 4, 2], [12, 4, 3]];
    ch.forEach(function (c, k) {
      var a = new Float32Array(n * n), top = 0;
      for (var o = 0, f = c[0], g = 1; o < c[1]; o++, f *= 2, g *= .55) { top += g; var L = new Float32Array(f * f); for (var i = 0; i < f * f; i++) L[i] = hash(i + o * 971 + c[2] * 7717); for (var y = 0; y < n; y++) for (var x = 0; x < n; x++) { var u = x / n * f, v = y / n * f, x0 = Math.floor(u), y0 = Math.floor(v), s = u - x0, t = v - y0; s = s * s * (3 - 2 * s); t = t * t * (3 - 2 * t); var x1 = (x0 + 1) % f, y1 = (y0 + 1) % f; a[y * n + x] += g * ((L[y0 * f + x0] * (1 - s) + L[y0 * f + x1] * s) * (1 - t) + (L[y1 * f + x0] * (1 - s) + L[y1 * f + x1] * s) * t); } }
      for (i = 0; i < n * n; i++) out[i * 4 + k] = clamp((a[i] / top - .5) * 1.9 + .5, 0, 1) * 255;
    });
    for (var j = 0; j < n * n; j++) out[j * 4 + 3] = 255; return out;
  }

  // ---------- a place's pictures ----------
  var DYN = [["fire1", "fire2", "fire3"], ["tent", "post", "torch"]], SLOW = ["sky", "glowE", "glowW", "sunE", "sunN", "sunW", "moon", "wall", "window"];
  var strips = null; // the flames, the same everywhere
  function fetchSet(key, tag) { // the files of one state of a place, as pictures the browser keeps packed
    var dir = BASE + key.replace(".", "/") + "/" + tag + "_", names = ART.places[key].lights.concat(["c", "z", "a", "m", "f", "g"]), out = {};
    return Promise.all(names.map(function (n) { return image(dir + n + ".webp").then(function (i) { out[n] = i; }); })).then(function () { return out; });
  }
  function load(key) {
    var art = ART.places[key], pl = { key: key, art: art, set: {}, patch: {}, tex: {}, made: "", busy: null }; if (!art) return Promise.reject(new Error("no such place: " + key));
    var first = depth_(pl) === 1 ? "d" : "n", wants = [fetchSet(key, first).then(function (s) { pl.set[first] = s; })];
    if (!strips) wants.push(Promise.all(["fire", "torch"].map(function (k) { return image(BASE + k + ".webp"); })).then(function (i) { strips = { fire: i[0], torch: i[1], t: {} }; }));
    return Promise.all(wants).then(function () { return pl; });
  }
  function patches(pl) { // which pieces lie over the picture now
    var out = [], all = pl.art.patches || {}; if (depth_(pl) === 1) return out;
    var logs = Object.keys(all).filter(function (k) { return /^logs/.test(k); }); if (logs.length) { var step = world.study >= 1 ? "logs3" : world.study >= .6 ? "logs0" : world.study >= .2 ? "logs2" : "logs1"; if (all[step]) out.push(step); }
    var things = Object.keys(all).filter(function (k) { return /^day/.test(k); }).sort(); if (things.length) out.push(things[world.things % things.length]);
    (world.kit || []).forEach(function (k) { if (all["kit_" + k]) out.push("kit_" + k); }); if (all.out1) out.push(world.out ? "out1" : "out0"); if (all.wait && world.out) out.push("wait"); return out;
  }
  // how far it is snowed in: nothing, tracks filling, tracks gone, things under, all of it
  function depth_(pl) { var a = world.away; if (!pl.art.sets.d) return 0; return a < .1 ? 0 : a < .3 ? .37 : a < .55 ? .51 : a < .9 ? .82 : 1; }
  function wanted(pl) { return [depth_(pl), patches(pl).join("+")].join("|"); }
  /** Lays the state of the place together: snow, what burns, what lies about. Its pictures leave the graphics card again. */
  function compose(pl, seen) {
    var state = wanted(pl); if (pl.made === state || pl.busy) return pl.busy || Promise.resolve(); var k = +state.split("|")[0], ps = patches(pl), need = [], art = pl.art, gone = (pl.had || []).some(function (n) { return /^(kit_|wait)/.test(n) && ps.indexOf(n) < 0; }), whole = !pl.made || pl.k !== k || gone, dir = BASE + pl.key.replace(".", "/") + "/";
    if (whole && k < 1 && !pl.set.n) need.push(fetchSet(pl.key, "n").then(function (s) { pl.set.n = s; })); if (whole && k > 0 && !pl.set.d) need.push(fetchSet(pl.key, "d").then(function (s) { pl.set.d = s; })); if (whole && k > 0 && k < 1 && !pl.order) need.push(image(dir + "order.webp").then(function (i) { pl.order = i; }));
    ps.forEach(function (n) { if (!pl.patch[n]) need.push(Promise.all([image(dir + "p_" + n + "_l.webp"), image(dir + "p_" + n + "_c.webp")].concat(/^logs/.test(n) ? [image(dir + "p_" + n + "_f.webp")] : [])).then(function (i) { pl.patch[n] = i; })); });
    pl.busy = Promise.all(need).then(function () {
      if (!gl || P !== pl) { pl.busy = null; return; } if (seen && pl.made && !last_) leave(0, true);
      var W = art.sets.n.w, H = art.sets.n.h, q = Math.min(1, Math.max(.5, canvas.width * 1.32 / W)); q = q > .8 ? 1 : q > .62 ? .75 : .5; W = Math.round(W * q); H = Math.round(H * q);
      if (pl.w !== W) { if (!whole) { pl.k = -1; pl.busy = null; return compose(pl); } drop(pl); pl.w = W; pl.h = H; }
      var T = pl.tex, R8 = [gl.R8, gl.RED, gl.UNSIGNED_BYTE], C8 = [gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE], has = function (n) { return art.lights.indexOf(n) >= 0; }, slowly = SLOW.filter(has);
      slowly.forEach(function (n) { if (!T[n]) T[n] = target(W, H, R8[0], R8[1], R8[2]); }); ["a", "b", "c", "x"].forEach(function (n) { if (!T["_" + n]) T["_" + n] = target(W, H, C8[0], C8[1], C8[2]); });
      if (!T.still) T.still = half ? target(W, H, gl.RGBA16F, gl.RGBA, gl.HALF_FLOAT) : target(W, H, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE);
      gl.disable(gl.DEPTH_TEST); gl.enable(gl.BLEND); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA); gl.bindVertexArray(vaos.lay); var u = use("lay"), order = k > 0 && k < 1 ? greyTex(pl.order) : null; bind(u.uN, 1, order || noiseTex);
      function layer(to, mask, name) { // one kind of light, or colour, or mask, in all its states
        gl.bindFramebuffer(gl.FRAMEBUFFER, to.f); gl.viewport(0, 0, W, H); gl.colorMask(!!(mask & 1), !!(mask & 2), !!(mask & 4), !!(mask & 8)); gl.uniform1f(u.uCut, mask === 8 ? 1 : 0); if (mask === 8) gl.disable(gl.BLEND); else gl.enable(gl.BLEND);
        if (whole) [["n", k < 1 ? 1 : 0], ["d", k]].forEach(function (s) {
          if (!s[1] || !pl.set[s[0]]) return; var im = pl.set[s[0]][name], col = name === "c", t = col ? tex(0, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, im) : greyTex(im); bind(u.uS, 0, t);
          var hi = art.sets.n.hi[name], hd = art.sets[s[0]].hi[name]; gl.uniform1f(u.uK, hi ? Math.cbrt(hd / hi) : 1); gl.uniform1f(u.uA, s[1]); gl.uniform1f(u.uFill, s[0] === "d" && k < 1 ? 1 : 0); gl.uniform1f(u.uSoft, 0); gl.uniform1f(u.uSnow, 0); gl.uniform4f(u.uTo, 0, 0, 1, 1); gl.uniform4f(u.uFrom, 0, 0, 1, 1); gl.drawArrays(gl.TRIANGLES, 0, 6); gl.deleteTexture(t);
        });
        ps.forEach(function (n) {
          var p = art.patches[n], i = art.lights.concat(["z", "a", "g"]).indexOf(name), col = name === "c"; if (i < 0 && !col) return; var im = pl.patch[n][col ? 1 : 0], t = col ? tex(0, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, im) : p.t || (p.t = greyTex(im)); bind(u.uS, 0, t);
          gl.uniform1f(u.uK, 1); gl.uniform1f(u.uA, 1); gl.uniform1f(u.uFill, 0); gl.uniform1f(u.uSoft, Math.min(.010, (p.at[2] - p.at[0]) * .12)); gl.uniform1f(u.uSnow, k); gl.uniform4f(u.uTo, p.at[0], p.at[1], p.at[2] - p.at[0], p.at[3] - p.at[1]); if (col) gl.uniform4f(u.uFrom, 0, 0, 1, 1); else gl.uniform4f(u.uFrom, (i % 5) / 5, Math.floor(i / 5) / p.rows, 1 / 5, 1 / p.rows); gl.drawArrays(gl.TRIANGLES, 0, 6); if (col) gl.deleteTexture(t);
        });
      }
      slowly.forEach(function (n) { layer(T[n], 15, n); });
      // three lights that flicker share a picture, one in each colour: the shader writes grey, the mask picks the channel
      DYN.forEach(function (g, j) { g.forEach(function (n, i) { if (has(n)) layer(T[j ? "_b" : "_a"], 1 << i, n); }); });
      layer(T._c, 15, "c"); layer(T._x, 1, "z"); layer(T._x, 2, "a"); layer(T._x, 8, "g");
      gl.colorMask(true, true, true, true); if (whole) cloth(pl, u, W, H, k); if (order) gl.deleteTexture(order); ps.forEach(function (n) { var p = art.patches[n]; if (p.t) { gl.deleteTexture(p.t); p.t = null; } });
      gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.disable(gl.BLEND); ps.forEach(function (n) { if (pl.patch[n][2]) { if (pl.front) gl.deleteTexture(pl.front); pl.front = tex(0, 0, gl.R8, gl.RED, gl.UNSIGNED_BYTE, pl.patch[n][2]); pl.frontAt = art.patches[n].at; } }); pl.made = state; pl.had = ps; pl.flames = pl.flames.filter(function (q) { return !q.extra; }).concat(ps.filter(function (n) { return (art.lit || {})[n]; }).map(function (n) { var q = art.lit[n]; return { at: from(pl, q.at), group: q.group, kind: q.kind, size: q.size, extra: true }; })); pl.k = k; pl.lit = 0; pl.busy = null; if (k <= 0) pl.set.d = null; if (k >= 1) pl.set.n = null;
      if (gl.getError()) throw new Error("the graphics card refused the camp's pictures");
    });
    pl.busy.catch(function () { pl.busy = null; }); return pl.busy;
  }
  // canvas and flying things share one number: above a half the canvas, below it what flies
  function cloth(pl, u, W, H, k) {
    var s = pl.set.n || pl.set.d, T = pl.tex; if (!s) return; gl.bindFramebuffer(gl.FRAMEBUFFER, T._x.f); gl.viewport(0, 0, W, H); gl.uniform1f(u.uCut, 0); gl.uniform1f(u.uSnow, 0); gl.colorMask(false, false, true, false); gl.clearColor(0, 0, .5, 0); gl.clear(gl.COLOR_BUFFER_BIT); gl.enable(gl.BLEND); gl.uniform1f(u.uA, 1); gl.uniform1f(u.uFill, 0); gl.uniform1f(u.uSoft, 0); gl.uniform4f(u.uTo, 0, 0, 1, 1); gl.uniform4f(u.uFrom, 0, 0, 1, 1); gl.uniform1f(u.uK, .5);
    var a = greyTex(s.m), b = greyTex(s.f); gl.blendEquation(gl.FUNC_ADD); gl.blendFunc(gl.ONE, gl.ONE); bind(u.uS, 0, a); gl.drawArrays(gl.TRIANGLES, 0, 6); gl.blendEquation(gl.FUNC_REVERSE_SUBTRACT); bind(u.uS, 0, b); gl.drawArrays(gl.TRIANGLES, 0, 6); gl.blendEquation(gl.FUNC_ADD); gl.deleteTexture(a); gl.deleteTexture(b); gl.colorMask(true, true, true, true); gl.clearColor(0, 0, 0, 0);
  }
  function drop(pl, full) { Object.keys(pl.tex).forEach(function (n) { free(pl.tex[n]); }); pl.tex = {}; pl.made = ""; ["shadow", "front"].forEach(function (n) { if (pl[n] && full) { gl.deleteTexture(pl[n]); pl[n] = null; } }); }

  // ---------- the light now ----------
  var L = null; // sky.js: the light of the moment, and what burns in it
  var AMBER = [1, .55, .20], TALLOW = [1, .60, .27], RED = [1, .385, .095], EMBER = [1, .33, .075];
  function moment() { return world.at || new Date(); }
  function burning() { // what is lit: by the hour, the work done, and how long nobody came
    var d = L.dark, dusk = smooth(5, -4, L.sun.alt), gone = smooth(.25, .9, world.away), s = world.study, hh = hour() < 12 ? hour() + 24 : hour(), late = L.sun.alt < 0 ? smooth(23.2, 24.4, hh) * smooth(29.2, 28.2, hh) : 0, awake = Sky.hash(Math.floor((moment() - 43200000) / 86400000) + 17) > .55; // some nights whoever keeps the stores can't sleep either
    if (P && P.art.indoors) { dusk = Math.max(dusk, .75); gone *= .68; } var b = P && P.art.lamps || {}, vigil = P && P.art.vigil; // in a room some light burns by day; by the sick somebody sits up
    var o = { fire: mix(mix(.16, 1, Math.pow(clamp(s, 0, 1), .75)), .05, gone), tent: dusk * (1 - gone) * (1 - (vigil ? .35 : awake ? .5 : .92) * clamp(late, 0, 1)), post: dusk * mix(.75, 1, gone) * (s > .3 || gone > .5 ? 1 : .0), wall: dusk * (1 - gone) * (s > .6 ? 1 : .35), torch: dusk * mix(1, .0, gone), window: dusk * mix(1, .12, gone) * (1 - .6 * clamp(late, 0, 1)), dusk: smooth(5, -4, L.sun.alt), d: d, late: late };
    if (P && P.embers) o.post = mix(o.post, mix(.55, 1, s) * (1 - .9 * gone), P.art.indoors || dusk > .2 ? 1 : .7); // a brazier glows as long as somebody feeds it
    if (world.out && P && P.art.out) o[P.art.out] = 0; // they took their lantern along
    Object.keys(b).forEach(function (k) { if (o[k] != null) o[k] *= b[k]; }); return o;
  }
  function hour() { var d = moment(); return d.getHours() + d.getMinutes() / 60; }
  var burn = null, W_ = null;
  function relight(pl) { W_ = Sky.weather(world.sign, moment()); L = Sky.light(moment(), W_); burn = burning(); pl.sunX = side(pl, L.sun.az, L.sun.alt); pl.starry = null; }
  function turn_(pl, az) { return (az - pl.art.facing - (pl.art.yaw || 0) + 900) % 360 - 180; } // how far to the right of where the eye looks
  /** A point of the place, as the eye has it: x right, y away, z up. */
  function from(pl, at) { var x = at[0] - pl.art.eye[0], y = at[1] - pl.art.eye[1]; return [x * pl.cy - y * pl.sy, x * pl.sy + y * pl.cy, (at[2] || 0) - pl.art.eye[2]]; }
  function side(pl, az, alt) { var r = turn_(pl, az) * Math.PI / 180; return .5 + pl.fx * Math.tan(clamp(r, -1.35, 1.35)); }
  function slowly(pl, whole) { // what sky, sun, moon and windows give, each in its colour. whole: they go into one picture, and by day eyes used to a room are laid over all of it: a candle in there isn't daylight
    relight(pl); var own = whole && pl.art.indoors ? mix(1, pl.art.daylight || 1, L.day) : 1;
    var az = L.sun.az, e = smooth(182, 128, az), w = smooth(182, 240, az), n = 1 - Math.max(e, w), g = L.evening ? 1 : 0, wi = window_(); return { sky: L.sky, glowE: scale(L.glow, 1 - g), glowW: scale(L.glow, g), sunE: scale(L.sunl, e), sunN: scale(L.sunl, n), sunW: scale(L.sunl, w), moon: L.moonl, wall: scale(TALLOW, burn.wall * L.flame * 1.1 * (1 / own)), window: scale(AMBER, wi * L.flame * .62) };
  }
  function brim(pl, c) { return L.day / Math.max(1e-4, (pl.art.brim || 1.1 + 1.3 * (1 - L.cover) * smooth(0, 6, L.sun.alt)) * (.21 * c[0] + .72 * c[1] + .07 * c[2])); } // nothing in a room gets brighter from a window than what's outside it
  function steady(pl) { // sky, sun, moon and windows into one picture
    var T = pl.tex, u, c = slowly(pl, true), hi = pl.art.sets.n.hi; gl.bindFramebuffer(gl.FRAMEBUFFER, T.still.f); gl.viewport(0, 0, pl.w, pl.h); gl.clear(gl.COLOR_BUFFER_BIT); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE); gl.bindVertexArray(vaos.add); u = use("add");
    SLOW.forEach(function (k) { if (!T[k]) return; var q = c[k]; if (q[0] + q[1] + q[2] < 1e-4) return; bind(u.uS, 0, T[k].t); gl.uniform3f(u.uC, q[0] * hi[k], q[1] * hi[k], q[2] * hi[k]); gl.drawArrays(gl.TRIANGLES, 0, 6); });
    gl.disable(gl.BLEND); gl.bindFramebuffer(gl.FRAMEBUFFER, null); pl.lit = now; pl.key = pl.key;
  }
  function scale(c, k) { return [c[0] * k, c[1] * k, c[2] * k]; }
  var pass = { at: 9, side: 1, k: 1 }; // somebody goes by a lit window
  function window_() { return burn.window * pass.k; }
  function flick(t, s, deep) { return 1 + deep * ((wander(t * 7.3, s) - .5) * .9 + (wander(t * 14.3, s + 3) - .5) * .34 + (wander(t * 2.1, s + 5) - .5) * .8); }

  // ---------- every frame ----------
  function lens(pl) { var a = pl.art, W = a.size[0], H = a.size[1], f = W / 2 / Math.tan(a.fov * Math.PI / 360); pl.fx = f / W; pl.fy = f / H; pl.hz = 1 - a.horizon; var y = (a.yaw || 0) * Math.PI / 180; pl.cy = Math.cos(y); pl.sy = Math.sin(y);
    var c = a.flames.filter(function (q) { return q.kind === "coals"; })[0]; pl.embers = !!c && c.group === "post"; pl.fire = a.fire || (c ? { at: c.at, page: c.page, coals: true } : { at: [0, 9, 0], page: [-9, -9, 9], coals: true });
    pl.flames = a.flames.map(function (q) { return { at: from(pl, q.at), group: q.group, kind: q.kind, size: q.size }; }); }
  function windowOf(pl) { // which part of the picture shows: a little less than all of it, so that there is room to look around
    var asp = frameOf ? frameOf : canvas.width / canvas.height, pa = pl.art.size[0] / pl.art.size[1], h = Math.min(.955, .955 * pa / asp), w = h * asp / pa; if (w > .98) { h *= .98 / w; w = .98; } h /= eye.z; w /= eye.z;
    var x = eye.cx - w / 2 + (1 - w) * .5 * eye.x * (eye.z > 1.01 ? .25 : .92), y = eye.cy - h / 2 + (1 - h) * .5 * eye.y * (eye.z > 1.01 ? .25 : 1); return [clamp(x, 0, 1 - w), clamp(y, 0, 1 - h), w, h];
  }
  var frameOf = 0, win = [0, 0, 1, 1], move = [0, 0, .11];
  function share(u, pl) { gl.uniform4f(u.uWin, win[0], win[1], win[2], win[3]); gl.uniform3f(u.uLens, pl.fx, pl.fy, pl.hz); gl.uniform3f(u.uMove, move[0], move[1], move[2]); gl.uniform1f(u.uT, now % 3600); }
  function hide(u, pl) { bind(u.uAux, 2, pl.tex._x.t); gl.uniform2f(u.uFar, pl.art.near, pl.art.octaves); gl.uniform2f(u.uRes, canvas.width, canvas.height); }
  function step(dt) {
    var pl = P; if (!pl || !gl) return; var calm = world.calm, k = Math.min(1, dt * 2.6); eye.x += (eye.tx - eye.x) * k; eye.y += (eye.ty - eye.y) * k; k = Math.min(1, dt * 3.4); eye.z += (eye.tz - eye.z) * k; eye.cx += (eye.tcx - eye.cx) * k; eye.cy += (eye.tcy - eye.cy) * k;
    veil += clamp(veilTo - veil, -dt * 3.2, dt * 1.5); gust = W_ ? W_.wind * (.45 + 1.1 * wander(now * .23, 21) * wander(now * .09, 22) * 1.8) : 0; pl.sway = (pl.sway || 0) + dt * (.35 + gust * 1.6); pl.flow = (pl.flow || 0) + dt * (.0035 + gust * .012);
    pass.at -= dt; if (pass.at < 0) { pass.at = 7 + Math.random() * 26; pass.t = 0; } if (pass.t != null) { pass.t += dt; pass.k = 1 - .55 * Math.sin(clamp(pass.t / 1.5, 0, 1) * Math.PI) * (world.people && world.away < .5 ? 1 : 0); if (pass.t > 1.5) { pass.t = null; pass.k = 1; } }
    if (pl.fixed == null) { var there = world.people && world.away < .3 && burn && burn.tent > .25 && wander(now / 70 + 3, 77) > .34 ? 1 : 0; pl.someone = (pl.someone || 0) + clamp(there - (pl.someone || 0), -dt / 2.2, dt / 2.8); } // whoever keeps the stores comes and goes
    if (!pl.lit || now - pl.lit > (pass.t != null ? .06 : 1.2) || pl.lit > now) steady(pl); win = windowOf(pl); var s = calm ? 0 : 1; move = [(eye.x * .060 + Math.sin(now * .31) * .006) * s, (-eye.y * .03 + Math.sin(now * .43 + 1) * .004) * s, .115];
    // the shadow counts, and rests; at some hours, watched and not disturbed, it only stands
    var stands = world.horror === "full" && (burn.late > .3 || world.tier > 0) && performance.now() - touched > 9000 && wander(now / 40, 91) > .6; pl.film = (pl.film == null ? now : pl.film) + (stands ? 0 : dt); flared = Math.max(0, flared - dt / 3.2);
    ["cold", "dim"].forEach(function (n) { pl[n] = pl[n] == null ? world[n] : pl[n] + (world[n] - pl[n]) * Math.min(1, dt * 1.6); });
    draw(pl); if (A.moved) A.moved();
  }
  var flared = 0; // wood was just put on
  function draw(pl) {
    var T = pl.tex, hi = pl.art.sets.n.hi, u, W = canvas.width, H = canvas.height, f = pl.fire, F = f.coals ? 0 : burn.fire, Z = f.size || 1, inside = pl.art.indoors, fl = inside ? Math.max(L.flame, .52) : L.flame, ex = L.exposure * mix(1, pl.art.day || 1, L.day) * mix(1, .86, L.cover * L.day) * mix(1, 1.55, L.dark * (1 - smooth(0, .5, F))), calm = world.calm ? .35 : 1, i;
    gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, W, H); gl.disable(gl.BLEND); gl.bindVertexArray(vaos.scene); u = use("scene"); share(u, pl);
    bind(u.uStill, 0, T.still.t); bind(u.uCol, 1, T._c.t); bind(u.uAux, 2, T._x.t); bind(u.uDynA, 3, T._a.t); bind(u.uDynB, 4, T._b.t); bind(u.uN, 5, noiseTex); bind(u.uShadow, 6, pl.shadow || blank); gl.uniform2f(u.uFar, pl.art.near, pl.art.octaves);
    var g = Math.pow(F, 1.15) * fl * ex * (1 + .30 * flared), w1 = .34 * flick(now, 1, .55 * calm), w2 = .46 * flick(now, 2, .55 * calm), w3 = .46 * flick(now, 3, .7 * calm) * smooth(.15, .7, F), hot = scale(RED, g); pl.fireNow = (w1 + w2 + w3) / 1.26 * Math.pow(F, 1.15);
    gl.uniform3fv(u.uFire, [hot[0] * w1, hot[1] * w1, hot[2] * w1, hot[0] * w2, hot[1] * w2, hot[2] * w2, hot[0] * w3, hot[1] * w3, hot[2] * w3]); gl.uniform4f(u.uKa, hi.fire1 || 0, hi.fire2 || 0, hi.fire3 || 0, 0); gl.uniform4f(u.uKb, hi.tent || 0, hi.post || 0, hi.torch || 0, 0); if (f.coals) pl.fireNow = burn.post * .32 * flick(now, 2, .4 * calm); // what a brazier sounds and shines like
    var beyond = inside ? mix(.42, 2.1, L.day) : 1; gl.uniform1f(u.uOut, beyond); var fogC = scale(mix3(L.horizon, scale(L.sky, 1.35), .45), ex * beyond * mix(1, .92, W_.mist)); gl.uniform3f(u.uRoom, inside ? pl.art.wall || 7 : 0, mix(1, pl.art.daylight || 1, L.day), inside ? brim(pl, fogC) : 0); gl.uniform2f(u.uMood, pl.cold || 0, pl.dim || 0);
    var b = function (n, c, k, s, d) { var q = burn[k] * fl * ex * n * flick(now, s, d * calm); return [c[0] * q, c[1] * q, c[2] * q]; }; pl.lampNow = { tent: flick(now, 11, .10 * calm), post: flick(now, 12, .16 * calm), torch: flick(now, 13, .45 * calm), wall: flick(now, 14, .16 * calm) };
    gl.uniform3fv(u.uTent, b(1.75, TALLOW, "tent", 11, .10)); gl.uniform3fv(u.uPost, pl.embers ? b(.80, EMBER, "post", 12, .30) : b(.95, TALLOW, "post", 12, .16)); gl.uniform3fv(u.uTorch, b(.72, RED, "torch", 13, .45)); gl.uniform3fv(u.uGlow, scale([1, .52, .17], window_() * fl * ex * .95 + .004));
    var q = ex * beyond; ["Zen", "Hor", "Side"].forEach(function (n) { gl.uniform3fv(u["u" + n], scale(L[{ Zen: "zenith", Hor: "horizon", Side: "side" }[n]], q)); }); var fog = [.0022 + W_.mist * .056 + W_.snow * .006, 0], fc = scale(mix3(L.horizon, scale(L.sky, 1.35), .45), q * mix(1, .92, W_.mist)); gl.uniform1f(u.uFog, fog[0]); gl.uniform3fv(u.uFogC, fc); pl.fogC = fc;
    gl.uniform3f(u.uFlow, pl.flow, pl.flow * .13, (calm < 1 ? .25 : 1) * (.30 + gust * 2.3)); gl.uniform1f(u.uSwayT, pl.sway); gl.uniform1f(u.uEx, ex); gl.uniform1f(u.uCover, L.cover); gl.uniform1f(u.uSunX, pl.sunX); var sa = L.sun, sv = Math.abs(turn_(pl, sa.az)) < 62 && sa.alt > -1.5; gl.uniform2f(u.uSunP, side(pl, sa.az), pl.hz - pl.fy * Math.tan(sa.alt * Math.PI / 180) / Math.max(.4, Math.cos(turn_(pl, sa.az) * Math.PI / 180))); gl.uniform3fv(u.uSunC, scale(mix3([1, .55, .28], [1, .93, .80], smooth(0, 16, sa.alt)), ex)); gl.uniform1f(u.uSunD, sv ? smooth(-1.5, 3, sa.alt) * Math.pow(1 - L.cover, 1.2) : 0); gl.uniform1f(u.uVeil, veil * veil); gl.uniform1f(u.uGrain, Math.floor(now * 24) % 64); gl.uniform1f(u.uDim, .62); gl.uniform2f(u.uPx, pl.art.size[0], pl.art.size[1]); gl.uniform1f(u.uSpark, inside ? 0 : W_.name === "frost" ? 1 : W_.wet ? 0 : .45);
    gl.uniform3fv(u.uFireC, scale(RED, ex * fl * 2.4)); gl.uniform4f(u.uFireAt, f.page[0], f.page[1] - (f.coals ? 0 : .055 * Z), f.coals ? pl.fireNow * .5 : pl.fireNow * F, .55 + (inside ? 0 : W_.mist * 1.6 + W_.snow * .5)); gl.uniform1f(u.uLying, .5 + .5 * wander(now * .9, 31));
    var m = L.moon, mx = side(pl, m.az), my = pl.hz - pl.fy * Math.tan(moonHigh(m.alt) * Math.PI / 180), ml = smooth(3, 12, m.alt) * mix(.16, 1, L.dark) * (1 - .93 * L.cover) * (Math.abs(turn_(pl, m.az)) < 75 ? 1 : 0); gl.uniform2f(u.uMoonP, mx, my); gl.uniform4f(u.uMoon, .0175, m.age * TAU, 0, 0); gl.uniform1f(u.uMoonL, ml);
    var sh = pl.art.shadows && pl.art.shadows[Object.keys(pl.art.shadows)[0]], on = sh && pl.shadow && world.people ? smooth(0, 1, pl.someone || 0) : 0; if (sh) { gl.uniform4f(u.uShAt, sh.at[0], sh.at[1], sh.at[2], sh.at[3]); gl.uniform4f(u.uShF, sh.across, sh.rows, ((pl.film || 0) / sh.length * sh.frames) % sh.frames, sh.frames); } gl.uniform1f(u.uShOn, on);
    gl.drawArrays(gl.TRIANGLES, 0, 6);

    gl.enable(gl.BLEND); var px = H / 720;
    if (L.stars > .01) stars(pl, px);
    // the enemy's or the neighbours' fires, far off
    if (pl.art.lights_far && burn.dusk > .05) farFires(pl, px, ex);
    var blow = inside ? 0 : gust, wind = [blow * 1.35 * (W_.name === "snow" ? 1 : .8), W_.name === "snow" && !inside ? .55 : 0, 0], amb = mix3(scale(L.sky, 1.15), scale(L.horizon, .8), .35), at = from(pl, f.at), ground = -pl.art.eye[2]; at[2] += .02;
    // smoke, behind the flames
    gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); gl.bindVertexArray(vaos.smoke); u = use("smoke"); share(u, pl); hide(u, pl); bind(u.uN, 5, noiseTex); gl.uniform1f(u.uEx, ex); gl.uniform1f(u.uVeil, veil * veil); gl.uniform3f(u.uWind, wind[0], wind[1], 0);
    var puff = function (p, sm, c, n, off) { gl.uniform3f(u.uAt, p[0], p[1], p[2]); gl.uniform4f(u.uSm, sm[0], sm[1], sm[2], sm[3]); gl.uniform3fv(u.uAmb, amb); gl.uniform3fv(u.uFireC, c); gl.drawArraysInstanced(gl.TRIANGLES, 0, 6, n); };
    var many = slow ? 14 : 34, fs = scale(RED, fl * pl.fireNow * 1.1); if (F > .02 && !pl.art.stove) puff([at[0], at[1] + .05, at[2] + (.45 + .45 * F) * Z], inside ? [.16, 2.1, .46 + .30 * F, .20 + .16 * Math.sqrt(F)] : [.105, 7.4, .72 + .62 * F, .34 + .34 * Math.sqrt(F)], fs, inside ? 14 : many); pl.flames.forEach(function (c) { if (c.kind === "coals" && burn[c.group] > .1) puff([c.at[0], c.at[1], c.at[2] + .12], [.20, inside ? .9 : 1.6, .26, .10 * burn[c.group]], scale(EMBER, fl * .10), 8); }); (pl.art.chimneys || []).forEach(function (c) { c = from(pl, c); if (burn.window + L.day * (world.away > .5 ? 0 : 1) > .15) puff([c[0], c[1], c[2]], [.055, 7.5, 1.7, .52], [0, 0, 0], many); });
    if (F > .45 && pl.art.pot) { var o = from(pl, pl.art.pot); puff(o, [.30, .85, .32, .16 * F], scale(fs, .25), 10); }
    // flames
    if (F > .03) {
      gl.bindVertexArray(vaos.flame); u = use("flame"); share(u, pl); hide(u, pl); var S = ART.flames.fire; bind(u.uS, 7, strip("fire")); bind(u.uFront, 6, pl.front || blankDark()); var fb = pl.frontAt || [0, 0, 0, 0]; gl.uniform4f(u.uBox, fb[0], fb[1], fb[2] - fb[0], fb[3] - fb[1]); gl.uniform1f(u.uGain, (.55 + .75 * fl) * veil * veil * Math.exp(-Math.max(0, at[1] - 2.5) * fog[0] * .85)); var big = mix(.42, 1.72, smooth(.05, 1, F)) * Z, frame = (now * 21) % S.frames; gl.uniform4f(u.uF, S.across, S.rows, frame, S.frames); gl.uniform3f(u.uAt, at[0], at[1] + .02, at[2]); gl.uniform4f(u.uSize, big * S.ratio * mix(1.25, 1, F), big, wind[0] * .30 * big, .075); gl.uniform1f(u.uCut, mix(.75, .0, smooth(.08, .5, F))); gl.drawArrays(gl.TRIANGLES, 0, 6);
      if (!slow && F > .3) { gl.uniform4f(u.uF, S.across, S.rows, (now * 19 + 30) % S.frames, S.frames); gl.uniform3f(u.uAt, at[0] + .05, at[1] + .20, at[2]); gl.uniform4f(u.uSize, -big * S.ratio * .86, big * .86, wind[0] * .3 * big, .06); gl.drawArrays(gl.TRIANGLES, 0, 6); }
    }
    if (burn.torch > .02) { gl.bindVertexArray(vaos.flame); u = use("flame"); share(u, pl); hide(u, pl); S = ART.flames.torch; bind(u.uS, 7, strip("torch")); gl.uniform4f(u.uBox, 0, 0, 0, 0); gl.uniform1f(u.uGain, 1.2 * burn.torch * veil * veil); gl.uniform1f(u.uCut, 0); pl.flames.forEach(function (c, i) { if (c.kind !== "torch") return; gl.uniform4f(u.uF, S.across, S.rows, (now * 22 + i * 17) % S.frames, S.frames); gl.uniform3f(u.uAt, c.at[0], c.at[1] - .05, c.at[2] - .10); gl.uniform4f(u.uSize, .62 * S.ratio * (i % 2 ? -1 : 1), .62, wind[0] * .22, .06); gl.drawArrays(gl.TRIANGLES, 0, 6); }); }
    // small flames and the shine round every light
    gl.blendFunc(gl.ONE, gl.ONE); gl.bindVertexArray(vaos.glow); u = use("glow"); share(u, pl); hide(u, pl); var haze = inside ? 0 : W_.mist, flakes = inside ? 0 : W_.snow; pl.flames.forEach(function (c) {
      var k = burn[c.group], open = c.kind !== "candle"; if (!k || k < .02 || (c.group === "tent" && !inside)) return; // a lantern behind canvas isn't seen itself
      k = Math.min(1, k / ((pl.art.lamps || {})[c.group] || 1));
      var b = k * (pl.lampNow[c.group] || 1), z = c.kind === "torch" ? 1.5 : c.kind === "coals" ? .85 : .62; gl.uniform3f(u.uAt, c.at[0], c.at[1], c.at[2]); gl.uniform1f(u.uSize, z * (1 + haze * .9)); gl.uniform1f(u.uCore, open ? 0 : z / (c.size * 1.25) * (1 + haze * .9)); gl.uniform1f(u.uBreath, b * veil * veil);
      gl.uniform3fv(u.uC, scale(c.kind === "torch" ? [1, .47, .14] : open ? EMBER : TALLOW, (c.kind === "torch" ? .34 : open ? .22 : .55) * fl * (.55 + haze * 1.1 + flakes * .4))); gl.drawArrays(gl.TRIANGLES, 0, 6); });
    if (F > (flared ? .08 : .3) && !world.calm && !pl.art.stove) { gl.bindVertexArray(vaos.sparks); u = use("sparks"); share(u, pl); hide(u, pl); gl.uniform3f(u.uAt, at[0], at[1], at[2] + .15); gl.uniform3f(u.uWind, wind[0], 0, 0); gl.uniform1f(u.uRise, .9 + .5 * F + .9 * flared); gl.uniform1f(u.uPxl, px * 2.1); gl.uniform1f(u.uK, fl * veil * Math.max(smooth(.3, 1, F), flared)); gl.drawArrays(gl.POINTS, 0, Math.min(SPARKS, Math.round(SPARKS * (F * .7 + flared)))); }
    var fall = W_.wet ? .75 : W_.snow; if (fall > .02) { gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_COLOR); gl.bindVertexArray(vaos.snow); u = use("snow"); share(u, pl); hide(u, pl); gl.uniform3f(u.uWind, W_.name === "white" ? 5.5 + gust * 3 : gust * 2.1, 0, 0); gl.uniform3fv(u.uAmb, scale(amb, W_.wet ? .7 : 1.05)); gl.uniform3f(u.uFireAt, at[0], at[1], at[2] + .6); gl.uniform3fv(u.uFireC, scale(RED, fl * pl.fireNow * 1.5)); gl.uniform1f(u.uPxl, px * 1.0); gl.uniform1f(u.uOut, inside ? pl.art.wall || 7 : 0); gl.uniform1f(u.uMany, clamp(fall * .80, 0, 1)); gl.uniform1f(u.uWet, W_.wet ? 1 : 0); gl.uniform1f(u.uEx, ex); gl.uniform1f(u.uVeil, veil * veil); gl.drawArrays(gl.POINTS, 0, slow ? SNOW / 2 : SNOW); }
    gl.disable(gl.BLEND); gl.bindVertexArray(null);
  }
  function moonHigh(a) { return 7 + 13.5 * (1 - Math.exp(-Math.max(0, a - 3) / 26)); } // let down, like the stars, to where a yard can see it
  function mix3(a, b, t) { return [mix(a[0], b[0], t), mix(a[1], b[1], t), mix(a[2], b[2], t)]; }
  function strip(k) { return strips.t[k] || (strips.t[k] = tex(0, 0, gl.R8, gl.RED, gl.UNSIGNED_BYTE, strips[k])); }
  var starBuf = null, starVao = null, farVao = null;
  function points(prog, data) { var b = shape(data, 4), a = gl.createVertexArray(); gl.bindVertexArray(a); gl.bindBuffer(gl.ARRAY_BUFFER, b.b); var at = gl.getAttribLocation(progs[prog].p, "a"); gl.enableVertexAttribArray(at); gl.vertexAttribPointer(at, 4, gl.FLOAT, false, 0, 0); return { v: a, b: b.b, n: b.n }; }
  function stars(pl, px) {
    if (!pl.starry) { // the real ones where they stand now, the faint ones made up; all let down a little, so that a walled yard has a sky
      if (starBuf) { gl.deleteBuffer(starBuf.b); gl.deleteVertexArray(starBuf.v); } var d = [], put = function (az, alt, mag, s) { var r = turn_(pl, az) * Math.PI / 180, a = (alt - 26) * Math.PI / 180; if (Math.abs(r) > 1.1 || a < -.05) return; d.push(.5 + pl.fx * Math.tan(r), pl.hz - pl.fy * Math.tan(a) / Math.cos(r), mag, s); };
      Sky.stars(moment()).forEach(function (s, i) { put(s.az, s.alt, s.mag, hash(i)); }); var turn = Sky.stars ? (moment().getTime() / 86400000 * 366.2422 / 365.2422 * 360) % 360 : 0; for (var i = 0; i < 620; i++) put((hash(i * 3.3) * 360 + turn) % 360, 24 + 40 * hash(i * 5.7 + 9), 3.6 + 1.9 * Math.pow(hash(i * 7.1), .6), hash(i + 400)); starBuf = points("stars", d); pl.starry = true;
    }
    gl.blendFunc(gl.ONE, gl.ONE); gl.bindVertexArray(starBuf.v); var u = use("stars"); share(u, pl); bind(u.uAux, 2, pl.tex._x.t); gl.uniform2f(u.uRes, canvas.width, canvas.height); gl.uniform1f(u.uBehind, 0); gl.uniform1f(u.uWarm, 0); gl.uniform1f(u.uK, L.stars * veil * 1.6); gl.uniform1f(u.uPxl, px); gl.drawArrays(gl.POINTS, 0, starBuf.n);
  }
  function farFires(pl, px, ex) { // small and still; a few go out towards morning
    if (!pl.farV) { var d = []; pl.art.lights_far.forEach(function (q, i) { d.push(q[0], q[1], q[2] || 0, hash(i * 3 + 5)); }); pl.farV = points("stars", d); }
    gl.blendFunc(gl.ONE, gl.ONE); gl.bindVertexArray(pl.farV.v); var u = use("stars"); share(u, pl); bind(u.uAux, 2, pl.tex._x.t); gl.uniform1f(u.uBehind, 40); gl.uniform2f(u.uFar, pl.art.near, pl.art.octaves); gl.uniform2f(u.uRes, canvas.width, canvas.height); gl.uniform1f(u.uK, burn.dusk * mix(.12, 1, L.dark) * veil * (1 - .96 * clamp(W_.mist * .9 + W_.snow * .45, 0, 1))); gl.uniform1f(u.uWarm, 1); gl.uniform1f(u.uPxl, px * .95); gl.drawArrays(gl.POINTS, 0, pl.farV.n);
  }
  var dark_ = null; function blankDark() { return dark_ || (dark_ = tex(1, 1, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array([0, 0, 0, 0]))); }

  // ---------- the loop ----------
  var raf = 0, last = 0, touched = 0, drawn = 0, scale_ = 1, ft = [], measured = 0, tried = null, slow = false, hold = false, fps = 0, held = 0, last_ = null, playing = false, way = null; // playing: between show() and stop(); nothing draws outside of it, whatever is still loading
  function size() { var host = canvas.parentNode, w0 = (host && host.clientWidth) || innerWidth, h0 = (host && host.clientHeight) || innerHeight, r = Math.min(window.devicePixelRatio || 1, Math.sqrt(2.1e6 / (w0 * h0))) * scale_, w = Math.max(320, Math.round(w0 * r)), h = Math.max(180, Math.round(h0 * r)); if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; } }
  function meter(ms) { // a slow machine gets a coarser picture instead of a stutter
    fps = fps ? fps * .95 + .05 * ms : ms; ft.push(ms); if (ft.length < 50) return; var mid = ft.sort(function (a, b) { return a - b; })[25]; ft = []; measured++; if (measured < 2 || measured === Infinity) return;
    if (tried && mid > tried.mid * .93) { scale_ = tried.scale; tried = null; slow = mid > 40; measured = Infinity; return; } tried = null; if (mid > 21 && scale_ > .5) { tried = { mid: mid, scale: scale_ }; scale_ = Math.max(.5, scale_ * .84); } else if (mid > 40) slow = true;
  }
  function frame(t) {
    raf = 0; if (hold || !P || !gl) return; raf = requestAnimationFrame(frame); if (window.Stage && Stage.resting && !Stage.resting()) { last = t; return; }
    var ms = last ? t - last : 16; last = t; if (document.visibilityState !== "visible") return; if (ms < 400) meter(ms); // left alone, it takes it easier
    // after 20 seconds 30 pictures a second, after four minutes 15
    var idle = t - touched, rest = idle > 20000 && !last_ && t - drawn < (idle > 240000 ? 62 : 30); now += Math.min(.05, ms / 1000); if (rest) { held += ms / 1000; return; } var dt = Math.min(.07, ms / 1000 + held); held = 0; drawn = t; size(); var want = wanted(P); if (want !== P.want) { P.want = want; P.wantAt = t; } if (P.made !== want && !P.busy && t - P.wantAt > 140 && !(P.bad === want && t - P.badAt < 30000)) { var pl = P; compose(pl, veil > .9).catch(function (e) { pl.bad = want; pl.badAt = t; broken(e); }); } if (P.made) step(dt);
  }
  window.addEventListener("resize", function () { if (dead && plain) plain.lay(); });
  function start() { if (!raf && !hold && playing && P && gl) { last = 0; raf = requestAnimationFrame(frame); } }
  function stop() { playing = false; asked++; if (raf) cancelAnimationFrame(raf); raf = 0; if (plain) plain.stop(); if (last_) { last_.remove(); last_ = null; } }
  function broken(e) { if (A.report && e) A.report(e); if (gl && gl.isContextLost && gl.isContextLost()) return; }

  // ---------- what the game calls ----------
  function begin(host) {
    if (canvas) { if (canvas.parentNode !== host) host.insertBefore(canvas, host.firstChild); return !!gl; } if (dead) return false;
    canvas = document.createElement("canvas"); canvas.className = "pl-view"; canvas.setAttribute("aria-hidden", "true"); host.insertBefore(canvas, host.firstChild);
    try { gl = canvas.getContext("webgl2", { antialias: false, alpha: false, powerPreference: "default" }); if (gl) build(); } catch (e) { gl = null; if (A.report) A.report(e); }
    if (!gl) { dead = true; canvas.remove(); canvas = null; return false; }
    var mine = canvas; canvas.addEventListener("webglcontextlost", function (e) { if (canvas !== mine) return; e.preventDefault(); lost(); }); return true;
  }
  var losses = 0;
  /** The graphics card let go: what is on the screen is loaded again where it stands now; anything else when it is next shown. */
  function lost() { var host = canvas.parentNode, live = playing && way && host && host.isConnected; gl = null; P = null; canvas.remove(); canvas = null; strips && (strips.t = {}); starBuf = null; dark_ = null; vaos = {}; if (++losses > 2) { dead = true; if (A.lost) A.lost(); return; } if (live) show(host, way.key, { lean: way.lean, cut: true }).catch(broken); }
  var asked = 0;
  /** Shows a place. o.side: -1 or 1, which way one walks there; o.world, o.lean ([x, y], z): how it is when it comes up; o.fresh: out of the dark, not over from the last one. */
  function show(host, key, o) {
    o = o || {}; playing = true; way = { key: key, lean: o.lean || null }; if (dead || !begin(host)) return plainly(host, key, o); touched = performance.now(); var mine = ++asked, old = P, put = function () { if (o.world) set(o.world); if (o.lean) jump(o.lean[0], o.lean[1]); else jump(null); };
    if (old && old.key === key) { if (o.cut || o.lean || o.world) { if (!o.fresh && veil > .5) leave(0, true); put(); }  if (o.fresh) veil = 0; veilTo = 1; if (old.made) { size(); steady(old); step(0); } start(); return Promise.resolve(true); }
    return load(key).then(function (pl) {
      if (mine !== asked || !gl) return false; lens(pl);
      return waitFor(isReady, mine).then(function () { if (mine !== asked || !gl) return false; if (old && P === old && old.made && !o.fresh) { leave(o.side || 0); veil = 1; } else veil = 0; if (P) drop(P, true); P = pl; put(); size(); relight(pl); return Promise.all([compose(pl), shade(pl)]); }).then(function (r) { if (r === false || mine !== asked) return false; veilTo = 1; now = now || 1; step(0); arrive(); start(); return true; });
    });
  }
  /** No graphics card to speak of: the same picture from the processor (still.js). */
  var plain = null;
  function plainly(host, key, o) {
    if (!window.Still || broke) return Promise.resolve(false); var mine = ++asked, mineIs = plain && plain.canvas; if (P && P.key === key && mineIs && mineIs.parentNode !== host) { var top_ = mineIs.nextSibling; if (top_) host.insertBefore(top_, host.firstChild); host.insertBefore(mineIs, host.firstChild); } // the old view is gone from the page: its picture moves into the new one before anything is measured
    if (o.world) Object.keys(o.world).forEach(function (k) { world[k] = o.world[k]; }); if (o.lean) jump(o.lean[0], o.lean[1]); else jump(null);
    plain = plain || Still({ flames: function () { return { im: strips, art: ART.flames }; }, moved: function () { if (A.moved) A.moved(); }, window: function (pl, h) { frameOf = h ? h.clientWidth / Math.max(1, h.clientHeight) : 16 / 9; eye.x = eye.y = 0; return win = windowOf(pl); },
      now: function () { var a = scale(L.sky, 260), q = Math.max(a[0], a[1], a[2], 1); return { burn: burn, snow: W_.snow, wet: W_.wet, gust: W_.wind, flake: a.map(function (v) { return clamp(v / q * 190 + 40, 60, 240); }) }; },
      light: function (pl) {
        var c = slowly(pl), F = pl.fire.coals ? 0 : burn.fire, inside = pl.art.indoors, beyond = inside ? mix(.42, 2.1, L.day) : 1, fl = inside ? Math.max(L.flame, .52) : L.flame, ex = L.exposure * mix(1, pl.art.day || 1, L.day) * mix(1, .86, L.cover * L.day) * mix(1, 1.55, L.dark * (1 - smooth(0, .5, F))) * (1 - world.dim * .55), day = inside ? mix(1, pl.art.daylight || 1, L.day) : 1, g = Math.pow(F, 1.15) * fl * ex, by = {};
        Object.keys(c).forEach(function (k) { by[k] = scale(c[k], ex * (k === "wall" || k === "window" ? 1 : day)); }); by.fire1 = scale(RED, g * .34); by.fire2 = scale(RED, g * .46); by.fire3 = scale(RED, g * .46 * smooth(.15, .7, F)); by.tent = scale(TALLOW, 1.75 * burn.tent * fl * ex); by.post = scale(pl.embers ? EMBER : TALLOW, .9 * burn.post * fl * ex); by.torch = scale(RED, .72 * burn.torch * fl * ex); pl.fireNow = pl.fire.coals ? burn.post * .32 : Math.pow(F, 1.15); gust = W_.wind;
        return { by: by, beyond: beyond, zen: scale(L.zenith, ex * beyond), hor: scale(L.horizon, ex * beyond), fog: .0022 + W_.mist * .056 + W_.snow * .006, fogC: scale(mix3(L.horizon, scale(L.sky, 1.35), .45), ex * beyond * mix(1, .92, W_.mist)), room: inside ? pl.art.wall || 7 : 2.5, brim: inside ? .7 * brim(pl, scale(mix3(L.horizon, scale(L.sky, 1.35), .45), ex * beyond)) : 0 };
      } });
    if (P && P.key === key && plain.canvas) { if (wanted(P) !== P.laid) return dress(P, host).then(function () { return true; }); plain._draw(); plain.start(); return Promise.resolve(true); }
    return load(key).then(function (pl) { if (mine !== asked) return false; lens(pl); P = pl; return dress(pl, host).then(function () { return true; }); }).catch(function (e) { broke = true; broken(e); return false; });
  }
  /** The same picture with what stands there today: whole or snowed in, and the pieces over it. */
  function dress(pl, host) {
    var d = depth_(pl) >= .8 && pl.art.sets.d ? "d" : "n", ps = d === "d" ? [] : patches(pl), dir = BASE + pl.key.replace(".", "/") + "/", mine = pl.laid = wanted(pl);
    return Promise.all([pl.set[d] ? null : fetchSet(pl.key, d).then(function (s) { pl.set[d] = s; })].concat(ps.map(function (n) { return pl.patch[n] || Promise.all([image(dir + "p_" + n + "_l.webp"), image(dir + "p_" + n + "_c.webp")]).then(function (i) { pl.patch[n] = i; }); }))).then(function () {
      if (P !== pl || !playing || pl.laid !== mine) return; relight(pl); plain.show(host, pl, d, ps.map(function (n) { return { p: pl.art.patches[n], im: pl.patch[n] }; })); });
  }
  var broke = false;
  /** The place one leaves stays as a picture until the next one is there, and then goes over into it. */
  function leave(side, soon) {
    if (!P || !P.made || !canvas.parentNode) return; if (last_) last_.remove(); last_ = document.createElement("canvas"); last_.className = "pl-last"; last_.width = Math.min(1280, canvas.width); last_.height = Math.round(last_.width * canvas.height / canvas.width); last_.dataset.side = side; draw(P); last_.getContext("2d").drawImage(canvas, 0, 0, last_.width, last_.height); canvas.parentNode.insertBefore(last_, canvas.nextSibling); if (soon) requestAnimationFrame(arrive);
  }
  function arrive() { var l = last_; if (!l) return; requestAnimationFrame(function () { l.classList.add("gone"); if (l.dataset.side !== "0" && !world.calm) l.style.transform = "translateX(" + -l.dataset.side * 5 + "%)"; setTimeout(function () { l.remove(); if (last_ === l) last_ = null; }, 900); }); }
  function waitFor(f, mine) { return new Promise(function (ok) { (function look() { if (mine !== asked || f()) ok(); else setTimeout(look, 16); })(); }); }
  function shade(pl) { // what stands in front of the fire, and whoever may stand behind the canvas
    var dir = BASE + pl.key.replace(".", "/") + "/", s = pl.art.shadows, all = [], grey = function (i) { return tex(0, 0, gl.R8, gl.RED, gl.UNSIGNED_BYTE, i); };
    if (pl.art.fire && pl.art.fire.box) all.push(image(dir + "front.webp").then(function (i) { if (gl && P === pl && !pl.front) { pl.front = grey(i); pl.frontAt = pl.art.fire.box; } }));
    if (s) all.push(image(dir + "s_" + Object.keys(s)[0] + ".webp").then(function (i) { if (gl && P === pl) pl.shadow = grey(i); }));
    return Promise.all(all).catch(broken);
  }
  function set(w) { Object.keys(w).forEach(function (k) { world[k] = w[k]; }); if (P && gl) { relight(P); P.lit = 0; } else if (P && plain) { relight(P); var on_ = plain.canvas && plain.canvas.parentNode; if (on_ && playing && P.laid && wanted(P) !== P.laid) dress(P, on_).catch(broken); else plain.again(); } }
  function look(x, y) { touched = performance.now(); eye.tx = clamp(x, -1, 1); eye.ty = clamp(y, -1, 1); }
  function jump(at, z) { lean(at, z); eye.z = eye.tz; eye.cx = eye.tcx; eye.cy = eye.tcy; }
  function lean(at, z) { touched = performance.now(); if (!at) { eye.tz = 1; eye.tcx = eye.tcy = .5; } else { eye.tz = z || 2; eye.tcx = at[0]; eye.tcy = at[1]; } if (dead && plain && P) { eye.z = eye.tz; eye.cx = eye.tcx; eye.cy = eye.tcy; plain.lay(); } }
  function at(x, y) { return [win[0] + x * win[2], win[1] + y * win[3]]; }
  /** Where a point of the picture is in the window now, 0..1. */
  function where(q) { return [(q[0] - win[0]) / win[2], (q[1] - win[1]) / win[3]]; }

  window.Place = {
    init: function (app) { A = app || {}; }, show: show, set: set, look: look, lean: lean, jump: jump, flare: function () { flared = 1; }, where: where, at: at, start: start, stop: stop, veil: function (v) { veilTo = v; }, has: function (key) { return !!(key && ART.places[key] && ART.places[key].sets && ART.places[key].sets.n); }, art: function (key) { return ART.places[key]; },
    get world() { return world; }, get light() { return L; }, get burn() { return burn; }, get weather() { return W_; }, get gust() { return gust; }, get key() { return P && P.key; }, get dead() { return broke || (dead && !window.Still); }, get plain() { return dead && !broke; }, get fire() { return P ? P.fireNow || 0 : 0; },
    meter: function () { return { ms: fps, scale: scale_, slow: slow, w: canvas ? canvas.width : 0, h: canvas ? canvas.height : 0 }; },
    _look: { get gl() { return gl; }, get P() { return P; }, get canvas() { return canvas; }, eye: eye, hold: function (h) { hold = h; if (!h) start(); }, step: function (dt, n) { size(); for (var i = 0; i < (n || 1); i++) { now += dt; step(dt); } if (gl) gl.finish(); }, time: function (t) { now = t; }, compose: function () { return P ? compose(P) : null; }, someone: function (v) { if (P) { P.someone = v; P.fixed = true; } }, set veil(v) { veil = v; }, isReady: isReady }
  };
})();
