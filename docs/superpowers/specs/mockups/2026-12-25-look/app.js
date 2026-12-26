// The new look, on real runs. A mockup for review: none of this code ships.
// Everything that moves is a person, a day or a possible outcome.
const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
const usd = (v, d = 0) => (Math.round(v * 10 ** d) < 0 ? "−$" : "$") + Math.abs(v).toLocaleString("en-US", { minimumFractionDigits: d, maximumFractionDigits: d });
const num = (v) => Math.round(v).toLocaleString("en-US"), pct = (v, d = 0) => (v * 100).toFixed(d) + "%";
const times = (n) => (n === 1 ? "once" : `${n} times`);
const clamp = (v, a, b) => Math.max(a, Math.min(b, v)), sum = (a) => a.reduce((x, y) => x + y, 0);
const still = () => matchMedia("(prefers-reduced-motion: reduce)").matches;
const median = (a) => { const s = [...a].sort((x, y) => x - y), n = s.length; return n ? (s[(n - 1) >> 1] + s[n >> 1]) / 2 : 0; };
const opened = new Set(), first = (page) => !still() && !opened.has(page) && opened.add(page);   // each page's picture plays once

/* ---- The run: 1,000 simulated people, 28 days, one campaign ---- */
const EACH = D.each, DAYS = D.days, AGES = ["13 to 17", "18 to 24", "25 to 34", "35 to 49", "50 to 64", "65 and over"];
const P = D.people.map(([age, match, free, days, clicks, buys], id) => {
  const day = [...days].map((c) => c.charCodeAt(0) - 48), seen = sum(day);
  return { id, age, day, seen, clicks, buys, group: !match ? "out" : free ? "free" : seen ? "saw" : "none" };
});
const COULD = P.filter((p) => p.group === "saw" || p.group === "none"), SAW = COULD.filter((p) => p.seen);
const BINS = [[0, 0, "None"], [1, 4, "1 to 4"], [5, 9, "5 to 9"], [10, 19, "10 to 19"], [20, 39, "20 to 39"], [40, 79, "40 to 79"], [80, 1e9, "80 or more"]];
const shade = (n) => (n === 0 ? 0 : n < 5 ? 1 : n < 20 ? 2 : n < 40 ? 3 : 4);

/* ---- 50 possible launches. In the product this is worked out in Python. ---- */
const N = 5000;
const bell = (p) => { let a = -6, b = 6; for (let i = 0; i < 44; i++) { const m = (a + b) / 2, t = 1 / (1 + 0.2316419 * Math.abs(m)), d = 0.3989422804 * Math.exp(-m * m / 2) * t * (0.31938153 + t * (-0.356563782 + t * (1.781477937 + t * (-1.821255978 + t * 1.330274429)))); (m > 0 ? 1 - d : d) < p ? a = m : b = m; } return (a + b) / 2; };
const Z = [0.8191725134, 0.6710436067, 0.5497004779].map((step) => Float64Array.from({ length: N }, (_, i) => bell((0.5 + (i + 1) * step) % 1)));
const rate = (z, low, mid, high) => (mid ? Math.min(mid * (z < 0 ? low / mid : high / mid) ** (Math.abs(z) / 0.6744897502), 1) : 0);      // between low and high half of the time; see evidence/2026-12-25-launches
const PLAN = { clicks: D.plan.expected.clicks / D.plan.expected.click_rate, spend: D.spend / 100 }, G = ["low", "expected", "high"].map((k) => [D.plan[k].click_rate, D.plan[k].purchase_rate]);
const START = { click: G[1][0], buy: G[1][1], price: 129, cost: 54 };
function launch(i, s, run) {
  const c = s.click / G[1][0], b = s.buy / G[1][1];
  const click = rate(Z[0][i], G[0][0] * c, s.click, G[2][0] * c), buy = rate(Z[1][i], G[0][1] * b, s.buy, G[2][1] * b), mean = run.clicks * click * buy;
  const sales = Math.max(0, Math.round(mean + Z[2][i] * Math.sqrt(mean)));
  return { i, click, buy, sales, kept: sales * (s.price - s.cost) - run.spend };
}
const all = (s, run = PLAN) => Array.from({ length: N }, (_, i) => launch(i, s, run));
const fifty = (every) => { const sorted = [...every].sort((a, b) => a.kept - b.kept); return { dots: Array.from({ length: 50 }, (_, k) => sorted[k * 100 + 50]), low: sorted[500].kept, high: sorted[4500].kept, lose: sorted.filter((x) => x.kept < 0).length / N }; };
const middle = (s, run = PLAN) => run.clicks * s.click * s.buy * (s.price - s.cost) - run.spend;
const loses = (f) => { const n = f.dots.filter((d) => d.kept < 0).length; return n ? `${n} of 50 possible launches lose${n === 1 ? "s" : ""} money` : f.lose ? "Fewer than 1 in 50 possible launches lose money" : "None of the possible launches loses money"; };
const ORDER = Array.from({ length: 50 }, (_, k) => (k * 21 + 13) % 50);       // one by one, in mixed order

/** Dots on one money line, piled where they would overlap; as large as the width and the tallest pile allow. */
function line(svg, { height, low, high, dots, also = [], room = height - 76, foot = 46 }) {
  const W = svg.clientWidth, n = W < 520 ? 2 : 4, x = (v) => 16 + (Math.min(v, high) - low) / (high - low) * (W - 76), y = height - foot, over = dots.some((d) => d.kept > high);
  const column = (d, r) => Math.floor((x(d.kept) - x(0)) / (2 * r + 1)), tallest = (r) => Math.max(...[dots, also].map((row) => { const c = {}; return Math.max(0, ...row.map((d) => c[column(d, r)] = (c[column(d, r)] || 0) + 1)); }));
  let r = clamp(W / 64, 6.5, 15); while (r > 3 && tallest(r) * (2 * r + 1) > room) r -= 0.5;
  svg.setAttribute("viewBox", `0 0 ${W} ${height}`); svg.setAttribute("height", height);
  $(".gr", svg).innerHTML = `<path class="b" d="M0,${y}H${W}"/><path class="z" d="M${x(0)},14V${y + 5}"/><text class="k" x="${x(0) + 8}" y="24">Break even</text>` + Array.from({ length: n + 1 }, (_, i) => high / n * i).map((v) => `<text x="${v === high && over ? W : x(v)}" y="${y + 20}" text-anchor="${v === high && over ? "end" : "middle"}">${usd(v)}${v === high && over ? " or more" : ""}</text>`).join("");
  const pile = (group, some, at) => { const h = {}; [...some.keys()].sort((i, j) => some[i].kept - some[j].kept || i - j).forEach((k) => { const b = column(some[k], r), up = h[b] = (h[b] || 0) + 1, e = $(`${group} [data-k="${k}"]`, svg); e.style.transform = `translate(${x(0) + (b + 0.5) * (2 * r + 1)}px,${at - r - 2 - (up - 1) * (2 * r + 1)}px)`; e.setAttribute("r", r); e.classList.toggle("neg", some[k].kept < 0); }); };
  return { x, y, W, r, pile };
}
const scaleTo = (v) => [5000, 10000, 20000, 40000, 80000, 160000, 320000].find((s) => s >= v * 1.02) || v;
const circles = (extra = "") => `<g class="pts">${Array.from({ length: 50 }, (_, k) => `<circle data-k="${k}" r="8" style="--w:${Math.round(260 * Math.sqrt(ORDER.indexOf(k) / 50))}ms"/>`).join("")}</g>${extra}`;
const actions = `<p class="row"><button class="btn main" type="button">Edit and run again</button><button class="btn" type="button">Save report</button></p>`;

