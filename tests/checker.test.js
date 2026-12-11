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
