"use strict";
// MOZHI dashboard. Every text from the backend is inserted as text, never as HTML.

const T = {
  skip: ["Go to the content", "உள்ளடக்கத்திற்குச் செல்ல"],
  nav_check: ["Check a sentence", "வாக்கியச் சரிபார்ப்பு"], nav_results: ["Evaluation", "மதிப்பீடு"], nav_about: ["How it works", "செயல்படும் விதம்"],
  theme: ["Light / dark", "ஒளி / இருள்"],
  h_check: ["Check a Tamil sentence and see the rule behind each correction", "தமிழ் வாக்கியத்தைச் சரிபார்த்து, ஒவ்வொரு திருத்தத்திற்கும் உரிய விதியை அறியுங்கள்"],
  choose_mode: ["Mode", "பயன்முறை"],
  m_rules: ["Rules only", "விதிகள் மட்டும்"], m_rules_d: ["Grammar rules on this computer. Immediate answer, without AI.", "இந்தக் கணினியில் இலக்கண விதிகள். உடனடி விடை; AI இல்லாமல்."],
  m_full: ["Hybrid AI", "கலப்பு AI"], m_full_d: ["Grammar rules combined with AI models on Kaggle. Usually 30 to 60 seconds.", "இலக்கண விதிகளும் Kaggle-இல் AI மாதிரிகளும் இணைந்தது. வழக்கமாக 30 முதல் 60 நொடி."],
  m_replay: ["Saved results", "சேமித்த முடிவுகள்"], m_replay_d: ["Recorded earlier with the real AI models; not a live run.", "உண்மையான AI மாதிரிகளைக் கொண்டு முன்பே பதிவு செய்தவை; நேரடி இயக்கம் அல்ல."],
  s_ready: ["Ready", "தயார்"], s_saved: ["Recorded", "பதிவு செய்தவை"],
  ai_not_connected: ["Off. Start the dashboard with --hybrid", "அணைக்கப்பட்டுள்ளது. Dashboard-ஐ --hybrid உடன் தொடங்கவும்"],
  ai_connecting: ["Connecting to Google Drive", "Google Drive உடன் இணைகிறது"], ai_offline: ["Offline. Start the Kaggle worker", "இணைப்பில் இல்லை. Kaggle worker-ஐத் தொடங்கவும்"],
  ai_drive_error: ["Google Drive cannot be reached", "Google Drive-ஐ அணுக முடியவில்லை"], ai_online: ["Online", "இணைப்பில் உள்ளது"], ai_busy: ["working", "செயல்பாட்டில்"],
  ai_sim: ["Simulation, no real AI models", "பாவனை; உண்மையான AI மாதிரிகள் இல்லை"], ai_backend: ["The backend does not answer", "Backend பதிலளிக்கவில்லை"],
  enter: ["Enter one Tamil sentence", "ஒரு தமிழ் வாக்கியத்தை உள்ளிடவும்"], go: ["Check sentence", "சரிபார்"], try: ["Try:", "முயன்று பார்க்க:"],
  letters: ["characters (limit 300)", "எழுத்துருக்கள் (வரம்பு 300)"], pick: ["Choose a recorded sentence", "பதிவு செய்த வாக்கியத்தைத் தேர்ந்தெடுக்கவும்"],
  p1: ["Rules checked", "விதிகள் சரிபார்க்கப்பட்டன"], p2: ["Sent to Kaggle", "Kaggle-க்கு அனுப்பப்பட்டது"], p3: ["AI models working", "AI மாதிரிகள் செயல்படுகின்றன"], p4: ["Result", "முடிவு"],
  elapsed: ["seconds so far. Usually 30 to 60 seconds, sometimes up to 3 minutes.", "நொடிகள் ஆகின்றன. வழக்கமாக 30 முதல் 60 நொடி; சில நேரங்களில் 3 நிமிடம் வரை."],
  interrupted: ["The Kaggle worker is not connected at the moment. Your sentence stays in the queue and continues when the worker is back.", "Kaggle worker தற்போது இணைப்பில் இல்லை. உங்கள் வாக்கியம் வரிசையில் உள்ளது; worker திரும்பியதும் தொடரும்."],
  again: ["resumed after an interruption", "தடங்கலுக்குப் பின் தொடரப்பட்டது"], stop: ["Stop waiting", "காத்திருப்பை நிறுத்து"],
  first: ["First result from the rules. The AI check is in progress.", "விதிகளின் முதல் முடிவு. AI சரிபார்ப்பு நடைபெறுகிறது."],
  original: ["Original sentence", "மூல வாக்கியம்"], corrected: ["Corrected sentence", "திருத்திய வாக்கியம்"],
  leg_rule: ["Rule-based correction", "விதி அடிப்படையிலான திருத்தம்"], leg_ai: ["AI suggestion", "AI பரிந்துரை"],
  only_rules: ["Show the corrected sentence without AI suggestions", "AI பரிந்துரைகள் இல்லாமல் திருத்திய வாக்கியத்தைக் காட்டு"],
  corrections: ["Corrections", "திருத்தங்கள்"], category: ["Category", "வகை"], word: ["Word", "சொல்"], explanation: ["Explanation for this sentence", "இந்த வாக்கியத்திற்கான விளக்கம்"],
  apply: ["Step by step", "படிப்படியாக"], rule: ["Rule", "விதி"], cited: ["Sources of the rule", "விதியின் ஆதாரங்கள்"], link: ["link", "இணைப்பு"],
  possible: ["Possible errors for review", "மறுபார்வைக்கு: இருக்கக்கூடிய பிழைகள்"], place: ["position in the sentence not identified", "வாக்கியத்தில் இடம் கண்டறியப்படவில்லை"],
  found_by: ["found by", "கண்டறிந்தது"], classifier: ["classifier", "வகைப்படுத்தி"], llm: ["language model", "மொழி மாதிரி"],
  notes: ["Notes", "குறிப்புகள்"], tech: ["Technical details", "தொழில்நுட்ப விவரங்கள்"], req: ["Request", "கோரிக்கை"], status: ["Status", "நிலை"], version: ["Versions", "பதிப்புகள்"],
  time: ["Processing time", "செயலாக்க நேரம்"], sec: ["s", "நொடி"], level: ["Uncertainty", "உறுதியின்மை"], low: ["low", "குறைவு"], medium: ["medium", "நடுத்தரம்"], high: ["high", "அதிகம்"],
  recorded: ["Recorded", "பதிவு"], source: ["Source", "ஆதாரம்"], net: ["The backend does not answer. Check that run_dashboard.py is still running.", "Backend பதிலளிக்கவில்லை. run_dashboard.py இயங்குகிறதா எனப் பார்க்கவும்."],
  fallback: ["The rules-only result is shown below.", "விதிகள் மட்டும் கொண்ட முடிவு கீழே உள்ளது."],
  // the same texts as FOOTER in scripts/step10/mozhi_app/core.py
  f_prototype: ["MOZHI is an academic research prototype. Its rules, corrections and explanations have not yet been validated by a Tamil language expert.",
    "MOZHI ஒரு கல்விசார் ஆய்வு முன்மாதிரி. இதன் விதிகளும் திருத்தங்களும் விளக்கங்களும் தமிழ் மொழி வல்லுநரால் இன்னும் சரிபார்க்கப்படவில்லை."],
  f_ai_content: ["AI-generated suggestions and explanations are not independently verified and may contain mistakes. Please review them before use.",
    "AI உருவாக்கும் பரிந்துரைகளும் விளக்கங்களும் தனியாகச் சரிபார்க்கப்படவில்லை; அவற்றில் தவறுகள் இருக்கலாம். பயன்படுத்தும் முன் சரிபார்க்கவும்."],
  f_no_guarantee: ["A result without corrections does not confirm that the sentence is free of errors.",
    "திருத்தம் எதுவும் காட்டப்படாதது, வாக்கியம் பிழையற்றது என்பதை உறுதிப்படுத்தாது."],
};
const SAMPLES = ["நான் புத்தகத்தை படித்தேன்", "அம்மா கடைக்கு போனார்", "அவன் வருகிரான்"];
const $ = (s) => document.querySelector(s);
const store = { get(k) { try { return localStorage.getItem(k); } catch { return null; } }, set(k, v) { try { localStorage.setItem(k, v); } catch { /* private window */ } } };
let lang = store.get("mozhi-lang") === "ta" ? "ta" : "en";
let mode = "rules_only", current = null, run = 0, busy = false, ai = { state: "connecting" }, library = [], chosen = null, view = {};