/* ============ Summary: should I do this? ============ */
const LEVERS = { click: { t: "Views that get a click", min: 0.001, max: 0.02, step: 0.0001, f: (v) => pct(v, 2), g: 0 }, buy: { t: "Clicks that lead to a sale", min: 0.005, max: 0.12, step: 0.001, f: (v) => pct(v, 1), g: 1 },
  price: { t: "Price", min: 60, max: 200, step: 1, f: usd }, cost: { t: "Cost of one sale", min: 10, max: 120, step: 1, f: usd } };
function summary(root) {
  const guess = (s, g) => ({ ...s, click: s.click * G[g][0] / G[1][0], buy: s.buy * G[g][1] / G[1][1] });      // both rates at the low (0), expected (1) or high (2) guess
  root.innerHTML = `<div class="lead"><h1 data-h></h1><p class="lede"><span data-v></span> <b data-p></b></p>${actions}</div>
    <dl class="figures">${[["Spent on ads", usd(PLAN.spend), "of a $5,000 budget"], ["People who saw an ad", num(D.saw), "of 45,350 in your ages"], ["Sales from ads"], ["Sales for each $1 spent"], ["Left after product and ads"]].map(([t, v = "", s = ""]) => `<div><dt>${t}</dt><dd><b>${v}</b><small>${s}</small></dd></div>`).join("")}</dl>
    <p class="note under">The small figures under the last three are for both rates at your low guess, and both at your high guess.</p>
    <section class="launches"><div class="side"><h2>50 possible launches</h2><p>Each dot is 1 of 50 equally likely results. We assume each real rate lands between your low and high guess half of the time. The dots follow from your guesses. They are not a forecast.</p><button class="btn" type="button" data-play>Play them one by one</button></div>
      <svg class="dots" role="img"><g class="gr"></g><g class="span"><path/><text class="k" text-anchor="middle">8 in 10 land here</text></g>${circles()}</svg>
      <div class="levers"><h2>Move what you are unsure about</h2><div class="levs">${Object.entries(LEVERS).map(([k, l]) => { const at = (v) => (v - l.min) / (l.max - l.min) * 100; return `<div class="lev"><label for="l-${k}">${l.t}</label><output id="o-${k}" for="l-${k}"></output><div class="rail">${l.g === undefined ? "" : `<i style="left:${at(G[0][l.g])}%;right:${100 - at(G[2][l.g])}%"></i>`}<input id="l-${k}" type="range" min="${l.min}" max="${l.max}" step="${l.step}"></div></div>`; }).join("")}</div>
        <p class="note">The colored part runs from your low to your high guess. <span data-even></span> <button class="link" type="button" data-reset>Back to your plan</button></p></div></section>
    <div class="steer"><section class="moves"><h2>What moves the result most</h2><table><thead><tr><th>If this alone changes by a fifth</th><th class="tor"><span class="sr">Range</span></th><th><i class="key lo"></i>A fifth lower</th><th><i class="key"></i>A fifth higher</th></tr></thead><tbody>${Object.entries(LEVERS).map(([k, l]) => `<tr data-r="${k}"><th>${l.t}</th><td class="tor"><div><i class="lo"></i><i class="up"></i><u></u></div></td><td data-lo></td><td data-up></td></tr>`).join("")}</tbody></table><p class="note">A new budget or audience changes who sees the ads, so that needs another run. Price does not change how many people buy here.</p></section>
    <section><h2>Before you spend</h2><ul class="risks"><li><b>The purchase rate is a guess</b><span>5% of clicks is our starting assumption, not a measured rate. Your own shop's rate would help most.</span></li><li><b>A few people saw most of the ads</b><span>The top fifth got ${pct(D.top)} of the views. One person saw ${D.most}. <a href="#marketing">See the spread</a></span></li><li><b>The comparison with ad-free people can't tell yet</b><span>Too few simulated people bought anything. <a href="#marketing">Plan a real test</a></span></li></ul></section></div>`;
  let s = { ...START }, order = [], timer = 0, F, hi = 0; const svg = $(".dots", root), words = (v) => (v >= 0 ? `${usd(v)} left` : `${usd(-v)} short`) + " after product and ads";
  function show(smooth) {
    root.classList.toggle("smooth", smooth && !still()); F = fifty(all(s)); const m = middle(s); if (F.high > hi || F.high < hi * 0.4) hi = scaleTo(Math.max(F.high, 1000));
    const L = line(svg, { height: 290, low: Math.min(-0.12 * hi, F.dots[0].kept * 1.1), high: hi, dots: F.dots, room: 200, foot: 62 }); L.pile(".pts", F.dots, L.y);
    $(".span path", root).setAttribute("d", `M${L.x(F.low)},${L.y + 30}v7H${L.x(F.high)}v-7`); const t = $(".span text", root); t.setAttribute("x", (L.x(F.low) + L.x(F.high)) / 2); t.setAttribute("y", L.y + 54);
    svg.setAttribute("aria-label", `50 possible launches. 8 in 10 leave between ${usd(F.low)} and ${usd(F.high)}. ${loses(F)}.`);
    $("[data-h]", root).textContent = "About " + words(Math.round(m / 100) * 100); $("[data-p]", root).textContent = loses(F) + ".";
    const lowest = middle(guess(s, 0)), highest = middle(guess(s, 2)), sold = (q) => PLAN.clicks * q.click * q.buy;
    [[sold, num], [(q) => sold(q) * q.price / PLAN.spend, (v) => usd(v, 2)], [middle, usd]].forEach(([of, f], i) => { const dd = $$(".figures dd", root)[i + 2]; $("b", dd).textContent = f(of(s)); $("small", dd).textContent = `${f(of(guess(s, 0)))} to ${f(of(guess(s, 2)))}`; });
    $("[data-v]", root).textContent = lowest >= 0 ? "The ads pay for themselves, even at your low guesses." : m >= 0 ? "The ads pay for themselves at the rates you expect, but not at your low guesses." : highest >= 0 ? "The ads lose money at the rates you expect." : "The ads lose money, even at your high guesses.";
    const even = PLAN.spend / (PLAN.clicks * s.click * (s.price - s.cost)); $("[data-even]", root).textContent = s.price <= s.cost ? "At this price the ads can't pay for themselves." : `The ads pay for themselves once ${pct(even, 1)} of clicks buy.`;
    for (const [k, l] of Object.entries(LEVERS)) { $(`#o-${k}`, root).textContent = l.f(s[k]); $(`#l-${k}`, root).value = s[k]; $(`#l-${k}`, root).setAttribute("aria-valuetext", l.f(s[k])); }
    const rows = Object.keys(LEVERS).map((k) => ({ k, lo: middle({ ...s, [k]: s[k] * 0.8 }), up: middle({ ...s, [k]: s[k] * 1.2 }) })).sort((a, b) => Math.abs(b.up - b.lo) - Math.abs(a.up - a.lo));
    const ends = rows.flatMap((q) => [q.lo, q.up]), a = Math.min(...ends, m), b = Math.max(...ends, m), pos = (v) => (v - a) / (b - a || 1);
    for (const q of rows) { const tr = $(`[data-r="${q.k}"]`, root), bar = (e, v) => { e.style.transform = `translateX(${Math.min(pos(v), pos(m)) * 100}%) scaleX(${Math.abs(pos(v) - pos(m))})`; }; bar($(".lo", tr), q.lo); bar($(".up", tr), q.up); $("u", tr).style.left = pos(m) * 100 + "%"; $("[data-lo]", tr).textContent = usd(Math.round(q.lo / 10) * 10); $("[data-up]", tr).textContent = usd(Math.round(q.up / 10) * 10); }
    const now = rows.map((q) => q.k); if (now.join() !== order.join()) { const body = $(".moves tbody", root), was = Object.fromEntries($$("tr", body).map((e) => [e.dataset.r, e.getBoundingClientRect().top])); now.forEach((k) => body.append($(`[data-r="${k}"]`, body)));
      if (order.length && !still()) $$("tr", body).forEach((e) => { const d = was[e.dataset.r] - e.getBoundingClientRect().top; if (d) e.animate([{ transform: `translateY(${d}px)` }, { transform: "none" }], { duration: 260, easing: "cubic-bezier(.77,0,.175,1)" }); }); order = now; }
  }
  const play = $("[data-play]", root), end = () => { clearInterval(timer); timer = 0; root.classList.remove("one"); $$(".on", svg).forEach((e) => e.classList.remove("on")); play.textContent = "Play them one by one"; show(false); };
  play.onclick = () => { if (timer) return end(); play.textContent = "Show all 50"; root.classList.add("one"); let at = 0; const next = () => { const k = ORDER[at % 50], l = F.dots[k]; $$(".on", svg).forEach((e) => e.classList.remove("on")); $(`[data-k="${k}"]`, svg).classList.add("on"); $("[data-h]", root).textContent = words(l.kept); $("[data-v]", root).textContent = `Launch ${at % 50 + 1} of 50:`; $("[data-p]", root).textContent = `${pct(l.click, 2)} of views click, ${pct(l.buy, 1)} of those buy, ${num(l.sales)} sales.`; at++; }; next(); timer = setInterval(next, 800); };
  for (const k of Object.keys(LEVERS)) $(`#l-${k}`, root).oninput = (e) => { if (timer) end(); s[k] = +e.target.value; show(true); };
  $("[data-reset]", root).onclick = () => { if (timer) end(); s = { ...START }; show(true); };
  show(false); if (first("summary")) root.classList.add("drop");
  return { resize: () => show(false), leave: () => clearInterval(timer) };
}

