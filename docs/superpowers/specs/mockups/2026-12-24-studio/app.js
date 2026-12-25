// Shell: state, formatting, routing, layers and the crowd picture.

const TOPICS = ["Local news", "Sports", "Technology", "Health", "Politics", "Entertainment", "Finance", "Lifestyle"];
const AGES = ["13 to 17", "18 to 24", "25 to 34", "35 to 49", "50 to 64", "65 and over"];
const CURRENCIES = {USD: "US dollar", EUR: "Euro", GBP: "British pound", CAD: "Canadian dollar", AUD: "Australian dollar", JPY: "Japanese yen", CNY: "Chinese yuan", INR: "Indian rupee", CHF: "Swiss franc", KWD: "Kuwaiti dinar"};
// European Central Bank reference rates, 24 December 2026, per US dollar.
const RATES = {EUR: .9350, GBP: .7828};

const FRESH = {
  goal: "sales", business: "Trail Co", name: "Trail shoe", type: "physical", about: "Light trail shoe with deep grip for wet rock", currency: "USD", price: "129", cost: "54",
  weekly: "40", picture: "drawn", forWhom: "People who run or hike on wet trails", benefit: "Grip on wet rock", rival: "Road running shoes", proof: "Deep lugs", category: "other", returns: "15.8", feeShare: "2.9", feeFixed: "0.30", ship: "9", stockWeeks: "6", cancel: "", again: "",
  places: ["US"], people: "50,000", ages: [1, 2, 3, 4, 5], interests: [], connect: "social", links: "10", friends: 30, change: "never", leaving: 0, differ: "same", spendOn: "Footwear", splitBy: "age",
  harmful: "typical", ai: 8, precision: 90, recall: 85, reviewer: 92, delay: "6", appeals: 70, order: "personal", optout: 20, visit: "20",
  budget: "5,000", budgetIs: "total", weeks: "4", start: "January", headline: "Grip for wet rock", words: "Deep lugs, light build, dry feet. Made for the trails you skip when it rains.", button: "Shop now", worth: "pays", target: "40",
  cpm: "8.00", most: "", clickLow: "0.38", click: "0.76", clickHigh: "1.14", buyLow: "3", buy: "5", buyHigh: "7", onlyAges: [], onlyInterests: [], kept: 10, daily: "4", label: true, rivals: [],
  cash: "20,000", startup: "8,000", overhead: "7,500", customerDays: "0", supplierDays: "30", loan: "", loanRate: "8", loanMonths: "36", tax: "", season: "even", growth: 0, skipMoney: false,
  plan: "Trail shoe launch", size: "300", exact: "", seed: "42", repeat: true, writer: "builtin",
};
const PREFS = {newCurrency: "USD", also: "", rate: "0.9350", theme: "system", motion: "system"};

const load = (k, d) => { try { return {...d, ...JSON.parse(localStorage.getItem(k) || "{}")}; } catch { return {...d}; } };
const keep = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* private browsing: nothing is kept */ } };
let S = load("sociosim-mock", FRESH), P = load("sociosim-mock-prefs", PREFS);

const $ = (q, el = document) => el.querySelector(q), $$ = (q, el = document) => [...el.querySelectorAll(q)];
const esc = v => String(v).replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
const num = v => { const n = parseFloat(String(v).replace(/[,\s]/g, "")); return Number.isFinite(n) ? n : 0; };
const count = (v, d = 0) => v.toLocaleString("en-US", {maximumFractionDigits: d, minimumFractionDigits: d});
const pct = (v, d = 0) => `${count(v, d)}%`;
const list = a => a.length < 2 ? a.join("") : `${a.slice(0, -1).join(", ")} and ${a.at(-1)}`;
function cash(v, code = "USD", d) {
  const f = new Intl.NumberFormat("en-US", {style: "currency", currency: code, currencyDisplay: "narrowSymbol", ...(d === undefined ? {} : {minimumFractionDigits: d, maximumFractionDigits: d})});
  return f.format(v).replace("-", "\u2212");
}
const usd = (v, d = 0) => cash(v, "USD", d);
const also = (v, d = 0) => P.also && num(P.rate) ? `about ${cash(v * num(P.rate), P.also, d)}` : "";
const symbol = c => new Intl.NumberFormat("en-US", {style: "currency", currency: c, currencyDisplay: "narrowSymbol"}).formatToParts(1).find(p => p.type === "currency").value;