const t = (k) => T[k][lang === "ta" ? 1 : 0];
const m = (x) => (x ? x[lang] || x.en : "");

function h(tag, props = {}, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) {
    if (k.startsWith("on")) e.addEventListener(k.slice(2), v);
    else if (v === true) e.setAttribute(k, "");
    else if (v !== false && v != null) e.setAttribute(k, v);
  }
  e.append(...kids.flat(Infinity).filter((x) => x != null && x !== false && x !== ""));
  return e;
}
const show = (el, ...kids) => { el.replaceChildren(...kids); el.hidden = !kids.length; };

async function api(path, body) {
  const r = await fetch("/api/" + path, body ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) } : {});
  const d = await r.json();
  if (!r.ok) throw Object.assign(new Error("api"), { shown: d.error });
  return d;
}

// ---------------------------------------------------------------------------------------------- result
function sentence(text, items) {
  const by = {};                                         // corrections never change the number of words
  for (const i of items) for (let n = i.location.word_start; n < i.location.word_end; n++) (by[n] ||= []).push(i);
  const p = h("p", { class: "sentence", lang: "ta" });
  (text || "").split(" ").forEach((w, n) => {
    if (n) p.append(" ");
    const hit = by[n];
    if (!hit) return p.append(w);
    const origin = hit.some((i) => i.correction.origin === "ai") ? "ai" : "rule";
    p.append(h("a", { class: "w " + origin, href: "#item-" + hit[0].error_id, title: t("leg_" + origin), onclick: (e) => { e.preventDefault(); $("#item-" + hit[0].error_id).scrollIntoView({ behavior: "smooth", block: "center" }); } },
      w, h("sup", {}, hit.map((i) => i.error_id).join(","))));
  });
  return p;
}

