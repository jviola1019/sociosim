// The five setup steps, their fields and their checks.

/* ---- Fields ---- */
const errs = {};
const wrap = (k, label, inner, {help, count: c, maybe, id = k} = {}) => `<div class="field"><label for="${id}">${label}${c ? `<span class="count" data-live="n-${k}"></span>` : ""}${maybe ? `<span class="maybe">Optional</span>` : ""}</label>${help ? `<p class="help" id="${k}-h">${help}</p>` : ""}${inner}<p class="err" id="${k}-e">${errs[k] ? icon("warn") + esc(errs[k]) : ""}</p></div>`;
const says = (k, help) => `aria-describedby="${help ? `${k}-h ` : ""}${k}-e" ${errs[k] ? 'aria-invalid="true"' : ""}`;
const text = (k, label, o = {}) => wrap(k, label, o.long ? `<textarea id="${k}" data-k="${k}" rows="${o.long}" ${says(k, o.help)}>${esc(S[k])}</textarea>` : `<input class="text" id="${k}" data-k="${k}" value="${esc(S[k])}" autocomplete="off" ${says(k, o.help)}>`, o);
const amount = (k, label, {before = "", after = "", ...o} = {}) => wrap(k, label, `<div class="box">${before && `<span>${before}</span>`}<input id="${k}" data-k="${k}" inputmode="decimal" autocomplete="off" value="${esc(S[k])}" ${says(k, o.help)}>${after && `<span>${after}</span>`}</div>`, o);
const price = (k, label, o = {}) => amount(k, label, {before: symbol(S.currency), ...o});
const select = (k, label, options, o = {}) => wrap(k, label, `<select id="${k}" data-k="${k}" ${says(k, o.help)}>${options.map(([v, t]) => `<option value="${v}" ${S[k] === v ? "selected" : ""}>${t}</option>`).join("")}</select>`, o);
const group = (k, label, options, {help, many} = {}) => `<fieldset class="field" id="${k}" tabindex="-1"><legend>${label}</legend>${help ? `<p class="help">${help}</p>` : ""}<div class="picks">${options.map(([v, t]) => `<label class="pick"><input type="${many ? "checkbox" : "radio"}" id="${k}-${v}" name="${k}" data-k="${k}" value="${v}" ${many ? S[k].includes(v) ? "checked" : "" : S[k] === v ? "checked" : ""}><span>${icon("check")}${t}</span></label>`).join("")}</div><p class="err" id="${k}-e">${errs[k] ? icon("warn") + esc(errs[k]) : ""}</p></fieldset>`;
const slide = (k, label, {help, max = 100, step = 1} = {}) => wrap(k, label, `<div class="slide"><input type="range" id="${k}-r" data-k="${k}" data-n="1" min="0" max="${max}" step="${step}" value="${S[k]}" aria-label="${label}"><div class="box"><input id="${k}" data-k="${k}" data-n="1" inputmode="decimal" value="${S[k]}" ${says(k, help)}><span>%</span></div></div>`, {help});
const onoff = (k, label, help) => `<div class="field"><div class="switch"><label for="${k}"><b>${label}</b>${help ? `<span class="help" style="display:block;margin:2px 0 0;font-weight:400">${help}</span>` : ""}</label><input type="checkbox" role="switch" id="${k}" data-k="${k}" ${S[k] ? "checked" : ""}></div></div>`;
const more = (id, title, hint, inner) => `<details class="more" id="${id}"><summary>${icon("right")}<span>${title} <small>${hint}</small></span></summary><div class="fields">${inner}</div></details>`;
const topics = TOPICS.map((t, i) => [i, t]), ages = AGES.map((t, i) => [i, t]);
const step = (h1, lede, fields, aside, back, next, label) => `<div class="setup"><div><div id="problems"></div><h1>${h1}</h1><p class="lede">${lede}</p><form class="fields" style="margin-top:32px" novalidate>${fields}</form>
  <div class="actions">${back ? `<a class="btn" href="#${back}">Back</a>` : "<span></span>"}${next ? `<button class="btn main" type="button" data-do="next" data-to="${next}">${label}</button>` : ""}</div></div><aside class="aside">${aside}</aside></div>`;

