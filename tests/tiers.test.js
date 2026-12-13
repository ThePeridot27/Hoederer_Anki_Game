// The vocab gate (D64): a tiered line shows the highest tier whose words the player knows.
// node tests/tiers.test.js
const path = require("path");
require(path.join(__dirname, "..", "addon", "web", "js", "tiers.js"));
const T = globalThis.Tiers;
let n = 0;
function ok(cond, msg) { if (!cond) { console.error("FAIL " + msg); process.exit(1); } n++; }

const line = "Hoederer: ⟦W: Drink. «水/みず/water». Slowly.⟧⟦S⦂水,飲む⦂水《みず》だ。飲《の》め。⟨Water. Drink.⟩⟧⟦F⦂水,飲む,急ぐ⦂水《みず》だ。ゆっくり飲《の》め。急《いそ》ぐと吐《は》くぞ。⟨Water. Drink slowly.⟩⟧";
const none = {}, some = { 水: 1, 飲む: 1 }, all = { 水: 1, 飲む: 1, 急ぐ: 1 };

let r = T.resolve(line, none, 1);
ok(r.tier === "W" && r.text.startsWith("Hoederer: Drink.") && r.text.indexOf("⟦") < 0, "nothing known: the woven line");
r = T.resolve(line, some, 1);
ok(r.tier === "S" && r.text === "Hoederer: 水《みず》だ。飲《の》め。⟨Water. Drink.⟩", "simple words known: the simple line");
r = T.resolve(line, all, 2);
ok(r.tier === "S", "full words known but stage 2: still simple");
r = T.resolve(line, all, 3);
ok(r.tier === "F" && r.text.indexOf("ゆっくり") > 0, "stage 3 and all words known: full");
r = T.resolve(line, some, 3);
ok(r.tier === "S", "stage 3 but one full word unknown: simple");
const forced = "Hoederer: ⟦W: I gave the order.⟧⟦F!⦂命令⦂命令《めいれい》したのは俺《おれ》だ。⟨I gave the order.⟩⟧";
ok(T.resolve(forced, { 命令: 1 }, 1).tier === "F", "F! shows full at any stage when the words are known");
ok(T.resolve(forced, {}, 4).tier === "W", "F! still needs its words");
const plain = "Hoederer: 水《みず》だ。⟨Water.⟩";
ok(T.resolve(plain, none, 1).tier === null && T.resolve(plain, none, 1).text === plain, "untiered lines pass through");
const choice = "⟦W: I can walk.⟧⟦S⦂歩く⦂「歩《ある》けます。」⟨I can walk.⟩⟧";
ok(T.resolve(choice, { 歩く: 1 }, 1).text === "「歩《ある》けます。」⟨I can walk.⟩", "choices resolve the same way");
ok(T.resolve("⟦W: x⟧⟦S⦂⦂ふん。⟨Hm.⟩⟧", none, 1).tier === "S", "a tier with no deck words always passes");
console.log("tiers: " + n + " checks passed");