const ICONS = {
  minus: "M6 12h12",
  check: "M4 12.5l5 5L20 6.5", down: "M6 9l6 6 6-6", right: "M9 6l6 6-6 6", gear: "M4 7h10M18 7h2M4 17h2M10 17h10M14 4.5v5M10 14.5v5", close: "M6 6l12 12M18 6L6 18",
  warn: "M12 4L2.5 20h19L12 4zM12 10v4.5M12 17.4v.1", info: "M12 3a9 9 0 100 18 9 9 0 000-18zM12 11v5M12 7.6v.1", more: "M5 12h.1M12 12h.1M19 12h.1", heart: "M12 20s-7.5-4.6-7.5-10A4.2 4.2 0 0112 7.4 4.2 4.2 0 0119.500 10c0 5.400-7.500 10-7.500 10z",
  image: "M4 5h16v14H4zM4 16l5-5 4 4 3-3 4 4M15.500 9h.1", video: "M4 5h16v14H4zM10 9l5 3-5 3z", plus: "M12 5v14M5 12h14", copy: "M9 9h11v11H9zM5 15H4V4h11v1", edit: "M4 20l1-4L16 5l3 3L8 19z", trash: "M5 7h14M10 7V4h4v3M7 7l1 13h8l1-13", eye: "M2.500 12S6 5.500 12 5.500 21.500 12 21.500 12 18 18.500 12 18.500 2.500 12 2.500 12zM12 9.500a2.500 2.500 0 100 5 2.500 2.500 0 000-5z", file: "M6 3h8l4 4v14H6zM14 3v4h4",
};
const icon = n => `<svg class="i" viewBox="0 0 24 24" aria-hidden="true"><path d="${ICONS[n]}"/></svg>`;
const sample = `<span class="tag">Sample</span>`;

/* ---- Pages ---- */
const PAGES = {};         // name: {title, html(), ready?()}
const LIVE = {};          // name: () => html, redrawn after every change
const STEPS = [["product", "Product"], ["audience", "Audience"], ["advertising", "Advertising"], ["money", "Money"], ["review", "Review and run"]];
const TABS = [["summary", "Summary"], ["feed", "Feed"], ["marketing", "Marketing"], ["financials", "Financials"], ["evidence", "Evidence"]];
let route = "", timer = 0;

const go = name => { if (location.hash === `#${name}`) show(); else location.hash = name; };
function show(focus = true) {
  const name = PAGES[location.hash.slice(1)] ? location.hash.slice(1) : "summary", moved = name !== route;
  route = name; clearInterval(timer); hideTip();
  const page = PAGES[name], step = STEPS.findIndex(s => s[0] === name), tab = TABS.some(t => t[0] === name);
  $("#top").innerHTML = top_(name);
  $("#subnav").innerHTML = step >= 0 ? `<ol>${STEPS.map(([id, t], i) => `<li class="${i < step ? "done" : ""}"><a href="#${id}" ${id === name ? 'aria-current="step"' : ""}><span class="n">${i < step ? icon("check") : i + 1}</span><span class="t">${t}</span></a></li>`).join("")}</ol>`
    : tab ? `<ul>${TABS.map(([id, t]) => `<li><a href="#${id}" ${id === name ? 'aria-current="page"' : ""}>${t}</a></li>`).join("")}</ul>` : "";
  $("#subnav").setAttribute("aria-label", step >= 0 ? "Setup steps" : "Results");
  $("#subnav [aria-current]")?.scrollIntoView({block: "nearest", inline: "nearest"});
  $("#main").innerHTML = page.html();
  document.title = `${page.title} | SocioSim Studio mockup`;
  refresh(); page.ready?.();
  if (moved && focus) { scrollTo(0, 0); const h = $("#main h1"); if (h) { h.tabIndex = -1; h.focus({preventScroll: true}); } }
}
function refresh() {
  $$("[data-live]").forEach(el => { el.innerHTML = LIVE[el.dataset.live](); });
  $$("[data-crowd]").forEach(drawCrowd); $$("[data-chart]").forEach(drawChart);
}
function redraw() {       // same page, new fields: keep the cursor and open sections where they were
  const id = document.activeElement?.id, open = $$("details[open]").map(d => d.id), y = scrollY;
  $("#main").innerHTML = PAGES[route].html(); refresh(); PAGES[route].ready?.();
  open.forEach(i => { const d = i && document.getElementById(i); if (d) d.open = true; });
  if (id) document.getElementById(id)?.focus({preventScroll: true});
  scrollTo(0, y);
}
const top_ = name => `
  <a class="brand" href="#runs" aria-label="SocioSim Studio, all runs"><svg viewBox="0 0 26 26" aria-hidden="true">${MARK}</svg><b>SocioSim</b></a>
  ${name === "runs" || name === "compare" ? "" : `<button class="plan" type="button" data-do="plan-menu" aria-haspopup="menu"><span>${esc(S.plan)}</span>${icon("down")}</button><span class="soft small state">Saved</span>`}
  <a class="nav push" href="#runs" ${name === "runs" ? 'aria-current="page"' : ""}>Runs</a>
  <button class="icon prefs" type="button" data-do="prefs">${icon("gear")}<span>Preferences</span></button>`;