/* ---- Checks ---- */
const above = (k, what) => () => num(S[k]) > 0 ? "" : what;
const between = (k, lo, hi, what) => () => S[k] === "" || (num(S[k]) >= lo && num(S[k]) <= hi && /\d/.test(S[k])) ? "" : what;
const CHECKS = {
  product: {name: () => S.name.trim() ? "" : "Enter a product name.", price: above("price", "Enter a price above 0."), cost: () => S.cost === "" ? "Enter what one sale costs you, or 0." : num(S.cost) >= num(S.price) ? "The cost is higher than the price, so every sale loses money. Check both." : "",
    weekly: between("weekly", 0, 1e9, "Enter a whole number, or 0 if you don't sell yet."), returns: between("returns", 0, 100, "Enter a percent from 0 to 100."), feeShare: between("feeShare", 0, 100, "Enter a percent from 0 to 100.")},
  audience: {places: () => S.places.length ? "" : "Choose at least one place.", people: between("people", 100, 1e9, "Enter a number from 100 to 1,000,000,000."), ages: () => S.ages.length ? "" : "Choose at least one age group.", links: between("links", 2, 50, "Enter an even number from 2 to 50."), delay: between("delay", 0, 168, "Enter 0 to 168 hours."), visit: between("visit", 5, 50, "Enter 5 to 50 posts.")},
  advertising: {budget: () => S.budget !== "" && num(S.budget) >= 0 ? "" : "Enter a budget, or 0 for no ads.", weeks: () => num(S.weeks) >= 1 && num(S.weeks) <= 52 ? "" : "Enter 1 to 52 weeks.", headline: () => S.headline.length > 40 ? `Shorten the headline by ${S.headline.length - 40} characters.` : "", words: () => S.words.length > 125 ? `Shorten the text by ${S.words.length - 125} characters.` : "",
    cpm: () => num(S.cpm) > 0 ? "" : `Enter a market price in ${S.currency}.`, click: () => num(S.clickLow) <= num(S.click) && num(S.click) <= num(S.clickHigh) ? "" : "Put the three click rates in order, lowest first.", buy: () => num(S.buyLow) <= num(S.buy) && num(S.buy) <= num(S.buyHigh) ? "" : "Put the three purchase rates in order, lowest first.", daily: between("daily", 1, 20, "Enter 1 to 20 ads.")},
  money: {}, review: {plan: () => S.plan.trim() ? "" : "Enter a name.", exact: between("exact", 100, 10000, "Enter 100 to 10,000 people.")},
};
CHECKS.advertising.clickLow = CHECKS.advertising.clickHigh = CHECKS.advertising.buyLow = CHECKS.advertising.buyHigh = undefined;
function check(k) {
  const f = CHECKS[route]?.[k]; if (!f) return;
  const m = f(); m ? errs[k] = m : delete errs[k];
  const e = document.getElementById(`${k}-e`); if (e) e.innerHTML = m ? icon("warn") + esc(m) : "";
  const i = document.getElementById(k); if (i) m ? i.setAttribute("aria-invalid", "true") : i.removeAttribute("aria-invalid");
}
// An error that appears while the mouse is down moves the page, and the click misses its button. So it waits for the release.
let held = null;
document.addEventListener("pointerdown", () => { held = []; }, true);
for (const up of ["pointerup", "pointercancel"]) document.addEventListener(up, () => setTimeout(() => { const all = held || []; held = null; all.forEach(f => f()); }), true);
document.addEventListener("focusout", e => {
  const el = e.target, k = el.dataset?.k; if (!k) return;
  if (el.closest(".box") && num(el.value) >= 1000 && k !== "seed") { const [whole, part] = el.value.split("."); S[k] = el.value = count(num(whole)) + (part ? `.${part}` : ""); keep("sociosim-mock", S); }
  const run = () => check({clickLow: "click", clickHigh: "click", buyLow: "buy", buyHigh: "buy"}[k] || k);
  held ? held.push(run) : run();
});

