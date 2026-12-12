// Run: node tests/checker.test.js
const assert = require("assert");
const C = require("../addon/web/js/checker.js");

const cases = [
  // [input, readings, expected verdict]
  ["taiin", ["たいいん"], "right"],
  ["たいいん", ["たいいん"], "right"],
  ["タイイン", ["たいいん"], "right"],
  ["ｔａｉｉｎ", ["たいいん"], "right"],
  ["tai in", ["たいいん"], "right"],
  ["ko-hi-", ["コーヒー"], "right"],
  ["kouhii", ["コーヒー"], "right"],
  ["koohii", ["コーヒー"], "typo"],
  ["terebi", ["テレビ"], "right"],
  ["se-ta-", ["セーター"], "right"],
  ["hitotsu", ["ひとつ"], "right"],
  ["hitotu", ["ひとつ"], "right"],
  ["hitosu", ["ひとつ"], "typo"],
  ["itsu", ["ひとつ"], "wrong"],
  ["", ["ひとつ"], "empty"],
  ["退院", ["たいいん"], "kanji"],
  ["shinbun", ["しんぶん"], "right"],
  ["kan", ["かん"], "right"],
  ["gakkou", ["がっこう"], "right"],
  ["gakou", ["がっこう"], "typo"],
  ["ni", ["に"], "right"],
  ["i", ["に"], "wrong"], // single kana: no typo leniency
  ["ue", ["うえ", "かみ"], "right"],
  ["kami", ["うえ", "かみ"], "right"],
  ["〜kata", ["かた"], "right"],
];

let failed = 0;
for (const [input, readings, expected] of cases) {
  const got = C.check(input, readings).verdict;
  if (got !== expected) {
    failed++;
    console.error(`FAIL ${JSON.stringify(input)} vs ${readings}: expected ${expected}, got ${got} (${C.norm(input)})`);
  }
}
// alternate readings accepted by the player count as right, and are marked
const alt = C.check("ichi", ["ひと"], ["いち"]);
assert.strictEqual(alt.verdict, "right");
assert.strictEqual(alt.alt, true);
assert.strictEqual(C.lev("かいしゃ", "かいしや"), 1);

if (failed) {
  console.error(`${failed} of ${cases.length} cases failed`);
  process.exit(1);
}
console.log(`checker: ${cases.length + 3} checks passed`);

// ---------- studies mode ----------
const textCases = [
  ["Abraham Maslow", ["Abraham Maslow", "Maslow"], "right"],
  ["maslow", ["Abraham Maslow", "Maslow"], "right"],
  ["Maslo", ["Abraham Maslow", "Maslow"], "typo"],
  ["Freud", ["Abraham Maslow", "Maslow"], "wrong"],
  ["classical conditioning", ["Classical conditioning"], "right"],
  ["clasical conditioning", ["Classical conditioning"], "typo"],
  ["operant conditioning", ["Classical conditioning"], "wrong"],
  ["the amygdala", ["Amygdala"], "right"],
  ["Piaget", ["Jean Piaget"], "wrong"],
  ["Jean Piaget.", ["Jean Piaget"], "right"],
  ["Wundt", ["Wilhelm Wundt / Wundt"].flatMap((s) => s.split(" / ")), "right"],
  ["", ["Wundt"], "empty"],
  ["1879", ["1879"], "right"],
  ["1878", ["1879"], "typo"],
  ["Bandura", ["Bandura"], "right"],
  ["Bandúra", ["Bandura"], "right"],
];
let textFailed = 0;
for (const [input, answers, expected] of textCases) {
  const got = C.checkText(input, answers).verdict;
  if (got !== expected) { textFailed++; console.error(`FAIL text ${JSON.stringify(input)} vs ${answers}: expected ${expected}, got ${got}`); }
}
if (textFailed) { console.error(`${textFailed} studies cases failed`); process.exit(1); }
console.log(`studies checker: ${textCases.length} checks passed`);