const category = (c) => {
  const ta = (c.name_ta || "").split(" – ").slice(1).join(" – ");
  return [lang === "ta" && ta ? ta : c.name_en, c.code ? ` (${c.code})` : ""].join("");
};

function explanation(x, src, notes) {
  const r = x.rule;
  return [
    h("h3", {}, t("explanation")), h("p", { class: "ta", lang: "ta" }, x.text_ta),
    notes.map((n) => h("p", { class: "note" }, m(n))),
    x.steps.length > 0 && [h("h3", {}, t("apply")), h("ol", { class: "apply", lang: "ta" }, x.steps.map((s) => h("li", {}, s)))],
    r && [h("h3", {}, `${t("rule")} ${x.rule_id}`), h("p", {}, h("b", {}, lang === "ta" ? r.title_ta : r.title_en)), h("p", { class: "ta", lang: "ta" }, r.rule_ta),
      lang === "en" && h("p", { class: "muted" }, r.summary_en)],
    src && h("details", {}, h("summary", {}, t("cited")), h("p", { class: "muted" }, src.cited),
      h("ul", {}, src.sources.map((s) => h("li", {}, h("b", {}, s.id + " "), s.text, s.links.map((u, n) => [" ", h("a", { href: u, target: "_blank", rel: "noopener noreferrer" }, `${t("link")} ${n + 1}`)]))))),
  ].flat(2);
}