const MARK = Array.from({length: 19}, (_, i) => { const r = 2.75 * Math.sqrt(i), a = i * 2.39996; return `<circle cx="${(13 + r * Math.cos(a)).toFixed(1)}" cy="${(13 + r * Math.sin(a)).toFixed(1)}" r="${i < 7 ? 1.7 : i < 13 ? 1.3 : .9}"/>`; }).join("");

/* ---- Small layers ---- */
let toastTimer = 0, undo = null;
function toast(text, undoFn) {
  undo = undoFn; const t = $("#toast");
  t.innerHTML = `<span>${esc(text)}</span>${undoFn ? `<button class="link" type="button" data-do="undo">Undo</button>` : ""}`;
  t.classList.add("on"); clearTimeout(toastTimer); toastTimer = setTimeout(() => t.classList.remove("on"), undoFn ? 10000 : 4000);
}
function place(pop, from) {
  pop.showPopover(); const a = from.getBoundingClientRect(), w = pop.offsetWidth, h = pop.offsetHeight;
  const x = Math.max(12, Math.min(a.left, innerWidth - w - 12)), below = a.bottom + h + 12 < innerHeight || a.top < h + 12;
  pop.style.left = `${x}px`; pop.style.top = `${below ? Math.min(a.bottom + 8, Math.max(8, innerHeight - h - 8)) : a.top - h - 8}px`;
  pop.style.transformOrigin = `${a.left + a.width / 2 - x}px ${below ? "0" : "100%"}`;
}
function menu(from, items) {
  const m = $("#menu"); m.innerHTML = items.map(([t, i, act, bad], n) => `<button class="menu-item ${bad ? "no" : ""}" type="button" data-n="${n}">${icon(i)}${esc(t)}</button>`).join("");
  m.onclick = e => { const b = e.target.closest("[data-n]"); if (b) { m.hidePopover(); items[b.dataset.n][2](); } };
  m.onkeydown = e => { const all = $$("button", m), at = all.indexOf(document.activeElement); if (/^Arrow(Up|Down)$/.test(e.key)) { e.preventDefault(); all[(at + (e.key === "ArrowDown" ? 1 : -1) + all.length) % all.length].focus(); } };
  place(m, from); $("button", m).focus();
}
function explain(from) {
  const x = EXPLAIN[from.dataset.explain](), p = $("#explain");
  p.innerHTML = `<h2>${x.title}</h2><p>${x.means}</p><dl>${x.rows.map(([a, b]) => `<div><dt>${a}</dt><dd>${b}</dd></div>`).join("")}</dl>`; place(p, from);
}
const EXPLAIN = {};
const tip = $("#tip"); const hideTip = () => { tip.hidden = true; };
function showTip(e, html) { tip.innerHTML = html; tip.hidden = false; const w = tip.offsetWidth, h = tip.offsetHeight; tip.style.transform = `translate(${Math.max(8, Math.min(e.clientX + 14, innerWidth - w - 8))}px,${e.clientY + h + 24 > innerHeight ? e.clientY - h - 12 : e.clientY + 16}px)`; }