/* ============ Feed: what happened, day by day ============ */
const BY = (() => {
  const views = [], fresh = [], ages = [], sofar = P.map(() => 0);
  for (let d = 0; d < DAYS; d++) {
    let v = 0, f = 0;
    for (const p of COULD) { const n = p.day[d]; if (!n) continue; v += n; if (!sofar[p.id]) f++; sofar[p.id] += n; }
    views.push(v); fresh.push(f);
    ages.push(AGES.map((_, a) => { const g = COULD.filter((p) => p.age === a), s = g.map((p) => sofar[p.id]); return { n: g.length, saw: s.filter(Boolean).length, views: sum(s) }; }));
  }
  const run = (a) => { let s = 0; return a.map((v) => s += v); };
  return { views, fresh, ages, reach: run(fresh), total: run(views) };
})();
const TOPICS = D.topics, WHY = { middle: "Saw about as many ads as the middle person", bought: "Clicked and bought", clicked: "Clicked", most: "Saw the most ads" };
const HARM = { fraud: "a scam", hate: "hate", misinfo: "a false claim", adult: "adult content", dangerous: "dangerous", political: "politics" };
function feed(root) {
  const last = BY.reach[DAYS - 1], soon = BY.reach.findIndex((r) => r >= last * 0.75) + 1, most = Math.max(...BY.views);
  const LW = 640, LH = 260, lx = (d) => 8 + (d + 1) / DAYS * (LW - 124), ly = (v) => LH - 30 - v * EACH / 45000 * (LH - 52), path = `M${lx(-1)},${ly(0)}` + BY.reach.map((v, d) => `L${lx(d).toFixed(1)},${ly(v).toFixed(1)}`).join("");
  root.innerHTML = `<div class="lead"><h1>Three in four people who saw the ad had seen it by day ${soon}</h1><p class="lede">From then on, ${Math.round((1 - sum(BY.fresh.slice(soon)) / sum(BY.views.slice(soon))) * 100)} of 100 views went to someone who had already seen it. Play the four weeks, or drag to any day.</p></div>
    <section class="play" aria-label="Replay the run"><button class="go" type="button" aria-label="Play the four weeks"><svg viewBox="0 0 24 24" aria-hidden="true"><path class="pl" d="M8 5l11 7-11 7z"/><path class="pa" d="M7 5h4v14H7zM13 5h4v14h-4z"/></svg></button>
      <p class="when"><b>Day <span data-day></span></b><span>of ${DAYS}</span></p>
      <div class="scrub"><div class="cells" aria-hidden="true">${BY.views.map((_, d) => `<i data-d="${d}"></i>`).join("")}</div><input id="day" type="range" min="1" max="${DAYS}" step="1" aria-label="Day"></div>
      <dl><div><dt>Views so far</dt><dd data-v></dd></div><div><dt>Spent so far</dt><dd data-s></dd></div><div><dt>Expected sales so far</dt><dd data-k></dd></div></dl></section>
    <div class="pair"><section><h2 data-ha></h2><svg class="reach" viewBox="0 0 ${LW} ${LH}" role="img" aria-label="People who had seen the ad by each day. The table by age below has the numbers."><defs><clipPath id="upto"><rect width="${LW}" height="${LH}"/></clipPath></defs>
        ${[0, 10000, 20000, 30000, 40000].map((v) => `<path class="g" d="M8,${ly(v / EACH)}H${LW - 116}"/><text x="${LW - 108}" y="${ly(v / EACH) + 4}">${num(v)}</text>`).join("")}${[1, 7, 14, 21, 28].map((d) => `<text x="${lx(d - 1)}" y="${LH - 8}" text-anchor="middle">${d === 1 ? "Day 1" : d}</text>`).join("")}
        <path class="lim" d="M8,${ly(COULD.length)}H${LW - 116}"/><path class="ghost" d="${path}"/><g clip-path="url(#upto)"><path class="fill" d="${path}L${lx(DAYS - 1)},${ly(0)}Z"/><path class="ln" d="${path}"/></g><g class="cur"><path d="M0,${ly(0)}V16"/><circle r="6"/></g><text class="k" x="12" y="${ly(COULD.length) - 7}">Everyone who could see it: ${num(COULD.length * EACH)}</text></svg></section>
      <section class="tall"><h2 data-hb></h2><div class="cols" role="img" aria-label="Views each day, split into first views and repeats">${BY.views.map((v, d) => `<i data-d="${d}" style="height:${v / most * 100}%"><u style="height:${BY.fresh[d] / v * 100}%"></u></i>`).join("")}</div><p class="ax"><span>Day 1</span><span>14</span><span>28</span></p><ul class="legend"><li><i class="sq s4"></i>Seeing it for the first time</li><li><i class="sq s2"></i>Had already seen it</li></ul></section></div>
    <section><h2>By age, day by day</h2><div class="scroll" tabindex="0" role="region" aria-label="By age, day by day"><table class="byage"><thead><tr><th>Age</th><th class="ht">Had seen it, day by day</th><th>Had seen it</th><th>Ads per person so far</th><th>Share of views</th></tr></thead><tbody>${AGES.slice(1).map((t, j) => { const a = j + 1; return `<tr><th>${t}</th><td class="ht"><div class="heat" aria-hidden="true">${BY.ages.map((x, d) => `<i data-d="${d}" style="background:color-mix(in oklab,var(--s4) ${Math.round(x[a].saw / x[a].n * 100)}%,var(--well))"></i>`).join("")}</div></td><td class="wb"><span data-sw="${a}"></span><b><i data-sb="${a}"></i></b></td><td data-av="${a}"></td><td class="wb"><span data-vw="${a}"></span><b><i data-vb="${a}"></i></b></td></tr>`; }).join("")}</tbody></table></div></section>
    <section class="visits"><div><h2>Three visits from the run</h2><p class="note">Choosing one moves the slider to its day. Who saw what, the order and the likes are from the run. SocioSim does not write the posts, so no wording is shown.</p><div class="ask" role="radiogroup" aria-label="Whose visit">${D.visits.map((v, i) => `<label><input type="radio" name="visit" id="visit-${i}" value="${i}"><span><b>Person ${v.person}, day ${Math.floor(v.hour / 24) + 1}</b><small>${AGES[v.age]}, follows ${TOPICS[v.interest]} most. ${WHY[v.why]}.</small></span></label>`).join("")}</div></div><ol class="stream"></ol></section>`;
  const range = $("#day", root), go = $(".go", root), rect = $("#upto rect", root), cur = $(".cur", root); let day = DAYS, timer = 0;
  function show(d, smooth) {
    day = d; const i = d - 1, ages = BY.ages[i]; root.classList.toggle("smooth", smooth && !still()); range.value = d; range.setAttribute("aria-valuetext", `Day ${d}`); $("[data-day]", root).textContent = d;
    const part = BY.total[i] / BY.total[DAYS - 1]; $("[data-v]", root).textContent = num(BY.total[i] * EACH); $("[data-s]", root).textContent = usd(PLAN.spend * part); $("[data-k]", root).textContent = num(D.plan.expected.sales * part);
    rect.style.transform = `scaleX(${lx(i) / LW})`; cur.style.transform = `translateX(${lx(i)}px)`; $("circle", cur).style.transform = `translateY(${ly(BY.reach[i])}px)`;
    $$("[data-d]", root).forEach((e) => { e.classList.toggle("later", +e.dataset.d > i); e.classList.toggle("today", +e.dataset.d === i); });
    ages.forEach((a, k) => { if (!k) return; $(`[data-sw="${k}"]`, root).textContent = pct(a.saw / a.n); $(`[data-sb="${k}"]`, root).style.transform = `scaleX(${a.saw / a.n})`; $(`[data-av="${k}"]`, root).textContent = (a.views / a.n).toFixed(1); $(`[data-vw="${k}"]`, root).textContent = pct(a.views / BY.total[i]); $(`[data-vb="${k}"]`, root).style.transform = `scaleX(${a.views / BY.total[i]})`; });
    $("[data-ha]", root).textContent = `${num(BY.reach[i] * EACH)} people had seen the ad by day ${d}`; $("[data-hb]", root).textContent = `On day ${d}, ${Math.round((1 - BY.fresh[i] / BY.views[i]) * 100)} of 100 views were repeats`;
  }
  const stop = () => { clearInterval(timer); timer = 0; go.classList.remove("on"); go.setAttribute("aria-label", "Play the four weeks"); };
  const start = () => { if (day === DAYS) show(1, false); go.classList.add("on"); go.setAttribute("aria-label", "Pause"); timer = setInterval(() => { show(day + 1, true); if (day === DAYS) stop(); }, 260); };
  go.onclick = () => (timer ? stop() : start()); range.oninput = () => { stop(); show(+range.value, false); };
  const visit = (i) => { $(".stream", root).innerHTML = D.visits[i].items.map((p) => (p.kind === "ad" ? `<li class="ad"><b>Trail shoe</b><span>Your ad, labeled Sponsored</span><em>$129</em></li>` : p.harm ? `<li class="cover"><b>Covered: ${HARM[p.harm] || p.harm}</b><span>Marked as harmful in the simulation</span></li>` : `<li><b>${TOPICS[p.topic][0].toUpperCase() + TOPICS[p.topic].slice(1)}</b><span>${{ text: "Text", image: "Photo", video: "Video" }[p.media]} by person ${p.by}</span><em>${p.likes} like${p.likes === 1 ? "" : "s"}</em></li>`)).join(""); };
  $$("[name=visit]", root).forEach((e) => { e.onchange = () => { visit(+e.value); stop(); show(Math.floor(D.visits[+e.value].hour / 24) + 1, true); }; }); $("#visit-1", root).checked = true; visit(1);
  show(DAYS, false); const wait = first("feed") ? setTimeout(start, 700) : 0;
  return { leave: () => { clearTimeout(wait); clearInterval(timer); } };
}