function item(i, src, notes) {
  const x = i.explanation;
  return h("article", { class: "card item " + i.correction.origin, id: "item-" + i.error_id },
    h("div", { class: "item-head" }, h("b", {}, i.error_id + "."), h("span", { class: "change", lang: "ta" }, h("s", {}, i.incorrect_text), " → ", i.corrected_text), h("span", { class: "tag" }, m(i.correction.label))),
    h("p", {}, `${t("category")}: `, h("b", {}, category(i.category))),
    x.visibility === "shown" && explanation(x, src, notes),
    x.visibility === "collapsed" && h("details", { class: "ai-text" }, h("summary", {}, m(x.toggle)), explanation(x, src, notes)),
    x.visibility === "unavailable" && h("p", { class: "note" }, m(x.message)));
}

function result(env, note) {
  const r = env.response, d = r.display, out = [], prov = env.provenance;
  if (d.outcome === "failed") return [h("div", { class: "problem" }, h("p", {}, m(d.message)))];
  out.push(h("div", { class: "banner " + (env.simulated ? "sim" : env.mode), "data-mode": env.mode }, m(env.label),
    env.mode === "replay" && [h("p", {}, `${t("recorded")}: ${prov.recorded} · ${prov.hardware} · ${prov.models}`), h("p", {}, m(prov.comment))],
    env.mode === "full_ai" && prov && h("p", {}, [prov.hardware, prov.attempt > 1 && t("again")].filter(Boolean).join(" · ")), note && h("p", {}, note)));
  const right = h("div"), both = d.corrected_text_contains_ai_suggestions;
  const fill = () => right.replaceChildren(h("h3", {}, t("corrected")),
    sentence(view.only ? d.corrected_text_rules_only : d.corrected_text, view.only ? d.items.filter((i) => i.correction.origin === "rule") : d.items));
  fill();
  const kinds = new Set(d.items.map((i) => i.correction.origin));
  out.push(h("div", { class: "card" }, h("p", { class: "outcome" }, m(env.presentation.message)),
    h("div", { class: "pair" }, h("div", {}, h("h3", {}, t("original")), sentence(d.original_text, d.items)), right),
    kinds.size > 0 && h("div", { class: "legend" }, ["rule", "ai"].filter((k) => kinds.has(k)).map((k) => h("span", {}, h("span", { class: "w " + k }, "அ"), " " + t("leg_" + k)))),
    both && h("label", { class: "switch" }, h("input", { type: "checkbox", id: "only", checked: !!view.only, onchange: (e) => { view.only = e.target.checked; fill(); } }), t("only_rules"))));
  if (d.items.length) out.push(h("h2", {}, t("corrections")), ...d.items.map((i) => item(i, env.sources[i.error_id], env.presentation.items[i.error_id])));
  if (d.possible_errors.length) out.push(h("div", { class: "card", id: "possible" }, h("h3", {}, t("possible")),
    h("ul", { class: "plain" }, d.possible_errors.map((p) => h("li", {}, h("b", {}, category(p.category)), ": ", p.text ? h("span", { class: "ta", lang: "ta" }, p.text) : t("place"),
      h("span", { class: "muted" }, ` (${t("found_by")}: ${T[p.detected_by] ? t(p.detected_by) : p.detected_by})`))))));
  const notes = env.presentation.notes;
  if (notes.length) out.push(h("div", { class: "card", id: "notes" }, h("h3", {}, t("notes")), h("ul", { class: "plain" }, notes.map((n) => h("li", {}, m(n))))));
  const total = r.timings_s.total, v = r.versions;
  out.push(h("details", { id: "tech" }, h("summary", {}, t("tech")), h("ul", {},
    h("li", {}, `${t("req")}: `, h("code", {}, r.request_id)), h("li", {}, `${t("status")}: ${r.status}`, r.status_reasons.map((s) => h("div", {}, `${s.component} (${s.kind}): ${m(s.message)}`))),
    r.result && h("li", {}, `${t("level")}: ${t(r.result.uncertainty.level)}`),
    total != null && h("li", {}, `${t("time")}: ${total < 1 ? total.toFixed(3) : total.toFixed(1)} ${t("sec")}`),
    h("li", {}, `${t("version")}: app ${env.app_version}, graph ${v.graph}, pipeline ${v.pipeline}`), prov && prov.source && h("li", {}, `${t("source")}: ${prov.source}`))));
  return out;
}

