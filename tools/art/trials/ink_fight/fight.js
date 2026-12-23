/* A trial fight in ink: a dark figure, two eyes, one scarf. Three blows, three strokes of one character.
   Everything is drawn live from joints and curves; the scarf and the coat are simulated. */
(function () {
'use strict';
const W = 1280, H = 720, GY = 596, D2R = Math.PI / 180;
const INK = '#16110f', WINE = '#8c1f2f', WINE_D = '#4e0f1c', WINE_L = '#b93a45', EYE = '#8df0a8';
const Q = .84, CX = 800, CY = 382;                       // where the character is written
const B = 0.5;                                  // one beat
const T = { open: 0.9, foe: 1.5, coil: 2.0, s1: 2.5, s2: 3.0, s3: 3.5, flick: 4.5, end: 7.2 };

// ---------- small tools ----------
function rnd(seed) { let a = seed | 0; return () => { a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
const clamp = (x, a, b) => x < a ? a : x > b ? b : x, lerp = (a, b, t) => a + (b - a) * t;
const seg = (t, a, b) => clamp((t - a) / (b - a), 0, 1), smooth = t => t * t * (3 - 2 * t);
const ease = { lin: t => t, io: smooth, out: t => 1 - Math.pow(1 - t, 3), xout: t => 1 - Math.pow(1 - t, 6), in: t => t * t * t, snap: t => t < .5 ? 16 * t ** 5 : 1 - Math.pow(-2 * t + 2, 5) / 2, back: t => { const c = 1.9; return 1 + (c + 1) * Math.pow(t - 1, 3) + c * Math.pow(t - 1, 2); } };
const noise1 = (() => { const r = rnd(5), v = Array.from({ length: 512 }, () => r() * 2 - 1); return x => { const i = Math.floor(x), f = smooth(x - i); return lerp(v[i & 511], v[(i + 1) & 511], f); }; })();
const layer = (w, h) => { const c = document.createElement('canvas'); c.width = w; c.height = h; return c; };

// ---------- shapes with a living edge ----------
let boil = 0;                                   // the edge is redrawn a few times a second, like a hand-inked film
function trace(c, P, closed = true, amp = 0, fr = 7.3) {  // a smooth line through points; [x, y, 1] is a corner
  const n = P.length, q = amp ? P.map((p, i) => [p[0] + noise1(i * fr + boil * 31.7) * amp, p[1] + noise1(i * fr * .7 + 90 + boil * 17.9) * amp, p[2]]) : P;
  c.moveTo(q[0][0], q[0][1]);
  for (let i = 0; i < (closed ? n : n - 1); i++) {
    const a = q[(i - 1 + n) % n], b = q[i], d = q[(i + 1) % n], e = q[(i + 2) % n], k = 1 / 6;
    const s1 = b[2] || (!closed && i === 0) ? 0 : 1, s2 = d[2] || (!closed && i === n - 2) ? 0 : 1;
    c.bezierCurveTo(b[0] + (d[0] - a[0]) * k * s1, b[1] + (d[1] - a[1]) * k * s1, d[0] - (e[0] - b[0]) * k * s2, d[1] - (e[1] - b[1]) * k * s2, d[0], d[1]);
  }
  if (closed) c.closePath();
}
function shape(c, P, fill, amp = 0, fr) { c.beginPath(); trace(c, P, true, amp, fr); c.fillStyle = fill; c.fill(); }
function ribbon(L, w) {                         // outline of a line with a half width at each point
  const A = [], Z = [], n = L.length;
  for (let i = 0; i < n; i++) {
    const a = L[Math.max(0, i - 1)], b = L[Math.min(n - 1, i + 1)], dx = b[0] - a[0], dy = b[1] - a[1], d = Math.hypot(dx, dy) || 1, h = w(i / (n - 1));
    A.push([L[i][0] - dy / d * h, L[i][1] + dx / d * h]); Z.push([L[i][0] + dy / d * h, L[i][1] - dx / d * h]);
  }
  return A.concat(Z.reverse());
}
function bone(a, b, wa, wb, bulge = 0) {        // a limb between two joints, a little fuller on one side
  const dx = b[0] - a[0], dy = b[1] - a[1], d = Math.hypot(dx, dy) || 1, nx = -dy / d, ny = dx / d, m = .38, wm = lerp(wa, wb, m);
  const M = [a[0] + dx * m, a[1] + dy * m];
  return [[a[0] + nx * wa, a[1] + ny * wa], [M[0] + nx * (wm + bulge), M[1] + ny * (wm + bulge)], [b[0] + nx * wb, b[1] + ny * wb], [b[0] + dx / d * wb, b[1] + dy / d * wb], [b[0] - nx * wb, b[1] - ny * wb], [M[0] - nx * (wm + Math.max(0, -bulge)), M[1] - ny * (wm + Math.max(0, -bulge))], [a[0] - nx * wa, a[1] - ny * wa], [a[0] - dx / d * wa, a[1] - dy / d * wa]];
}

// ---------- cloth: chains of points that remember where they were ----------
function chain(n, len) { return { n, len, p: Array.from({ length: n }, () => [0, 0]), q: Array.from({ length: n }, () => [0, 0]), ready: false }; }
function pull(ch, anchor, dir, dt, o) {
  if (!ch.ready) { ch.p.forEach((p, i) => { p[0] = anchor[0] + dir[0] * ch.len * i; p[1] = anchor[1] + dir[1] * ch.len * i; ch.q[i] = p.slice(); }); ch.ready = true; }
  const t = sim.t;
  for (let i = 1; i < ch.n; i++) {
    const p = ch.p[i], q = ch.q[i], vx = (p[0] - q[0]) * o.keep, vy = (p[1] - q[1]) * o.keep, s = i / ch.n;
    const g = noise1(t * 1.7 + i * .16 + o.seed) * .6 + noise1(t * 4.1 - i * .33 + o.seed * 3) * .5;
    const wx = o.wind * (1 + .35 * noise1(t * .8 + o.seed)), wy = g * o.flap;
    q[0] = p[0]; q[1] = p[1];
    p[0] += vx + wx * dt * dt; p[1] += vy + (o.fall + wy * (.3 + s)) * dt * dt;
  }
  ch.p[0] = anchor.slice(); ch.q[0] = anchor.slice();
  for (let k = 0; k < 10; k++) for (let i = 1; i < ch.n; i++) {
    const a = ch.p[i - 1], b = ch.p[i], dx = b[0] - a[0], dy = b[1] - a[1], d = Math.hypot(dx, dy) || 1e-6, e = (d - ch.len) / d;
    if (i === 1) { b[0] -= dx * e; b[1] -= dy * e; } else { a[0] += dx * e * .45; a[1] += dy * e * .45; b[0] -= dx * e * .55; b[1] -= dy * e * .55; }
    if (b[1] > GY - 2) b[1] = GY - 2;
  }
  if (o.stiff) for (let i = 1; i < 5; i++) { const a = ch.p[i], w = o.stiff / (i * .8 + .2); a[0] = lerp(a[0], anchor[0] + dir[0] * ch.len * i, w); a[1] = lerp(a[1], anchor[1] + dir[1] * ch.len * i, w); }
}

// ---------- the clerk's joints ----------
// Angles in degrees: 0 hangs down, 90 points the way he faces, 180 is straight up.
const POSE = {
  stand: { lean: 3, head: 2, lN: [13, 9], lF: [-13, 5], aN: [-16, 26], aF: [8, 22], br: -38 },
  wait: { lean: 6, head: -2, lN: [18, 16], lF: [-16, 8], aN: [-26, 30], aF: [12, 30], br: -52 },
  coil: { lean: 46, head: -30, lN: [74, 98], lF: [-34, 52], aN: [-78, 26], aF: [62, 74], br: -104 },
  dash: { lean: 56, head: -42, lN: [84, 34], lF: [-70, 12], aN: [122, 4], aF: [-66, 24], br: 112 },
  skid: { lean: 24, head: -10, lN: [58, 34], lF: [-34, 66], aN: [112, 14], aF: [-62, 30], br: 128 },
  spring: { lean: 40, head: -34, lN: [80, 116], lF: [-10, 74], aN: [-30, 50], aF: [40, 60], br: -70 },
  high: { lean: -14, head: 26, lN: [64, 104], lF: [-6, 62], aN: [176, 34], aF: [120, 30], br: 238 },
  cleave: { lean: 58, head: -22, lN: [58, 92], lF: [-36, 30], aN: [58, 4], aF: [-40, 50], br: 48 },
  land: { lean: 50, head: -26, lN: [82, 124], lF: [-52, 44], aN: [22, 6], aF: [-64, 30], br: -14 },
  coil2: { lean: 42, head: -30, lN: [70, 96], lF: [-44, 40], aN: [150, 60], aF: [56, 60], br: 226 },
  through: { lean: 56, head: -36, lN: [86, 40], lF: [-72, 14], aN: [70, 4], aF: [-80, 20], br: 62 },
  rest: { lean: 30, head: -20, lN: [80, 106], lF: [-62, 16], aN: [64, 8], aF: [-58, 26], br: 74 },
  flick: { lean: 18, head: -8, lN: [58, 74], lF: [-46, 16], aN: [-34, 10], aF: [20, 40], br: -58 },
  after: { lean: 1, head: 4, lN: [10, 6], lF: [-15, 5], aN: [-14, 18], aF: [6, 16], br: -30 },
};
const L = 270, R0 = 1072;
const KEYS = [ // time, pose, x, height off the ground, facing, how it gets here
  [0, 'stand', L, 0, 1, 'lin'], [T.foe, 'stand', L, 0, 1, 'lin'], [T.foe + .28, 'wait', L, 0, 1, 'io'], [T.coil, 'wait', L + 2, 0, 1, 'io'], [T.coil + .22, 'coil', L - 14, 0, 1, 'out'], [T.s1 - .02, 'coil', L - 22, 0, 1, 'lin'],
  [T.s1 + .06, 'dash', CX - 27, 34, 1, 'in'], [T.s1 + .16, 'dash', CX + 176, 12, 1, 'out'], [T.s1 + .28, 'skid', CX + 221, 0, 1, 'out'],
  [T.s1 + .285, 'spring', CX + 225, 0, -1, 'lin'], [T.s1 + .34, 'spring', CX + 220, 0, -1, 'lin'], [T.s2 - .03, 'high', CX + 56, 216, -1, 'out'], [T.s2 + .02, 'high', CX + 36, 220, -1, 'lin'],
  [T.s2 + .09, 'cleave', CX - 63, 120, -1, 'in'], [T.s2 + .15, 'land', CX - 203, 0, -1, 'lin'], [T.s2 + .26, 'land', CX - 227, 0, -1, 'out'],
  [T.s2 + .265, 'coil2', CX - 227, 0, 1, 'lin'], [T.s3 - .02, 'coil2', CX - 236, 0, 1, 'out'], [T.s3 + .06, 'through', CX + 27, 20, 1, 'in'], [T.s3 + .16, 'rest', CX + 200, 0, 1, 'out'], [T.s3 + .42, 'rest', R0, 0, 1, 'out'],
  [T.flick - .04, 'rest', R0 + 3, 0, 1, 'lin'], [T.flick + .07, 'flick', R0 + 3, 0, 1, 'xout'], [T.flick + .5, 'flick', R0 + 3, 0, 1, 'lin'], [T.flick + 1.15, 'after', R0 + 4, 0, 1, 'io'], [T.end + 3, 'after', R0 + 4, 0, 1, 'lin'],
];
const LEN = { torso: 74, neck: 13, thigh: 78, shin: 80, arm: 50, fore: 47 };
const dirOf = (a, f) => [Math.sin(a * D2R) * f, Math.cos(a * D2R)];
const add = (p, d, l) => [p[0] + d[0] * l, p[1] + d[1] * l];

function poseAt(t) {
  let i = 0; while (i < KEYS.length - 2 && KEYS[i + 1][0] <= t) i++;
  const a = KEYS[i], b = KEYS[i + 1], u = ease[b[5]](seg(t, a[0], b[0])), p = POSE[a[1]], q = POSE[b[1]], m = (x, y) => lerp(x, y, u);
  const o = { x: m(a[2], b[2]), air: m(a[3], b[3]), f: a[4] };
  for (const k of ['lean', 'head', 'br']) o[k] = m(p[k], q[k]);
  for (const k of ['lN', 'lF', 'aN', 'aF']) o[k] = [m(p[k][0], q[k][0]), m(p[k][1], q[k][1])];
  const br = Math.sin(t * 2.6) * (1 - seg(t, T.coil, T.coil + .1) + seg(t, T.flick + .8, T.flick + 1.4));
  o.lean += br * .8; o.breath = br;
  return o;
}
function joints(o) {
  const f = o.f, J = {};
  const legs = (p, l) => { const k = add(p, dirOf(l[0], f), LEN.thigh), s = l[0] - l[1], an = add(k, dirOf(s, f), LEN.shin); return [k, an, s]; };
  // the lowest foot stands on the ground
  let [kN, aN] = legs([0, 0], o.lN), [kF, aF] = legs([0, 0], o.lF);
  const low = Math.max(aN[1], aF[1], kN[1] - 6, kF[1] - 6) + 13;
  const P = [o.x, GY - low - o.air];
  J.P = P; [J.kN, J.fN, J.sN] = legs([P[0] + 4 * f, P[1]], o.lN); [J.kF, J.fF, J.sF] = legs([P[0] - 5 * f, P[1]], o.lF);
  const up = [Math.sin(o.lean * D2R) * f, -Math.cos(o.lean * D2R)], fw = [-up[1] * f, up[0] * f];
  J.up = up; J.fw = fw;
  J.C = add(P, up, LEN.torso + (o.breath || 0) * .8);
  J.sNr = add(add(J.C, up, -9), fw, -3); J.sFr = add(add(J.C, up, -9), fw, 9);
  J.N = add(J.C, up, LEN.neck);
  const h = (o.lean + o.head) * D2R, hu = [Math.sin(h) * f, -Math.cos(h)];
  J.H = add(add(J.N, hu, 17), fw, 4); J.ha = Math.atan2(hu[0], -hu[1]);
  J.eN = add(J.sNr, dirOf(o.aN[0], f), LEN.arm); J.hN = add(J.eN, dirOf(o.aN[0] + o.aN[1], f), LEN.fore);
  J.eF = add(J.sFr, dirOf(o.aF[0], f), LEN.arm); J.hF = add(J.eF, dirOf(o.aF[0] + o.aF[1], f), LEN.fore);
  J.bd = dirOf(o.br, f); J.f = f;
  return J;
}

// ---------- the state of the picture ----------
const sim = { t: 0 };
let S;
function reset() {
  sim.t = 0;
  S = { tails: [chain(16, 14), chain(13, 13.5)], coat: [chain(8, 18.5), chain(8, 18), chain(8, 17), chain(7, 17.5)], trail: [], drops: [], blots: [], ghosts: [], done: {}, log: {}, clock: 0, stop: 0, shake: 0, J: null, prev: null, r: rnd(77), look: 1 };
  for (let i = 0; i < 240; i++) advance(1 / 240, true);
  sim.t = 0;
}
function once(name, t, fn, stop = 0) { if (!S.done[name] && sim.t >= t) { S.done[name] = 1; S.log[name] = S.clock; S.stop = stop; fn(); } }
function splash(x, y, n, dir, speed, spread, size = 1) {
  const r = S.r;
  for (let i = 0; i < n; i++) { const a = dir + (r() - .5) * spread, v = speed * (.25 + r() * r() * 1.1); S.drops.push({ x: x + (r() - .5) * 16, y: y + (r() - .5) * 16, vx: Math.cos(a) * v, vy: Math.sin(a) * v, r: (1.1 + r() * r() * r() * 7) * size, life: 0 }); }
}
const wash = x => x;

function advance(dt, still) {
  if (!still) sim.t += dt; else sim.t += 0;
  const t = sim.t, o = poseAt(t), J = joints(o);
  S.o = o; S.J = J;
  // three blows
  if (!still) {
    once('open', T.open, () => {}); once('foe', T.foe, () => {}); once('coil', T.coil, () => {}); once('d1', T.s1, () => {}); once('jump', T.s1 + .34, () => {}); once('d2', T.s2 + .02, () => {}); once('land', T.s2 + .15, () => {}); once('d3', T.s3, () => {}); once('turn', T.flick + 1.0, () => {});
    once('a', T.s1 + .072, () => { splash(CX + 20, CY - 60, 46, -.12, 1050, .9); S.shake = 9; }, .05);
    once('m', T.s1 + .13, () => { splash(CX - 236, GY - 6, 34, -Math.PI / 2, 620, 2.4); S.shake = 12; });
    once('b', T.s2 + .07, () => { splash(CX - 30, CY + 20, 50, 2.35, 1000, 1.0); S.shake = 11; }, .05);
    once('c', T.s3 + .06, () => { splash(CX + 60, CY + 60, 60, .72, 1150, .9); S.shake = 13; }, .085);
    once('f', T.flick + .015, () => { splash(J.hN[0] - 40, J.hN[1] + 40, 26, 2.5, 760, .7, .7); });
    once('x', T.flick + .06, () => {
      const r = S.r;
      for (let i = 0; i < 620; i++) { const y = GY - 14 - r() * 290, hw = 84 * (1 - Math.pow((GY - y) / 340, 3)) + 14, x = CX - 14 + (r() - .5) * 2 * hw, a = Math.atan2(y - CY - 10, x - CX); S.drops.push({ x, y, vx: Math.cos(a) * (60 + r() * 420) + (r() - .5) * 120, vy: Math.sin(a) * (40 + r() * 330) - 190 * r(), r: .7 + Math.pow(r(), 5.5) * 10 + r() * 1.6, life: -r() * .2 }); }
      S.shake = 10;
    });
  }
  S.shake *= Math.pow(.0009, dt);
  // scarf and coat
  const f = J.f, back = [-J.fw[0], -J.fw[1]], nape = add(add(J.N, back, 9), J.up, -3), windy = still ? 1 : 1;
  const W1 = -1500 * windy;
  pull(S.tails[0], nape, [back[0] * .9, back[1] * .9 - .2], dt, { keep: .985, wind: W1, fall: 330, flap: 2600, seed: 3 });
  pull(S.tails[1], add(nape, J.up, -4), [back[0] * .9, back[1] * .9 + .2], dt, { keep: .984, wind: W1 * .86, fall: 520, flap: 2300, seed: 11 });
  const hip = (d, u) => add(add(J.P, J.fw, d), J.up, u);
  const legA = Math.atan2(J.kN[0] - J.P[0], J.kN[1] - J.P[1]), legF = Math.atan2(J.kF[0] - J.P[0], J.kF[1] - J.P[1]);
  const a0 = Math.min(legA * f, legF * f), a1 = Math.max(legA * f, legF * f), dn = a => [Math.sin(a) * f, Math.cos(a)];
  const cw = { keep: .970, wind: -560, fall: 1150, flap: 1000 };
  pull(S.coat[0], hip(-15, 12), dn(Math.min(a0 - .22, -.34)), dt, { ...cw, seed: 21, stiff: .16 });
  pull(S.coat[1], hip(-7, 8), dn(Math.min(a0 * .7, -.1)), dt, { ...cw, seed: 24, stiff: .12 });
  pull(S.coat[2], hip(6, 8), dn(a1 * .5 + .02), dt, { ...cw, seed: 27, stiff: .14 });
  pull(S.coat[3], hip(14, 10), dn(Math.min(a1 * .85 + .12, 1.15)), dt, { ...cw, seed: 29, stiff: .2 });
  // where the eyes have been
  const e = eyeAt(J, 0); S.trail.unshift([e[0], e[1], t]); while (S.trail.length && t - S.trail[S.trail.length - 1][2] > .13) S.trail.pop();
  // ink in the air
  for (const d of S.drops) {
    d.life += dt; if (d.life < 0) continue;
    d.vy += 1500 * dt; d.vx *= 1 - 1.1 * dt; d.x += d.vx * dt; d.y += d.vy * dt;
    if (d.y > GY + 4 + d.r * 1.6 + (d.r * 97 % 26)) { d.dead = 1; if (S.blots.length < 700) S.blots.push([d.x, d.y, d.r * (1.2 + (d.r * 31 % 1)), d.r * .42]); }
  }
  S.drops = S.drops.filter(d => !d.dead);
  if (S.prev && Math.hypot(J.P[0] - S.prev[0], J.P[1] - S.prev[1]) / dt > 900) { S.gt = (S.gt || 0) + dt; if (S.gt > 1 / 75) { S.gt = 0; S.ghosts.push({ o: { ...o }, t }); } }
  S.ghosts = S.ghosts.filter(g => t - g.t < .17);
  S.prev = J.P.slice();
}

// ---------- drawing him ----------
function headLocal(J, x, y, look = J.f) { const c = Math.cos(J.ha), s = Math.sin(J.ha); x *= look; return [J.H[0] + x * c - y * s, J.H[1] + x * s + y * c]; }
function eyeAt(J, far) { return headLocal(J, far ? 17.5 : 8.5, 1.5, S && S.lookNow != null ? S.lookNow * J.f : J.f); }

function limbs(c, parts, ink, sep) {
  if (sep) { c.beginPath(); parts.forEach(p => trace(c, p)); c.strokeStyle = sep; c.lineWidth = 2.6; c.lineJoin = 'round'; c.setLineDash([17, 9, 6, 13, 30, 21]); c.stroke(); c.setLineDash([]); }
  parts.forEach(p => shape(c, p, ink, .5));
}
function armParts(s, e, h, a, f, w) {   // sleeve, a cuff that stands out a little, the hand
  const d = dirOf(a, f), n = [-d[1], d[0]], p = add(h, d, -12), q = add(h, d, 1);
  return [bone(s, e, w, w * .74, 1.5 * f), bone(e, p, w * .78, w * .60, 1.5 * f), [add(add(h, d, -20), n, w * .62), add(q, n, w * .76).concat(1), add(q, n, -w * .76).concat(1), add(add(h, d, -20), n, -w * .62)], bone(add(h, d, 1), add(h, d, 9), 5.6, 4.4)];
}
function legParts(hip, k, a, s, f) {
  const d = dirOf(s, f), toe = [f * Math.cos(Math.max(-.2, Math.min(.9, -s * D2R * .55 * 1)) * 1), Math.sin(clamp(-(s) * .012, -.2, .75))];
  const flat = a[1] > GY - 30, tx = flat ? f : toe[0], ty = flat ? .04 : toe[1] + .25, h = add(a, d, 7);
  return [bone(hip, k, 15.5, 9.5, 2 * f), bone(k, a, 10.2, 6.2, -3.2 * f),
    [[a[0] - f * 7, a[1] - 5], [h[0] - f * 8, h[1] + 4, 1], [h[0] + tx * 12, h[1] + 5 + ty * 10], [h[0] + tx * 25, h[1] + 4 + ty * 25, 1], [h[0] + tx * 20, h[1] - 3 + ty * 18], [a[0] + f * 6, a[1] - 4]]];
}
const HAIR = [ // angle on the skull (0 = crown, + = to the back), length, width, bend
  [-52, 9, 9, 20], [-28, 13, 12, 24], [0, 17, 15, 25], [27, 27, 15, 22], [50, 24, 16, 20], [74, 36, 14, 14], [97, 29, 13, 12], [120, 37, 11, 4], [140, 24, 9, 0]];

function body(c, J, o, ink, plain) {
  const f = J.f, sep = plain ? null : 'rgba(226,214,190,.42)';
  const G = S.coat.map(ch => ch.p);
  // far limbs
  limbs(c, legParts(add(J.P, J.fw, -4), J.kF, J.fF, J.sF, f), ink, null);
  limbs(c, armParts(J.sFr, J.eF, J.hF, o.aF[0] + o.aF[1], f, 13), ink, null);
  // skirt of the coat behind
  if (!plain) { const hem = [G[0], G[1], G[2]]; coatPanel(c, hem, ink, null, 5); }
  // the body
  const up = J.up, fw = J.fw, at = (d, u) => [J.P[0] + fw[0] * d + up[0] * u, J.P[1] + fw[1] * d + up[1] * u];
  shape(c, [at(-17, -6), at(-17, 14), at(-15, 28), at(-23, 52), at(-24, 68), at(-15, 80), at(0, 87), at(12, 82), at(21, 68), at(19, 48), at(13, 28), at(16, 10), at(17, -6), at(0, -14)], ink, .5);
  limbs(c, legParts(add(J.P, J.fw, 3), J.kN, J.fN, J.sN, f), ink, sep);
  if (!plain) coatPanel(c, [G[1], G[2], G[3]], ink, sep, 3);
  // the brush he fights with, then the arm that holds it
  brushStaff(c, J, ink, plain);
  limbs(c, armParts(J.sNr, J.eN, J.hN, o.aN[0] + o.aN[1], f, 15.5), ink, sep);
}
function coatPanel(c, ch, ink, sep, notch) {
  const a = ch[0], z = ch[ch.length - 1], P = [];
  a.forEach((p, i) => P.push(i === a.length - 1 ? [p[0], p[1], 1] : p));
  for (let k = 0; k < ch.length - 1; k++) { const p = ch[k][ch[k].length - 1], q = ch[k + 1][ch[k + 1].length - 1]; for (let j = 1; j < 3; j++) { const u = j / 3; P.push([lerp(p[0], q[0], u), lerp(p[1], q[1], u) - (j % 2 ? notch : -notch * .7), 1]); } if (k < ch.length - 2) P.push([q[0], q[1], 1]); }
  for (let i = z.length - 1; i >= 0; i--) P.push(i === z.length - 1 ? [z[i][0], z[i][1], 1] : z[i]);
  c.beginPath(); trace(c, P, true, .6);
  if (sep) { c.strokeStyle = sep; c.lineWidth = 2.4; c.setLineDash([26, 16, 9, 30]); c.stroke(); c.setLineDash([]); }
  c.fillStyle = ink; c.fill();
}
function brushStaff(c, J, ink, plain) {
  const d = J.bd, n = [-d[1], d[0]], h = J.hN, a = add(h, d, -44), b = add(h, d, 78);
  shape(c, ribbon([a, add(h, d, 0), add(h, d, 40), b], t => 2.1 + t * .9), ink);
  shape(c, ribbon([add(h, d, 72), add(h, d, 82), add(h, d, 90)], t => 4.4), ink);
  // bristles drag behind the movement
  const v = S.tipV || [0, 0], drag = clamp((v[0] * n[0] + v[1] * n[1]) * -.012, -20, 20), tip = add(add(h, d, 128), n, drag), mid = add(add(h, d, 104), n, drag * .35);
  shape(c, ribbon([add(h, d, 86), add(h, d, 95), mid, add(add(h, d, 118), n, drag * .7), tip], t => t < .2 ? 5 + t * 12 : 7.6 * Math.pow(1 - (t - .2) / .8, .72) + .3), ink, .5);
  S.tip = tip;
  if (!plain) { c.strokeStyle = 'rgba(226,214,190,.30)'; c.lineWidth = 1; c.beginPath(); const p = add(h, d, 73), q = add(h, d, 89); c.moveTo(p[0] - n[0] * 4, p[1] - n[1] * 4); c.lineTo(p[0] + n[0] * 4, p[1] + n[1] * 4); c.moveTo(q[0] - n[0] * 4, q[1] - n[1] * 4); c.lineTo(q[0] + n[0] * 4, q[1] + n[1] * 4); c.stroke(); }
}
function head(c, J, ink, look) {
  const q = (x, y, k) => { const p = headLocal(J, x, y, look * J.f); return k ? [p[0], p[1], 1] : p; };
  // skull and jaw, seen a little from the front
  shape(c, [q(-17, 2), q(-18, -9), q(-9, -20), q(4, -22), q(15, -16), q(20, -5), q(20.5, 4), q(18, 13), q(11, 21), q(3, 20), q(-8, 13)], ink);
  const t = sim.t, lag = clamp((S.hv || 0) * -.02, -26, 26);
  HAIR.forEach(([a, l, w, b], i) => {
    const g = noise1(t * 2.2 + i * .4) * 5 + lag * J.f * look * (a > 0 ? 1 : .4), A = (-90 - a) * D2R, x = 1 + Math.cos(A) * 15, y = -4 + Math.sin(A) * 15;
    const A2 = A - (b + g) * D2R * 2.2, mx = x + Math.cos(A) * l * .5, my = y + Math.sin(A) * l * .5 + 2, ex = mx + Math.cos(A2) * l * .62, ey = my + Math.sin(A2) * l * .62 + 3;
    const nx = -Math.sin(A), ny = Math.cos(A);
    shape(c, [q(x - nx * w, y - ny * w), q(mx - nx * w * .72, my - ny * w * .72), q(ex, ey, 1), q(mx + nx * w * .52, my + ny * w * .52), q(x + nx * w, y + ny * w)], ink, .3);
  });
  // a fringe that falls over the brow
  [[-6, 6, 4], [2, 9, 4.6], [10, 6, 4.4], [17, 8, 3.6]].forEach(([x, l, w], i) => shape(c, [q(x - w, -14), q(x - w * .3 + 1, -7 + l * .3), q(x + 2.6 + noise1(t * 2 + i) * 1.2, -7 + l, 1), q(x + w * .8, -8), q(x + w, -14)], ink, .2));
}
function eyes(c, J, look, open) {
  const b = S.big || 1, k = [[7.5 - (b - 1) * 3, 1.4, 5.7 * b, 1.05 * b * b], [17.0 + (b - 1) * 3, 1.0, 3.1 * b, .97 * b * b]];
  k.forEach(([x, y, w, s], i) => {
    const q = (a, b, z) => { const p = headLocal(J, x + a, y + b, look * J.f); return z ? [p[0], p[1], 1] : p; }, o = open * s, z = S.calm || 0;
    const P = i === 0 ? [q(-w, lerp(-1.9, -.2, z) * o - .3, 1), q(-w * .2, -2.7 * o), q(w * .95, lerp(1.0, .1, z) * o, 1), q(w * .45, 2.5 * o), q(-w * .45, 1.6 * o)] : [q(w, lerp(-2.0, -.2, z) * o - .3, 1), q(w * .2, -2.7 * o), q(-w * .95, lerp(1.0, .1, z) * o, 1), q(-w * .4, 2.5 * o), q(w * .5, 1.5 * o)];
    if (open < .08) { c.beginPath(); trace(c, [q(-w * .8, .4), q(0, 1.5), q(w * .8, .6)], false); c.strokeStyle = 'rgba(141,240,168,.35)'; c.lineWidth = .7; c.stroke(); return; }
    const m = q(0, 0), g = c.createRadialGradient(m[0], m[1], 0, m[0], m[1], 11 + 8 * S.gleam);
    g.addColorStop(0, `rgba(110,235,150,${(.16 + .34 * S.gleam) * open})`); g.addColorStop(1, 'rgba(80,200,120,0)');
    c.fillStyle = g; c.beginPath(); c.arc(m[0], m[1], 22, 0, 7); c.fill();
    shape(c, P, EYE);
    const h = q((i ? -.1 : .1) * w, .3 * o); c.fillStyle = 'rgba(240,255,240,.95)'; c.beginPath(); c.ellipse(h[0], h[1], w * .34, 1.15 * o, J.ha, 0, 7); c.fill();
  });
}
function eyeTrail(c) {
  const P = S.trail; if (P.length < 4) return;
  const d = Math.hypot(P[0][0] - P[P.length - 1][0], P[0][1] - P[P.length - 1][1]); if (d < 40) return;
  const a = clamp((d - 40) / 160, 0, 1);
  for (const [w, col] of [[5, `rgba(70,190,115,${.28 * a})`], [2.1, `rgba(160,250,185,${.85 * a})`]]) shape(c, ribbon(P.map(p => [p[0], p[1]]), t => w * (1 - t) + .1), col);
}
function scarfTail(c, ch, w0, w1, seed) {
  // a smooth spine through the chain
  const n = ch.n, P = []; for (let i = 0; i < n - 1; i++) for (let k = 0; k < 3; k++) { const a = ch.p[Math.max(0, i - 1)], b = ch.p[i], d = ch.p[i + 1], e = ch.p[Math.min(n - 1, i + 2)], u = k / 3, u2 = u * u, u3 = u2 * u; P.push([.5 * (2 * b[0] + (d[0] - a[0]) * u + (2 * a[0] - 5 * b[0] + 4 * d[0] - e[0]) * u2 + (3 * b[0] - a[0] - 3 * d[0] + e[0]) * u3), .5 * (2 * b[1] + (d[1] - a[1]) * u + (2 * a[1] - 5 * b[1] + 4 * d[1] - e[1]) * u2 + (3 * b[1] - a[1] - 3 * d[1] + e[1]) * u3)]); }
  P.push(ch.p[n - 1]);
  const t = sim.t, turn = u => .62 + .38 * Math.sin(u * 7 - t * 5 + seed), wd = u => lerp(w0, w1, Math.pow(u, .8)) * turn(u);
  const out = ribbon(P, wd);
  c.beginPath(); trace(c, out, true, .5); c.fillStyle = WINE; c.fill();
  c.save(); c.clip();
  // the underside where it turns, the light along the top, and the marks of the brush
  const side = (k, a, b, col) => { const m = P.length, U = P.map((p, i) => { const q = P[Math.min(m - 1, i + 1)], o = P[Math.max(0, i - 1)], dx = q[0] - o[0], dy = q[1] - o[1], d = Math.hypot(dx, dy) || 1, h = wd(i / (m - 1)), s = dx > 0 ? 1 : -1; return [p, [-dy / d * h * s, dx / d * h * s]]; }); const A = U.map(([p, n2], i) => [p[0] + n2[0] * a(i / (m - 1)), p[1] + n2[1] * a(i / (m - 1))]), Z = U.map(([p, n2], i) => [p[0] + n2[0] * b(i / (m - 1)), p[1] + n2[1] * b(i / (m - 1))]); shape(c, A.concat(Z.reverse()), col); };
  side(1, u => .15 + .55 * Math.sin(u * 7 - t * 5 + seed + 1.4), () => 1.3, WINE_D);
  side(1, u => -.62 + .1 * Math.sin(u * 9 + seed), u => -.36 + .16 * Math.sin(u * 7 - t * 5 + seed), WINE_L);
  c.lineWidth = .8;
  for (let k = 0; k < 7; k++) { const v = -.85 + k * .28; c.strokeStyle = k % 2 ? 'rgba(40,6,14,.38)' : 'rgba(236,150,140,.16)'; c.beginPath(); P.forEach((p, i) => { const q = P[Math.min(P.length - 1, i + 1)], o = P[Math.max(0, i - 1)], dx = q[0] - o[0], dy = q[1] - o[1], d = Math.hypot(dx, dy) || 1, h = wd(i / (P.length - 1)) * v; i ? c.lineTo(p[0] - dy / d * h, p[1] + dx / d * h) : c.moveTo(p[0] - dy / d * h, p[1] + dx / d * h); }); c.stroke(); }
  c.restore();
  // fringe
  const m = P.length, e = P[m - 1], g = P[m - 4], dx = e[0] - g[0], dy = e[1] - g[1], d = Math.hypot(dx, dy) || 1, h = wd(1);
  for (let k = 0; k < 8; k++) { const v = -1 + k * 2 / 7, l = 12 + noise1(k * 3.3 + seed) * 4, s = noise1(t * 5 + k * .5 + seed) * .5, x = e[0] - dy / d * h * v, y = e[1] + dx / d * h * v; shape(c, ribbon([[x - dx / d * 2, y - dy / d * 2], [x + (dx / d - dy / d * s * .5) * l * .5, y + (dy / d + dx / d * s * .5) * l * .5], [x + (dx / d - dy / d * s) * l, y + (dy / d + dx / d * s) * l]], u => 1.7 * (1 - u * .75)), k % 3 ? WINE : WINE_D); }
}
function scarfWrap(c, J, look) {
  const q = (d, u, k) => { const p = add(add(J.N, J.fw, d), J.up, u); return k ? [p[0], p[1], 1] : p; }, hq = (x, y) => headLocal(J, x, y, look * J.f), g = noise1(sim.t * 1.6) * 1.2;
  const lower = [q(-20, 1), q(-23, -11), q(-10, -22), q(8, -29 + g), q(24, -24 + g), q(29, -9), q(23, 4), q(0, 2)];
  c.beginPath(); trace(c, lower, true, .4); c.fillStyle = WINE; c.fill(); c.save(); c.clip();
  shape(c, [q(-26, -14), q(-8, -17), q(12, -22), q(30, -13), q(32, -34), q(-20, -34)], WINE_D);
  c.strokeStyle = WINE_L; c.lineWidth = 1.3; c.beginPath(); trace(c, [q(-20, -6), q(-4, -13), q(14, -16), q(27, -9)], false); c.stroke();
  c.restore();
  const upper = [q(-21, 4), q(-21, -7), q(-6, -13), q(12, -14), q(26, -4), hq(24, 14), hq(21.5, 8.2), hq(12, 7), hq(0, 8.5), hq(-15, 5)];
  c.strokeStyle = 'rgba(40,6,14,.75)'; c.lineWidth = 1.6; c.beginPath(); trace(c, upper, true, .4); c.stroke(); c.fillStyle = WINE; c.fill(); c.save(); c.clip();
  // folds climb from the front of the neck to the nape
  shape(c, ribbon([q(27, -10), q(8, -8), q(-10, 0), hq(-18, 8)], u => 2.6 * Math.sin(u * Math.PI) + .4), WINE_D);
  shape(c, ribbon([hq(25, 17), q(12, 2), q(-4, 7), hq(-14, 6)], u => 1.7 * Math.sin(u * Math.PI) + .2), WINE_D);
  shape(c, ribbon([q(22, -6), q(6, -3), q(-10, 4)], u => 1.0 * Math.sin(u * Math.PI) + .1), WINE_L);
  shape(c, ribbon([hq(20, 11), hq(8, 9.6), hq(-6, 10)], u => 1.0 * Math.sin(u * Math.PI) + .1), WINE_L);
  c.restore();
}

// ---------- the one he fights: grey wash, heavy, no face ----------
function foe(c, t) {
  const breath = Math.sin(t * 2.1) * 2, raise = smooth(seg(t, T.foe, T.foe + .5)), swing = ease.in(seg(t, T.s1 - .1, T.s1 + .1));
  const kick = (a, k) => { const u = seg(t, a, a + .34); return u > 0 && u < 1 ? Math.exp(-u * 4.5) * Math.cos(u * 15) * k : 0; };
  const lean = -4 + raise * 10 - swing * 27 + kick(T.s1 + .05, 7) - kick(T.s2 + .07, 6) + kick(T.s3 + .06, 9), jit = t > T.s3 + .1 && t < T.flick + .1 ? noise1(t * 46) * 1.1 : 0;
  const x0 = CX + 26 + jit + kick(T.s1 + .05, 12) - kick(T.s2 + .07, 10) + kick(T.s3 + .06, 14);
  const b = (x, y, k) => { const a = lean * D2R * Math.pow(clamp(-y / 330, 0, 1.2), 1.15), cy = -40; const X = x, Y = y - cy; return [x0 + (X * Math.cos(a) - Y * Math.sin(a)) * Q, GY + (cy + X * Math.sin(a) + Y * Math.cos(a)) * Q, k]; };
  const g = c.createLinearGradient(0, GY - 400, 0, GY + 6); g.addColorStop(0, '#2f2a28'); g.addColorStop(.35, '#4a4340'); g.addColorStop(.8, '#6b635d'); g.addColorStop(1, 'rgba(120,111,102,.55)');
  // the maul
  const ang = lerp(lerp(-10, 62, raise), -128, swing) * D2R, hx = lerp(lerp(-92, 6, raise), -128, swing), hy = lerp(lerp(-176, -418, raise), -150, swing) + breath - 60 * Math.sin(swing * Math.PI);
  const H1 = b(hx, hy), d = [Math.sin(ang), -Math.cos(ang)], n = [-d[1], d[0]], A = add(H1, d, -78 * Q), Z = add(H1, d, 122 * Q);
  shape(c, ribbon([A, H1, Z], () => 5), '#2a2523', .6);
  const m = (u, v, k) => [Z[0] + (d[0] * u + n[0] * v) * Q, Z[1] + (d[1] * u + n[1] * v) * Q, k];
  // cloak and hood
  const s = (i, a) => noise1(t * 1.3 + i) * a;
  const cloak = [b(-108 + s(1, 5), -4, 1), b(-92, -30, 1), b(-100 + s(2, 4), -110), b(-98, -190), b(-104, -250 + breath), b(-84, -296 + breath), b(-50, -318 + breath), b(-46, -350 + breath), b(-34, -384 + breath, 1), b(0, -392 + breath), b(28, -360 + breath), b(44, -322 + breath), b(84, -304 + breath), b(112, -252 + breath), b(108, -180), b(118 + s(3, 5), -100), b(126 + s(4, 7), -26), b(134 + s(5, 7), 2, 1), b(104, -14, 1), b(84, 4, 1), b(52, -16, 1), b(26, 5, 1), b(-6, -14, 1), b(-36, 5, 1), b(-66, -15, 1), b(-84, 3, 1)];
  c.beginPath(); trace(c, cloak, true, 1.1); c.fillStyle = g; c.fill(); c.save(); c.clip();
  // folds, laid in darker wash
  [[-78, -262, -88, -6, 11], [-52, -240, -66, 0, 22], [-20, -210, -16, 0, 12], [4, -286, 14, 0, 30], [34, -170, 48, 0, 10], [56, -280, 78, 0, 26], [84, -200, 104, 0, 12], [100, -240, 122, 0, 14]].forEach(([x, y, x2, y2, w], i) => shape(c, ribbon([b(x, y), b(lerp(x, x2, .5) + s(i + 9, 5), lerp(y, y2, .5)), b(x2 + s(i + 20, 8), y2)], u => w * Math.sin(Math.min(1, u * 1.4) * Math.PI / 2) * .5 * (1.25 - u * .5)), 'rgba(24,19,18,.30)', 1.2));
  c.restore();
  // the dark inside the hood
  shape(c, [b(-44, -346 + breath), b(-34, -372 + breath), b(-14, -376 + breath), b(-6, -352 + breath), b(-16, -326 + breath), b(-36, -322 + breath)], '#171210', .6);
  // arms
  const sh1 = b(-72, -270 + breath), sh2 = b(70, -272 + breath), H2 = add(H1, d, -46 * Q), el = (p, q, k) => [(p[0] + q[0]) / 2 + (q[1] - p[1]) * k, (p[1] + q[1]) / 2 - (q[0] - p[0]) * k];
  const e1 = el(sh1, H1, lerp(lerp(.34, -.30, raise), .30, swing)), e2 = el(sh2, H2, lerp(lerp(-.18, .30, raise), -.18, swing));
  const AR = [bone(sh2, e2, 25, 18), bone(e2, H2, 18, 11), bone(sh1, e1, 27, 19), bone(e1, H1, 19, 12)];
  c.beginPath(); [...AR].forEach(p => trace(c, p)); c.strokeStyle = 'rgba(226,214,190,.34)'; c.lineWidth = 2.6; c.setLineDash([30, 18, 9, 26]); c.stroke(); c.setLineDash([]);
  AR.forEach(p => shape(c, p, '#322c29', .7));
  shape(c, [m(-10, -40, 1), m(4, -60, 1), m(40, -66), m(74, -48, 1), m(80, 8), m(70, 52, 1), m(36, 62), m(-2, 54, 1), m(-12, 20)], '#231e1c', 1.2);
  c.strokeStyle = 'rgba(226,214,190,.26)'; c.lineWidth = 2; c.setLineDash([22, 12, 8, 17]); c.beginPath(); trace(c, [m(8, -48), m(20, -10), m(10, 40)], false); c.stroke(); c.beginPath(); trace(c, [m(66, -34), m(54, 8), m(60, 44)], false); c.stroke(); c.setLineDash([]);
}

// ---------- brush strokes ----------
const curveOf = P => { const o = []; for (let i = 0; i < P.length - 1; i++) for (let k = 0; k < 26; k++) { const a = P[Math.max(0, i - 1)], b = P[i], d = P[i + 1], e = P[Math.min(P.length - 1, i + 2)], u = k / 26, u2 = u * u, u3 = u2 * u; o.push([0, 1].map(j => .5 * (2 * b[j] + (d[j] - a[j]) * u + (2 * a[j] - 5 * b[j] + 4 * d[j] - e[j]) * u2 + (3 * b[j] - a[j] - 3 * d[j] + e[j]) * u3))); } o.push(P[P.length - 1]); return o; };
const at0 = (x, y) => [CX + x * Q, CY + y * Q], cap = (u, a, b) => Math.sqrt(clamp(u / a, 0, 1)) * Math.sqrt(clamp((1 - u) / b, 0, 1));
const STROKES = [ // the character 大, in the order it is written
  { t: T.s1 + .035, d: .10, w: u => (17 + 8 * Math.exp(-u * 9) + 9 * Math.exp(-(1 - u) * 12) - 3 * Math.sin(u * Math.PI)) * cap(u, .035, .010), P: curveOf([at0(-204, -46), at0(-90, -60), at0(60, -70), at0(204, -86)]), dry: .75, hairs: 26 },
  { t: T.s2 + .02, d: .12, w: u => (18 + 7 * Math.exp(-u * 10)) * Math.pow(1 - u, .36) * cap(u, .03, .001) + .3, P: curveOf([at0(14, -212), at0(8, -110), at0(-16, -10), at0(-84, 98), at0(-204, 196)]), dry: 1.1, hairs: 20 },
  { t: T.s3 + .02, d: .12, w: u => u < .74 ? 8 + 22 * Math.pow(u / .74, 1.35) : 30 * Math.pow(1 - (u - .74) / .26, .7) + .3, P: curveOf([at0(0, -58), at0(36, 24), at0(100, 106), at0(232, 186)]), dry: 1.05, hairs: 22 }];
function strokes(c, t) {
  STROKES.forEach((s, i) => {
    const u = ease.out(seg(t, s.t, s.t + s.d)); if (u <= 0) return;
    const n = s.P.length, m = Math.max(3, Math.floor(u * n)), QQ = s.P.slice(0, m), wd = v => s.w(v * (m - 1) / (n - 1)) * Q, keep = boil; boil = 3 + i;   // a dry stroke no longer moves
    const wet = clamp((t - s.t) * 1.5, 0, 1);
    c.globalAlpha = .13 * wet; shape(c, ribbon(QQ, v => wd(v) + 6 * wet), INK, 3, .11); c.globalAlpha = 1;
    shape(c, ribbon(QQ, wd), INK, 1.9, .19);
    // hairs of the brush that ran dry
    c.save(); c.globalCompositeOperation = 'destination-out'; const r = rnd(40 + i);
    for (let k = 0; k < s.hairs; k++) {
      const v = r() * 1.9 - .95, a = s.dry * .45 + r() * .55, b = Math.min(1, a + .1 + r() * .45), ia = Math.floor(a * n), ib = Math.min(m - 1, Math.floor(b * n)); if (ib - ia < 4) continue;
      const Lk = []; for (let j = ia; j <= ib; j += 2) { const p = s.P[Math.max(0, j - 1)], q = s.P[Math.min(n - 1, j + 1)], dx = q[0] - p[0], dy = q[1] - p[1], d = Math.hypot(dx, dy) || 1, h = s.w(j / (n - 1)) * Q * v; Lk.push([s.P[j][0] - dy / d * h, s.P[j][1] + dx / d * h]); }
      if (Lk.length > 3) { c.globalAlpha = .55 + r() * .4; shape(c, ribbon(Lk, z => (.35 + r() * .02 + (k % 5 ? .5 : 1.3)) * (b > .9 ? Math.sqrt(z) : Math.sin(z * Math.PI))), '#000'); }
    }
    c.restore();
    const r2 = rnd(90 + i), e = s.P[m - 1], p = s.P[Math.max(0, m - 6)], an = Math.atan2(e[1] - p[1], e[0] - p[0]);
    for (let k = 0; k < 22 * u; k++) { const q = an + (r2() - .5) * 1.1, l = 8 + Math.pow(r2(), 1.6) * 92, z = .45 + Math.pow(r2(), 5) * 5; c.fillStyle = INK; c.beginPath(); c.ellipse(e[0] + Math.cos(q) * l, e[1] + Math.sin(q) * l, z * 1.5, z, q, 0, 7); c.fill(); }
    boil = keep;
  });
}

// ---------- paper, mountains, ground: painted once ----------
let BG, GRAIN;
function paint(k) {
  const pad = 200, w = W + pad * 2, h = H + pad * 2; BG = layer(w * k, h * k); BG.pad = pad; const c = BG.getContext('2d'); c.scale(k, k); c.translate(pad, pad);
  c.fillStyle = '#e9dfca'; c.fillRect(-pad, -pad, w, h);
  const r = rnd(9), blur = v => { c.filter = v ? `blur(${v * k}px)` : 'none'; };
  // evening wash, with the moon left unpainted
  blur(26); for (let i = 0; i < 26; i++) { c.fillStyle = `rgba(92,82,76,${.03 + r() * .035})`; c.beginPath(); c.ellipse(-100 + r() * (W + 200), 20 + r() * 230, 170 + r() * 260, 26 + r() * 60, (r() - .5) * .2, 0, 7); c.fill(); }
  blur(1.2); c.fillStyle = '#f3ebd9'; c.beginPath(); c.arc(1046, 168, 82, 0, 7); c.fill(); blur(0);
  // ridges: dark along the edge, gone at the foot
  const ridge = (y0, amp, a, seed, rough, bl) => {
    const q = rnd(seed), P = []; let y = y0; for (let x = -pad; x <= W + pad; x += 14) { y += (q() - .5) * rough + (y0 + Math.sin(x / 210 + seed) * amp + Math.sin(x / 91 + seed * 2) * amp * .45 - y) * .22; P.push([x, y]); }
    const g = c.createLinearGradient(0, y0 - amp * 1.4, 0, y0 + 190); g.addColorStop(0, `rgba(52,45,42,${a})`); g.addColorStop(.35, `rgba(70,62,57,${a * .5})`); g.addColorStop(1, 'rgba(90,82,76,0)');
    blur(bl); c.fillStyle = g; c.beginPath(); c.moveTo(-pad, y0 + 220); P.forEach(p => c.lineTo(p[0], p[1])); c.lineTo(W + pad, y0 + 220); c.fill();
    blur(bl * .8); for (let i = 2; i < P.length - 2; i++) { const p = P[i], dy = P[i + 2][1] - P[i - 2][1], s = dy > 0 ? 1 : -1, l = 14 + q() * 46; if (q() < .45) continue; c.strokeStyle = `rgba(40,34,32,${a * .34 * q()})`; c.lineWidth = 1.5 + q() * 5; c.lineCap = 'round'; c.beginPath(); c.moveTo(p[0], p[1] + 5 + q() * 14); c.quadraticCurveTo(p[0] + s * l * .5, p[1] + l * .5 + 6, p[0] + s * l * .75, p[1] + l * 1.2 + 8); c.stroke(); }
    return P;
  };
  ridge(330, 74, .30, 4, 26, 3); ridge(412, 46, .34, 11, 20, 1.6); const near = ridge(492, 22, .46, 17, 12, 1);
  blur(.6); for (let i = 0; i < 90; i++) { const x = -pad + r() * w, p = near[clamp(Math.round((x + pad) / 14), 0, near.length - 1)], t = 20 + r() * 34, y = p[1] + 8 + r() * 20; c.fillStyle = `rgba(38,33,31,${.22 + r() * .3})`; c.beginPath(); c.moveTo(x, y - t); for (let j = 1; j <= 4; j++) { c.lineTo(x + t * .22 * j / 4, y - t + t * j / 4); c.lineTo(x + t * .1 * j / 4, y - t + t * j / 4 - 2); } for (let j = 4; j >= 1; j--) { c.lineTo(x - t * .1 * j / 4, y - t + t * j / 4 - 2); c.lineTo(x - t * .22 * j / 4, y - t + t * j / 4); } c.fill(); }
  blur(16); c.fillStyle = 'rgba(236,227,208,.85)'; c.fillRect(-pad, 536, w, 38);
  // the ground: one wide dry stroke, and its thinning under it
  blur(5); let g = c.createLinearGradient(0, GY - 8, 0, GY + 120); g.addColorStop(0, 'rgba(50,43,40,.42)'); g.addColorStop(.3, 'rgba(80,72,66,.22)'); g.addColorStop(1, 'rgba(110,100,92,.02)'); c.fillStyle = g; c.fillRect(-pad, GY - 2, w, 330);
  blur(0); for (let i = 0; i < 260; i++) { const x = -pad + r() * w, y = GY - 5 + Math.pow(r(), 2.2) * 70, l = 60 + r() * 420; c.strokeStyle = `rgba(28,23,21,${(.10 + r() * .36) * (1 - (y - GY) / 95)})`; c.lineWidth = .6 + r() * 3.2; c.beginPath(); c.moveTo(x, y); c.quadraticCurveTo(x + l / 2, y + (r() - .5) * 5, x + l, y + (r() - .5) * 4); c.stroke(); }
  // dry grass
  for (let i = 0; i < 74; i++) { const s = r() < .5, x = s ? -120 + r() * 330 : 1120 + r() * 300, l = 18 + r() * 58, y = GY + 4 + r() * 30, b = -10 - r() * 36; c.fillStyle = `rgba(24,19,17,${.35 + r() * .5})`; c.beginPath(); c.moveTo(x - 1.6, y); c.quadraticCurveTo(x - 1 + b * .2, y - l * .7, x + b, y - l); c.quadraticCurveTo(x + 2 + b * .25, y - l * .6, x + 1.6, y); c.fill(); }
  // fibres in the paper
  for (let i = 0; i < 900; i++) { const x = -pad + r() * w, y = -pad + r() * h, a = r() * 7, l = 4 + r() * 16; c.strokeStyle = r() < .5 ? `rgba(120,98,70,${.05 + r() * .1})` : `rgba(255,250,236,${.1 + r() * .2})`; c.lineWidth = .5 + r() * .5; c.beginPath(); c.moveTo(x, y); c.quadraticCurveTo(x + Math.cos(a) * l * .5 + 2, y + Math.sin(a) * l * .5, x + Math.cos(a) * l, y + Math.sin(a) * l); c.stroke(); }
  // grain for the ink: where the paper shows through
  GRAIN = layer(512, 512); const d = GRAIN.getContext('2d'), im = d.createImageData(512, 512), q = rnd(3), v = new Float32Array(512 * 512); for (let i = 0; i < v.length; i++) v[i] = q();
  for (let y = 0; y < 512; y++) for (let x = 0; x < 512; x++) { let s = 0; for (let j = -2; j <= 2; j++) s += v[y * 512 + ((x + j) & 511)]; s /= 5; const o = (y * 512 + x) * 4; im.data[o] = 233; im.data[o + 1] = 223; im.data[o + 2] = 202; im.data[o + 3] = clamp((s - .56) * 420, 0, 90); } d.putImageData(im, 0, 0);
}

// ---------- the camera ----------
const CAM = [[0, 296, 366, 3.1, 'lin'], [T.open + .15, 306, 360, 2.8, 'io'], [T.foe + .3, 552, 398, 1.3, 'io'], [T.coil + .3, 478, 432, 1.55, 'io'], [T.s1 - .1, 486, 436, 1.56, 'lin'], [T.s1 + .15, 800, 410, 1.28, 'io'], [T.s2 - .1, 806, 312, 1.14, 'io'], [T.s2 + .05, 802, 312, 1.14, 'lin'], [T.s2 + .24, 772, 402, 1.32, 'io'], [T.s3 - .02, 730, 412, 1.36, 'io'], [T.s3 + .16, 856, 402, 1.28, 'xout'], [T.s3 + .5, 936, 408, 1.36, 'out'], [T.flick - .02, 962, 416, 1.48, 'io'], [T.flick + .3, 886, 394, 1.26, 'out'], [T.end, 880, 392, 1.22, 'io'], [T.end + 3, 880, 392, 1.22, 'lin']];
function camera(t) { let i = 0; while (i < CAM.length - 2 && CAM[i + 1][0] <= t) i++; const a = CAM[i], b = CAM[i + 1], u = ease[b[4]](seg(t, a[0], b[0])); return [lerp(a[1], b[1], u), lerp(a[2], b[2], u), Math.exp(lerp(Math.log(a[3]), Math.log(b[3]), u))]; }

let A1, A2, K = 1;
function draw(c) {
  const t = sim.t, k = K, J = S.J, o = S.o; boil = Math.floor(t * 11);
  const [cx, cy, z] = camera(t), sx = noise1(t * 60) * S.shake, sy = noise1(t * 60 + 50) * S.shake;
  const X = clamp(cx, W / 2 / z - 190, W + 190 - W / 2 / z), Y = clamp(cy, H / 2 / z - 190, H + 60 - H / 2 / z);
  const view = d => d.setTransform(k * z, 0, 0, k * z, (W / 2 - X * z + sx) * k, (H / 2 - Y * z + sy) * k), flat = d => d.setTransform(1, 0, 0, 1, 0, 0);
  const clear = d => { flat(d); d.globalAlpha = 1; d.globalCompositeOperation = 'source-over'; d.clearRect(0, 0, d.canvas.width, d.canvas.height); view(d); };
  const put = (cv, a = 1) => { flat(c); c.globalAlpha = a; c.drawImage(cv, 0, 0); c.globalAlpha = 1; view(c); };
  const grain = (d, a) => { flat(d); d.globalCompositeOperation = 'source-atop'; d.globalAlpha = a; const g = d.createPattern(GRAIN, 'repeat'); g.setTransform(new DOMMatrix([k * z * .8, 0, 0, k * z * .8, (W / 2 - X * z) * k, (H / 2 - Y * z) * k])); d.fillStyle = g; d.fillRect(0, 0, d.canvas.width, d.canvas.height); d.globalAlpha = 1; d.globalCompositeOperation = 'source-over'; view(d); };
  S.big = lerp(1.24, 1, clamp((z - 1.4) / 1.2, 0, 1));
  view(c); c.imageSmoothingQuality = 'high'; c.drawImage(BG, -BG.pad, -BG.pad, W + BG.pad * 2, H + BG.pad * 2);
  // ink already on the ground, and shadows
  c.fillStyle = 'rgba(22,17,15,.80)'; for (const b of S.blots) { c.beginPath(); c.ellipse(b[0], b[1], b[2], b[3], 0, 0, 7); c.fill(); }
  const shade = (x, w, a) => { const g = c.createRadialGradient(x, 0, 0, x, 0, w); g.addColorStop(0, `rgba(20,15,13,${a})`); g.addColorStop(1, 'rgba(20,15,13,0)'); c.save(); c.translate(0, GY + 7); c.scale(1, .1); c.fillStyle = g; c.fillRect(x - w, -w, w * 2, w * 2); c.restore(); };
  shade(J.P[0], 92, .5 * clamp(1 - o.air / 260, .15, 1));
  const gone = seg(t, T.flick + .06, T.flick + .62);
  if (gone < 1) shade(CX + 16, 165, .45 * (1 - gone));
  // the one he fights
  const d1 = A1.getContext('2d'), d2 = A2.getContext('2d');
  if (gone < 1) {
    clear(d1); foe(d1, Math.min(t, T.flick + .06)); grain(d1, .22);
    if (gone <= 0) put(A1, .96); else {
      const G = 900, cut = [[[-G, -G], [G, -G], [G, -100], [196, -82], [-196, -50], [-G, -20]], [[-G, -20], [-196, -50], [-4, -62], [-18, -10], [-86, 98], [-200, 190], [-400, 420], [-G, 420]], [[-4, -62], [2, -54], [38, 26], [100, 106], [222, 180], [400, 420], [-400, 420], [-200, 190], [-86, 98], [-18, -10]], [[2, -62], [196, -82], [G, -100], [G, 420], [400, 420], [222, 180], [100, 106], [38, 26]]];
      const v = [[34, -46, 5], [-62, 20, -6], [2, 34, 0], [66, 18, 6]], e = ease.out(gone);
      cut.forEach((P0, i) => { const P = P0.map(p => [p[0] * Q, p[1] * Q]); c.save(); view(c); c.translate(CX + v[i][0] * e, CY + v[i][1] * e + 40 * gone * gone); c.rotate(v[i][2] * D2R * e); c.beginPath(); P.forEach((p, j) => j ? c.lineTo(p[0], p[1]) : c.moveTo(p[0], p[1])); c.closePath(); c.clip(); c.translate(-CX, -CY);
        c.transform(1 / (k * z), 0, 0, 1 / (k * z), -(W / 2 - X * z + sx) / z, -(H / 2 - Y * z + sy) / z); c.globalAlpha = .96 * Math.pow(1 - gone, 1.5); c.drawImage(A1, 0, 0); c.restore(); });
    }
  }
  // what he has written
  if (t > T.s1) { clear(d1); strokes(d1, t); put(A1); }
  // where he was a moment ago
  for (const g of S.ghosts) { clear(d2); const keep = S.o; body(d2, joints(g.o), g.o, INK, true); head(d2, joints(g.o), INK, 1); S.o = keep; put(A2, .20 * (1 - (t - g.t) / .17)); }
  // him
  S.lookNow = 1 - 2 * smooth(seg(t, T.flick + 1.0, T.flick + 1.35));
  S.calm = Math.max(1 - seg(t, T.foe, T.coil), seg(t, T.flick + .9, T.flick + 1.4));
  S.gleam = Math.exp(-Math.pow((t - T.open - .12) / .16, 2)) + .7 * Math.exp(-Math.pow((t - T.s1 + .12) / .10, 2)) + .5 * Math.exp(-Math.pow((t - T.flick - 1.5) / .2, 2));
  const blink = 1 - Math.exp(-Math.pow((t - T.flick - 2.15) / .05, 2)), open = smooth(seg(t, T.open, T.open + .16)) * blink;
  clear(d2);
  scarfTail(d2, S.tails[1], 7, 12, 5);
  body(d2, J, o, INK, false);
  scarfTail(d2, S.tails[0], 7.5, 13.5, 1);
  head(d2, J, INK, Math.abs(S.lookNow) < .25 ? .25 * Math.sign(S.lookNow || 1) : S.lookNow);
  scarfWrap(d2, J, S.lookNow < 0 ? S.lookNow : S.lookNow);
  grain(d2, .13);
  put(A2);
  eyeTrail(c); eyes(c, J, S.lookNow, open);
  // ink in the air
  c.fillStyle = INK; for (const d of S.drops) if (d.life >= 0) { const v = Math.hypot(d.vx, d.vy), a = Math.atan2(d.vy, d.vx); c.beginPath(); c.ellipse(d.x, d.y, d.r * (1 + Math.min(v / 420, 3)), d.r * (1 - Math.min(v / 1900, .5)), a, 0, 7); c.fill(); }
  // specks on the wind
  for (let i = 0; i < 46; i++) { const p = i * 137.5 % 1, sp = 60 + i * 29 % 70, x = ((i * 211.7 - t * sp * 1.6) % 1700 + 1700) % 1700 - 200, y = ((i * 97.3 + t * sp * .5) % 760 + 760) % 760 - 30 + Math.sin(t * 1.4 + i) * 9; c.fillStyle = i % 3 ? 'rgba(255,251,240,.85)' : 'rgba(70,62,58,.28)'; c.beginPath(); c.ellipse(x, y, 1.1 + i % 4 * .5, 1 + i % 3 * .4, 0, 0, 7); c.fill(); }
  // edge of the sheet, a little darker
  flat(c); const g = c.createRadialGradient(W * k / 2, H * k * .5, H * k * .45, W * k / 2, H * k * .5, W * k * .66); g.addColorStop(0, 'rgba(60,44,30,0)'); g.addColorStop(1, 'rgba(60,44,30,.30)'); c.fillStyle = g; c.fillRect(0, 0, W * k, H * k);
}
function step(dt) {
  const n = Math.max(1, Math.round(dt * 240)); for (let i = 0; i < n; i++) {
    S.clock += dt / n; if (S.stop > 0) { S.stop -= dt / n; continue; }
    const p = S.tip && S.tip.slice(), hx = S.J && S.J.H[0]; advance(dt / n);
    const h = S.J.hN, d = S.J.bd, q = add(h, d, 120); if (S.lastTip) { const v = [(q[0] - S.lastTip[0]) * n / dt / 10, (q[1] - S.lastTip[1]) * n / dt / 10]; S.tipV = S.tipV ? [lerp(S.tipV[0], v[0], .08), lerp(S.tipV[1], v[1], .08)] : v; } S.lastTip = q;
    if (hx != null) S.hv = lerp(S.hv || 0, (S.J.H[0] - hx) * n / dt, .06);
  }
}
window.Fight = { T, setup(canvas, k = 1) { K = k; canvas.width = W * k; canvas.height = H * k; A1 = layer(W * k, H * k); A2 = layer(W * k, H * k); paint(k); reset(); return canvas.getContext('2d'); }, reset, step, draw, sim, state: () => S };
})();