/* ============ Marketing: who saw it, how often, who acted ============ */
const bez = (() => { const c = (a, b, t) => 3 * a * (1 - t) ** 2 * t + 3 * b * (1 - t) * t * t + t ** 3; return (x) => { if (x <= 0) return 0; if (x >= 1) return 1; let lo = 0, hi = 1; for (let i = 0; i < 18; i++) { const m = (lo + hi) / 2; c(0.77, 0.175, m) < x ? lo = m : hi = m; } return c(0, 1, (lo + hi) / 2); }; })();
const QUESTIONS = {
  who: { q: "Who saw the ads?", kind: "bars", alone: "", a: () => `${num(SAW.length)} of 1,000 simulated people saw your ad. ${num(COULD.length - SAW.length)} could have, but never came across it.`, groups: () => [["Saw the ad", "saw"], ["Never came across it", "none"], ["Kept ad-free to compare", "free"], ["Not in your ages", "out"]].map(([t, g]) => [t, P.filter((p) => p.group === g)]) },
  often: { q: "How often?", kind: "cols", alone: "Could not see the ads", under: "Ads seen in four weeks", a: () => `The top fifth of people got ${pct(D.top)} of the views. One person saw the ad ${D.most} times; the middle person saw it ${D.median}.`, groups: () => BINS.map(([a, b, t]) => [t, COULD.filter((p) => p.seen >= a && p.seen <= b)]) },
  ages: { q: "Which ages?", kind: "cols", alone: "", under: "Age", a: () => "Every age from 18 up saw it about equally often. The ages differ in size, not in how the ad reached them.", groups: () => AGES.map((t, i) => [t, P.filter((p) => p.age === i)]), note: (g) => (g[0].group === "out" ? "not included" : `middle person saw ${median(g.filter((p) => p.group !== "free").map((p) => p.seen))}`) },
  acted: { q: "Who acted?", kind: "bars", alone: "Did not see the ad", a: () => { const c = SAW.filter((p) => p.clicks.length); return `${c.length} of the ${num(SAW.length)} who saw the ad clicked, and ${c.filter((p) => p.buys.length).length} bought. That is too few buyers to judge from, so sales come from your click and purchase rates.`; }, groups: () => [["Saw it, did not click", SAW.filter((p) => !p.clicks.length)], ["Clicked", SAW.filter((p) => p.clicks.length && !p.buys.length)], ["Bought", SAW.filter((p) => p.buys.length)]] },
};
const needed = (base, lift, kept) => { const d = base * lift, p = base + d; return 7.849 * (p * (1 - p) / (1 - kept) + base * (1 - base) / kept) / (d * d); };   // as in the first mockup
function marketing(root) {
  root.innerHTML = `<div class="crowd"><section class="tell"><h1>Most people saw the ad, but not evenly</h1><dl class="figs"><div><dt>Ad views</dt><dd>${num(D.views)}</dd></div><div><dt>Clicks</dt><dd>${num(D.plan.expected.clicks)}</dd></div><div><dt>Sales from ads</dt><dd>${num(D.plan.expected.sales)}</dd></div></dl>
      <div class="ask" role="radiogroup" aria-label="Ask the crowd">${Object.entries(QUESTIONS).map(([k, q]) => `<label><input type="radio" name="ask" id="ask-${k}" value="${k}"><span>${q.q}</span></label>`).join("")}</div></section>
    <section class="stage"><p class="say" aria-live="polite"></p><div class="plot"><canvas role="img"></canvas><div class="marks"></div><div class="tip" hidden></div></div>
      <ul class="legend"><li><i class="s0"></i>Saw none</li><li><i class="s1"></i>1 to 4 ads</li><li><i class="s2"></i>5 to 19</li><li><i class="s3"></i>20 to 39</li><li><i class="s4"></i>40 or more</li><li><i class="ck"></i>Clicked</li></ul>
      <p class="note">Each dot is one simulated person and stands for ${EACH} real ones. <span data-who></span> <button class="link" type="button" data-follow>Follow someone else</button></p><details><summary>Show as a table</summary><div class="tbl"></div></details></section></div>
    <div class="pair"><section><h2>Did the ads cause the sales?</h2><p class="verdict">This run can't tell</p><svg class="cause" role="img" aria-label="The difference is somewhere between ${Math.abs(D.free.low * 100).toFixed(1)} points lower and ${(D.free.high * 100).toFixed(1)} points higher, and that includes no difference"></svg><p>We kept ${P.filter((p) => p.group === "free").length} simulated people from seeing the ads, and ${D.free.people} of them were online when an ad could have shown. Only ${D.free.buyers} bought, so the difference could be chance. The sales figures do not rest on this check.</p></section>
      <section><h2>Plan a real test</h2><p>Keep some real people from seeing the ads, then compare sales. This works out how many people you need.</p><div class="three">${[["base", "Buy without ads", "0.32"], ["lift", "Smallest rise to spot", "50"], ["kept", "Kept ad-free", "10"]].map(([k, t, v]) => `<label for="t-${k}">${t}<span class="box"><input id="t-${k}" inputmode="decimal" value="${v}"><i>%</i></span></label>`).join("")}</div><p class="big" data-need aria-live="polite"></p></section></div>
    <section><h2>${pct(D.beside.share, 1)} of ad views sat beside a harmful post</h2><p>That is about ${num(D.beside.views)} of ${num(D.views)}. Better flagging and faster review lower it.</p></section>`;
  const cv = $("canvas", root), c = cv.getContext("2d"), marks = $(".marks", root), tip = $(".tip", root), F32 = () => new Float32Array(1000), [X, Y, FX, FY, TX, TY, L] = Array.from({ length: 7 }, F32);
  let W = 0, H = 0, r = 4, view = "", t0 = 0, raf = 0, dead = false, dim = new Set(), over = -1, chosen = P.reduce((a, p) => (p.seen > a.seen ? p : a)).id, ink = {};
  const inks = () => { const s = getComputedStyle(root); for (const k of ["s0", "s1", "s2", "s3", "s4", "ck", "ink"]) ink[k] = s.getPropertyValue("--" + k).trim(); };
  const disc = () => { const k = Math.min(W, H) / 2 / Math.sqrt(1000) * 0.92; P.forEach((_, i) => { const a = i * 2.39996, d = k * Math.sqrt(i + 0.5); X[i] = W / 2 + d * Math.cos(a); Y[i] = H / 2 + d * Math.sin(a); }); };
  const sort = (g) => [...g].sort((a, b) => b.seen - a.seen || a.id - b.id);
  function place(k) {
    const q = QUESTIONS[k], groups = q.groups(), inside = new Set(groups.flatMap((g) => g[1].map((p) => p.id))), rest = P.filter((p) => !inside.has(p.id)), n = groups.length, tray = rest.length ? 1 : 0, most = Math.max(...groups.map((g) => g[1].length), 1); let html = "";
    if (q.kind === "bars") {                      // bars of dots, all equally tall, so a bar's length is its count; they flow like words
      const bars = [...groups, ...(tray ? [[q.alone, rest, "soft"]] : [])], head = 30; c.font = '16px "Schibsted Grotesk"'; const names = bars.map(([t, g]) => c.measureText(`${num(g.length)} ${t}`).width);
      const flow = (s, rows) => { let x = 0, y = 0; const at = bars.map(([, g], j) => { const w = Math.max(Math.ceil(g.length / rows) * s, names[j]); if (x && x + w > W) { x = 0; y += head + rows * s + 18; } x += w + 30; return [x - w - 30, y]; }); return { at, h: y + head + rows * s }; };
      let best = [0, 4]; for (let rows = 4; rows < 40; rows++) { let s = Math.min(16, W / Math.ceil(most / rows)); while (s > best[0] && flow(s, rows).h > H) s -= 0.25; if (s > best[0]) best = [s, rows]; }
      const [s, rows] = best, { at } = flow(s, rows); r = s * 0.4;
      bars.forEach(([t, g, soft], j) => { (soft ? g : sort(g)).forEach((p, i) => { TX[p.id] = at[j][0] + s * (Math.floor(i / rows) + 0.5); TY[p.id] = at[j][1] + head + s * (i % rows + 0.5); }); html += `<p class="${soft || ""}" style="left:${at[j][0]}px;top:${at[j][1]}px"><b>${num(g.length)}</b> ${t}</p>`; });
    } else {                                      // one column of dots for each group; its height is the count
      const wide = W / n, low = 58, trayH = tray ? 74 : 0; let best = [0, 3];
      for (let k = 2; k < 24; k++) { const s = Math.min((wide - (W < 560 ? 6 : 18)) / k, (H - low - 26 - trayH) / Math.ceil(most / k), 15); if (s > best[0]) best = [s, k]; }
      const [s, k] = best, base = H - low - trayH, cols = Math.floor(W / s); r = s * 0.4;
      groups.forEach(([t, g], j) => { const x0 = wide * j; sort(g).forEach((p, i) => { TX[p.id] = x0 + s * (i % k + 0.5); TY[p.id] = base - s * (Math.floor(i / k) + 0.5); }); html += `<p style="left:${x0}px;top:${base - s * Math.ceil(g.length / k) - 26}px"><b>${num(g.length)}</b></p><p class="x" style="left:${x0}px;top:${base + 6}px;width:${wide - 6}px">${t}${q.note ? `<small>${q.note(g)}</small>` : ""}</p>`; });
      if (!q.note) html += `<p class="soft" style="left:0;top:${H - trayH - 20}px">${q.under}</p>`;
      if (tray) { rest.forEach((p, i) => { TX[p.id] = s * (i % cols + 0.5); TY[p.id] = H - 32 + s * (Math.floor(i / cols) + 0.5) - (Math.ceil(rest.length / cols) - 1) * s / 2; }); html += `<p class="soft" style="left:0;top:${H - 62}px"><b>${num(rest.length)}</b> ${q.alone}</p>`; }
    }
    dim = new Set(rest.map((p) => p.id)); return html;
  }
  function draw() {
    if (!W) return; c.clearRect(-8, -8, W + 16, H + 16); const dots = [[], [], [], [], []], faint = [], hot = [];
    P.forEach((p, i) => { const out = view && dim.has(i); (out ? faint : dots[shade(p.seen)]).push(i); if (p.clicks.length && !out) hot.push(i); });
    const path = (ids, rad) => { c.beginPath(); for (const i of ids) { c.moveTo(X[i] + rad, Y[i]); c.arc(X[i], Y[i], rad, 0, 6.2832); } };
    c.globalAlpha = 0.45; c.lineWidth = 1; c.strokeStyle = ink.s0; path(faint, Math.max(r * 0.6, 1)); c.stroke(); c.globalAlpha = 1; c.lineWidth = Math.max(1, r * 0.24); path(dots[0], r - c.lineWidth / 2); c.stroke();
    for (let s = 1; s < 5; s++) { c.fillStyle = ink["s" + s]; path(dots[s], r); c.fill(); }
    c.lineWidth = Math.max(1.5, r * 0.42); c.strokeStyle = ink.ck; path(hot, r * 0.86); c.stroke();
    for (const i of [chosen, over]) if (i >= 0) { c.lineWidth = 2; c.strokeStyle = ink.ink; path([i], r + 4); c.stroke(); }
  }
  function step(now) { if (dead) return; let going = false; for (let i = 0; i < 1000; i++) { const u = clamp((now - t0 - L[i]) / 850, 0, 1), e = bez(u); X[i] = FX[i] + (TX[i] - FX[i]) * e; Y[i] = FY[i] + (TY[i] - FY[i]) * e; if (u < 1) going = true; } draw(); raf = going ? requestAnimationFrame(step) : 0; }
  function show(k, move) {
    if (W < 40) return; const q = QUESTIONS[k], html = place(k), groups = q.groups(); view = k; over = -1; tip.hidden = true; $(".say", root).textContent = q.a(); marks.innerHTML = html; marks.classList.toggle("late", move && !still());
    cv.setAttribute("aria-label", q.q + " " + groups.map(([t, g]) => `${t}: ${g.length}`).join(", ") + ".");
    $(".tbl", root).innerHTML = `<table><thead><tr><th>${q.under || "Group"}</th><th>Simulated people</th><th>Share</th><th>Ads the middle person saw</th></tr></thead><tbody>${groups.map(([t, g]) => `<tr><th>${t}</th><td>${num(g.length)}</td><td>${pct(g.length / 1000, 1)}</td><td>${median(g.map((p) => p.seen))}</td></tr>`).join("")}</tbody></table>`;
    cancelAnimationFrame(raf); raf = 0; if (!move || still()) { X.set(TX); Y.set(TY); draw(); return; }
    FX.set(X); FY.set(Y); for (let i = 0; i < 1000; i++) L[i] = 200 * TX[i] / W; t0 = performance.now(); raf = requestAnimationFrame(step);     // people settle left to right
  }
  function size() { const b = $(".plot", root).getBoundingClientRect(), d = devicePixelRatio || 1; W = b.width; H = b.height; cv.width = (W + 16) * d; cv.height = (H + 16) * d; cv.style.cssText = `width:${W + 16}px;height:${H + 16}px;left:-8px;top:-8px`; c.setTransform(d, 0, 0, d, 8 * d, 8 * d); }
  const says = (p) => `<b>Age ${AGES[p.age]}</b><br>${{ out: "Not in your audience", free: "Kept ad-free to compare", none: "Never came across the ad", saw: `Saw the ad ${times(p.seen)}` }[p.group]}${p.clicks.length ? `<br>Clicked ${times(p.clicks.length)}${p.buys.length ? " and bought" : ""}` : ""}`;
  cv.onpointermove = (e) => { const b = cv.getBoundingClientRect(), x = e.clientX - b.left - 8, y = e.clientY - b.top - 8; let m = 256, i = -1; for (let j = 0; j < 1000; j++) { const d = (X[j] - x) ** 2 + (Y[j] - y) ** 2; if (d < m) { m = d; i = j; } } if (i === over) return; over = i; if (!raf) draw(); tip.hidden = i < 0; if (i < 0) return; tip.innerHTML = says(P[i]); tip.style.transform = `translate(${clamp(X[i] - 90, 0, W - 190)}px,${Y[i] > 110 ? Y[i] - 96 : Y[i] + 18}px)`; };
  cv.onpointerleave = () => { over = -1; tip.hidden = true; if (!raf) draw(); }; cv.onclick = () => { if (over >= 0) { chosen = over; follow(); } };
  const follow = () => { const p = P[chosen]; $("[data-who]", root).textContent = `The ring follows one of them, age ${AGES[p.age]}, who saw ${p.seen ? `the ad ${times(p.seen)}` : "no ads"}.`; if (!raf) draw(); };
  $("[data-follow]", root).onclick = () => { chosen = SAW[Math.floor(Math.random() * SAW.length)].id; follow(); };
  $$("[name=ask]", root).forEach((o) => { o.onchange = () => show(o.value, !o.matches(":focus-visible")); });
  const cause = () => { const svg = $(".cause", root), w = svg.clientWidth, x = (v) => 8 + (v + 8) / 12 * (w - 16), a = x(D.free.low * 100), b = x(D.free.high * 100); svg.setAttribute("viewBox", `0 0 ${w} 92`); svg.setAttribute("height", 92); svg.innerHTML = `<path class="z" d="M${x(0)},6V66"/><text class="k" x="${x(0) + 7}" y="16">No difference</text><path class="r" d="M${a},44H${b}"/><path class="e" d="M${a},36v16M${b},36v16"/>${[-8, -4, 0, 4].map((v) => `<text x="${x(v)}" y="84" text-anchor="${v === -8 ? "start" : v === 4 ? "end" : "middle"}">${v < 0 ? "−" + -v : v} points</text>`).join("")}`; };
  const need = () => { const [a, b, k] = ["base", "lift", "kept"].map((i) => parseFloat($(`#t-${i}`, root).value) / 100); const n = needed(a, b, k); $("[data-need]", root).textContent = a > 0 && b > 0 && k > 0 && k < 1 && a * (1 + b) < 1 ? `You need about ${num(Math.ceil(n / 100) * 100)} people` : "Enter three percentages above 0"; };
  $$(".three input", root).forEach((e) => { e.oninput = need; }); need(); cause(); inks(); size(); follow(); const intro = first("marketing"); $("#ask-who", root).checked = true; let wait = 0;
  if (intro) { disc(); draw(); wait = setTimeout(() => show("who", true), 500); } else show("who", false);
  return { resize: () => { size(); cause(); show(view || "who", false); }, themed: () => { inks(); draw(); }, leave: () => { dead = true; clearTimeout(wait); cancelAnimationFrame(raf); } };
}