// ---------------------------------------------------------------------------------------------- running a check
function paint() {                                       // redraws everything after a change of state or language
  document.documentElement.lang = lang;
  document.querySelectorAll("[data-t]").forEach((e) => { e.textContent = t(e.dataset.t); });
  $("#lang").textContent = lang === "en" ? "தமிழ்" : "English";
  $("#text").setAttribute("aria-label", t("enter"));
  count(); state();
  $("#form").hidden = mode === "replay";
  show($("#library"), ...(mode !== "replay" ? [] : library.map((x) => h("button", { type: "button", "aria-pressed": String(chosen === x.id), "data-id": x.id, onclick: () => replay(x.id) }, h("b", {}, m(x.title)), h("span", { lang: "ta" }, x.text)))));
  progress();
  show($("#error"), ...(view.error ? [h("div", { class: "problem" }, h("p", {}, m(view.error)), current && h("p", {}, t("fallback")))] : []));
  const open = [...document.querySelectorAll("#result details[open]")].length;
  $("#result").replaceChildren(...(current ? result(current, busy ? t("first") : null) : []));
  if (open && view.keep) document.querySelectorAll("#result details.ai-text").forEach((d) => { d.open = view.keep.has(d.closest("article").id); });
}
function count() { $("#count").textContent = `${[...$("#text").value].length} ${t("letters")}`; }

function state() {
  const sim = ai.state === "online" && ai.real_model !== true, e = $("#ai-state");
  e.className = "state" + (ai.state === "online" ? (sim ? " sim" : " ok") : "");
  e.textContent = t("ai_" + ai.state) + (ai.state === "online" ? ` · ${sim ? t("ai_sim") : ai.hardware}${ai.busy ? " · " + t("ai_busy") : ""}` : "");
}

function progress() {
  const j = view.job, at = j && j.state === "running" ? 2 : 1;
  show($("#progress"), ...(!busy || !j ? [] : [
    h("ol", { class: "steps" }, ["p1", "p2", "p3", "p4"].map((k, n) => h("li", { class: n < at ? "done" : n === at ? "now" : "" }, t(k)))),
    j.state === "interrupted" && h("p", { class: "warn" }, t("interrupted")),
    h("p", { class: "muted" }, `${Math.round(j.elapsed_s)} ${t("elapsed")} `, j.attempt > 1 && `(${t("again")}) `, h("button", { type: "button", id: "stop", onclick: () => { run++; finish({}); } }, t("stop")))].filter(Boolean)));
}

function finish(change) {
  busy = false;
  if (change.result) { current = change.result; view.keep = null; }
  view.job = null; view.error = change.error || null;
  $("#go").disabled = false;
  paint();
}

async function check(text) {
  const me = ++run;
  current = null; view = {}; busy = true; $("#go").disabled = true; paint();
  try {
    const a = await api("check", { text, mode });
    if (me !== run) return;
    current = a.rules;
    if (a.ai_error || !a.job) return finish({ error: a.ai_error });
    view.job = a.job; paint();
    for (let fails = 0; ;) {
      await new Promise((ok) => setTimeout(ok, 1000));
      if (me !== run) return;
      let j;
      try { j = await api("jobs/" + a.job.id); fails = 0; } catch (e) { if (e.shown || ++fails > 10) throw e; continue; }
      if (me !== run) return;
      if (j.state === "done" || j.state === "failed") return finish(j);
      view.job = j; progress();
    }
  } catch (e) {
    if (me === run) finish({ error: e.shown || { en: T.net[0], ta: T.net[1] } });
  }
}

