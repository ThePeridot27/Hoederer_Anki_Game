/* The medic's shelf, the records room (D120), and what goes on in it. DON'T TELL THE PLAYER WHAT IS IN HERE: he wants to find it himself.
   It is uneasy while the lamps are few and at rest when they all burn. Rules: about one small thing a minute, at the edges, never the same as the last three; nothing
   begins because of an answer, nothing right after a miss; no sudden noise, no light that jumps (every change takes a quarter of a second or more). Off means nothing at all. */
(function () {
  "use strict";
  var R = { level: 2, cut: ["A", "A", "A"], edge: [[-1, -1], [.183, .183], [.3405, .440]], next: null, ready: null, air: 0, now: null, begin: begin, step: step, turn: turn, quiet: function (s) { calm = Math.max(calm, s); }, gain: gain, some: some, events: null };
  var clock = 0, due = 30, calm = 0, moved = -40, ev = null, past = [], X = null, lit = [0, 0, 0, 0, 0, 0, 0], busy = false;
  function ss(a, b, x) { x = Math.min(1, Math.max(0, (x - a) / (b - a))); return x * x * (3 - 2 * x); }
  function hold(t, a, b, up, down) { return ss(a, a + up, t) * (1 - ss(b - down, b, t)); }
  function still() { return { pass: [0, .1, 0], dark: [0, 0, .1, 0], eyes: null, dust: null, paper: null, breath: null, add: [0, 0, 0, 0, 0, 0, 0], dim: [1, 1, 1, 1, 1, 1, 1], stop: 0 }; }
  function begin(p) { R.now = still(); ev = null; past = []; clock = 0; due = 24 + Math.random() * 22; moved = -30; R.next = R.ready = null; busy = false; var k = R.level === 0 ? 0 : p; R.cut = [k > .30 ? "B" : "A", k > .5 ? "C" : k > .22 ? "B" : "A", "A"]; }
  R.now = still();
  /** cold, l1 to l4, door, stove */
  function gain(p, t, s, flick) {
    var e = R.now, q = s === 2 ? [.52, 1.0 * flick(t, 1, .09), 1.0 * flick(t, 2, .09), 1.05 * flick(t, 3, .08), 1.05 * flick(t, 4, .08), 1.05 * flick(t, 6, .03), 1.15 * flick(t, 9, .26)]
      : [.30 + .06 * p, (1.12 + .08 * p) * flick(t, 1, .11), ss(.13, .25, p) * 1.05 * flick(t, 2, .10), ss(.38, .50, p) * 1.25 * flick(t, 3, .10), ss(.62, .74, p) * 1.25 * flick(t, 4, .10), .024, 0];
    return q.map(function (v, i) { return v * e.dim[i] + e.add[i] * flick(t, 11 + i, .30); });
  }
  // w: how likely for p; lo: also when horror is reduced; go: what it does at t seconds; snd: what is heard, and when
  var EV = {
    lamp4: { w: function (p) { return p < .60 ? 1.1 : 0; }, len: 9, snd: [[0, "click", { g: .20, pan: -.25, lp: 1400 }]], go: function (t, e) { e.add[4] = 1.15 * hold(t, .15, 8.6, .9, 1.4); } },
    nearer: { w: function (p) { return p < .36 ? .7 : 0; }, len: 12.5, snd: [[0, "click", { g: .18, pan: -.2, lp: 1200 }], [4.4, "click", { g: .24, pan: -.3, lp: 2000 }]], go: function (t, e) { e.add[4] = 1.1 * hold(t, .1, 4.8, .8, .9); e.add[3] = 1.2 * hold(t, 4.8, 10.6, .7, 1.2); } },
    someone: { w: function (p) { return p < .70 ? 1.1 : 0; }, len: 8.5, snd: [[2.3, "step", { g: .17, pan: -.3, lp: 750 }], [3.2, "step", { g: .20, pan: -.27, lp: 750 }], [4.1, "step", { g: .16, pan: -.24, lp: 750 }]], go: function (t, e) { e.add[5] = .42 * hold(t, 0, 8.4, 1.6, 2); e.pass = [.215 + .10 * ss(1.9, 4.9, t), .0145, hold(t, 1.7, 5.2, .5, .5) * .95]; } },
    stands: { w: function (p) { return p < .5 ? .6 : 0; }, len: 9, go: function (t, e) { e.add[5] = .30 * hold(t, 0, 9, 2, 1.2); e.pass = [.2640, .0145, hold(t, .1, 7.3, .1, .35)]; } },
    eyes: { w: function (p) { return .9; }, lo: 1, len: 9, go: function (t, e) { var b = 1 - hold(t, 2.6, 2.95, .12, .12) - hold(t, 5.9, 6.2, .1, .1); e.eyes = { at: [.2591, .594, 10.2], k: 1 * hold(t, .2, 8.4, .8, .9) * b }; } },
    halt: { w: function (p) { return p < .72 ? 1 : 0; }, len: 7, snd: [[0, "hush", 5.2]], go: function (t, e) { e.stop = hold(t, 0, 6.6, .7, 1.4); } },
    dust: { w: function () { return 1; }, lo: 1, len: 5.4, snd: [[.1, "roof", { g: .15, pan: -.2, lp: 420 }], [1.0, "roof", { g: .18, pan: -.05, lp: 420 }], [2.0, "roof", { g: .13, pan: .1, lp: 420 }]], go: function (t, e) { e.dust = { k: t / 5, at: [.30, 5.0 - .5 * ss(0, 2.4, t), 3.05] }; } },
    window: { w: function (p) { return p < .6 ? .9 : 0; }, len: 6.5, go: function (t, e) { e.dark = [.248, .339, .040, .97 * hold(t, .1, 6.3, .6, .8)]; } },
    dip: { w: function (p) { return p < .7 ? .8 : 0; }, lo: 1, len: 5, snd: [[.2, "sough", { g: .10, pan: -.5, lp: 1200 }]], go: function (t, e) { e.dim[1] = 1 - .58 * hold(t, .1, 4.6, .8, 2); e.dim[2] = 1 - .4 * hold(t, .5, 4.8, .8, 2); } },
    breath: { w: function (p) { return p < .66 ? .9 : 0; }, len: 5.5, snd: [[.3, "sough", { g: .12, pan: -.25, lp: 1000 }]], go: function (t, e) { e.breath = { k: t / 5.5, at: [.40, 6.3, 1.50] }; } },
    paper: { w: function () { return .9; }, lo: 1, len: 4.6, snd: [[0, "paper", { g: .26, pan: -.1, lp: 3500 }], [4.2, "paper", { g: .20, pan: -.2, lp: 2400 }]], go: function (t, e) { e.paper = { k: t / 4.4, at: [.50, 4.7, 1.9] }; } },
    drawer: { w: function (p) { return p < .72 ? .9 : 0; }, len: 3.4, snd: [[.1, "drawer", { g: .13, pan: .55, lp: 2200 }]], go: function () { } }
  }; R.events = EV;
  function pick(p) { var L = Object.keys(EV).filter(function (k) { return past.indexOf(k) < 0 && (R.level > 1 || EV[k].lo) && EV[k].w(p) > 0; }), sum = L.reduce(function (a, k) { return a + EV[k].w(p); }, 0), u = Math.random() * sum; for (var i = 0; i < L.length; i++) { u -= EV[L[i]].w(p); if (u <= 0) return L[i]; } return L[0]; }
  function some(k) { if (ev) return ev.k; k = k || pick(R.p || 0); if (!k) return null; ev = { k: k, t: 0, said: 0 }; past.push(k); if (past.length > 4) past.shift(); return k; }
  function step(dt, now, x) {
    X = x; R.p = now.p; R.stage = now.stage; clock += dt; calm = Math.max(0, calm - dt); var e = R.now = still();
    if (now.stage === 1) {
      if (!ev && R.level && !x.calm && clock > due) { if (calm > 0) due = clock + calm + 2; else some(); }
      if (ev) { var E = EV[ev.k]; ev.t += dt; E.go(ev.t, e); (E.snd || []).forEach(function (s, i) { if (ev.t >= s[0] && ev.said <= i) { ev.said = i + 1; x.tell("snd", s); } }); if (ev.t >= E.len) { ev = null; due = clock + (now.p < .5 ? 38 + Math.random() * 38 : 60 + Math.random() * 55) * (R.level < 2 ? 1.6 : 1); } }
    } else { ev = null; R.ready = null; var c = clock % 19, b = 1 - hold(c, 6, 6.5, .2, .2) - hold(c, 6.9, 7.3, .15, .15); e.eyes = R.cat && !x.calm ? { at: [R.cat[0], R.cat[1], R.cat[2] - .06], m: .52, k: .55 * hold(c, 1, 11.5, 1.6, 2.2) * b, col: [.85, .92, .45] } : null; }
    if (!x.calm) R.air += dt * (1 - e.stop); if (R.next) { var n = R.next; n[2] += dt / (x.calm ? .01 : .38); if (n[2] >= 1) { R.cut[n[0]] = n[1]; R.next = null; x.sweep(); } }
  }
  /** A card changes, the eye is on it: now and then something in the room stands elsewhere. Its pictures are fetched at one card and shown at a later one, so that it
      really happens while one looks at the card. The thing under the sheet only ever comes nearer. */
  function turn(p) {
    if (R.ready) { if (!R.next && calm <= 0 && R.stage === 1) { R.next = R.ready; R.ready = null; moved = clock; if (R.next[0] === 2 && Math.random() < .6) X.tell("snd", [0, "drawer", { g: .08, pan: .5, lp: 1500 }]); } return; }
    if (!R.level || R.next || busy || !X || clock - moved < (p < .5 ? 45 : 85) || Math.random() > (p < .5 ? .6 : .35)) return; var L = [], c = R.cut;
    ["A", "B", "C"].forEach(function (v) { if (v !== c[0]) L.push([0, v, 1]); }); if (c[2] !== "A") L.push([2, "A", p > .45 ? 3 : 1]); else if (p < .62) { L.push([2, "C", .8]); L.push([2, "B", .8]); } if (R.level > 1) { if (c[1] === "A" && p > .10) L.push([1, "B", 1.6]); if (c[1] === "B" && p > .34) L.push([1, "C", 1.6]); }
    var sum = L.reduce(function (a, q) { return a + q[2]; }, 0), u = Math.random() * sum, q = L[0]; for (var i = 0; i < L.length; i++) { u -= L[i][2]; if (u <= 0) { q = L[i]; break; } } busy = true; X.layers(q[1]).then(function () { busy = false; if (R.stage === 1) R.ready = [q[0], q[1], 0]; }, function () { busy = false; });
  }
  window.Room = R;
})();
