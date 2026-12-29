/* Mock of the Python bridge, for previewing the UI in a plain browser.
 * ?state=unstarted (default) | siege | campaign | capped  ·  &new=1 makes contract cards new
 * &first=studies puts the shelf in front  ·  &chest=empty | some | full  ·  &stores=empty | some | full | march | out | news | letter  ·  &shelf=sky|garden|wagon|records|plain|lot is where one studies, &far=.4 how far the day is, &sday=100 which day it is, &many=20 so many cards  ·  &hasty=8 shows the held-key notice
 * &fail=1 makes the first answer fail the way a Python error does (Anki has graded, the page hears an error)
 * tests/test_bridge.py checks that every command and camp field here also exists in the add-on. */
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
  var CHEST = (D.chests || {})[params.get("chest") || "some"];
  var STORES = (D.stores || {})[params.get("stores") || params.get("chest") || "some"];
  function bag(g) { if (!STORES.satchel.items.some(function (i) { return i.id === g.id; })) STORES.satchel.items.push({ id: g.id, name: g.name, effect: g.effect, use: g.id === "shield" ? "" : "Use it", n: 0 }); STORES.satchel.items.forEach(function (i) { i.n = STORES.pack.satchel[i.id] || i.n; }); }
  function stall() { STORES.goods.forEach(function (x) { x.afford = x.price <= S.supplies; }); return { stores: STORES, chest: CHEST, supplies: S.supplies }; }
  var fails = params.get("fail") === "1" ? 1 : 0;
  function failOnce() { if (!fails) return null; fails--; return { error: "Something went wrong (PermissionError). Details saved to error.log." }; }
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
      autoplay_sentence_audio: false, sfx_volume: params.get("sound") ? 0.5 : 0.0, amb_volume: params.get("sound") ? 0.5 : 0.0, camp_power: params.get("power") || "full", quick_mode: false, reduce_motion: false, field_overrides: {},
      portrait_zoom: Number(params.get("zoom") || 1), portrait_focus_y: Number(params.get("focus") || 15), portrait_backdrop: params.get("backdrop") || "dark", horror_effects: params.get("horror") || "full",
      lamp_beside: params.get("lamp") === "1", lights_after: params.get("lights") === "1", camp_home: params.get("home") || "table" }, // off unless asked for: most checks are about the card
    supplies: mode === "unstarted" ? 0 : 214,
    siege: { remaining: 1323, today: mode === "capped" ? 150 : 0, cap: 150, kept: 0, lost: 0, initial: null,
      started: mode !== "unstarted", backup_done: mode !== "unstarted", broken: false, days_left: 9 },
  };
  if (mode === "siege" || mode === "capped") { S.siege.initial = 1323; S.siege.kept = 61; S.siege.lost = 89; S.siege.remaining = 1173; S.siege.days_left = 8; }
  function pick(key) { var l = D.lines[key] || [""]; return l[0]; }
  function hist(seed, scale, newShare) {
    var out = [], names = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"], months = ["Nov", "Dec"];
    for (var ago = 29; ago >= 0; ago--) {
      seed = (seed * 9301 + 49297) % 233280; var r = seed / 233280, n = mode === "unstarted" ? 0 : (r < 0.15 ? 0 : Math.round(scale * (0.35 + r)));
      var dt = new Date(2026, 11, 14 - ago);
      out.push({ ago: ago, label: names[dt.getDay()] + " " + dt.getDate() + " " + ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"][dt.getMonth()],
        answers: n, new: Math.round(n * newShare), intro: 0, done: n > 90, lost: ago > 25 ? null : Math.round(n * (0.1 + 0.15 * r)), minutes: Math.round(n * 0.25), estimated: ago > 25 });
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
      phase: phase, deck: S.settings.deck, decks: ["Default", "KANJI::Core 2000 kanji vocab", "KANJI::Reading vocab"], 
      supplies: S.supplies, siege: S.siege, siege_intro: D.lines.siege_intro,
      counts: { new: 20, learning: 6, review: 143 }, settings: S.settings,
      line: mode === "unstarted" ? "" : mode === "capped" ? pick("siege_capped") : mode === "campaign" ? "Your watch. 169 words today, 20 of them new. Start." : "Wall's still standing. Get to work.",
      line_kind: "speech", line_tr: "", past_siege: false,
      study_today: { minutes: 12, needed: 30, done: false },
      first: params.get("first") || "language", chest: CHEST, stores: STORES, hasty: Number(params.get("hasty") || 0), history: { kanji: stats(hist(11, 150, 0.12)), studies: stats(hist(5, 240, 0.08)) },
      place: { ground: params.get("ground") || "toll", study: Number(params.get("study") || .4), away: Number(params.get("away") || 0), sign: params.get("sign") || "lantern", things: Number(params.get("things") || 3), out: params.get("stores") === "out" }, // ?home=fire opens the camp itself
      clarity: { value: 100, tier: Number(params.get("clarity") || 0), missed: 0 },
      studies: studiesInfo(), mind: litNow(), halls: { day: 100, seen: S.hallsSeen = S.hallsSeen || {}, deep: +(new URLSearchParams(location.search).get("deep") || .4) },
      portraits: PORTRAITS, player: PLAYER, stage: 1, story: storyPayload(),
      study_decks: ["Default", "KANJI::Core 2000 kanji vocab", "KANJI::Reading vocab", "Psihologija", "Psiho izpit (filtered)"],
      save: { episodes: 2, latest: "Who's in the House", latest_part: "The Siege", mirror: true, restored: false },
      meters: { trust: mode === "unstarted" ? 0 : 3, respect: 0, bond: 0, stage: 1, stage_name: "Outsider", next: null, campaign: { pool: 0, secured: 0, share: 0 } },
      lang_today: { cards: mode === "unstarted" ? 0 : 57, bundles: 5, to_next_bundle: 3, bundle_size: 10, bundle_pay: 4, bundle_pay_review: 2, watch_bonus: 10, watch_done: mode === "capped" },
    };
  }
  // Reflection: real words, made-up memories (?lamp=1 the lamp beside the card, ?lights=1 the lights after a session)
  var MIND = JSON.parse(JSON.stringify((D.mind || {})[mode === "campaign" ? "campaign" : "siege"] || { places: [], day: 600 }));
  function lampOf(id) { var hit = null; MIND.places.forEach(function (p) { p.words.forEach(function (w) { if (w[0] === id) hit = w; }); }); return hit; }
  function light(id, to) { var w = lampOf(id); if (!w) return null; light.was = [id, w.slice(4)]; [].splice.apply(w, [4, 4].concat(to)); return { id: id, light: to }; }
  function unlight() { var u = light.was; light.was = null; return u ? light(u[0], u[1]) : null; }
  function litNow() { var n = { lit: 0, met: 0, day: MIND.day }; MIND.places.forEach(function (p) { p.words.forEach(function (w) { if (w[4] !== "n") n.met++; if (w[4] === "h" && Math.pow(1 + (Math.pow(0.9, -1 / w[7]) - 1) * w[6] / w[5], -w[7]) > 0.8235) n.lit++; }); }); return n; }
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
  // where one studies (D120): the stars and the topic each card has, and how far the day is. Only with ?shelf=, so that the other checks see the plain page
  [[2, "03 Teoretski pristopi"], [3, "05 Otroci in mladostniki"], [1, ""], [0, ""], [0, ""]].forEach(function (q, i) { studyCards[i].stars = q[0]; studyCards[i].stars_field = i < 2 ? "Pomembnost" : ""; studyCards[i].topic = q[1]; });
  S.settings.shelf_theme = params.get("shelf") || "plain"; S.settings.shelf_lines = params.get("lines") || "stay";
  if (params.get("many")) { var few = studyCards.slice(); while (studyCards.length < +params.get("many")) { var again = JSON.parse(JSON.stringify(few[studyCards.length % few.length])); again.cid = again.nid = 9100 + studyCards.length; studyCards.push(again); } }
  function placeNow() { // like engine.studies_place: all there is today, or the goal
    var before = Number(params.get("far") || 0), n = studyCards.length, goal = Number(S.settings.studies_goal || 0), done = sidx + before / Math.max(.001, 1 - before) * n, p = STUD.completed || sidx >= n ? 1 : Math.max(goal ? (sidx + before * goal) / goal : 0, done / (done + n - sidx));
    return { day: Number(params.get("sday") || 100), p: Math.min(1, p), topics: params.get("topics") === "0" ? [{ name: "", all: 120, have: 40, today: sidx }] : TOPICS.map(function (t, i) { return { name: t, all: 24 + i * 7 % 13, have: 4 + i * 3, today: i === 2 ? Math.ceil(sidx / 2) : i === 4 ? Math.floor(sidx / 2) : 0 }; }) };
  }
  var STUD = { answered: Number(params.get("sanswered") || 15), crates: 1, goal: 0, completed: false };
  var LIM = { new_today: null, review_today: null, new_usual: 9999, review_usual: 9999, preset: "Psiho izpit" };
  function today() { return { minutes: 12 + sidx, needed: 30, worked: false, crate_pay_review: 5, answered: STUD.answered, crates: Math.floor(STUD.answered / 10), to_next_crate: 10 - STUD.answered % 10, crate_size: 10, crate_pay: 10, goal: Number(S.settings.studies_goal || 0), goal_bonus: 10, completed: STUD.completed }; }
  // stars and topics, as shelf.py counts them: new cards by [topic][stars]; ?filtered=1 is an old filtered deck, ?away=1 one that keeps cards
  var PICK = { stars: [], topics: [], first: false }, TOPICS = ["01 Uvod in zgodovina", "02 Svetovalni odnos", "03 Teoretski pristopi", "04 Proces svetovanja", "05 Otroci in mladostniki", "06 Krizne intervencije", "07 Evalvacija in poklicni razvoj"];
  if (params.get("stars")) PICK.stars = params.get("stars").split(",").map(Number);
  function fresh(t, r) { return [0, 9, 14, 13][r] + (t * r) % 4 - (t === 0 ? r * 4 : 0); }
  function sum(stars, topics) { var n = 0; TOPICS.forEach(function (name, t) { [3, 2, 1].forEach(function (r) { if ((!stars.length || stars.indexOf(r) >= 0) && (!topics.length || topics.indexOf(name) >= 0)) n += fresh(t, r); }); }); return n; }
  function filterInfo() {
    if (params.get("filtered") && !STUD.home) return { filtered: true, home: "Psihologija" };
    return Object.assign({ filtered: false, active: !!(PICK.stars.length || PICK.topics.length || PICK.first), away: params.get("away") && !STUD.home ? [{ did: 7, name: "Izpit ★★★", cards: 34 }] : [], outside: PICK.stars.length ? 6 : 0, left: [],
      ranks: [3, 2, 1].map(function (r) { return { stars: r, new: sum([r], PICK.topics), all: 60 }; }), names: TOPICS.map(function (t) { return { name: t, new: sum(PICK.stars, [t]), all: 40 }; }) }, PICK);
  }
  function studiesInfo() {
    return params.get("studies") === "0" ? { deck: null, counts: null } :
      { deck: params.get("filtered") && !STUD.home ? "Izpit ★★★" : "Psihologija", counts: { new: Math.min(sum(PICK.stars, PICK.topics), LIM.new_today != null ? LIM.new_today : 9999), learning: 3, review: 20 }, today: today(), filter: filterInfo(), limits: params.get("filtered") && !STUD.home ? { filtered: true } : LIM, commit: S.settings.studies_commit || "think" };
  }
  var LANG = { cards: 57, tenths: 0 };
  function pay() { // what every kanji answer gets back from the add-on
    LANG.cards++;
    var paid = LANG.cards % 10 === 0 ? 2 : 0;
    S.supplies += paid;
    return { leech: false, reset: false, paid: paid, extras: [], pack: STORES.pack, bundle: !!paid, lang_today: Object.assign(camp().lang_today, { cards: LANG.cards, to_next_bundle: 10 - LANG.cards % 10 }) };
  }
  function dayLedger() { return { answered: 172, supplies_earned: 48, bundles: 5, siege_kept: S.siege.kept, siege_lost: S.siege.lost }; }
  var sidx = 0, studiesDone = 0;
  window.__mockBoot = function () { return Object.assign({ version: params.get("pyversion") || D.version || "preview", sounds: params.get("sound") ? D.sounds : {}, answers: params.get("sound") ? D.answers : {} }, camp()); };
  function G_MODE() { return window.Game && Game._state.mode; }
  window.__mockBridge = function (cmd, a) {
    switch (cmd) {
      case "camp": return camp();
      case "siege.begin": S.siege.started = true; S.siege.initial = S.siege.remaining; return { status: S.siege };
      case "siege.next":
      case "contract.next":
        if (params.get("endless")) idx %= cards.length; // the same few cards for as long as one likes
        if (idx >= cards.length || (cmd === "siege.next" && S.siege.today >= 6 && !params.get("endless"))) {
          return cmd === "siege.next"
            ? { done: true, broken: false, status: S.siege, line: pick("siege_debrief_mostly_lost"), watch_bonus: 10, day_ledger: dayLedger() }
            : { done: true, counts: { new: 0, learning: 0, review: 0 }, later: 3, line: pick("contract_debrief"), watch_bonus: 10, day_ledger: dayLedger() };
        }
        var c = cards[idx]; c.mode = cmd.split(".")[0];
        return { done: false, card: c, status: S.siege, counts: { new: 20 - Math.min(idx, 20), learning: 6, review: 143 - idx } };
      case "siege.answer":
        var sl = light(cards[idx].nid, a.outcome === "lost" ? ["l", 0, 0, 0] : ["h", 24, 0, 0.154]);
        idx++; S.siege.today++; S.siege.remaining--; if (a.outcome === "keep") S.siege.kept++; else S.siege.lost++;
        return failOnce() || Object.assign(pay(), { reset: a.outcome === "lost", light: sl });
      case "contract.answer": var cl = light(cards[idx].nid, a.rating === "good" ? ["h", 24, 0, 0.154] : ["c", 1, 0, 0.154]); idx++; return failOnce() || Object.assign(pay(), { light: cl });
      case "reflection": return JSON.parse(JSON.stringify(MIND));
      case "studies.next":
        if (sidx >= studyCards.length) { var n = studiesDone; studiesDone = 0; return { done: true, counts: { new: 0, learning: 0, review: 0 }, later: 0, left: PICK.stars.length ? [{ stars: 2, new: 97 }, { stars: 1, new: 66 }] : [], bonus: n ? 10 : 0, cards: n, today: today(), place: placeNow(), line: n ? "Good. Put the books back where you found them." : "Nothing left on the shelf for today." }; }
        return { done: false, card: studyCards[sidx], counts: { new: 252, learning: 3, review: 20 - sidx }, today: today(), place: placeNow() };
      case "studies.answer":
        sidx++; studiesDone++; STUD.answered++;
        var paid = STUD.answered % 10 === 0 ? 10 : 0;
        return failOnce() || { leech: false, reset: false, paid: paid, extras: [], pack: STORES.pack, crate: !!paid, goal: false, today: today() };
      case "studies.rebuild": return { studies: studiesInfo(), count: 40 };
      case "studies.plan":
        if (a.goal != null) S.settings.studies_goal = a.goal;
        if (a.commit) S.settings.studies_commit = a.commit;
        if (a.new != null) LIM.new_today = a.new === "usual" ? null : a.new;
        if (a.review != null) LIM.review_today = a.review === "usual" ? null : a.review;
        ["stars", "topics", "first"].forEach(function (k) { if (a[k] != null) PICK[k] = a[k]; });
        return { studies: studiesInfo(), settings: S.settings };
      case "studies.home": STUD.home = true; return { studies: studiesInfo(), settings: S.settings, deck: "Psihologija", count: 34 };
      case "studies.layout":
        var cur = studyCards[sidx];
        cur.prompt_parts.forEach(function (p) { if (p.field === a.field) { if (a.role === "auto") { p.auto = true; } else { p.role = a.role; p.auto = false; } } });
        return { card: cur };
      case "undo":
        if (sidx && G_MODE() === "studies") { sidx--; STUD.answered--; } else { idx = Math.max(0, idx - 1); S.siege.today = Math.max(0, S.siege.today - 1); }
        return { undone: "Answer Card", refund: 0, today: today(), light: unlight() };
      case "settings.set": S.settings[a.key] = a.value; return { settings: S.settings };
      case "halls.seen": (S.hallsSeen = S.hallsSeen || {})[a.id] = 100; return { ok: true };
      case "fell_back": return { line: pick("fell_back"), today: today(), day_ledger: dayLedger(), status: S.siege };
      case "card.bury": case "card.suspend": idx++; return { ok: true };
      case "card.edit": case "open_portraits": case "open_sounds": case "quit": case "hasty": return { ok: true };
      case "save.export": return { path: "C:/Users/you/a_spared_life_save.json" };
      case "save.import": return { camp: camp() };
      case "stores.buy": var g = STORES.goods.filter(function (x) { return x.id === a.item; })[0];
        if (g.price > S.supplies) return { error: "Not enough supplies." };
        S.supplies -= g.price; g.sold = true;
        if (g.kind === "provision") { STORES.pack.satchel[g.id] = (STORES.pack.satchel[g.id] || 0) + 1; bag(g); }
        else { STORES.yours.push({ id: g.id, name: g.name, effect: g.effect, tool: g.kind === "tool", on: true }); CHEST.items.forEach(function (i) { if (i.id === g.id) i.owned = true; }); }
        return stall();
      case "stores.aside": STORES.goods.forEach(function (x) { x.aside = x.id === a.item && !x.aside; }); return stall();
      case "stores.shuffle": S.supplies -= STORES.shuffle.price; STORES.shuffle.done = true; STORES.goods.reverse(); return stall();
      case "stores.use":
        STORES.pack.satchel[a.item]--; if (!STORES.pack.satchel[a.item]) delete STORES.pack.satchel[a.item];
        STORES.satchel.items = STORES.satchel.items.filter(function (i) { return STORES.pack.satchel[i.id]; });
        if (a.item === "candle") STORES.pack.candle = { left: 25, of: 25, pay: 16 };
        if (a.item === "sledge") STORES.pack.sledge = { units: 0, of: 10, pay: 2 };
        if (a.item === "tea") STORES.pack.rested = 3;
        if (a.item === "order") STORES.pack.order = { text: "Fifteen new cards, as slowly as you like.", unit: "new cards", done: 0, need: 15, pay: 18 };
        return stall();
      case "stores.toggle": STORES.yours.forEach(function (y) { if (y.id === a.item) y.on = !y.on; }); return stall();
      case "stores.send": S.supplies -= 8; STORES.road.out = { place: "The woods", days: 1 }; return stall();
      case "stores.news": STORES.road.news = null; return stall();
      case "stores.letter": STORES.letter = null; return stall();
      case "stores.pin": return { pin: a.text };
      case "stores.kin": return { mixed: a.typed ? [{ word: "公園", reading: "こうえん", meaning: "park" }] : [], family: [{ word: "学校", reading: "がっこう", meaning: "school" }, { word: "学生", reading: "がくせい", meaning: "student" }] };
      case "stores.almanac": return { days: [31, 44, 12, 60, 25, 38, 19].map(function (n, i) { return { "in": i + 1, studies: n, kanji: (i * 7) % 11 }; }) };
      case "chest.read":
        CHEST.notes.forEach(function (n) { if (n.id === a.id && !n.read) { n.read = true; CHEST.unread--; } });
        return { chest: CHEST };
      case "card.flag": return { flag: 1 };
      case "card.refresh": return { card: cards[idx] };
      case "story.unlock": mapName = "ready"; S.supplies -= 30; return { story: storyPayload(), supplies: S.supplies };
      case "story.map_shown": MAPS[mapName].map.shown = a.count; return {};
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
      default: return { error: "The preview doesn't know the command " + cmd };
    }
  };
})();