async function replay(id) {
  const me = ++run;
  try {
    const env = await api("replay/" + encodeURIComponent(id));
    if (me !== run) return;
    chosen = id; view = {}; busy = false; $("#go").disabled = false; current = env; paint();
  } catch (e) { if (me === run) { current = null; finish({ error: e.shown || { en: T.net[0], ta: T.net[1] } }); } }
}

async function health() {
  if (!document.hidden) {
    try { ai = (await api("health")).full_ai; } catch { ai = { state: "backend" }; }
    state();
  }
  setTimeout(health, 4000);
}

// ---------------------------------------------------------------------------------------------- evaluation page
const track = (v, top, main, label) => {
  const f = h("div", { class: "fill" + (main ? " main" : "") });
  f.style.width = `${(78 * v) / top}%`;
  return h("div", { class: "track", title: label }, f, h("span", {}, label));
};
const bars = (rows, top, digits) => h("div", { class: "chart" }, rows.map((r) => [h("div", {}, r.name), track(r.value, top, r.main, r.value.toFixed(digits))]).flat());
const list = (xs) => h("ul", {}, xs.map((x) => h("li", {}, x)));

function evaluation(d) {
  const c = d.correction, from = (s) => h("details", {}, h("summary", {}, "Read from"), h("ul", {}, s.map((x) => h("li", {}, h("code", {}, x)))));
  const block = (b, used, digits) => h("div", { class: "card" }, h("h3", {}, b.title), h("p", { class: "muted" }, b.measure + ", higher is better"),
    bars(b.rows.map((r) => ({ ...r, main: used(r.name) })), Math.max(...b.rows.map((r) => r.value)), digits), b.reading && list(b.reading), from(b.sources));
  return [h("h1", {}, "Saved evaluation results"), h("div", { class: "banner replay" }, d.note),
    h("div", { class: "card" }, h("h3", {}, c.title), h("p", { class: "muted" }, c.measure + ", higher is better"),
      bars(c.systems.map((s) => ({ name: s.name + (s.kind === "planned" ? "" : `, ${s.kind}`), value: s.f05, main: s.name.startsWith("8.2.0 (") })), 1, 3),
      h("p", {}, `8.2.0 compared with 8.1.0: +${c.test.difference.toFixed(3)} F0.5 (95% interval ${c.test.ci[0].toFixed(3)} to ${c.test.ci[1].toFixed(3)}, p = ${c.test.p.toFixed(4)}).`), list(c.reading),
      h("div", { class: "scroll" }, h("table", {}, h("thead", {}, h("tr", {}, ["System", "Precision", "Recall", "F0.5", "Fully corrected", "Correct sentences damaged"].map((x) => h("th", { scope: "col" }, x)))),
        h("tbody", {}, c.systems.map((s) => h("tr", {}, [s.name + (s.kind === "planned" ? "" : ` (${s.kind})`), s.precision.toFixed(3), s.recall.toFixed(3), s.f05.toFixed(3), `${s.fully_corrected} of ${s.with_errors}`, `${s.false_corrections} of ${s.correct_sentences}`].map((x) => h("td", {}, x))))))), from(c.sources)),
    h("div", { class: "card" }, h("h3", {}, "Fully corrected sentences by type of error"), h("p", { class: "muted" }, h("span", { class: "key" }), "8.1.0, before the rules   ", h("span", { class: "key main" }), "8.2.0, with the rules"),
      h("div", { class: "chart" }, c.groups.map((g) => [h("div", {}, `${g.name} (${g.n})`), h("div", {}, track(g.before, 32, false, String(g.before)), track(g.after, 32, true, String(g.after)))]).flat())),
    block(d.classifier, (n) => n.includes("used"), 4), block(d.retrieval, (n) => n.includes("used"), 4), block(d.llm, (n) => n.includes("guided"), 3),
    h("div", { class: "card" }, h("h3", {}, d.integration.title), h("table", {}, h("tbody", {}, d.integration.rows.map((r) => h("tr", {}, h("td", {}, r.name), h("td", {}, r.value))))), list(d.integration.reading), from(d.integration.sources)),
    h("div", { class: "card" }, h("h3", {}, "Scope and limits of these results"), list(d.limits)),
    h("h2", {}, "Saved graphs"), h("div", { class: "figures" }, d.figures.map((f) => h("figure", {}, h("a", { href: "/api/figures/" + f.name, target: "_blank", rel: "noopener" }, h("img", { src: "/api/figures/" + f.name, alt: f.caption, loading: "lazy" })), h("figcaption", {}, f.caption))))];
}

