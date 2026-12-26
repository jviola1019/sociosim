import assert from "node:assert/strict";
import { test } from "node:test";
import type { Card, ControlInfo } from "./api.gen.ts";
import { asTyped, differences, get, inCurrency, minutesInWords, peopleNeeded, removeProduct, set, smallestLift, timeLeft, whatItBuys } from "./model.ts";

test("reading and changing one place leaves the rest as it was", () => {
  const file = { products: [{ name: "Shoe" }, { name: "Sock" }], audience: { people: 100 } };
  const next = set(file, "products.1.price_minor", 500);
  assert.deepEqual(next.products, [{ name: "Shoe" }, { name: "Sock", price_minor: 500 }]);
  assert.equal(next.audience, file.audience);               // the very same object: nothing to check again
  assert.deepEqual(file.products[1], { name: "Sock" });
  assert.deepEqual(set(file, "platform.ai_share", 0.2), { ...file, platform: { ai_share: 0.2 } });
  assert.deepEqual(set(file, "audience.people", undefined).audience, {});
  assert.equal(get(file, "products.1.name"), "Sock");
  assert.equal(get(file, "platform.ai_share"), undefined);
});

test("removing a product keeps campaigns on theirs", () => {
  assert.deepEqual(
    removeProduct({ products: ["A", "B", "C"], campaigns: [{ product: 2 }, { product: 1 }] }, 0).campaigns,
    [{ product: 1 }, { product: 0 }]);
  const file = { products: ["A", "B"], campaigns: [{ weeks: 1 }, { product: 1, weeks: 2 }] };      // no product: the first
  assert.deepEqual(removeProduct(file, 0), { products: ["B"], campaigns: [{ product: 0, weeks: 2 }] });
  assert.deepEqual(removeProduct({ products: ["A", "B"], campaigns: [{ product: 1, weeks: 2 }, { product: 1, weeks: 3 }] }, 1),
    { products: ["A"], campaigns: [{ product: 0, weeks: 2 }, { product: 0, weeks: 3 }] });          // none would be left: all stay
});

const crowd = ["18-24", "25-34"].flatMap((age) => ["sports", "health"].map((interest) => ({ age, interest })));
const campaign = { budget_minor: 500_000, budget_is: "total", weeks: 4, market_cpm_minor: 800, only_ages: [], only_interests: [] };
const plan = {
  audience: { people: 50_000, ages: ["18-24"], interests: [] },
  ads: { kept_ad_free: 0.1, daily_limit: 4 },
  campaigns: [campaign],
};

test("what a budget buys", () => {
  const buys = whatItBuys(plan, crowd);
  assert.deepEqual({ ...buys, perPerson: Math.round((buys?.perPerson ?? 0) * 10) }, { spend: 500_000, views: 625_000, perPerson: 278, limited: false });
  assert.equal(whatItBuys(set(plan, "campaigns.0.budget_is", "per_day"), crowd)?.spend, 14_000_000);
});
test("the daily limit is for all ads together", () => {
  const most = 22_500 * 4 * 28;
  assert.deepEqual(whatItBuys(set(plan, "campaigns.0.budget_minor", 1e9), crowd), { spend: 1e9, views: most, perPerson: 112, limited: true });
  const two = set(plan, "campaigns", [{ ...campaign, budget_minor: 1e9 }, { ...campaign, budget_minor: 1e9, weeks: 2 }]);
  assert.equal(whatItBuys(two, crowd)?.views, most);
});
test("nothing is worked out from an amount that can't be read", () => {
  assert.equal(whatItBuys(set(plan, "campaigns.0.budget_minor", "12,x"), crowd), null);
  assert.equal(whatItBuys(set(plan, "campaigns.0.market_cpm_minor", undefined), crowd), null);
  assert.deepEqual(whatItBuys(set(plan, "audience.ages", []), crowd), { spend: 500_000, views: 0, perPerson: 0, limited: true });
});

test("changing the currency", () => {
  const controls = ["products[].price_minor", "campaigns[].budget_minor", "campaigns[].market_cpm_minor"]
    .map((path) => ({ path, kind: "money" }) as ControlInfo);
  const file = { currency: "USD", products: [{ price_minor: 12_950 }], campaigns: [{ budget_minor: "12,x", market_cpm_minor: 900 }] };
  assert.deepEqual(inCurrency(file, "JPY", controls),
    { currency: "JPY", products: [{ price_minor: 130 }], campaigns: [{ budget_minor: "12,x" }] });
  assert.deepEqual(inCurrency(file, "KWD", controls, 0.3).products, [{ price_minor: 38_850 }]);
  assert.deepEqual(inCurrency({ ...file, currency: "EUR" }, "GBP", controls).campaigns, file.campaigns);
});