const WHOLE = new Set(["type", "places", "budgetIs", "worth", "picture", "differ", "splitBy"]);   // these show or hide other fields
function change(el) {
  const k = el.dataset.k, old = S[k];
  if (Array.isArray(old)) { const v = isNaN(el.value) ? el.value : +el.value; S[k] = el.checked ? [...old, v].sort() : old.filter(x => x !== v); }
  else if (typeof old === "boolean") S[k] = el.checked;
  else S[k] = el.dataset.n ? num(el.value) : el.value;
  if (el.dataset.n) $$(`[data-k="${k}"]`).forEach(o => { if (o !== el) o.value = S[k]; });
  keep("sociosim-mock", S);
  if (errs[k] || el.type === "checkbox") check(k);
  if (k === "currency" && old !== S.currency) { S.was = {from: old, price: S.price, cost: S.cost}; if (S.currency !== "USD") S.cpm = ""; else S.cpm ||= "8.00"; redraw(); }
  else if (WHOLE.has(k)) redraw(); else refresh();
}
Object.assign(DO, {
  "next": b => {
    Object.keys(CHECKS[route]).forEach(check); const bad = Object.keys(CHECKS[route]).filter(k => errs[k]);
    if (!bad.length) return go(b.dataset.to);
    $("#problems").innerHTML = `<div class="problems" role="alert" tabindex="-1"><h2>${bad.length === 1 ? "Fix 1 thing to continue" : `Fix ${bad.length} things to continue`}</h2><ul>${bad.map(k => `<li><button class="link" style="color:var(--bad)" type="button" data-do="fix" data-id="${k}">${esc(errs[k])}</button></li>`).join("")}</ul></div>`;
    $(".problems").focus(); $(".problems").scrollIntoView({block: "center"});
  },
  "fix": b => { const el = document.getElementById(b.dataset.id); if (el) { const d = el.closest("details"); if (d) d.open = true; el.focus(); } },
  "convert": b => { const r = b.dataset.rate; if (+r) { S.price = (num(S.price) * r).toFixed(2); S.cost = (num(S.cost) * r).toFixed(2); } delete S.was; keep("sociosim-mock", S); redraw(); },
  "rival": () => { S.rivals = [...S.rivals, {name: `Rival ${S.rivals.length + 1}`, budget: "5,000"}]; keep("sociosim-mock", S); redraw(); },
  "unrival": b => { const gone = S.rivals[b.dataset.i]; S.rivals = S.rivals.filter((_, i) => i !== +b.dataset.i); redraw(); toast("Rival removed", () => { S.rivals = [...S.rivals, gone]; redraw(); }); },
  "skip-money": () => { S.skipMoney = true; go("review"); }, "keep-money": () => { S.skipMoney = false; keep("sociosim-mock", S); go("money"); },
  "run": () => { Object.keys(CHECKS.review).forEach(check); if (!errs.plan && !errs.exact) go("running"); }, "stop": () => { go("review"); toast("Run stopped. Your setup is kept."); },
});

/* ---- 1 Product ---- */
const TYPES = [["physical", "Physical product"], ["subscription", "Subscription"], ["service", "App or service"]];
const ad = small => `<article class="post" aria-label="Your ad"><header><span class="face co">${esc((S.business || S.name || "A").slice(0, 1).toUpperCase())}</span><div><b>${esc(S.business || "Your business")}</b><span class="ad-tag">${S.label ? "Sponsored" : "No ad label"}</span></div></header>
  <p class="words">${esc(S.words)}</p>${S.picture === "drawn" && S.type === "physical" ? `<img src="assets/shoe-trail.jpg" alt="A teal and orange trail shoe standing on wet rocks in a forest" width="800" height="1000">` : `<div class="typeset"><b>${esc(S.name || "Your product")}</b><span>${esc(S.about)}</span></div>`}
  <div class="buy"><div><b>${esc(S.headline || S.name)}</b><span class="num">${cash(num(S.price), S.currency)}${S.type === "subscription" ? " a month" : ""}</span></div><span class="btn main">${esc(S.button)}</span></div></article>`;