const ABOUT = {
  en: { title: "How MOZHI checks a sentence", steps: [["Find the type of error", "IndicBERT, trained for this project, estimates which of eight error categories are present."],
    ["Apply the grammar rules", "Fixed rules correct sandhi (joining) errors and some fixed spellings. This step needs no AI and is the only one in the rules-only mode."],
    ["Look up related rules", "A search in the project's grammar knowledge base finds the rules that fit the error type."],
    ["Ask the language model", "Qwen3-8B suggests further corrections. Its suggestions are always labelled as AI."],
    ["Check and explain", "Changes that fail the safety checks are removed. Rule corrections get an explanation from the rule; AI explanations stay closed until you open them."]],
    h: "What the two markings mean", p: [["rule", "A grammar rule of the project made this correction. The rule, its steps and its sources are shown directly."],
      ["ai", "The language model made this suggestion. Its explanation opens on request."]], l: "Scope", limits: ["MOZHI is strongest on sandhi (joining) errors.", "Spelling, agreement and meaning errors are harder to detect. In the held-out evaluation, 41 of 120 sentences with errors were fully corrected.", "In Hybrid AI mode the sentence is sent through your Google Drive to your Kaggle session. In the other modes it stays on this computer."] },
  ta: { title: "MOZHI ஒரு வாக்கியத்தைச் சரிபார்க்கும் விதம்", steps: [["பிழை வகையைக் கண்டறிதல்", "இந்தத் திட்டத்திற்காகப் பயிற்றுவிக்கப்பட்ட IndicBERT, எட்டு பிழை வகைகளில் எவை உள்ளன என மதிப்பிடுகிறது."],
    ["இலக்கண விதிகளைப் பொருத்துதல்", "நிலையான விதிகள் சந்திப் பிழைகளையும் சில எழுத்துப்பிழைகளையும் திருத்துகின்றன. இதற்கு AI தேவையில்லை."],
    ["தொடர்புடைய விதிகளைத் தேடுதல்", "திட்டத்தின் இலக்கண அறிவுத்தளத்தில் பிழை வகைக்கு ஏற்ற விதிகள் தேடப்படுகின்றன."],
    ["மொழி மாதிரியைக் கேட்டல்", "Qwen3-8B மேலும் திருத்தங்களைப் பரிந்துரைக்கிறது. அவை எப்போதும் AI எனக் குறிக்கப்படும்."],
    ["சரிபார்த்து விளக்குதல்", "பாதுகாப்புச் சோதனைகளில் தேறாத மாற்றங்கள் நீக்கப்படுகின்றன. விதித் திருத்தங்களுக்கு விதியின் விளக்கம் காட்டப்படும்; AI விளக்கங்கள் நீங்கள் திறக்கும் வரை மூடியிருக்கும்."]],
    h: "இரு குறியீடுகளின் பொருள்", p: [["rule", "திட்டத்தின் இலக்கண விதி இந்தத் திருத்தத்தைச் செய்தது. விதியும் படிகளும் ஆதாரங்களும் நேரடியாகக் காட்டப்படும்."],
      ["ai", "மொழி மாதிரி இந்தப் பரிந்துரையைச் செய்தது. அதன் விளக்கத்தை விரும்பினால் திறந்து படிக்கலாம்."]], l: "பயன்பாட்டு எல்லை", limits: ["MOZHI சந்திப் பிழைகளைத் திருத்துவதில் சிறப்பாகச் செயல்படுகிறது.", "எழுத்து, இயைபு, பொருள் பிழைகளைக் கண்டறிவது கடினமானது. தனியாக ஒதுக்கிய மதிப்பீட்டுத் தொகுப்பில், பிழையுள்ள 120 வாக்கியங்களில் 41 முழுமையாகத் திருத்தப்பட்டன.", "கலப்பு AI பயன்முறையில் வாக்கியம் உங்கள் Google Drive வழியாக உங்கள் Kaggle அமர்வுக்கு அனுப்பப்படும். மற்ற பயன்முறைகளில் அது இந்தக் கணினியிலேயே இருக்கும்."] },
};
function about() {
  const a = ABOUT[lang];
  return [h("h1", {}, a.title), h("ol", { class: "flow" }, a.steps.map(([x, y]) => h("li", {}, h("div", {}, h("b", {}, x), h("p", {}, y))))),
    h("h2", {}, a.h), a.p.map(([k, x]) => h("p", {}, h("span", { class: "w " + k }, t("leg_" + k)), " ", x)), h("h2", {}, a.l), list(a.limits)].flat();
}