/* ============ Evidence: how far can I trust this? ============ */
function evidence(root) {
  const F = fifty(all(START)), runs = D.seeds.map((q) => ({ kept: q * (middle(START) + PLAN.spend) - PLAN.spend })), lo = Math.min(...runs.map((r) => r.kept)), up = Math.max(...runs.map((r) => r.kept)), m = D.moderation;
  root.innerHTML = `<div class="lead"><h1>Your guesses matter far more than luck in the simulation</h1><p class="lede">${runs.length} runs of this plan, changing only the random seed, left ${usd(lo)} to ${usd(up)}. Changing the two rates between your guesses moves it from ${usd(D.plan.low.kept_minor / 100)} to ${usd(D.plan.high.kept_minor / 100)}.</p></div>
    <section class="launches"><div class="side"><h2>One plan, two kinds of doubt</h2><p>The dots spread because your two rates are guesses. The lines below them are the same plan run ${runs.length} times.</p><p>How close the lines sit shows how steady the simulator is, not how close it is to real life.</p></div><svg class="dots" role="img" aria-label="50 possible launches spread from ${usd(F.dots[0].kept)} to ${usd(F.dots[49].kept)}. ${runs.length} repeat runs stay between ${usd(lo)} and ${usd(up)}."><g class="gr"></g>${circles(`<g class="rug">${runs.map((_, i) => `<path style="--w:${i * 60}ms" d="M0,-18V18"/>`).join("")}</g><g class="names"><text class="k" text-anchor="end">50 possible launches</text><text class="k">${runs.length} repeat runs</text></g>`)}</svg></section>
    <section><h2>What the results rest on</h2><table class="rest"><thead><tr><th>Input</th><th>Value</th><th class="l">Where it comes from</th></tr></thead><tbody>${[["Clicks that lead to a sale", "5%", "Our assumption", 1], ["Market price for 1,000 views", "$8.00", "Our assumption", 1], ["Real rate lands between low and high guess", "Half of the time", "Our assumption, close to how 15 large US Facebook campaigns spread", 1], ["Views that get a click", "0.76%", "Middle of 15 large US Facebook campaigns, 2015", 0], ["Price and cost of one sale", "$129 and $54", "Entered by you", 0], ["Normal sales", "40 a week", "Entered by you", 0]].map(([a, b, c, w]) => `<tr><th>${a}</th><td>${b}</td><td class="l"><i class="tag${w ? " own" : ""}"></i>${c}</td></tr>`).join("")}</tbody></table></section>
    <section class="split"><div><h2>Why fewer posts are removed than flagged</h2><p>You set 85% of harmful posts to be flagged. A post is removed at once only if its score is high enough. Some others go to a reviewer first.</p></div><ul class="steps">${[["Harmful posts", m.harmful], ["Flagged", m.flagged], ["Removed at once", m.removed_at_once], ["Removed in all, with reviewers", m.removed_in_all]].map(([t, v]) => `<li><span>${t}</span><b>${num(v)}</b><i style="width:${v / m.harmful * 100}%"></i></li>`).join("")}</ul></section>
    <section><h2>What this can't tell you</h2><p>The people are simulated. The run shows what follows from your numbers and ours. It is not a forecast of what real customers will do, and nobody has compared it with a real campaign.</p></section>`;
  const svg = $(".dots", root), show = () => { const L = line(svg, { height: 330, low: -5000, high: 40000, dots: F.dots, room: 200 }), [one, two] = $$(".names text", svg); L.pile(".pts", F.dots, L.y - 62); one.setAttribute("x", L.W); one.setAttribute("y", 24); two.setAttribute("x", L.x(up) + 12); two.setAttribute("y", L.y - 22); $(".gr", svg).insertAdjacentHTML("beforeend", `<path class="b" d="M0,${L.y - 62}H${L.W}"/>`); $$(".rug path", svg).forEach((e, i) => { e.style.transform = `translate(${L.x(runs[i].kept)}px,${L.y - 26}px)`; }); };
  show(); if (first("evidence")) root.classList.add("drop"); return { resize: show };
}