PAGES.product = {title: "Product", html: () => step("What are you selling?", "A few basics about the product and what one sale earns you.", `
  ${group("goal", "What do you want from the ads?", [["sales", "Sell more"], ["signups", "Get sign-ups"], ["known", "Get known"]])}
  <div class="two">${text("business", "Business name", {maybe: 1})}${text("name", "Product name")}</div>
  ${group("type", "What kind of product is it?", TYPES)}
  ${text("about", "Describe it", {maybe: 1, long: 2, help: "One plain sentence. It is used to draw the picture and write the feed."})}
  ${select("currency", "Currency", Object.entries(CURRENCIES).map(([c, n]) => [c, `${n} (${c})`]))}
  ${S.was ? `<div class="ask" role="group" aria-label="Change of currency"><p>Your price was ${cash(num(S.was.price), S.was.from)}. Keep the number, or convert it?</p><div class="row"><button class="btn" type="button" data-do="convert" data-rate="0">Keep ${esc(S.was.price)}</button>${S.was.from === "USD" && RATES[S.currency] ? `<button class="btn" type="button" data-do="convert" data-rate="${RATES[S.currency]}">Convert to ${cash(num(S.was.price) * RATES[S.currency], S.currency)}</button>` : ""}</div></div>` : ""}
  <div class="two">${price("price", S.type === "subscription" ? "Price a month" : "Price")}${price("cost", S.type === "subscription" ? "Cost a month per customer" : "Cost of one sale", {help: ""})}</div>
  ${amount("weekly", "Normal weekly sales", {maybe: 1, help: "What you sell in a week without ads. Enter 0 if it is new.", after: "a week"})}
  ${group("picture", "Picture for the ad", [["drawn", "Draw one"], ["photo", "Use my photo"], ["type", "Words only"]], {help: S.picture === "photo" ? "In the product you choose a file here. This mockup shows words until then." : ""})}
  ${more("more-pos", "Positioning", "who it is for, why choose you", `${text("forWhom", "Who is it for?", {maybe: 1})}${text("benefit", "Main benefit", {maybe: 1})}${text("rival", "What would they buy instead?", {maybe: 1})}${text("proof", "Why should they believe you?", {maybe: 1, help: "A fact about the product, not a promise."})}<div data-live="pos-check"></div><p class="note">This checks your ad and helps write the feed. It never changes the numbers.</p>`)}
  ${more("more-product", "Costs and returns", S.type === "physical" ? "returns, card fees, shipping, stock" : S.type === "subscription" ? "card fees, cancellations" : "card fees, repeat purchases", `
    ${select("category", "Product category", [["online", "Online shop"], ["retail", "Retail"], ["other", "Other"]], {help: "Sets the starting click rate."})}
    ${S.type === "physical" ? amount("returns", "Returned", {after: "% of sales", help: "US retailers expected 15.8% overall and 19.3% online in 2025 (NRF)."}) : ""}
    <div class="two">${amount("feeShare", "Card fee", {after: "%", help: "Stripe's US price is 2.9% + $0.30."})}${price("feeFixed", "Plus, for each sale", {help: "Kept by Stripe even after a refund."})}</div>
    ${S.type === "physical" ? `<div class="two">${price("ship", "Shipping for each order")}${amount("stockWeeks", "Stock you hold", {after: "weeks of sales"})}</div>` : ""}
    ${S.type === "subscription" ? amount("cancel", "Customers who cancel", {after: "% a month", help: "Leave empty if you don't know. The results then say what is missing."}) : amount("again", "Repeat purchases", {after: "a year per customer"})}`)}`,
  `<h2>Your ad</h2><div data-live="ad"></div><div data-live="keep" style="margin-top:20px"></div>`, "", "audience", "Next: Audience")};
LIVE.ad = () => `<div style="max-width:380px">${ad()}</div>${S.picture === "drawn" && S.type === "physical" ? `<p class="note">Picture drawn by AI on this computer.</p>` : ""}`;
LIVE.keep = () => { const k = num(S.price) - num(S.cost); return `<p style="max-width:380px"><b class="num">${k < 0 ? `You lose ${cash(-k, S.currency)} on` : `You keep ${cash(k, S.currency)} from`} each sale</b> before returns, fees and ads.</p>`; };