async function page() {
  const p = ["results", "about"].includes(location.hash.slice(1)) ? location.hash.slice(1) : "check";
  document.querySelectorAll("nav a").forEach((a) => (a.dataset.page === p ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current")));
  for (const x of ["check", "results", "about"]) $("#page-" + x).hidden = x !== p;
  if (p === "about") $("#page-about").replaceChildren(...about());
  if (p === "results" && !$("#page-results").childElementCount) {
    try { $("#page-results").replaceChildren(...evaluation(await api("evaluation"))); } catch { $("#page-results").replaceChildren(h("div", { class: "problem" }, h("p", {}, t("net")))); }
  }
}

// ---------------------------------------------------------------------------------------------- start
const dark = store.get("mozhi-theme") || (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
document.documentElement.dataset.theme = dark;
$("#theme").addEventListener("click", () => { const n = document.documentElement.dataset.theme === "dark" ? "light" : "dark"; document.documentElement.dataset.theme = n; store.set("mozhi-theme", n); });
$("#lang").addEventListener("click", () => {
  lang = lang === "en" ? "ta" : "en"; store.set("mozhi-lang", lang);
  view.keep = new Set([...document.querySelectorAll("#result details.ai-text[open]")].map((d) => d.closest("article").id));
  paint(); page();
});
$("#form").addEventListener("submit", (e) => { e.preventDefault(); if (!busy) check($("#text").value); });
$("#text").addEventListener("input", count);
$("#text").addEventListener("keydown", (e) => { if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); $("#form").requestSubmit(); } });
document.querySelectorAll("input[name=mode]").forEach((r) => r.addEventListener("change", () => { mode = r.value; run++; chosen = null; current = null; view = {}; busy = false; $("#go").disabled = false; paint(); }));
$("#samples").append(...SAMPLES.map((s) => h("button", { type: "button", lang: "ta", onclick: () => { $("#text").value = s; count(); if (!busy) check(s); } }, s)));
addEventListener("hashchange", page);
document.querySelector("input[name=mode][value=rules_only]").checked = true;
paint(); page(); health();
api("replay").then((x) => { library = x; if (mode === "replay") paint(); }).catch(() => {});
