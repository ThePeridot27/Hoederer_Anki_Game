// The places of the medic's shelf (D120), as far as they go without a picture: which one when, whose light the constellations have, which sounds there are.
const fs = require("fs"), path = require("path"), vm = require("vm"), assert = require("assert");
const js = path.join(__dirname, "..", "addon", "web", "js"), sounds = path.join(__dirname, "..", "addon", "web", "sounds");
const box = { window: {}, Math, console, Float32Array, setInterval() {}, clearInterval() {}, setTimeout, performance };
box.window.window = box.window; vm.createContext(box);
for (const f of ["shelf_sky.js", "shelf_room.js", "shelf_sounds.js", "shelf.js"]) vm.runInContext(fs.readFileSync(path.join(js, f), "utf8"), box);
const { Shelf, Night, ShelfSound, Room } = box.window; let n = 0; const ok = (v, m) => { n++; assert.ok(v, m); };

// one a day: each once in four days, never the same two days running, and the day alone decides
const seen = {}; let alike = 0;
for (let d = 0; d < 4000; d++) {
  const t = Shelf.themeFor(d); ok(Shelf.names.includes(t)); ok(t === Shelf.themeFor(d)); ok(t !== Shelf.themeFor(d + 1), "twice running at day " + d); seen[t] = (seen[t] || 0) + 1;
  if (d % 4 === 0) ok(new Set([0, 1, 2, 3].map(i => Shelf.themeFor(d + i))).size === 4, "four days, four places"); if (t === Shelf.themeFor(d + 4)) alike++;
}
ok(Object.values(seen).every(v => v === 1000)); ok(alike > 700 && alike < 1300, "the order isn't the same every time: " + alike);

// the constellations fill with the day: never back, all of them when it is done, and a topic's own cards first
const rnd = Night.rng(7);
for (let run = 0; run < 400; run++) {
  const T = Array.from({ length: 1 + Math.floor(rnd() * 9) }, (_, i) => ({ name: "t" + i, all: 5 + Math.floor(rnd() * 40), have: 0, today: 0 })), figs = [];
  T.forEach((t, i) => { const of = i ? 1 + Math.floor(rnd() * 3) : 2; for (let k = 0; k < of; k++) figs.push({ topic: i, part: k, of }); });
  const goal = 10 + Math.floor(rnd() * 80); let was = Night.lights(figs, T, 0); ok(was.every(v => v === 0), "dark at first");
  for (let c = 1; c <= goal; c++) {
    const i = Math.floor(Math.pow(rnd(), 2) * T.length), first = T.every(t => !t.today); T[i].today++; const now = Night.lights(figs, T, c / goal);
    now.forEach((v, k) => ok(v >= was[k] - 1e-3 && v <= 1, "it never goes back")); ok(Math.abs(now.reduce((a, b) => a + b, 0) - c / goal * figs.length) < .02 * figs.length, "every card gives the same light");
    if (first && figs.length / goal < 1) ok(now.every((v, k) => !v || figs[k].topic === i), "the first card lights its own topic"); was = now;
  }
  ok(was.every(v => v === 1), "all there at the end");
}
ok(Night.lights([{ topic: 0, part: 0, of: 1 }], [{ today: 0 }], 1)[0] === 1, "a day that is done is done, whatever was counted");

// every sound that can be asked for is there
const has = f => fs.existsSync(path.join(sounds, f)), files = new Set(); ShelfSound.use("");
for (const k of Object.keys(ShelfSound.TAKES)) for (let i = 0; i < 80; i++) files.add(ShelfSound._file(k));
const ask = f => { for (let i = 0; i < 40; i++) files.add(ShelfSound._file(f)); };
for (const r of Object.values(ShelfSound.road)) { if (r.bed) ask(r.bed[0]); r.now.forEach(q => ask(q[0])); }
for (const e of Object.values(Room.events)) (e.snd || []).forEach(s => { if (s[1] !== "hush") ask(s[1]); });
for (const theme of Shelf.names) for (let stage = 1; stage < 6; stage++) for (const p of [0, .3, .6, .9, 1]) { ShelfSound.state({ theme, stage, p, road: { name: "mill" } }); const w = ShelfSound.want(); ok(Object.keys(w[0]).length, theme + " is never silent"); Object.keys(w[0]).forEach(ask); w[1].forEach(q => ask(q[0])); for (const b of Object.values(w[0])) ok(b[0] < .4, "beds stay low"); }
for (const f of files) ok(has(f), "missing " + f); ask("roll"); ok(files.size > 40);
const own = fs.readdirSync(path.join(sounds, "shelf")).map(f => "shelf/" + f); own.forEach(f => ok(files.has(f), "nobody asks for " + f));
console.log("shelf: " + n + " checks passed, " + files.size + " takes there");