/* ---- 2 Audience ---- */
PAGES.audience = {title: "Audience", html: () => step("Who could see your ads?", "Describe the people. SocioSim builds a small crowd that stands in for them.", `
  ${group("places", "Where are they?", [["US", "United States"], ["EU", "European Union"], ["CN", "China"]], {many: 1, help: "This also sets which platform rules apply."})}
  ${amount("people", "How many people?", {after: "people", help: "Everyone you could reach, before ages and interests narrow it."})}
  ${group("ages", "Ages", ages, {many: 1})}
  ${group("interests", "Main interests", topics, {many: 1, help: "Choose none to include everyone."})}
  ${more("more-groups", "Groups", "who buys more", groupsField())}
  ${more("more-links", "Connections", "how people know each other", `
    ${group("connect", "How are people connected?", [["social", "Like a social network"], ["close", "Close communities"]])}
    ${amount("links", "Typical connections", {after: "per person"})}${slide("friends", "Friends who also know each other")}
    ${group("change", "How fast do connections change?", [["never", "Never"], ["slowly", "Slowly"], ["quickly", "Quickly"]])}${slide("leaving", "People leaving each month", {max: 90})}`)}
  ${more("more-posts", "Posts and moderation", "harmful posts, reviewers, appeals", `
    ${group("harmful", "How much harmful content?", [["low", "Low"], ["typical", "Typical"], ["high", "High"]])}${slide("ai", "Posts made with AI")}
    ${slide("precision", "Of posts flagged, how many deserve it?")}${slide("recall", "Of harmful posts, how many get flagged?", {help: "Fewer are removed than flagged. Evidence shows why."})}
    ${slide("reviewer", "How often are reviewers right?")}<div class="two">${amount("delay", "Review delay", {after: "hours"})}</div>${slide("appeals", "Wrong removals reversed on appeal")}`)}
  ${more("more-feed", "The feed", "order and length", `
    ${group("order", "What order do posts appear in?", [["personal", "Personal"], ["new", "Newest first"], ["random", "Random"]])}
    ${amount("visit", "Posts seen per visit", {after: "posts"})}${S.places.includes("EU") ? slide("optout", "People who turn off personal feeds", {help: "Asked because your audience includes the EU."}) : ""}`)}`,
  `<h2>Your crowd</h2><figure style="max-width:420px"><svg class="crowd" data-crowd="match" aria-labelledby="crowd-text"></svg></figure><div data-live="crowd-text"></div>`, "product", "advertising", "Next: Advertising")};
// Yearly household spending, US Bureau of Labor Statistics, 2025: [everyone, highest-income fifth].
const SPEND = {"Footwear": [470, 989], "Clothing": [2010, 4262], "Eating out": [4142, 8108], "Tickets and memberships": [979, 2677], "Personal care": [986, 1978], "Furniture and home": [2355, 4902], "TV and audio": [894, 1316], "Pets, toys and hobbies": [1115, 2274]};
const SPLIT = {age: AGES.slice(1), gender: ["Women", "Men"], income: ["Lower income", "Middle income", "Higher income"], education: ["High school or less", "Some college", "Bachelor's or higher"], job: ["Managers and professionals", "Office and sales", "Service", "Trades and transport", "Not working or retired"], family: ["No children at home", "Children at home"], area: ["Main city", "Suburbs and other towns", "Rural"]};
for (const [k, a] of Object.entries(SPLIT)) a.forEach((_, i) => { FRESH[`own-${k}-${i}`] = "100"; S[`own-${k}-${i}`] ??= "100"; CHECKS.audience[`own-${k}-${i}`] = between(`own-${k}-${i}`, 0, 1000, "Enter a percent from 0 to 1,000."); });
const groupsField = () => `<p class="soft">Each simulated person gets an age, gender, income, education, job, family and area that go together, as they do in real US households.</p>
    ${S.places.some(p => p !== "US") ? `<p class="note">We have this for the US only. People elsewhere keep just an age and interests.</p>` : ""}
    ${group("differ", "Do some groups buy more than others?", [["same", "Everyone the same"], ["spend", "Follow US spending"], ["own", "Enter my own"]], {help: "This decides who buys, not how many. Your overall purchase rate stays the same."})}
    ${S.differ === "spend" ? select("spendOn", "What kind of spending is it?", Object.keys(SPEND).map(t => [t, t])) + `<div data-live="spend-note"></div>` : ""}
    ${S.differ === "own" ? select("splitBy", "Groups by", [["age", "Age"], ["gender", "Gender"], ["income", "Income"], ["education", "Education"], ["job", "Job"], ["family", "Family"], ["area", "Area"]]) + `<div class="two">${SPLIT[S.splitBy].map((t, i) => amount(`own-${S.splitBy}-${i}`, t, {after: "% of average"})).join("")}</div><p class="note">100 is average. 200 means they buy twice as often. Use figures from your own sales.</p>` : ""}`;
LIVE["spend-note"] = () => { const [all, top] = SPEND[S.spendOn]; return `<p class="note">The highest-income fifth of US households spends ${count(top / all, 1)} times the average on this (Bureau of Labor Statistics, 2025). That buying follows spending is our assumption.</p>`; };
LIVE["crowd-text"] = () => { const n = PEOPLE.filter(inPlan).length, all = num(S.people); return `<p id="crowd-text" style="margin-top:16px"><b class="num">About ${count(Math.round(all * n / CROWD / 100) * 100)} of your ${count(all)} people match.</b> Each of the 300 dots stands for about ${count(all / CROWD)} of them. Filled dots match your ages and interests.</p>`; };

