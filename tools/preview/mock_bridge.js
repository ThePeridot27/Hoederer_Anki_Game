/* Mock of the Python bridge, for previewing the UI in a plain browser.
 * ?state=unstarted (default) | siege | campaign | capped  ·  &new=1 makes contract cards new */
(function () {
  var params = new URLSearchParams(location.search);
  var mode = params.get("state") || "unstarted";
  var D = window.MOCK_DATA;
  var cards = D.cards.map(function (c, i) {
    var copy = JSON.parse(JSON.stringify(c));
    if (params.get("new") === "1") copy.kind = "new";
    if (i === 2) { copy.leech = true; copy.lapses = 5; }
    return copy;
  });
  var idx = 0;
  var S = {
    settings: { deck: "KANJI::Core 2000 kanji vocab", siege_daily_cap: 150, context_on_prompt: true, autoplay_word_audio: true,
      autoplay_sentence_audio: false, sfx_volume: 0.0, quick_mode: false, reduce_motion: false, field_overrides: {},
      portrait_zoom: Number(params.get("zoom") || 1), portrait_focus_y: Number(params.get("focus") || 15), portrait_backdrop: params.get("backdrop") || "dark", horror_effects: params.get("horror") || "full" },
    supplies: mode === "unstarted" ? 0 : 214,
    siege: { remaining: 1323, today: mode === "capped" ? 150 : 0, cap: 150, kept: 0, lost: 0, initial: null,
      started: mode !== "unstarted", backup_done: mode !== "unstarted", broken: false, days_left: 9 },
  };
  if (mode === "siege" || mode === "capped") { S.siege.initial = 1323; S.siege.kept = 61; S.siege.lost = 89; S.siege.remaining = 1173; S.siege.days_left = 8; }
  function pick(key) { var l = D.lines[key] || [""]; return l[0]; }
  function ledger() {
    var out = [];
    for (var d = 0; d < 14; d++) out.push({ day: 600 - 13 + d, answered: mode === "unstarted" ? 0 : [0, 0, 40, 85, 120, 0, 0, 30, 150, 150, 142, 150, 98, 150][d] });
    return out;
  }
  function camp() {
    var phase = mode === "campaign" ? "campaign" : "siege";
    return {
      phase: phase, deck: S.settings.deck, decks: ["Default", "KANJI::Core 2000 kanji vocab", "KANJI::Reading vocab"], today: 600,
      day_ledger: mode === "unstarted" ? { answered: 0, readings_right: 0, time_ms: 0, supplies_earned: 0 }
        : { answered: 150, readings_right: 71, time_ms: 1380000, supplies_earned: 160 },
      totals: {}, supplies: S.supplies, siege: S.siege, siege_intro: D.lines.siege_intro,
      counts: { new: 20, learning: 6, review: 143 }, settings: S.settings,
      line: mode === "unstarted" ? "" : mode === "capped" ? pick("siege_capped") : mode === "campaign" ? "Your watch. 169 words today, 20 of them new. Start." : "Wall's still standing. Get to work.",
      portrait: params.get("portrait") ? "test_portrait.png" : null, ledger: ledger(),
      clarity: { value: 100, tier: Number(params.get("clarity") || 0), missed: 0 },
    };
  }
  window.__mockBoot = function () { return Object.assign({ version: "preview" }, camp()); };
  window.__mockBridge = function (cmd, a) {
    switch (cmd) {
      case "camp": return camp();
      case "siege.begin": S.siege.started = true; S.siege.initial = S.siege.remaining; return { status: S.siege };
      case "siege.next":
      case "contract.next":
        if (idx >= cards.length || (cmd === "siege.next" && S.siege.today >= 6)) {
          return cmd === "siege.next"
            ? { done: true, broken: false, status: S.siege, line: pick("siege_debrief_mostly_lost") }
            : { done: true, counts: { new: 0, learning: 0, review: 0 }, later: 3, line: pick("contract_debrief") };
        }
        var c = cards[idx]; c.mode = cmd.split(".")[0];
        return { done: false, card: c, status: S.siege, counts: { new: 20 - Math.min(idx, 20), learning: 6, review: 143 - idx } };
      case "siege.answer":
        idx++; S.siege.today++; S.siege.remaining--; if (a.outcome === "keep") S.siege.kept++; else S.siege.lost++;
        return { leech: false, reset: a.outcome === "lost" };
      case "contract.answer": idx++; return { leech: false };
      case "undo": idx = Math.max(0, idx - 1); return { undone: "Answer Card" };
      case "settings.set": S.settings[a.key] = a.value; return { settings: S.settings };
      case "fell_back": return { line: pick("fell_back") };
      case "card.flag": return { flag: 1 };
      case "card.refresh": return { card: cards[idx] };
      default: return { ok: true };
    }
  };
})();
