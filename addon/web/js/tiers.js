/* The vocab gate for tiered lines (D64).
 * A tiered line holds up to three versions of the same line:
 *   ⟦W: English with «woven» words⟧⟦S⦂水,飲む⦂simple Japanese⟨tr⟩⟧⟦F⦂…⦂full Japanese⟨tr⟩⟧
 * The build writes in the deck words each Japanese tier uses. The game shows the highest
 * tier whose words the player knows (card in review, interval of 3+ days): Full only from
 * stage 3 (Comrade) unless the line forces it with F!, then Simple, then the woven line.
 */
(function (root) {
  "use strict";
  var BLOCK = /⟦([WSF])(!?)(?:⦂([^⦂⟧]*)⦂)?:?\s*([^⟧]*)⟧/g;
  var FULL_STAGE = 3;

  function parse(text) {
    var segs = {}, first = -1, last = -1, m;
    BLOCK.lastIndex = 0;
    while ((m = BLOCK.exec(text))) {
      if (first < 0) first = m.index;
      last = BLOCK.lastIndex;
      segs[m[1]] = { text: m[4], force: m[2] === "!", words: (m[3] || "").split(",").filter(Boolean) };
    }
    if (first < 0) return null;
    return { prefix: text.slice(0, first), suffix: text.slice(last), segs: segs };
  }

  function knowsAll(words, known) {
    for (var i = 0; i < words.length; i++) if (!known[words[i]]) return false;
    return true;
  }

  function pick(segs, known, stage) {
    known = known || {};
    var f = segs.F, s = segs.S;
    if (f && (f.force || (stage || 1) >= FULL_STAGE) && knowsAll(f.words, known)) return "F";
    if (s && knowsAll(s.words, known)) return "S";
    if (segs.W) return "W";
    return s ? "S" : "F";
  }

  // Returns {text, tier}; tier is null for a plain line.
  function resolve(text, known, stage) {
    var p = parse(String(text));
    if (!p) return { text: text, tier: null };
    var tier = pick(p.segs, known, stage);
    return { text: (p.prefix + p.segs[tier].text + p.suffix).replace(/\s+$/, ""), tier: tier };
  }

  root.Tiers = { parse: parse, pick: pick, resolve: resolve, FULL_STAGE: FULL_STAGE };
})(typeof window !== "undefined" ? window : globalThis);