/* ---- 3 Advertising ---- */
const MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
const three = (k, label, help) => `<fieldset class="field"><legend>${label}</legend><p class="help" id="${k}-h">${help}</p><div class="three">${[["Low", "Low guess"], ["", "Expected"], ["High", "High guess"]].map(([s, t]) => `<div><label class="small soft" for="${k}${s}">${t}</label><div class="box"><input id="${k}${s}" data-k="${k}${s}" inputmode="decimal" value="${esc(S[k + s])}" aria-describedby="${k}-h ${k}-e"><span>%</span></div></div>`).join("")}</div><p class="err" id="${k}-e">${errs[k] ? icon("warn") + esc(errs[k]) : ""}</p></fieldset>`;
PAGES.advertising = {title: "Advertising", html: () => step("What will you spend, and on what?", "Set the budget and write the ad. We fill in the rest with starting values you can change.", `
  <div class="two">${price("budget", S.budgetIs === "total" ? "Budget" : "Budget a day")}${group("budgetIs", "Budget is", [["total", "In total"], ["day", "Per day"]])}</div>
  <div class="two">${select("start", "Starts in", MONTHS.map(m => [m, m]))}${amount("weeks", "Runs for", {after: "weeks"})}</div>
  ${text("headline", "Headline", {count: 1})}${text("words", "Text", {long: 3, count: 1})}
  ${select("button", "Button", ["Shop now", "Learn more", "Sign up", "Book now", "Download"].map(t => [t, t]))}
  ${group("worth", "The ads are worth it if", [["pays", "They pay for themselves"], ["target", "Each sale costs less than a target"]])}
  ${S.worth === "target" ? price("target", "Most you'd pay to win one sale") : ""}
  ${more("more-rates", "Clicks and purchases", "low, expected and high guesses", `
    ${three("click", "Views that get a click", "The middle of 15 large US Facebook campaigns in 2015 was 0.76%. Half of them were between 0.38% and 1.14%. Use your own rate if you know it.")}
    ${three("buy", "Clicks that lead to a sale", "Our assumption, not a measured rate. Use your own if you know it.")}`)}
  ${more("more-price", "Ad prices and rivals", "what views cost, who bids against you", `
    <div class="two">${price("cpm", "Market price for 1,000 views", {help: S.currency === "USD" ? "Our assumption. Marketing firms report about $1 to $18." : `Needed in ${S.currency}. Our $8.00 assumption is in dollars.`})}${price("most", "Most you'd pay for 1,000 views", {help: "Leave empty to pay the going price."})}</div>
    ${S.rivals.map((r, i) => `<div class="switch"><span><b>${esc(r.name)}</b><br><span class="soft small">Budget ${cash(num(r.budget), S.currency, 0)} over the same weeks</span></span><button class="btn quiet" type="button" data-do="unrival" data-i="${i}">Remove</button></div>`).join("")}
    <div><button class="btn" type="button" data-do="rival">${icon("plus")}Add a rival</button></div>`)}
  ${more("more-who", "Who sees the ads", "ages, interests, daily limit, comparison group", `
    ${group("onlyAges", "Show only to these ages", ages.filter(([i]) => S.ages.includes(i)), {many: 1, help: "Choose none to use your whole audience."})}${group("onlyInterests", "Show only to people whose main interest is", topics, {many: 1})}
    ${amount("daily", "Most ads per person per day", {after: "ads"})}
    ${slide("kept", "People kept from seeing the ads", {max: 50, help: "They show what sells without ads, so you can compare."})}
    ${onoff("label", "Label ads as ads", "US and EU rules expect paid posts to be labelled.")}`)}`,
  `<h2>What this buys</h2><div data-live="buys"></div><div data-live="ad" style="margin-top:28px"></div>`, "audience", "money", "Next: Money")};
const spendAll = () => num(S.budget) * (S.budgetIs === "day" ? num(S.weeks) * 7 : 1);
LIVE.buys = () => { const v = num(S.cpm) ? spendAll() / num(S.cpm) * 1000 : 0, n = num(S.people) * PEOPLE.filter(inPlan).length / CROWD * (1 - S.kept / 100), most = n * num(S.daily) * num(S.weeks) * 7;
  return `<div style="max-width:380px"><p class="sum"><span>Total spend</span><b>${cash(spendAll(), S.currency, 0)}</b></p><p class="sum"><span>Ad views, up to</span><b>${count(Math.min(v, most))}</b></p><p class="sum"><span>Views per person, on average</span><b>${n ? count(Math.min(v, most) / n, 1) : "0"}</b></p>
  <p class="note">${v > most ? "Your daily limit stops the budget being spent. Raise the limit, or lower the budget." : "A quick sum from the budget and the market price. The run works out who sees them."}</p></div>`; };
