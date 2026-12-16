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
  var ST = D.story;
  var seenParam = (params.get("seen") || "").split(",").filter(Boolean);
  var SP = { seen: {}, vars: {}, met: (params.get("met") || "hoederer,ilse").split(","), due: params.get("due") || "" };
  seenParam.forEach(function (id) { SP.seen[id] = 1; });
  var PORTRAITS = {};
  if (params.get("portrait")) PORTRAITS.hoederer = { url: "test_portrait.png", frame: { zoom: Number(params.get("zoom") || 1), x: 50, y: Number(params.get("focus") || 15), backdrop: params.get("backdrop") || "dark" } };
  var PLAYER = { name: "Luke", name_jp: "ルーク" };
  var MAPS = D.maps || {};
  var mapName = params.get("map") || "early";
  if (MAPS[mapName] && !seenParam.length) MAPS[mapName].seen.forEach(function (id) { SP.seen[id] = 1; });
  function storyPayload() {
    if (!ST) return { available: false, due: [], journal: [], vars: {}, met: [] };
    var mp = MAPS[mapName] || {};
    var due = SP.due ? [SP.due] : (mp.due || []);
    return { available: true, due: due.filter(function (d) { return !SP.seen[d]; }), vars: SP.vars, met: SP.met, map: mp.map,
      journal: ST.scenes.filter(function (s) { return SP.seen[s.id]; }).map(function (s) { return { id: s.id, title: s.title, part: s.part, revised: /[?&]revised=1/.test(location.search) && s.id !== "a1_night" }; }) };
  }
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
  function hist(seed, scale, newShare) {
    var out = [], names = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"], months = ["Nov", "Dec"];
    for (var ago = 29; ago >= 0; ago--) {
      seed = (seed * 9301 + 49297) % 233280; var r = seed / 233280, n = mode === "unstarted" ? 0 : (r < 0.15 ? 0 : Math.round(scale * (0.35 + r)));
      var dt = new Date(2026, 11, 14 - ago);
      out.push({ ago: ago, label: names[dt.getDay()] + " " + dt.getDate() + " " + ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"][dt.getMonth()],
        answers: n, new: Math.round(n * newShare), lost: ago > 25 ? null : Math.round(n * (0.1 + 0.15 * r)), minutes: Math.round(n * 0.25), estimated: ago > 25 });
    }
    return out;
  }
  function stats(series) {
    var week = series.filter(function (x) { return x.ago < 7; }), studied = series.filter(function (x) { return x.answers; });
    var best = studied.reduce(function (a, x) { return !a || x.answers > a.answers ? x : a; }, null);
    return { series: series, today: series[series.length - 1], streak: 6, total: 2340,
      week: { answers: week.reduce(function (a, x) { return a + x.answers; }, 0), days: week.filter(function (x) { return x.answers; }).length,
              minutes: week.reduce(function (a, x) { return a + x.minutes; }, 0), held_pct: 84 },
      average: studied.length ? Math.round(studied.reduce(function (a, x) { return a + x.answers; }, 0) / studied.length) : 0,
      best: best ? { answers: best.answers, ago: best.ago, label: best.label } : null };
  }
  function camp() {
    var phase = mode === "campaign" ? "campaign" : "siege";
    return {
      phase: phase, deck: S.settings.deck, decks: ["Default", "KANJI::Core 2000 kanji vocab", "KANJI::Reading vocab"], today: 600,
      day_ledger: mode === "unstarted" ? { answered: 0, readings_right: 0, time_ms: 0, supplies_earned: 0 }
        : { answered: 172, readings_right: 71, time_ms: 1980000, supplies_earned: 160, studies_answered: 22 },
      totals: {}, supplies: S.supplies, siege: S.siege, siege_intro: D.lines.siege_intro,
      counts: { new: 20, learning: 6, review: 143 }, settings: S.settings,
      line: mode === "unstarted" ? "" : mode === "capped" ? pick("siege_capped") : mode === "campaign" ? "Your watch. 169 words today, 20 of them new. Start." : "Wall's still standing. Get to work.",
      portrait: params.get("portrait") ? "test_portrait.png" : null, ledger: ledger(), history: { kanji: stats(hist(11, 150, 0.12)), studies: stats(hist(5, 240, 0.08)) },
      clarity: { value: 100, tier: Number(params.get("clarity") || 0), missed: 0 },
      studies: studiesInfo(),
      portraits: PORTRAITS, player: PLAYER, stage: 1, story: storyPayload(),
      study_decks: ["Default", "KANJI::Core 2000 kanji vocab", "KANJI::Reading vocab", "Psihologija", "Psiho izpit (filtered)"],
      save: { episodes: 2, latest: "Who's in the House", latest_part: "The Siege", mirror: true, restored: false },
      meters: { trust: mode === "unstarted" ? 0 : 3, respect: 0, bond: 0, stage: 1, stage_name: "Outsider", next: null, campaign: { pool: 0, secured: 0, share: 0 } },
      lang_today: { cards: mode === "unstarted" ? 0 : 57, bundles: 5, to_next_bundle: 3, bundle_size: 10, bundle_pay: 4, bundle_pay_review: 2, watch_bonus: 10, watch_done: mode === "capped" },
    };
  }
  function part(field, role, html, auto) { return { field: field, role: role, html: html, auto: auto !== false }; }
  var studyCards = [
    { cid: 9009, nid: 9009, mode: "studies", kind: "review", leech: true, lapses: 2, flag: 0, card_type: "basic", check: "self", note_type: "Psiho vprašanja",
      prompt_parts: [part("Tema", "label", "03 Teoretski pristopi"), part("Pomembnost", "badge", "★★"),
        part("Vprašanje", "question", "Katere so štiri življenjske pozicije v transakcijski analizi?")],
      prompt: "Katere so štiri življenjske pozicije v transakcijski analizi?",
      answer: "<table><tr><th>Pozicija</th><th>Kaj pomeni</th></tr><tr><td>Jaz sem OK, ti si OK</td><td>zdrava pozicija: spoštujem sebe in tebe, tudi ko se ne strinjava – blizu brezpogojnemu sprejemanju</td></tr>" +
        "<tr><td>Jaz nisem OK, ti si OK</td><td>podrejenost, strah pred zavrnitvijo, ne izraža svojih želja in potreb – »žrtev«</td></tr>" +
        "<tr><td>Jaz sem OK, ti nisi OK</td><td>obsojanje, nezaupanje, vzvišenost; paranoidna drža</td></tr><tr><td>Jaz nisem OK, ti nisi OK</td><td>brezup, »svet je grozen«, ni želje po spremembi</td></tr></table>",
      extra: "", extra_parts: [{ field: "Zakaj", html: "Koncept pojasnjuje naš pogled na svet in način vstopanja v odnose. Svetovalec naj bo večino časa v poziciji »jaz sem OK, ti si OK«." },
        { field: "Vir", html: "Teorije, pros. 6; zapiski str. 13–14" }],
      answers: [], alt_answers: [], prompt_audio: [], answer_audio: [], deck: "Psihologija::Teorije" },
    { cid: 9010, nid: 9010, mode: "studies", kind: "new", leech: false, lapses: 0, flag: 0, card_type: "basic", check: "self", note_type: "Psiho vprašanja",
      prompt_parts: [part("Tema", "label", "03 Teorije razvoja in temeljni pojmi"), part("Pomembnost", "badge", "★★★"),
        part("Vprašanje", "question", "Pojasni razliko med asimilacijo in akomodacijo pri Piagetu ter navedi primer za vsako.")],
      prompt: "03 Teorije razvoja<br>★★★<br>Pojasni razliko …",
      answer: "<ul><li><b>Asimilacija</b>: novo izkušnjo vključimo v obstoječo shemo, ne da bi shemo spreminjali. Otrok, ki pozna psa, vse štirinožce imenuje »kuža«. Pomembno: shema ostane enaka, spremeni se razlaga izkušnje.</li>" +
        "<li><b>Akomodacija</b>: obstoječo shemo spremenimo ali ustvarimo novo, ker izkušnja vanjo ne paše. Otrok opazi, da mačka mijavka in ni kuža, zato ustvari novo kategorijo.</li>" +
        "<li><b>Ravnotežje (ekvilibracija)</b>: proces, ki uravnava obe; neravnotežje sproži učenje, ko stare sheme ne zadoščajo. Piaget ga razume kot gonilo kognitivnega razvoja skozi stadije.</li>" +
        "<li><b>Primer v praksi</b>: učenec v šoli najprej poskusi novo nalogo rešiti po starem postopku (asimilacija); ko to ne uspe, prilagodi postopek (akomodacija).</li>" +
        "<li><b>Kritika</b>: Piaget je podcenjeval sposobnosti mlajših otrok in vpliv kulture (Vigotski).</li></ul>",
      extra: "", extra_parts: [{ field: "Vir", html: "Marjanovič Umek in Zupančič, Razvojna psihologija (2004), str. 41–47" }],
      answers: [], alt_answers: [], prompt_audio: [], answer_audio: [], deck: "Psihologija::Razvojna" },
    { cid: 9001, nid: 9001, mode: "studies", kind: "review", leech: false, lapses: 0, flag: 0, card_type: "basic", check: "self", note_type: "Basic",
      prompt_parts: [part("Front", "question", "What is the fundamental attribution error?")],
      prompt: "What is the fundamental attribution error?",
      answer: "<ul><li>Overestimating <b>dispositional</b> (personality) causes</li><li>and underestimating situational causes</li></ul>when explaining <i>other people's</i> behaviour.",
      extra: "Also called correspondence bias. Weaker in collectivist cultures.", extra_parts: [{ field: "Notes", html: "Also called correspondence bias. Weaker in collectivist cultures." }],
      answers: [], alt_answers: [], prompt_audio: [], answer_audio: [], deck: "Psychology::Social" },
    { cid: 9002, nid: 9002, mode: "studies", kind: "review", leech: false, lapses: 1, flag: 0, card_type: "cloze", check: "typed", note_type: "Cloze",
      prompt_parts: [part("Text", "question", '<span class="cloze-gap">[…]</span> pairs a neutral stimulus with an unconditioned stimulus until the neutral stimulus alone triggers the response.')],
      prompt: '<span class="cloze-gap">[…]</span> pairs a neutral stimulus with an unconditioned stimulus until the neutral stimulus alone triggers the response.',
      answer: '<span class="cloze-ans">Classical conditioning</span> pairs a neutral stimulus with an unconditioned stimulus until the neutral stimulus alone triggers the response.',
      extra: "Pavlov", extra_parts: [{ field: "Extra", html: "Pavlov" }], answers: ["Classical conditioning"], alt_answers: [], prompt_audio: [], answer_audio: [], deck: "Psychology::Learning" },
    { cid: 9003, nid: 9003, mode: "studies", kind: "new", leech: false, lapses: 0, flag: 0, card_type: "basic", check: "typed", note_type: "Basic",
      prompt_parts: [part("Front", "question", "Who proposed the hierarchy of needs?")],
      prompt: "Who proposed the hierarchy of needs?", answer: "Abraham Maslow", extra: "", extra_parts: [], answers: ["Abraham Maslow", "Maslow"],
      alt_answers: [], prompt_audio: [], answer_audio: [], deck: "Psychology::Motivation" },
  ];
  var STUD = { answered: Number(params.get("sanswered") || 15), crates: 1, goal: 0, completed: false };
  var LIM = { new_today: null, review_today: null, new_usual: 9999, review_usual: 9999, preset: "Psiho izpit" };
  function today() { return { answered: STUD.answered, crates: Math.floor(STUD.answered / 10), to_next_crate: 10 - STUD.answered % 10, crate_size: 10, crate_pay: 10, goal: Number(S.settings.studies_goal || 0), goal_bonus: 10, completed: STUD.completed }; }
  function studiesInfo() {
    return params.get("studies") === "0" ? { deck: null, counts: null } :
      { deck: "Psihologija", counts: { new: LIM.new_today != null ? Math.min(252, LIM.new_today) : 252, learning: 3, review: 20 }, today: today(), limits: LIM, commit: S.settings.studies_commit || "think" };
  }
  var sidx = 0, studiesDone = 0;
  window.__mockBoot = function () { return Object.assign({ version: params.get("pyversion") || D.version || "preview" }, camp()); };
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
      case "studies.next":
        if (sidx >= studyCards.length) { var n = studiesDone; studiesDone = 0; return { done: true, counts: { new: 0, learning: 0, review: 0 }, later: 0, bonus: n ? 10 : 0, cards: n, today: today(), line: n ? "Good. Put the books back where you found them." : "Nothing left on the shelf for today." }; }
        return { done: false, card: studyCards[sidx], counts: { new: 252, learning: 3, review: 20 - sidx }, today: today() };
      case "studies.answer":
        sidx++; studiesDone++; STUD.answered++;
        var paid = STUD.answered % 10 === 0 ? 10 : 0;
        return { leech: false, paid: paid, crate: !!paid, goal: false, today: today() };
      case "studies.plan":
        if (a.goal != null) S.settings.studies_goal = a.goal;
        if (a.commit) S.settings.studies_commit = a.commit;
        if (a.new != null) LIM.new_today = a.new === "usual" ? null : a.new;
        if (a.review != null) LIM.review_today = a.review === "usual" ? null : a.review;
        return { studies: studiesInfo(), settings: S.settings };
      case "studies.layout":
        var cur = studyCards[sidx];
        cur.prompt_parts.forEach(function (p) { if (p.field === a.field) { if (a.role === "auto") { p.auto = true; } else { p.role = a.role; p.auto = false; } } });
        return { card: cur };
      case "undo": idx = Math.max(0, idx - 1); return { undone: "Answer Card", refund: 0, today: today() };
      case "settings.set": S.settings[a.key] = a.value; return { settings: S.settings };
      case "fell_back": return { line: pick("fell_back"), today: today() };
      case "card.flag": return { flag: 1 };
      case "card.refresh": return { card: cards[idx] };
      case "story.unlock": mapName = "ready"; S.supplies -= 30; return { story: storyPayload(), supplies: S.supplies };
      case "story.load": return { story: ST.story, scenes: ST.scenes, vars: ST.vars };
      case "story.known": return { known: (params.get("known") || "水,本,言葉,食べる,寒い").split(",") };
      case "story.done":
        if (!a.replay) { SP.seen[a.id] = 1; Object.assign(SP.vars, a.vars || {}); (a.met || []).forEach(function (m) { if (SP.met.indexOf(m) < 0) SP.met.push(m); }); }
        window.__lastStoryDone = a; return { story: storyPayload(), stage: 1 };
      case "portrait.choose": PORTRAITS[a.slot] = { url: "test_portrait.png", frame: { zoom: 1, x: 50, y: 15, backdrop: "dark" } }; return { portraits: PORTRAITS };
      case "portrait.remove": delete PORTRAITS[a.slot]; return { portraits: PORTRAITS };
      case "portrait.frame": var fr = a.frame || { zoom: 1, x: 50, y: 15, backdrop: "dark" }; if (PORTRAITS[a.slot]) PORTRAITS[a.slot].frame = fr; return { frame: fr };
      case "player.set": PLAYER = { name: a.name, name_jp: a.name_jp }; return { player: PLAYER };
      case "log": (window.__logged = window.__logged || []).push(a); return { ok: true };
      default: return { ok: true };
    }
  };
})();