/* ============ Compare: which plan leaves more, and how often? ============ */
function compare(root) {
  const B = { clicks: D.double.clicks / D.double.click_rate, spend: D.double.spend / 100 }, a = all(START), b = all(START, B), A50 = fifty(a), B50 = fifty(b);
  const better = Math.round(a.filter((x, i) => b[i].kept > x.kept).length / N * 50), pairs = A50.dots.map((d) => ({ a: d, b: b[d.i] })), lossA = -sum(a.filter((x) => x.kept < 0).map((x) => x.kept)) / a.filter((x) => x.kept < 0).length, lossB = -sum(b.filter((x) => x.kept < 0).map((x) => x.kept)) / b.filter((x) => x.kept < 0).length;
  const row = (t, x, y, f) => `<tr><th>${t}</th><td>${f(x)}</td><td>${f(y)}</td><td>${x > 0 ? (y >= x ? "+" : "−") + pct(Math.abs(y / x - 1)) : ""}</td></tr>`;
  root.innerHTML = `<div class="lead"><h1>Twice the budget leaves more in ${better} of 50 possible launches</h1><p class="lede">When a launch goes wrong, it also loses more: about ${usd(Math.round(lossB / 100) * 100)} on average, against ${usd(Math.round(lossA / 100) * 100)}.</p></div>
    <section class="launches two"><div class="side"><h2>The same 50 launches, under each plan</h2><p data-pair>Both plans meet the same luck, so each dot above has a partner below.</p><button class="btn" type="button" data-play>Play them one by one</button></div><svg class="dots" role="img" aria-label="Trail shoe launch: ${loses(A50)}. Double budget: ${loses(B50)}."><g class="gr"></g><g class="names"><text class="k">Trail shoe launch, ${usd(PLAN.spend)}</text><text class="k">Double budget, ${usd(B.spend)}</text></g><path class="join"/><g class="pts a">${pairs.map((_, k) => `<circle data-k="${k}"/>`).join("")}</g><g class="pts b">${pairs.map((_, k) => `<circle data-k="${k}"/>`).join("")}</g></svg></section>
    <section><h2>What happened</h2><div class="scroll" tabindex="0" role="region" aria-label="What happened, side by side"><table class="rest"><thead><tr><th>Result</th><th>Trail shoe launch</th><th>Double budget</th><th>Change</th></tr></thead><tbody>${row("Spent", PLAN.spend, B.spend, usd)}${row("Ad views", D.views, D.double.views, num)}${row("People who saw an ad", D.saw, D.double.saw, num)}${row("Sales from ads", D.plan.expected.sales, D.double.sales, num)}${row("Left after product and ads", middle(START), middle(START, B), usd)}<tr><th>Launches that lose money</th><td>${A50.dots.filter((d) => d.kept < 0).length} of 50</td><td>${B50.dots.filter((d) => d.kept < 0).length} of 50</td><td></td></tr></tbody></table></div></section>
    <section class="caution"><h2>Read the bigger budget as a best case</h2><p>SocioSim does not yet tire people of an ad over the weeks, so doubling a budget about doubles the sales. Real campaigns usually gain less from each extra dollar.</p></section>`;
  const svg = $(".dots", root), hi = scaleTo(B50.high); let L, timer = 0;
  const show = () => { L = line(svg, { height: 430, low: Math.min(-hi * 0.1, B50.dots[0].kept * 1.2), high: hi, dots: pairs.map((p) => p.a), also: pairs.map((p) => p.b), room: 150 }); const mid = L.y - 186; $(".gr", svg).insertAdjacentHTML("beforeend", `<path class="b" d="M0,${mid}H${L.W}"/>`); L.pile(".a", pairs.map((p) => p.a), mid); L.pile(".b", pairs.map((p) => p.b), L.y); $$(".names text", svg).forEach((t, i) => { t.setAttribute("x", L.W); t.setAttribute("text-anchor", "end"); t.setAttribute("y", i ? mid + 24 : 24); }); };
  const play = $("[data-play]", root), say = $("[data-pair]", root), end = () => { clearInterval(timer); timer = 0; root.classList.remove("one"); $$(".on", svg).forEach((e) => e.classList.remove("on")); $(".join", svg).removeAttribute("d"); play.textContent = "Play them one by one"; say.textContent = "Both plans meet the same luck, so each dot above has a partner below."; };
  play.onclick = () => { if (timer) return end(); play.textContent = "Show all 50"; root.classList.add("one"); let at = 0; const next = () => { const k = ORDER[at % 50], p = pairs[k], where = (g) => new DOMMatrix(getComputedStyle($(`.${g} [data-k="${k}"]`, svg)).transform); $$(".on", svg).forEach((e) => e.classList.remove("on")); $$(`[data-k="${k}"]`, svg).forEach((e) => e.classList.add("on")); const f = where("a"), t = where("b"); $(".join", svg).setAttribute("d", `M${f.e},${f.f}L${t.e},${t.f}`); say.textContent = `Launch ${at % 50 + 1} of 50: ${usd(p.a.kept)} with ${usd(PLAN.spend)} of ads, ${usd(p.b.kept)} with ${usd(B.spend)}.`; at++; }; next(); timer = setInterval(next, 1000); };
  show(); return { resize: () => { end(); show(); }, leave: () => clearInterval(timer) };
}