LIVE["n-headline"] = () => `${S.headline.length} of 40`; LIVE["n-words"] = () => `${S.words.length} of 125`;

/* ---- 4 Money ---- */
PAGES.money = {title: "Money", html: () => step("What does the business run on?", "This turns ad results into a profit, cash and balance forecast. You can skip it and still get the marketing results.", `
  ${price("cash", "Cash you start with")}${price("startup", "One-off costs to get started", {help: "Such as tools, samples, a website."})}${price("overhead", "Running costs each month", {help: "Such as rent, wages and software. Leave out ads and product costs."})}
  ${more("more-pay", "When money moves", "payment days", `<div class="two">${amount("customerDays", "Customers pay you after", {after: "days"})}${amount("supplierDays", "You pay suppliers after", {after: "days"})}</div>`)}
  ${more("more-loan", "Loan and tax", "leave empty if none", `${price("loan", "Loan")}<div class="two">${amount("loanRate", "Interest", {after: "% a year"})}${amount("loanMonths", "Paid back over", {after: "months"})}</div>${amount("tax", "Tax on profit", {after: "%"})}`)}
  ${more("more-year", "The year ahead", "busy season, market growth", `${group("season", "Busy season", [["even", "Even all year"], ["holiday", "Holiday peak"], ["own", "My own months"]], {help: "US online sales in the last quarter ran about 14% above the seasonally adjusted level in 2025 (Census)."})}${slide("growth", "Market growth each year", {max: 50})}`)}
  <div><button class="btn quiet" style="padding-left:0" type="button" data-do="skip-money">Skip this step</button></div>`,
  `<h2>Before ads</h2><div data-live="month"></div>`, "advertising", "review", "Next: Review")};
const planMoney = () => ({price: num(S.price), cost: num(S.cost), returns: S.type === "physical" ? num(S.returns) : 0, feeShare: num(S.feeShare), feeFixed: num(S.feeFixed), ship: S.type === "physical" ? num(S.ship) : 0});
LIVE.month = () => { const one = perOrder(planMoney()), need = num(S.overhead) / one * 12 / 52, c = v => cash(v, S.currency);
  return `<div style="max-width:380px"><p class="sum"><span>Price</span><b>${c(num(S.price))}</b></p><p class="sum"><span>After returns, product, shipping and card fees</span><b>${c(one)}</b></p><p class="sum"><span>Sales needed to cover running costs</span><b>${one > 0 ? `${count(Math.ceil(need))} a week` : "No number is enough"}</b></p>
  <p class="verdict ${one > 0 && num(S.weekly) >= need ? "ok" : "mid"}" style="margin-top:16px">${icon(one > 0 && num(S.weekly) >= need ? "check" : "warn")}<span>${one <= 0 ? "Each sale loses money. Raise the price or lower the costs." : num(S.weekly) >= need ? `Your normal ${esc(S.weekly)} a week covers them.` : `Your normal ${esc(S.weekly || 0)} a week falls short by ${count(Math.ceil(need - num(S.weekly)))}.`}</span></p></div>`; };