/* ---- The crowd: one dot per simulated person ---- */
const CROWD = 300, PEOPLE = RUN.people.map(([age, topic, seen, clicks], id) => ({id, age, topic, seen, clicks}));
const spot = Array.from({length: CROWD}, (_, i) => { const r = 11.2 * Math.sqrt(i + .5), a = i * 2.39996323; return [200 + r * Math.cos(a), 200 + r * Math.sin(a)]; });
const inPlan = p => S.ages.includes(p.age) && (!S.interests.length || S.interests.includes(p.topic));
const shade = n => n < 1 ? 0 : n < 5 ? 1 : n < 20 ? 2 : n < 40 ? 3 : 4;
const LOOK = {
  match: p => inPlan(p) ? {fill: "var(--accent)", r: 7.2} : {ring: 1, r: 5.4},
  seen: p => p.seen === -2 ? {fill: "var(--edge)", r: 2.2} : p.seen < 1 ? {ring: 1, r: 6.2, dash: p.seen === -1} : {fill: `var(--s${shade(p.seen)})`, r: 7.6, clicked: p.clicks},
};
LOOK.age = LOOK.seen;
LOOK.run = p => { const n = p.seen > 0 ? Math.round(p.seen * runShare) : p.seen; return LOOK.seen({...p, seen: n, clicks: runShare > .97 ? p.clicks : 0}); };
let runShare = 0;
const RANK = {match: p => inPlan(p) ? 0 : 1, seen: p => -p.seen, run: p => -p.seen};
function drawCrowd(svg) {
  const mode = svg.dataset.crowd, look = LOOK[mode];
  if (!svg.childElementCount) {
    svg.setAttribute("viewBox", "0 0 400 400"); svg.setAttribute("role", "img");
    svg.innerHTML = PEOPLE.map(p => `<circle data-p="${p.id}"/>`).join("") + PEOPLE.filter(p => p.clicks).map(p => `<circle data-p="${p.id}" class="hole"/>`).join("");
    svg.onpointermove = e => { const c = e.target.closest("circle"); c ? showTip(e, person(PEOPLE[c.dataset.p])) : hideTip(); }; svg.onpointerleave = hideTip;
  }
  let at;
  if (mode === "age") {
    const cols = [0, 0, 0, 0, 0, 0]; at = [];
    [...PEOPLE].sort((a, b) => b.seen - a.seen).forEach(p => { const n = cols[p.age]++, x = 12 + p.age * 66; at[p.id] = [x + (n % 4) * 15, 366 - Math.floor(n / 4) * 14.2]; });
  } else { const rank = RANK[mode]; at = []; [...PEOPLE].sort((a, b) => rank(a) - rank(b) || a.id - b.id).forEach((p, i) => { at[p.id] = spot[i]; }); }
  $$("circle", svg).forEach(c => {
    const i = +c.dataset.p, hole = c.classList.contains("hole"), l = look(PEOPLE[i]), k = mode === "age" ? .82 : 1;
    c.style.transform = `translate(${at[i][0].toFixed(1)}px,${at[i][1].toFixed(1)}px)`;
    if (hole) { c.setAttribute("r", l.clicked ? (3 * k).toFixed(1) : 0); c.style.fill = "var(--bg)"; return; }
    c.setAttribute("r", (l.r * k).toFixed(1)); c.style.fill = l.ring ? "transparent" : l.fill;
    c.style.stroke = l.ring ? "var(--edge)" : "none"; c.style.strokeWidth = 1.3; c.style.strokeDasharray = l.dash ? "2.4 2" : "none";
  });
}
const person = p => `<b>Simulated person ${p.id}</b><br>${AGES[p.age]}, follows ${TOPICS[p.topic].toLowerCase()} most.<br>` +
  (route === "audience" ? inPlan(p) ? "In your audience." : "Outside your audience." : p.seen === -2 ? "Outside your ages." : p.seen === -1 ? "Kept ad-free to compare." : p.seen ? `Saw the ad ${p.seen} time${p.seen > 1 ? "s" : ""}${p.clicks ? `, clicked ${p.clicks > 1 ? `${p.clicks} times` : "once"}` : ""}.` : "Never saw the ad.");

/* ---- Charts draw at their real width ---- */
const CHARTS = {};
function drawChart(svg) { const w = Math.round(svg.clientWidth || 300), {h, draw} = CHARTS[svg.dataset.chart]; const H = typeof h === "function" ? h(w) : h; svg.setAttribute("viewBox", `0 0 ${w} ${H}`); svg.style.height = `${H}px`; svg.innerHTML = draw(w, H, svg); }
let lastWidth = innerWidth; addEventListener("resize", () => { if (innerWidth !== lastWidth) { lastWidth = innerWidth; $$("[data-chart]").forEach(drawChart); } });