/* ============ Runs: every plan on one money line ============ */
function runs(root) {
  const B = { clicks: D.double.clicks / D.double.click_rate, spend: D.double.spend / 100 }, list = [["Trail shoe launch", START, PLAN, "Today"], ["Trail shoe, double budget", START, B, "Today"], ["Trail shoe at $100", { ...START, price: 100 }, PLAN, "Yesterday"], ["Trail shoe at $84", { ...START, price: 84 }, PLAN, "Yesterday"]].map(([name, s, run, when]) => ({ name, when, run, m: middle(s, run), f: fifty(all(s, run)) }));
  const low = Math.min(...list.map((l) => l.f.low), 0) * 1.05, high = Math.max(...list.map((l) => l.f.high)) * 1.03, x = (v) => (v - low) / (high - low) * 100;
  root.innerHTML = `<div class="lead"><h1>Plan an ad campaign before you pay for it</h1><p class="lede">Describe what you sell and what you want to spend. SocioSim shows your ads to simulated people and works out what comes back.</p><p class="row"><button class="btn main" type="button">New plan</button><button class="btn" type="button">Open a file</button></p></div>
    <section><h2>Your runs</h2><div class="scroll" tabindex="0" role="region" aria-label="Your runs"><table class="runs"><thead><tr><th>Run</th><th>Spent</th><th class="rg">Left after product and ads, 8 in 10 launches</th><th>Expected</th><th>Lose money</th></tr></thead><tbody>${list.map((l) => `<tr><th>${l.name}<small>${l.when}, 1,000 people</small></th><td>${usd(l.run.spend)}</td><td class="rg"><div role="img" aria-label="${usd(l.f.low)} to ${usd(l.f.high)}"><u style="left:${x(0)}%"></u><i style="left:${x(l.f.low)}%;right:${100 - x(l.f.high)}%"></i><b style="left:${x(l.m)}%"></b></div></td><td>${usd(l.m)}</td><td>${l.f.dots.filter((d) => d.kept < 0).length} of 50</td></tr>`).join("")}</tbody></table></div><p class="note">The thin line is break even. All runs share one scale, so their bars can be compared.</p></section>`;
  return {};
}