test("how long a run still takes", () => {
  const left = (progress: number, elapsed_s: number, expected_s: number) => timeLeft({ progress, elapsed_s, expected_s });
  assert.equal(left(0, 0, 160), "About 3 minutes left.");
  assert.equal(left(0.5, 40, 80), "About 40 seconds left.");
  assert.equal(left(0.5, 300, 80), "About 3 minutes left.");           // much slower than expected
  assert.equal(left(0.9, 90, 100), "About 10 seconds left.");
  assert.equal(left(0.98, 98, 100), "Almost done.");
  assert.deepEqual([0.2, 0.9, 1.4, 11.3].map(minutesInWords), ["Under a minute", "About 1 minute", "About 1 minute", "About 11 minutes"]);
});

test("differences reads like the setup", () => {
  const controls = [
    { path: "name", label: "Name", kind: "text" }, { path: "campaigns[].budget_minor", label: "Budget", kind: "money" },
    { path: "campaigns[].weeks", label: "Runs for", kind: "number", unit: "weeks" },
    { path: "audience.interests", label: "Main interests", kind: "many", choices: [{ value: "sports", name: "Sports" }], default: [] },
    { path: "run.random_seed", label: "Random seed", kind: "number", unit: "" },
  ].map((c) => ({ choices: [], default: null, ...c }) as unknown as ControlInfo);
  const A = { name: "A", currency: "USD", campaigns: [{ budget_minor: 500_000, weeks: 4 }], run: { random_seed: 1 } };
  const B = { name: "B", currency: "USD", campaigns: [{ budget_minor: 1_000_000, weeks: 4 }], run: { random_seed: 2 } };
  assert.deepEqual(differences(A, B, controls), [{ label: "Budget", a: "$5,000", b: "$10,000" }]);
  assert.deepEqual(differences(A, A, controls), []);
  const two = { ...A, audience: { interests: ["sports"] }, campaigns: [A.campaigns[0], { budget_minor: 100, weeks: 1 }] };
  assert.deepEqual(differences(two, { ...two, audience: {}, campaigns: [A.campaigns[0], { budget_minor: 100, weeks: 2 }] }, controls),
    [{ label: "Runs for, Campaign 2", a: "1 week", b: "2 weeks" }, { label: "Main interests", a: "Sports", b: "Any" }]);
  assert.deepEqual(differences(A, two, controls).map((d) => [d.label, d.a]), [["Campaign 2", "None"], ["Main interests", "Any"]]);
});

test("differences in the ad are kept apart from what changes a result", () => {
  const controls = [
    { path: "campaigns[].headline", label: "Headline", kind: "text", looks: true }, { path: "campaigns[].weeks", label: "Runs for", kind: "number", unit: "weeks" },
  ].map((c) => ({ choices: [], default: null, looks: false, ...c }) as unknown as ControlInfo);
  const A = { currency: "USD", campaigns: [{ weeks: 4 }] }, B = { currency: "USD", campaigns: [{ headline: "Made for mud", weeks: 2 }] };
  assert.deepEqual(differences(A, B, controls), [
    { label: "Headline", a: "Not entered", b: "Made for mud", ad: true }, { label: "Runs for", a: "4 weeks", b: "2 weeks" }]);
});

test("an ad as it is typed right now", () => {
  const ask = { kind: "ship", name: "Sho", looks: "gray", words: null } as const;
  const card: Card = { whose: "yours", place: 1, by: "Sho", headline: "Sho", text: "", button: "Shop now", price_minor: null,
    labeled: true, kind: "ship", picture: "shoe", ask, asked: "0123456789abcdef" };
  const buttons = [{ value: "book", name: "Book now" }], file = { products: [{ name: "Sock" }, { name: " Shoe ", price_minor: 12_900 }] };
  assert.deepEqual(asTyped(card, { ...file, campaigns: [{}, { product: 1 }] }, buttons),
    { ...card, by: "Shoe", headline: "Shoe", price_minor: 12_900, ask: { ...ask, name: "Shoe" } });
  const all = asTyped(card, { ...file, business: "Peak", campaigns: [{}, { product: 1, headline: "Made for mud", text: "Light.", button: "book" }] }, buttons);
  assert.deepEqual([all.by, all.headline, all.text, all.button], ["Peak", "Made for mud", "Light.", "Book now"]);
  const none = asTyped(card, { products: [{ price_minor: "12,x" }], campaigns: [{}, { headline: "  " }] }, buttons);
  assert.deepEqual([none.by, none.headline, none.price_minor], ["Your product", "Your product", null]);
});

test("people needed", () => {
  assert.equal(Math.round(peopleNeeded(0.0032, 0.5, 0.1)), 114072);
  assert.equal(Math.round(peopleNeeded(0.05, 0.2, 0.5)), 16310);
});

test("smallest rise is the inverse", () => {
  assert.ok(Math.abs(smallestLift(0.05, 0.5, peopleNeeded(0.05, 0.2, 0.5)) - 0.2) < 1e-6);
  assert.ok(Math.abs(smallestLift(0.0032, 0.1, 114072) - 0.5) < 1e-5);
});

test("too few people to see any rise, even if everyone bought", () => assert.equal(smallestLift(0.6, 0.1, 5), Infinity));