/* ---- Preferences ---- */
function prefs() {
  const opt = (k, v, t) => `<label class="pick"><input type="radio" name="p-${k}" data-pref="${k}" value="${v}" ${P[k] === v ? "checked" : ""}><span>${icon("check")}${t}</span></label>`;
  $("#prefs").innerHTML = `<header><h2 id="prefs-title">Preferences</h2><button class="icon" type="button" data-do="close-prefs" aria-label="Close preferences">${icon("close")}</button></header><div>
  <p class="soft">These change how things look. They never change a result.</p>
  <section><h2>Currency</h2>
    <div class="field"><label for="p-new">New plans use</label><select id="p-new" data-pref="newCurrency">${Object.entries(CURRENCIES).map(([c, n]) => `<option value="${c}" ${P.newCurrency === c ? "selected" : ""}>${n} (${c})</option>`).join("")}</select></div>
    <div class="field"><label for="p-also">Also show amounts in</label><select id="p-also" data-pref="also"><option value="">Nothing else</option>${["EUR", "GBP"].map(c => `<option value="${c}" ${P.also === c ? "selected" : ""}>${CURRENCIES[c]} (${c})</option>`).join("")}</select></div>
    ${P.also ? `<div class="field"><label for="p-rate">Rate</label><div class="box"><span>1 USD =</span><input id="p-rate" data-pref="rate" inputmode="decimal" value="${esc(P.rate)}"><span>${P.also}</span></div>
      <p class="note">${num(P.rate) === RATES[P.also] ? "European Central Bank, 24 December 2026. For information only." : "Typed in by you."} <button class="link" type="button" data-do="rate">Get today's rate</button></p></div>
      <p class="small">$5,000.00 is ${also(5000, 2)}.</p>` : ""}
  </section>
  <section><h2>Appearance</h2>
    <fieldset class="field"><legend>Theme</legend><div class="picks">${opt("theme", "system", "Match device")}${opt("theme", "light", "Light")}${opt("theme", "dark", "Dark")}</div></fieldset>
    <fieldset class="field"><legend>Motion</legend><div class="picks">${opt("motion", "system", "Match device")}${opt("motion", "reduced", "Less motion")}</div></fieldset></section>
  <section><h2>Pictures</h2><p>SocioSim can draw product pictures on this computer, with nothing sent online.</p>
    <div class="row"><button class="btn" type="button" data-do="fake" data-say="Mockup only: nothing is downloaded">Install picture maker, 6.7 GB</button></div><p class="note">Needs a graphics card. It took about 40 seconds a picture on an 8 GB card.</p></section>
  <section><h2>Your data</h2><p>Everything stays on this computer.</p>
    <div class="row"><button class="btn" type="button" data-do="fake" data-say="Mockup only: no backup is made">Back up my plans</button><button class="btn" type="button" data-do="reset">Reset this mockup</button></div></section></div>`;
}
function applyPrefs() {
  const r = document.documentElement; if (P.theme !== "system") r.dataset.theme = P.theme; else if (applyPrefs.set) delete r.dataset.theme; applyPrefs.set = P.theme !== "system";
  r.dataset.motion = P.motion; keep("sociosim-mock-prefs", P);
}

/* ---- Events ---- */
const DO = {
  "undo": () => { undo?.(); $("#toast").classList.remove("on"); },
  "prefs": () => { prefs(); $("#prefs").showModal(); }, "close-prefs": () => $("#prefs").close(),
  "rate": () => { P.rate = RATES[P.also].toFixed(4); applyPrefs(); prefs(); refresh(); toast("Rate updated"); },
  "reset": () => { S = {...FRESH}; P = {...PREFS}; keep("sociosim-mock", S); applyPrefs(); $("#prefs").close(); show(); toast("Mockup reset"); },
  "fake": b => toast(b.dataset.say),
  "plan-menu": b => menu(b, [["Rename", "edit", () => { go("review"); setTimeout(() => $("#plan")?.focus(), 50); }], ["Duplicate", "copy", () => { S.plan += " copy"; keep("sociosim-mock", S); show(false); toast("Plan duplicated"); }], ["Save to a file", "file", () => toast("Mockup only: no file is saved")]]),
  "explain": b => explain(b),
};
document.addEventListener("click", e => {
  const x = e.target.closest("[data-explain]"); if (x) return explain(x);
  const b = e.target.closest("[data-do]"); if (b) DO[b.dataset.do]?.(b, e);
  if (e.target === $("#prefs")) $("#prefs").close();
});
document.addEventListener("input", e => {
  const el = e.target;
  if (el.dataset.pref) { P[el.dataset.pref] = el.value; if (el.dataset.pref === "also" && el.value) P.rate = RATES[el.value].toFixed(4); applyPrefs(); if (el.dataset.pref === "also") { prefs(); $("#p-also").focus(); } refresh(); if (route !== "runs") $("#main").dispatchEvent(new Event("prefs")); return; }
  if (el.dataset.k) change(el);
});
document.addEventListener("keydown", () => document.documentElement.classList.add("instant"), true);
document.addEventListener("pointerdown", () => document.documentElement.classList.remove("instant"), true);
addEventListener("hashchange", () => show());

function start() {
  $("#hide-notice").onclick = () => { $("#notice").hidden = true; $("#main").focus(); };
  $("#skip").onclick = e => { e.preventDefault(); $("#main").focus(); };
  const go_ = d => { if (d?.S) S = {...FRESH, ...d.S}; applyPrefs(); show(false); };
  const hot = window.claude?.hot; hot?.snapshot?.(() => ({S})); hot?.ready ? hot.ready(go_) : go_(hot?.data);
}