/* ---- 5 Review ---- */
const rows = (title, to, items) => `<section><h2><span>${title}</span><a href="#${to}">Edit<span class="sr"> ${title.toLowerCase()}</span></a></h2><dl>${items.map(([a, b]) => `<div><dt>${a}</dt><dd>${b}</dd></div>`).join("")}</dl></section>`;
const pick = (a, names, none) => a.length ? list(a.map(i => names[i])) : none;
PAGES.review = {title: "Review and run", html: () => step("Check it, then run it", "Everything you chose, in plain words.", `
  <div class="review">
  ${rows("Product", "product", [["Product", `${esc(S.name)}, sold by ${esc(S.business)}`], ["Positioning", esc(statement_(S)) || "Not set"], ["Price and cost", `${cash(num(S.price), S.currency)}, costs you ${cash(num(S.cost), S.currency)}`], ["Normal sales", `${esc(S.weekly || 0)} a week without ads`]])}
  ${rows("Audience", "audience", [["People", `${count(num(S.people))} in ${list(S.places.map(p => ({US: "the United States", EU: "the European Union", CN: "China"})[p]))}`], ["Ages", S.ages.length === 5 && !S.ages.includes(0) ? "18 and over" : pick(S.ages, AGES, "None")], ["Interests", pick(S.interests, TOPICS, "Any")], ["Groups", {same: "Everyone buys at the same rate", spend: `Follow US spending on ${S.spendOn.toLowerCase()}`, own: `Your own rates by ${S.splitBy}`}[S.differ]]])}
  ${rows("Advertising", "advertising", [["Budget", `${cash(spendAll(), S.currency, 0)} over ${esc(S.weeks)} weeks from ${S.start}`], ["Worth it if", S.worth === "pays" ? "The ads pay for themselves" : `Each sale costs less than ${cash(num(S.target), S.currency)} in ads`], ["Click rate", `${esc(S.click)}%, between ${esc(S.clickLow)}% and ${esc(S.clickHigh)}%`], ["Purchase rate", `${esc(S.buy)}%, between ${esc(S.buyLow)}% and ${esc(S.buyHigh)}%`]])}
  ${S.skipMoney ? `<section><h2><span>Money</span><button class="link" type="button" data-do="keep-money">Add</button></h2><p class="soft" style="padding-top:10px">Skipped. The Financials tab will list what it needs.</p></section>` : rows("Money", "money", [["Starting cash", cash(num(S.cash), S.currency, 0)], ["Costs", `${cash(num(S.startup), S.currency, 0)} to start, ${cash(num(S.overhead), S.currency, 0)} a month`]])}
  </div>`,
  `<h2 class="sr">Run</h2><form class="fields" novalidate>${text("plan", "Name")}
  <fieldset class="field"><legend>How big a run?</legend><p class="help">A bigger crowd is steadier and takes longer.</p><div class="choices">${[["300", "Quick look", "About 1 minute", "300 people. Good for trying ideas."], ["1000", "Standard", "About 3 minutes", "1,000 people. Good for most plans."], ["3000", "Thorough", "About 4 minutes", "3,000 people. For small groups and final checks. Not run twice."]].map(([v, t, d, s]) => `<label class="choice"><input type="radio" name="size" data-k="size" value="${v}" id="size-${v}" ${S.size === v ? "checked" : ""}><span><b>${t}</b><span class="num" style="all:unset">${d}</span><small>${s}</small></span></label>`).join("")}</div></fieldset>
  ${more("more-run", "Advanced", "exact size, random seed, repeat check", `<div class="two">${amount("exact", "Exact number of people", {help: "Replaces the size above."})}${amount("seed", "Random seed", {help: "The same seed gives the same run."})}</div>${onoff("repeat", "Prove this run can be repeated", "Runs it twice and compares every event.")}${group("writer", "Who writes the posts?", [["builtin", "Built in"], ["local", "An AI model on this computer"]])}`)}
  <button class="btn main" type="button" data-do="run" style="min-height:52px;font-size:1.0625rem">Run simulation</button></form>`, "money", "", "")};

/* ---- Running ---- */
PAGES.running = {title: "Running", html: () => `<div class="running"><div><h1>Running ${esc(S.plan)}</h1><p class="lede" data-live="day"></p><progress id="bar" max="1" value="0" aria-label="Progress"></progress><div class="row" style="justify-content:space-between"><span class="soft num" data-live="shown"></span><button class="btn" type="button" data-do="stop">Stop run</button></div>
  <p class="note" style="margin-top:28px">You can leave this page. The run carries on and appears under Runs when it is done.</p></div>
  <figure><svg class="crowd" data-crowd="run" aria-label="300 simulated people. A stronger color means more ads seen so far."></svg></figure></div>`,
  ready: () => { runShare = 0; refresh(); timer = setInterval(() => { runShare = Math.min(1, runShare + .02); $("#bar").value = runShare; refresh(); if (runShare === 1) { clearInterval(timer); go("summary"); toast("Run finished"); } }, 130); }};
LIVE.day = () => { const d = Math.min(28, Math.floor(runShare * 28) + 1); return `Week ${Math.ceil(d / 7)} of 4, day ${d}. About ${Math.max(1, Math.ceil(50 * (1 - runShare)))} seconds left.`; };
LIVE.shown = () => `${count(BASE.views * runShare)} ad views so far`;
