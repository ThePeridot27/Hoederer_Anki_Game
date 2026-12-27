/* answers.js without a sound card: the draw, the order of things, what stands in when nothing is ready. */
const fs = require("fs"), path = require("path"), vm = require("vm"), assert = require("assert");
const SND = path.join(__dirname, "../addon/web/sounds/answers"), files = {};
for (const t of fs.readdirSync(SND)) files[t] = Object.fromEntries(fs.readdirSync(path.join(SND, t)).map(f => [f.slice(0, -4), t + "/" + f]));
let clock = 0, played = [], stopped = 0, shields = 0, broken = () => false;
const param = () => ({ value: 1, cancelScheduledValues() {}, setTargetAtTime() {}, setValueAtTime() {} });
const ctx = { get currentTime() { return clock / 1000; }, createBufferSource: () => ({ connect() {}, start() { played.push(this.buffer); }, stop() { stopped++; } }), createGain: () => ({ gain: param(), connect() {} }) };
const w = { performance: { now: () => clock }, setTimeout: (f) => { f(); }, Math, Promise };
w.window = w; w.Sfx = { volume: .5, bus: () => ({ ctx, hold: {} }), decode: u => ({ then(ok, no) { if (broken(u)) no(new Error(u)); else ok(u); return { then(f) { f(); } }; } }), play(k) { if (k === "shield") shields++; } };
vm.createContext(w); vm.runInContext(fs.readFileSync(path.join(__dirname, "../addon/web/js/answers.js"), "utf8"), w);
const A = w.Answers; let n = 0; const ok = (c, m) => { n++; assert(c, m); };
A.init(files, { hit: ["/_addons/x/web/sounds/hit_01.ogg"] });
ok(A.ORDER.join() === "door,pool,clock,tape,signal,siren" && A.ORDER.every(t => files[t]), "every theme has its folder");

// the draw: all six come, never one of the last two
let last = [], seen = {}; for (let i = 0; i < 900; i++) { const t = A.draw("lot", last); if (last.includes(t)) assert.fail("again: " + t); seen[t] = (seen[t] || 0) + 1; last = last.concat(t).slice(-2); }
ok(Object.keys(seen).length === 6 && Object.values(seen).every(v => v > 90), "all six come about as often: " + JSON.stringify(seen));
ok(A.draw("clock", ["clock", "clock"]) === "clock", "a theme that is set always comes"); ok(A.draw("lamps", []) === null, "lamps: none of them"); ok(A.begin({ want: "lamps" }) === null && !A.right(1) && !A.wrong(false), "then the lamps speak");

for (const t of A.ORDER) {
  ok(A.begin({ want: t }) === t && A._state().ready === (t === "tape" ? 26 : Object.keys(files[t]).length), t + " is unpacked: " + A._state().ready); played = [];
  const goes = t === "tape" || t === "signal";
  for (let i = 1; i <= 23; i++) { clock += 3000; ok(A.right(i), `${t}: right ${i}`); ok(A.wait() === (i % 10 ? .6 : 1.2), "the word waits"); clock += 400; ok(A.wait() === 0, "but only for its own answer"); }
  const names = played.map(p => p.split("/")[1].slice(0, -4));
  names.forEach((x, i) => { const k = i + 1; if (k % 10 === 0) ok(/^tenth_/.test(x), `${t} ${k}: ${x}`); else if (goes) ok(x === "right_" + ((k - Math.floor(k / 10) - 1) % 18 + 1), `${t} plays on: ${k} ${x}`); else ok(new RegExp("^right_" + k % 10 + "[ab]$").test(x), `${t} ${k}: ${x}`); });
  if (goes) { A.wrong(false); A.right(1); ok(A._state().place === 4, "and a miss doesn't wind it back"); } // 21 pieces of 18 were heard: the fourth is next
  played = []; for (let i = 0; i < 40; i++) { ok(A.wrong(false), t + ": wrong"); } const ws = played.map(p => p.split("/")[1].slice(0, -4));
  ok(new Set(ws).size === 5 && ws.every((x, i) => !i || x !== ws[i - 1]), `${t}: five ways, never one twice running: ${[...new Set(ws)]}`);
  if (t === "tape") ok(new Set(ws.map(x => x.slice(-1))).size === 1, "one song a session");
  A.right(1); ok(A.last && A.sound(A.last), "the halls can give it back"); A.wrong(false); ok(!/wrong/.test(A.last), "but never a wrong one");
}
A.begin({ want: "door" }); shields = 0; A.wrong(true); ok(shields === 1, "the shield is heard when it takes one");
A.settle(); ok(A._state().now === null, "a card later it lets go"); A.right(10); A.settle(); ok(/tenth/.test(A._state().now), "a tenth rings on"); A.end(); ok(!A.theme && !A.right(1) && A.calm === 1, "over is over");
broken = u => /right_[2-9]|tenth/.test(u); A.begin({ want: "door" }); played = []; ok(A.right(7) && /right_1/.test(played[0]), "not ready: a step before it"); ok(!A.right(10), "no tenth ready: the lamps' tenth stands in"); broken = () => true; A.begin({ want: "pool" }); ok(!A.right(1) && !A.wrong(false), "nothing loads: the lamps"); broken = () => false;
A.init(files, { hit: ["/_addons/x/user_files/sounds/hit.ogg"], miss: ["/_addons/x/web/sounds/miss_01.ogg"] }); A.begin({ want: "door" }); ok(!A.right(1) && A.wrong(false), "what the player put in place of a sound stays his");
w.Sfx.volume = 0; played = []; A.init(files, {}); A.begin({ want: "door" }); ok(A.right(1) && !played.length, "silence is silence");
console.log(`answers: ${n} checks passed`);