/* ---- Shell ---- */
const PAGES = { runs: ["Runs", runs], summary: ["Summary", summary], feed: ["Feed", feed], marketing: ["Marketing", marketing], evidence: ["Evidence", evidence], compare: ["Compare", compare] };
const root = $("main"), theme = $(".theme"); let page = {}, width = 0;
$(".top nav").innerHTML = Object.entries(PAGES).map(([k, [t]]) => `<a href="#${k}">${t}</a>`).join("");
function open() { const k = PAGES[location.hash.slice(1)] ? location.hash.slice(1) : "summary"; page.leave?.(); root.className = k; root.innerHTML = ""; $$(".top nav a").forEach((a) => (a.hash === "#" + k ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current"))); page = PAGES[k][1](root) || {}; width = root.clientWidth; scrollTo(0, 0); }
const label = () => { theme.textContent = document.documentElement.dataset.theme === "light" ? "Dark theme" : "Light theme"; };
theme.onclick = () => { const r = document.documentElement; r.dataset.theme = r.dataset.theme === "light" ? "dark" : "light"; };
new MutationObserver(() => { label(); page.themed?.(); }).observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
new ResizeObserver(() => { if (root.clientWidth !== width) { width = root.clientWidth; page.resize?.(); } }).observe(root);
addEventListener("hashchange", open); label(); open();
