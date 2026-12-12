/* Reading checker: turns what the player typed into comparable kana and judges it.
 * Works in Anki's web view (global `Checker`) and in Node for tests (module.exports).
 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) {
    module.exports = factory(require("../vendor/wanakana.min.js"));
  } else {
    root.Checker = factory(root.wanakana);
  }
})(typeof self !== "undefined" ? self : this, function (wanakana) {
  "use strict";

  var STRIP = /[〜~\s　。.、,！!？?「」()（）・\-]/g;
  // vowel of each hiragana, used to resolve the long-vowel mark ー
  var VOWEL_ROWS = {
    "あ": "あかがさざただなはばぱまやらわぁゃ",
    "い": "いきぎしじちぢにひびぴみりぃ",
    "う": "うくぐすずつづぬふぶぷむゆるぅゅっ",
    "え": "えけげせぜてでねへべぺめれぇ",
    "お": "おこごそぞとどのほぼぽもよろをぉょ",
  };
  var VOWEL_OF = {};
  Object.keys(VOWEL_ROWS).forEach(function (v) {
    VOWEL_ROWS[v].split("").forEach(function (ch) { VOWEL_OF[ch] = v; });
  });
  // ー after an o-sound is read as う (こーひー = こうひい), matching how words are spelled in kana
  var LONG_FOR = { "あ": "あ", "い": "い", "う": "う", "え": "え", "お": "う" };

  function kataToHira(s) {
    var out = "";
    for (var i = 0; i < s.length; i++) {
      var c = s.charCodeAt(i);
      out += c >= 0x30a1 && c <= 0x30f6 ? String.fromCharCode(c - 0x60) : s[i];
    }
    return out;
  }

  function resolveLongVowels(s) {
    var out = "";
    for (var i = 0; i < s.length; i++) {
      if (s[i] === "ー" && out.length) {
        var v = VOWEL_OF[out[out.length - 1]];
        out += v ? LONG_FOR[v] : "";
      } else {
        out += s[i];
      }
    }
    return out;
  }

  /** Romaji and leftover latin letters become kana; everything ends up as plain hiragana. */
  function norm(input) {
    var s = String(input || "").normalize("NFKC").trim().toLowerCase();
    if (/[a-z]/.test(s) && wanakana) s = wanakana.toKana(s);
    s = kataToHira(s);
    s = resolveLongVowels(s);
    return s.replace(STRIP, "");
  }

  function lev(a, b) {
    if (a === b) return 0;
    var prev = [], cur = [], i, j;
    for (j = 0; j <= b.length; j++) prev[j] = j;
    for (i = 1; i <= a.length; i++) {
      cur = [i];
      for (j = 1; j <= b.length; j++) {
        cur[j] = Math.min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
      }
      prev = cur;
    }
    return prev[b.length];
  }

  /**
   * verdict: "empty" | "kanji" (typed kanji, not a reading) | "right" | "typo" (one slip) | "wrong"
   */
  function check(input, readings, alts) {
    var n = norm(input);
    if (!n) return { verdict: "empty", typed: n };
    if (/[一-龯㐀-䶿]/.test(n)) return { verdict: "kanji", typed: n };
    var all = (readings || []).concat(alts || []);
    var best = null, bestD = Infinity;
    for (var i = 0; i < all.length; i++) {
      var r = norm(all[i]);
      if (!r) continue;
      if (r === n) return { verdict: "right", typed: n, matched: all[i], alt: i >= (readings || []).length };
      var d = lev(n, r);
      if (d < bestD) { bestD = d; best = all[i]; }
    }
    if (bestD === 1 && n.length >= 2) return { verdict: "typo", typed: n, closest: best };
    return { verdict: "wrong", typed: n, closest: best };
  }

  // ---------- studies mode: short answers in Latin script ----------
  var ARTICLES = /\b(a|an|the)\b/g;

  /** Lowercase, accents and punctuation removed, articles dropped, spaces collapsed. */
  function normText(input) {
    var s = String(input || "").normalize("NFKD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
    s = s.replace(/[^\p{L}\p{N}\s]/gu, " ").replace(ARTICLES, " ");
    return s.replace(/\s+/g, " ").trim();
  }

  function typoAllowance(len) {
    if (len < 3) return 0;
    if (len <= 10) return 1;
    if (len <= 20) return 2;
    return 3;
  }

  /** verdict: "empty" | "right" | "typo" | "wrong" */
  function checkText(input, answers, alts) {
    var n = normText(input);
    if (!n) return { verdict: "empty", typed: String(input || "").trim() };
    var all = (answers || []).concat(alts || []);
    var best = null, bestD = Infinity, bestLen = 0;
    for (var i = 0; i < all.length; i++) {
      var r = normText(all[i]);
      if (!r) continue;
      if (r === n || r.replace(/ /g, "") === n.replace(/ /g, "")) {
        return { verdict: "right", typed: String(input).trim(), matched: all[i], alt: i >= (answers || []).length };
      }
      var d = lev(n, r);
      if (d < bestD) { bestD = d; best = all[i]; bestLen = r.length; }
    }
    if (bestD <= typoAllowance(bestLen)) return { verdict: "typo", typed: String(input).trim(), closest: best };
    return { verdict: "wrong", typed: String(input).trim(), closest: best };
  }

  return { norm: norm, check: check, lev: lev, kataToHira: kataToHira, normText: normText, checkText: checkText };
});
