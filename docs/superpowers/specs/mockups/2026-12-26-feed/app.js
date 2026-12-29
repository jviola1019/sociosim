// The picture feed, on a real run. A mockup for review: none of this code ships.
const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)], main = $("main"), box = $("dialog");
const num = (n) => n.toLocaleString("en-US"), some = (n, one) => `${num(n)} ${one}${n === 1 ? "" : "s"}`, safe = (s) => s.replace(/[&<>"]/g, (c) => `&#${c.charCodeAt(0)};`);
const I = { heart: "M12 20s-7-4.4-7-9.6A4.1 4.1 0 0 1 12 7.600a4.100 4.100 0 0 1 7 2.800C19 15.600 12 20 12 20z", share: "M17 3l4 4-4 4M21 7H9a5 5 0 0 0-5 5v1M7 21l-4-4 4-4M3 17h12a5 5 0 0 0 5-5v-1", eye: "M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12zM12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6z", x: "M6 6l12 12M18 6L6 18", ok: "M5 12l5 5L20 7", warn: "M12 3l10 18H2zM12 10v5M12 18v.01", person: "M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM4 21a8 8 0 0 1 16 0" };
const icon = (n) => `<svg class="i" viewBox="0 0 24 24" aria-hidden="true"><path d="${I[n]}"/></svg>`;
const TOPICS = ["Local news", "Sports", "Technology", "Health", "Politics", "Entertainment", "Finance", "Lifestyle"], AGES = ["13 to 17", "18 to 24", "25 to 34", "35 to 49", "50 to 64", "65 and over"];
const HARM = { hate: "hate", harassment: "harassment", fraud: "scam", misinfo: "false claim", adult: "adult content", illegal_goods: "illegal goods", self_harm: "self-harm" };

/* Words by topic, for (0) and against (1). The product has more of them, and a picture for each photo. */
const WORDS = [
  [["The new bus line starts on Monday. Finally a direct one.", "Library stays open late from this week. Good decision."], ["Main Street is closed again. Third time this month.", "Nobody told us about the road works. Again."]],
  [["First one here. Kickoff in an hour.", "Personal best this morning. My legs disagree."], ["We gave that one away in the last five minutes.", "Three injuries before the season even starts."]],
  [["Took it apart and it works again. Did not expect that.", "Batteries that last two days. More of this, please."], ["Another update, another button in a new place.", "Why does a lamp need an account?"]],
  [["Cooked at home all week. Day five and still going.", "Slept eight hours. Who is this person?"], ["Two hours in a waiting room for a five minute talk.", "Every article says something else about coffee."]],
  [["Council meets at seven. Plenty of seats left.", "Good turnout at the town hall tonight."], ["Another meeting, another decision put off.", "They read the questions and answered other ones."]],
  [["Soundcheck before the doors open.", "Watched it twice. Still finding new details."], ["Two hours long and it needed one.", "They changed the ending. Why would you change the ending?"]],
  [["The coin jar is finally full. Counting tonight.", "Paid off the last bit today. Small dance in the kitchen."], ["Same basket, same shop, five dollars more.", "Read the small print. Twice. Still not sure."]],
  [["Slow breakfast, no phone. Well, one photo.", "First tomatoes from the balcony. All four of them."], ["Moved all the furniture. Moved it all back.", "Weekend plans: laundry. Again."]]];
const PICS = [["local_news", "local_news_2"], ["sports"], ["technology", "technology_2"], ["health"], ["politics", "politics_2"], ["entertainment", "entertainment_2"], ["finance", "finance_2"], ["lifestyle", "lifestyle_2"]];
const CAPTION = { local_news: "Main Street is closed again. Third time this month.", local_news_2: "Market day. Came for apples, left with four bags.", sports: "First one here. Kickoff in an hour.", technology: "Took it apart. Let's see if it goes back together.", technology_2: "It moves! Mostly in the wrong direction.", health: "Cooked at home all week. Day five and still going.", politics: "Council meets at seven. Plenty of seats left.", politics_2: "Pens are out, come and ask your questions.", entertainment: "Soundcheck before the doors open.", entertainment_2: "Do not call. The last episode is on.", finance: "The coin jar is finally full. Counting tonight.", finance_2: "Envelope evening. Wish me luck.", lifestyle: "Slow breakfast, no phone. Well, one photo.", lifestyle_2: "Tomatoes from the balcony. Any day now." };
const ALT = { local_news: "A wet street closed by a red and white barrier", local_news_2: "Crates of apples under a striped awning", sports: "A ball on the line of an empty pitch", technology: "An opened laptop with screws beside it", technology_2: "A small robot arm on a workbench", health: "Hands slicing vegetables on a board", politics: "An empty meeting room with a lectern", politics_2: "A table with paper and pens outside a brick building", entertainment: "A microphone on an empty stage", entertainment_2: "A bowl of popcorn on a sofa, with the TV on", finance: "A jar of coins beside a notebook", finance_2: "Envelopes, a calculator and tea on a table", lifestyle: "Coffee and toast by a window", lifestyle_2: "Tomato plants on a balcony" };

const ad = { name: "Trail shoe", price: "$129.00", headline: "Made for muddy trails", text: "A light shoe with deep grip, for paths that never quite dry out.", button: "Shop now", pic: "shoe_plain" };
const CLEAN = "No lettering found. Look closely yourself: the check can miss small letters, and shapes that look like a brand.";
const TRIES = [["trail_shoe", "Drawn 1", "no", "Lettering found on it: “VAKA”. It may be nonsense or another brand's name."], ["shoe_plain", "Drawn 2", "ok", CLEAN], ["typeset", "Name only", "ok", "The name, set large. Nothing is drawn."]];
const typeset = () => `<div class="typeset"><small>${ad.price}</small><b>${safe(ad.name)}</b></div>`;
const picture = (name, alt, fresh) => (name === "typeset" ? typeset() : `<img class="${fresh ? "fresh" : ""}" src="pics/${name}.webp" alt="${alt}" loading="lazy">`);

/* ---- Feed ---- */
let whose = 0, only = "all", page = 9;
const at = (hour) => `day ${Math.floor(hour / 24) + 1}, ${String(hour % 24).padStart(2, "0")}:00`;
const face = (letter) => `<span class="face" aria-hidden="true">${letter ?? icon("person")}</span>`;
function adCard(rival) {
  const it = rival ? { name: "Stride road shoes", headline: "Stride road shoes", text: "", button: "Shop now", pic: "rival_shoe", price: "A rival's ad" } : ad;
  return `<li class="post ${rival ? "" : "ad"}"><div class="by">${face(it.name[0])}<div><b>${safe(it.name)}</b><small>Sponsored</small></div></div>
    <div class="pic">${picture(it.pic, rival ? "White running shoes with red soles on a track" : "A gray trail shoe on a rock beside a forest path")}</div>
    <div class="offer"><b>${safe(it.headline)}</b><small>${it.price}</small><i>${it.button}</i></div>${it.text ? `<p class="says">${safe(it.text)}</p>` : ""}
    ${rival ? "" : `<div class="own"><span>Your ad. ${Math.round(100 * D.campaign.saw / D.campaign.could_see)}% of the people who could see it did, about ${Math.round(D.campaign.views / D.campaign.saw)} times each.</span><button class="btn" type="button" data-change>Change picture</button></div>`}</li>`;
}
function card(p, used) {
  if (p.kind !== "post") return adCard(p.kind === "rival");
  const seen = `<span>${icon("eye")}Seen by ${num(p.saw)} of ${D.people}</span>`;
  if (p.harm) return `<li class="post covered"><b>Covered: ${HARM[p.harm]}</b><span>Marked as harmful in the simulation, so SocioSim writes no words for it. Seen by ${num(p.saw)} of ${D.people}${p.gone ? ` before it was removed on ${at(p.gone)}` : ", and never removed"}.</span></li>`;
  const counts = `<p class="counts"><span class="in">${icon("heart")}${some(p.likes, "like")}</span>${p.shares ? `<span>${icon("share")}${some(p.shares, "share")}</span>` : ""}${seen}</p>`;
  const lines = WORDS[p.topic][p.stance < 0 ? 1 : 0], n = Number(p.id.slice(1)), shot = p.media !== "text" && (PICS[p.topic].find((x) => !used.has(x)) ?? PICS[p.topic][0]);
  if (shot) used.add(shot);
  const text = shot ? CAPTION[shot] : lines.find((x) => !used.has(x)) ?? lines[n % 2]; used.add(text);
  const image = shot ? `<div class="pic">${picture(shot, ALT[shot])}${p.media === "video" ? `<span class="tag">Video, shown as a photo</span>` : ""}</div>` : "";
  const about = `${TOPICS[p.topic]}, ${at(p.hour)}${p.ai ? ", made with AI" : ""}`;
  if (p.of !== null) return `<li class="post"><div class="by">${face()}<div><b>Person ${p.by}</b><small>Shared this on ${at(p.hour)}</small></div></div><div class="orig"><div class="by">${face()}<div><b>Person ${p.of}</b><small>${TOPICS[p.topic]}</small></div></div>${image}<p class="says" style="padding-top:${shot ? 12 : 0}px">${text}</p></div>${counts}</li>`;
  return `<li class="post ${shot ? "" : "words"}"><div class="by">${face()}<div><b>Person ${p.by}</b><small>${about}</small></div></div>${shot ? `${image}${counts}<p class="says">${text}</p>` : `<p class="says">${text}</p>${counts}`}</li>`;
}
function items() {
  if (only === "ads") return [{ kind: "ad" }, { kind: "rival" }];
  if (only === "harm") return D.harmful;
  if (whose) return D.visits[whose - 1].items;
  const all = [...D.sample]; all.splice(1, 0, { kind: "ad" }); all.splice(9, 0, { kind: "rival" }); return all;
}
function feed() {
  const WHY = { middle: "about as many ads as the middle person", bought: "clicked one ad and bought", most: "the most ads of anyone" }, share = Math.round(D.impressions / D.ads.ad);
  main.innerHTML = `<div class="lead"><h1 tabindex="-1">Your ad was 1 in ${share} of everything people saw</h1>
    <p class="lede">Scroll what people saw in this run. The run decided who posted, about what, the likes and who saw it. SocioSim wrote the words and drew the pictures afterwards, so they changed no result.</p></div>
    <fieldset class="picks" style="margin-top:20px"><legend class="sr">Show</legend><label class="pick"><input type="radio" name="view" checked><span>The posts</span></label><label class="pick"><input type="radio" name="view" disabled><span>Day by day</span></label></fieldset>
    <div class="scroll-feed"><div class="rail-side">
      <fieldset class="asks" style="margin:0"><legend>Whose feed?</legend>${[["Everyone", `A fair sample of all ${num(D.impressions)} views, with each ad once`], ...D.visits.map((v) => [`Person ${v.person}, day ${Math.floor(v.hour / 24) + 1}`, `${AGES[v.age]}, follows ${TOPICS[v.interest].toLowerCase()} most. Saw ${v.ads_seen_in_run} ads, ${WHY[v.why]}`])].map(([a, b], i) => `<label><input type="radio" name="whose" value="${i}" ${i === whose ? "checked" : ""}><span><b>${a}</b><small>${b}.</small></span></label>`).join("")}</fieldset>
      <fieldset class="picks"><legend>Show only</legend>${[["all", "Everything"], ["ads", "Ads"], ["harm", "Harmful posts"]].map(([v, t]) => `<label class="pick"><input type="radio" name="only" value="${v}" ${v === only ? "checked" : ""}><span>${t}</span></label>`).join("")}</fieldset>
      <p class="note">Likes, shares and views are counts from the ${D.people} simulated people. In the whole run, ${Math.round(100 * D.shares.harmful)}% of what people saw was harmful.</p></div>
    <div><ol class="posts" aria-label="Posts"></ol><p class="row" style="justify-content:center;margin-top:20px"><button class="btn" type="button" id="more">Show more</button></p></div></div>`;
  const fill = () => { const all = items(), used = new Set(); $(".posts").innerHTML = all.slice(0, page).map((p) => card(p, used)).join(""); $("#more").hidden = page >= all.length; };
  fill();
  main.onchange = (e) => { if (e.target.name === "whose") { whose = Number(e.target.value); only = "all"; $("[name=only][value=all]").checked = true; } if (e.target.name === "only") only = e.target.value; page = 9; fill(); };
  main.onclick = (e) => { if (e.target.id === "more") { page += 9; fill(); } if (e.target.closest("[data-change]")) choose(); };
}

/* ---- Change picture ---- */
function choose(pick = ad.pic, drawing = 0) {
  const [name, , tone, says] = TRIES.find((t) => t[0] === pick);
  box.innerHTML = `<div class="choose"><div class="pic big">${picture(name, "The chosen picture", true)}</div><div><h2 id="choose">Picture of the ${ad.name.toLowerCase()}</h2>
    <p class="note">Used wherever this product is shown. It never changes a result.</p>
    <fieldset class="tries" style="margin-top:18px"><legend>Choose one</legend>${TRIES.map(([n, t]) => `<label class="mini"><input type="radio" name="try" value="${n}" ${n === pick ? "checked" : ""}><div class="pic">${picture(n, "")}</div><span>${t}</span></label>`).join("")}</fieldset>
    <p class="said ${tone}">${icon(tone === "no" ? "warn" : "ok")}<span>${says}</span></p>
    <div style="margin-top:16px;min-height:74px" aria-live="polite">${drawing ? `<p class="small" style="margin-bottom:8px">Drawing another, about 30 seconds</p><div class="meter"><i style="transform:scaleX(${drawing})"></i></div>` : `<p class="row"><button class="btn" type="button" data-draw>Draw another</button><button class="btn" type="button">Use my own photo</button></p>`}</div>
    <p class="row" style="margin-top:20px"><button class="btn main" type="button" data-use>Use this picture</button></p></div></div><button class="icon x" type="button" aria-label="Close">${icon("x")}</button>`;
  box.onchange = (e) => { choose(e.target.value); $(`[value="${e.target.value}"]`, box).focus(); };
  box.onclick = (e) => {
    if (e.target.closest(".x") || e.target === box) box.close();
    if (e.target.closest("[data-use]")) { ad.pic = pick; box.close(); route(); $("[data-change]")?.focus(); }
    if (e.target.closest("[data-draw]")) { let t = 0; choose(pick, 0.02); const go = setInterval(() => { t += 0.1; if (!box.open) return clearInterval(go); if (t >= 1) { clearInterval(go); if (!TRIES.some((x) => x[0] === "shoe_plain_2")) TRIES.splice(2, 0, ["shoe_plain_2", "Drawn 3", "ok", CLEAN]); choose("shoe_plain_2"); } else $(".meter i", box).style.transform = `scaleX(${t})`; }, 300); }
  };
  if (!box.open) box.showModal();
}

/* ---- Your ad: the new fields of steps 1 and 3 ---- */
function yourAd() {
  const row = (id, label, most, tag, help = "") => `<div class="field"><div class="of"><label for="${id}" style="font-weight:600">${label}</label><output for="${id}"></output></div>${help && `<p class="help">${help}</p>`}${tag === "area" ? `<textarea id="${id}" data-most="${most}">${safe(ad[id])}</textarea>` : `<input class="text" id="${id}" data-most="${most}" value="${safe(ad[id])}">`}</div>`;
  main.innerHTML = `<div class="setup"><div class="parts"><section><h1 tabindex="-1">How your ad looks</h1><p class="lede" style="margin:0">These fields join the setup. They change the ad, not its results: SocioSim can't tell good wording from bad.</p></section>
    <section><h2>In step 1, Product</h2><fieldset class="picks"><legend>What kind of product?</legend>${["Something you ship", "Subscription", "Service", "App or website"].map((t, i) => `<label class="pick"><input type="radio" name="kind" ${i ? "" : "checked"}><span>${t}</span></label>`).join("")}</fieldset>
      <div class="field"><label for="looks">What does it look like?</label><p class="help">Optional. Used to draw the picture.</p><textarea id="looks">Gray trail running shoe with black laces and a thick black sole</textarea></div>
      <div class="now"><div class="pic mini">${picture(ad.pic, "The picture in use")}</div><div><b>Picture</b><p class="note">Drawn on this computer</p><p style="margin-top:8px"><button class="btn" type="button" data-change>Change picture</button></p></div></div></section>
    <section><h2>In step 3, Advertising</h2>${row("headline", "Headline", 40)}${row("text", "Text", 125, "area")}<div class="field"><label for="button">Button</label><select id="button">${["Shop now", "Learn more", "Sign up", "Book now", "Get the app"].map((t) => `<option ${t === ad.button ? "selected" : ""}>${t}</option>`).join("")}</select></div></section></div>
    <aside class="aside"><h2>In the feed</h2><ol id="preview"></ol></aside></div>`;
  const show = () => { $("#preview").innerHTML = adCard(false); $(".own", main)?.remove(); $$("[data-most]").forEach((f) => { const o = $(`output[for=${f.id}]`), n = f.value.length, m = Number(f.dataset.most); o.textContent = `${n} of ${m}`; o.className = n > m ? "over" : ""; }); };
  show(); main.onchange = null;
  main.oninput = (e) => { if (e.target.id in ad) { ad[e.target.id] = e.target.value; show(); } };
  main.onclick = (e) => { if (e.target.closest("[data-change]")) choose(); };
}

/* ---- Preferences: Pictures ---- */
let have = 0;
function pictures() {
  const PARTS = [["Drawing program", "stable-diffusion.cpp (MIT license) with NVIDIA's runtime (NVIDIA license)", "1.4 GB"], ["Picture model", "Z-Image-Turbo and Qwen3 4B, Apache 2.0 license", "6.7 GB"], ["Lettering check", "PP-OCR, Apache 2.0 license", "31 MB"]];
  main.innerHTML = `<div class="pics-page"><h1 tabindex="-1">Pictures</h1><p class="lede" style="margin:0">This section joins Preferences. ${have === 1 ? "SocioSim can draw pictures of your products." : "SocioSim can draw a picture of each product on this computer. Nothing about your plan leaves it."}</p>
    <ul class="have">${PARTS.map(([a, b, c]) => `<li><b>${a}</b><small>${b}</small><span class="size">${have === 1 ? "Installed" : c}</span></li>`).join("")}</ul>
    ${have === 0 ? `<p class="note">Takes 8.1 GB of disk space. Needs an NVIDIA graphics card with 8 GB of memory. Found: GeForce RTX 3070 Laptop, 8 GB.</p><p class="row"><button class="btn main" type="button" data-get>Download and install, 7.7 GB</button></p><p class="note">Without it, products show their name set large, or your own photo.</p>`
      : have < 1 ? `<div><p class="small" style="margin-bottom:8px">Downloading the picture model, ${(have * 7.7).toFixed(1)} of 7.7 GB</p><div class="meter"><i style="transform:scaleX(${have})"></i></div></div><p class="row"><button class="btn" type="button" data-stop>Stop</button></p>`
        : `<p class="note">14 pictures saved, 1.6 MB. They are in your backup.</p><p class="row"><button class="btn" type="button">Delete saved pictures</button><button class="btn no" type="button" data-remove>Remove, frees 8.1 GB</button></p>`}</div>`;
  main.onchange = main.oninput = null;
  main.onclick = (e) => {
    if (e.target.closest("[data-get]")) { have = 0.02; pictures(); const go = setInterval(() => { if (location.hash !== "#pictures" || !have) return clearInterval(go); have = Math.min(1, have + 0.07); if (have > 0.99) { have = 1; clearInterval(go); } pictures(); }, 250); }
    if (e.target.closest("[data-stop],[data-remove]")) { have = 0; pictures(); }
  };
}

function route() {
  const name = location.hash.slice(1) || "feed"; main.className = name === "feed" ? "result feed" : "";
  $$(".top nav a").forEach((a) => (a.hash === `#${name}` ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current")));
  ({ feed, ad: yourAd, pictures })[name]();
}
addEventListener("hashchange", () => { route(); scrollTo(0, 0); $("h1").focus({ preventScroll: true }); });
$("#theme").onclick = (e) => { const r = document.documentElement, dark = r.dataset.theme === "dark"; r.dataset.theme = dark ? "light" : "dark"; e.target.textContent = dark ? "Dark" : "Light"; };
route();
