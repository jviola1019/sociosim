// What the pages work out about a plan. A plan is kept exactly as typed, finished
// or not, so any value in it can be missing or be text nobody could read.
import type { Card, ControlInfo, Input, Job, Report } from "./api.gen.ts";
import { count, currencyName, decimals, money, plain, rate } from "./format.ts";

export type PlanFile = Record<string, unknown>;

/** What is at a place such as "campaigns.0.budget_minor". */
export const get = (part: unknown, path: string): unknown =>
  path.split(".").reduce<unknown>((at, key) => (at as PlanFile | null | undefined)?.[key], part);

/** A copy with one place changed, or without it if `value` is undefined. */
export function set<T>(part: T, path: string, value: unknown): T {
  const [key = "", ...rest] = path.split(".");
  const copy = (Array.isArray(part) ? [...part] : { ...part }) as PlanFile;
  const next = rest.length ? set(copy[key] ?? {}, rest.join("."), value) : value;
  if (next === undefined) delete copy[key];
  else copy[key] = next;
  return copy as T;
}

/** "campaigns.0.weeks" is described by the control "campaigns[].weeks". */
export const controlPath = (path: string): string => path.replace(/\.\d+(?=\.|$)/g, "[]");

/** Every place in this plan that a control describes. */
export function placesOf(file: PlanFile, control: string): string[] {
  const [list = "", field] = control.split("[].");
  if (!field) return [control];
  const items = get(file, list);
  return Array.isArray(items) ? items.map((_, i) => `${list}.${i}.${field}`) : [];
}

/** The plan with our starting values where nothing was entered. */
export function filledIn(file: PlanFile, controls: ControlInfo[], assumed: { path: string; value: unknown }[]): PlanFile {
  const ours = new Map(assumed.map((i) => [i.path, i.value]));
  let full = file;
  for (const c of controls)
    for (const path of placesOf(file, c.path)) {
      const value = get(file, path) ?? ours.get(path) ?? c.default;
      if (value !== null && value !== undefined) full = set(full, path, value);
    }
  return full;
}

/** Takes the product's own campaigns with it. If none would be left, they stay for the first product. */
export function removeProduct<T extends { products: unknown[]; campaigns: { product?: number }[] }>(file: T, index: number): T {
  const left = file.campaigns.filter((c) => (c.product ?? 0) !== index)
    .map((c) => ({ ...c, product: (c.product ?? 0) - ((c.product ?? 0) > index ? 1 : 0) }));
  return { ...file, products: file.products.filter((_, i) => i !== index),
    campaigns: left.length ? left : file.campaigns.map((c) => ({ ...c, product: 0 })) };
}

/** The same plan in another currency: the same numbers, or converted. */
export function inCurrency(file: PlanFile, to: string, controls: ControlInfo[], rate = 1): PlanFile {
  const from = String(file.currency), size = 10 ** (decimals(to) - decimals(from));
  let next = set(file, "currency", to);
  for (const c of controls.filter((c) => c.kind === "money"))
    for (const path of placesOf(file, c.path)) {
      const minor = get(file, path);
      // Ours is in dollars. In any other currency the price has to be entered.
      if (from === "USD" && path.endsWith(".market_cpm_minor")) next = set(next, path, undefined);
      else if (typeof minor === "number") next = set(next, path, Math.round(minor * size * rate));
    }
  return next;
}

export interface Person { age: string; interest: string }

const allows = (list: unknown, value: string) => !Array.isArray(list) || !list.length || list.includes(value);

export const inAudience = (file: PlanFile, p: Person): boolean => {
  const ages = get(file, "audience.ages");
  return Array.isArray(ages) && ages.includes(p.age) && allows(get(file, "audience.interests"), p.interest);
};

/** A quick sum for a filled-in plan, or null if an amount is missing. The run
 * works out who really sees what. */
export function whatItBuys(file: PlanFile, crowd: Person[]):
  { spend: number; views: number; perPerson: number; limited: boolean } | null {
  const number = (path: string) => { const v = get(file, path); return typeof v === "number" ? v : NaN; };
  const could = number("audience.people") * (1 - number("ads.kept_ad_free")), aDay = number("ads.daily_limit");
  const people = crowd.filter((p) => inAudience(file, p));
  const reached = new Set<Person>();
  let spend = 0, wanted = 0, views = 0, longest = 0;
  for (const [i] of ((file.campaigns as unknown[]) ?? []).entries()) {
    const at = `campaigns.${i}`, days = number(`${at}.weeks`) * 7;
    const cost = number(`${at}.budget_minor`) * (get(file, `${at}.budget_is`) === "per_day" ? days : 1);
    const mine = people.filter((p) => allows(get(file, `${at}.only_ages`), p.age) && allows(get(file, `${at}.only_interests`), p.interest));
    const buys = (cost / number(`${at}.market_cpm_minor`)) * 1000;
    for (const p of mine) reached.add(p);
    spend += cost;
    wanted += buys;
    views += Math.min(buys, ((could * mine.length) / crowd.length) * aDay * days);
    longest = Math.max(longest, days);
  }
  const all = (could * reached.size) / crowd.length;
  views = Math.min(views, all * aDay * longest);            // the daily limit counts every ad
  if (!Number.isFinite(views) || !Number.isFinite(spend)) return null;
  return { spend, views, perPerson: all ? views / all : 0, limited: views < wanted };
}

export const items = (file: PlanFile, name: string) => (Array.isArray(file[name]) ? file[name] : []) as PlanFile[];

/** The name of a product, campaign or rival, for a button or in front of a problem. */
export function itemName(file: PlanFile, kind: string, i: number): string {
  if (kind === "campaigns") return `Campaign ${i + 1}`;
  const name = items(file, kind)[i]?.name;
  return typeof name === "string" && name ? name : `${kind === "rivals" ? "Rival" : "Product"} ${i + 1}`;
}

/** An ad with the words that are typed right now. The server's answer, a moment later, has the rest. */
export function asTyped(card: Card, file: PlanFile, buttons: { value: string; name: string }[]): Card {
  const at = `campaigns.${card.place}`, product = `products.${get(file, `${at}.product`) ?? 0}`;
  const said = (path: string) => { const v = get(file, path); return typeof v === "string" ? v.trim() : ""; };
  const name = said(`${product}.name`) || "Your product", price = get(file, `${product}.price_minor`);
  return {
    ...card, by: said("business") || name, headline: said(`${at}.headline`) || name, text: said(`${at}.text`),
    button: buttons.find((b) => b.value === get(file, `${at}.button`))?.name ?? card.button,
    price_minor: typeof price === "number" && price > 0 ? price : null, ask: card.ask && { ...card.ask, name },
  };
}

/** The name a new product or rival keeps its pictures under, also after it is renamed. */
export const newId = (): string => Array.from(crypto.getRandomValues(new Uint8Array(8)), (n) => n.toString(16).padStart(2, "0")).join("");

/* ---- A plan in words ---- */

export interface Row { name: string; words: string; path?: string }
export interface Section { title: string; step?: "product" | "audience" | "advertising"; rows: Row[] }

const and = new Intl.ListFormat("en");
const plural = (n: number, one: string) => `${count(n)} ${one}${n === 1 ? "" : "s"}`;
const capital = (text: string) => text.charAt(0).toUpperCase() + text.slice(1);
/** Without cents if there are none. */
export const amount = (minor: number, currency: string) => money(minor, currency, minor % 10 ** decimals(currency) ? undefined : 0);

/** One value as a reader says it. What could not be read stays as typed. */
function say(c: ControlInfo, value: unknown, currency: string, inMoney = money): string {
  const named = (v: unknown) => c.choices.find((x) => x.value === v)?.name ?? String(v);
  if (value === undefined || value === null || value === "") return "Not entered";
  if (c.path === "currency") return `${currencyName(String(value))} (${value})`;
  if (c.path === "audience.ages" && Array.isArray(value)) {
    const from = c.choices.length - value.length;           // the youngest `from` groups are left out
    if (from <= 1 && c.choices.slice(from).every((x) => value.includes(x.value))) return from ? "18 and over" : "13 and over";
  }
  if (c.kind === "one") return named(value);
  if (c.kind === "many") return Array.isArray(value) && value.length ? and.format(value.map(named)) : "Any";
  if (c.kind === "switch") return value ? "Yes" : "No";
  if (c.kind === "each") return Object.entries(value).map(([k, v]) => `${named(k)} ${typeof v === "number" ? rate(v) : v}`).join(", ");
  if (typeof value !== "number") return String(value);
  if (c.kind === "money") return inMoney(value, currency);
  if (c.kind === "percent") return rate(value);
  return c.unit ? `${count(value)} ${value === 1 ? c.unit.replace(/s$/, "") : c.unit}` : plain(value);
}

/** Every choice in a plan. `full` is the plan with our starting values filled in. */
export function inWords(file: PlanFile, controls: ControlInfo[], full = file): Section[] {
  const known = new Map(controls.map((c) => [c.path, c])), currency = String(file.currency);
  const told = new Set<string>();                 // what is said already
  const at = (path: string) => { told.add(path); return get(full, path); };
  const words = (path: string) => {
    const c = known.get(controlPath(path));
    return c ? say(c, at(path), currency) : "";
  };
  /** The value inside a sentence, or only "Not entered". */
  const sentence = (path: string, rest: (value: string) => string) => (at(path) === undefined ? words(path) : rest(words(path)));
  const budgetOf = (path: string) => { const v = at(path); return typeof v === "number" ? amount(v, currency) : words(path); };
  const guesses = (path: string) => `${words(path)}, between ${words(`${path}_low`)} and ${words(`${path}_high`)}`;
  const products = items(file, "products"), campaigns = items(file, "campaigns");

  const product = products.flatMap((_, i): Row[] => {
    const p = `products.${i}`, name = words(`${p}.name`);
    const cost = at(`${p}.unit_cost_minor`) === undefined ? "cost not entered" : `costs you ${words(`${p}.unit_cost_minor`)}`;
    const price = sentence(`${p}.price_minor`, (is) => `${is}, ${cost}`);
    const weekly = at(`${p}.weekly_sales`), usual = weekly ? `${words(`${p}.weekly_sales`)} without ads` : "";
    if (products.length > 1) return [{ name: itemName(file, "products", i), words: [price, usual].filter(Boolean).join(", ") }];
    return [{ name: "Product", words: name }, { name: "Price and cost", words: price }, { name: "Normal sales", words: usual || "None yet" }];
  });

  const where = at("audience.places");
  const places = Array.isArray(where) ? where.map((v) => known.get("audience.places")?.choices.find((c) => c.value === v)?.name ?? String(v)) : [];
  const audience: Row[] = [
    { name: "People", words: sentence("audience.people", (n) => `${n.replace(/ people$/, "")} in ${and.format(places.map((p) => p.replace(/^(?=United|European)/, "the ")))}`) },
    { name: "Ages", words: words("audience.ages") },
    { name: "Interests", words: capital(words("audience.interests").toLowerCase()) },
  ];

  const target = at("worth_it_if") === "target";
  const worth: Row = { name: "Worth it if", words: target ? `Each sale costs less than ${words("target_cost_minor")} in ads` : "The ads pay for themselves" };
  const rivals = items(file, "rivals").map((_, i): Row => {
    const r = `rivals.${i}`, most = at(`${r}.max_cpm_minor`);
    at(`${r}.name`);
    return { name: itemName(file, "rivals", i), words: sentence(`${r}.budget_minor`, () => `${budgetOf(`${r}.budget_minor`)} budget. Pays ${most ? `at most ${words(`${r}.max_cpm_minor`)}` : "the going price"} for 1,000 views.`) };
  });
  const each = campaigns.map((_, i): Section => {
    const c = `campaigns.${i}`, budget = at(`${c}.budget_minor`), weeks = at(`${c}.weeks`);
    const long = typeof weeks === "number" ? plural(weeks, "week") : words(`${c}.weeks`);
    const perDay = at(`${c}.budget_is`) === "per_day";
    const total = typeof budget === "number" && typeof weeks === "number" ? `, ${amount(budget * weeks * 7, currency)} in all` : "";
    const whoAges = at(`${c}.only_ages`), whoLikes = at(`${c}.only_interests`);
    const only = [
      Array.isArray(whoAges) && whoAges.length && `ages ${words(`${c}.only_ages`)}`,
      Array.isArray(whoLikes) && whoLikes.length && `interested in ${words(`${c}.only_interests`).toLowerCase()}`,
    ].filter(Boolean).join(", ");
    const most = at(`${c}.max_cpm_minor`), which = Number(at(`${c}.product`) ?? 0);
    return {
      title: campaigns.length > 1 ? `${itemName(file, "campaigns", i)}, ${itemName(file, "products", which)}` : "Advertising",
      step: "advertising",
      rows: [
        ...(campaigns.length === 1 && products.length > 1 ? [{ name: "Product", words: itemName(file, "products", which) }] : []),
        { name: "Budget", words: sentence(`${c}.budget_minor`, () => `${budgetOf(`${c}.budget_minor`)} ${perDay ? `a day for ${long}${total}` : `over ${long}`}`) },
        ...(only ? [{ name: "Shown only to", words: capital(only) }] : []),
        ...(campaigns.length === 1 ? [worth] : []),
        { name: "Market price", words: sentence(`${c}.market_cpm_minor`, (price) => `${price} for 1,000 views${most ? `. You pay at most ${words(`${c}.max_cpm_minor`)}.` : ""}`) },
        { name: "Click rate", words: guesses(`${c}.click_rate`) },
        { name: "Purchase rate", words: guesses(`${c}.purchase_rate`) },
        ...(campaigns.length === 1 ? rivals : []),
      ],
    };
  });

  const eu = Array.isArray(where) && where.includes("EU");
  const typed = (which: (c: ControlInfo) => boolean) => controls.filter((c) => which(c) && c.step < 5 && (eu || c.path !== "platform.eu_opt_out"))
    .flatMap((c) => placesOf(file, c.path).map((path) => ({ c, path })))
    .filter(({ c, path }) => !told.has(path) && get(file, path) !== undefined && JSON.stringify(get(file, path)) !== JSON.stringify(c.default))
    .map(({ c, path }): Row => {
      const [kind = "", i] = path.split(".");
      const whose = items(file, kind).length > 1 ? `, ${itemName(file, kind, Number(i))}` : "";
      return { name: c.label + whose, words: say(c, get(file, path), currency), path };
    });
  const looks = typed((c) => c.looks), changed = typed((c) => c.advanced && !c.looks);
  return [
    { title: "Product", step: "product", rows: [{ name: "Goal", words: words("goal") }, ...product] },
    { title: "Audience", step: "audience", rows: audience },
    ...(campaigns.length > 1 ? [{ title: "Advertising", step: "advertising" as const, rows: [worth, ...rivals] }] : []),
    ...each,
    ...(looks.length ? [{ title: "How the ads look", rows: looks }] : []),
    ...(changed.length ? [{ title: "Changed under advanced", rows: changed }] : []),
  ];
}

/* ---- What a result rests on ---- */

export interface Basis extends Pick<Input, "path" | "label" | "value" | "unit" | "source"> { low?: Input["value"]; high?: Input["value"]; notes: string[] }

/** Each input once, with its low and high guess beside it. */
export function basis({ inputs, scenario }: Pick<Report, "inputs" | "scenario">): Basis[] {
  const at = new Map(inputs.map((i) => [i.path, i])), file = scenario as unknown as PlanFile;
  return inputs.filter((i) => !/_(low|high)$/.test(i.path)).map(({ note, ...i }) => {
    const [low, high] = [at.get(`${i.path}_low`), at.get(`${i.path}_high`)], [kind = "", n] = i.path.split(".");
    const whose = LISTS.includes(kind) && items(file, kind).length > 1 ? `, ${itemName(file, kind, Number(n))}` : "";
    return {
      ...i, label: i.label + whose, notes: [...new Set([note, low?.note, high?.note].flatMap((x) => x || []))],
      ...(low && high && { low: low.value, high: high.value }),
    };
  });
}

/** The value of an input, or one of its guesses, as the setup shows it. */
export function basisInWords({ path }: Basis, value: Input["value"], scenario: Report["scenario"], controls: ControlInfo[]): string {
  const c = controls.find((c) => c.path === controlPath(path));
  if (/^campaigns\.\d+\.product$/.test(path)) return itemName(scenario as unknown as PlanFile, "products", Number(value));
  if (c?.kind === "each" && typeof value === "number") return rate(value);
  return c ? say(c, value, scenario.currency, amount) : String(value);
}

/* ---- Two plans, or two runs of one ---- */

/** `ad`: only in how an ad looks, which changes no result. */
export interface Difference { label: string; a: string; b: string; ad?: true }

const LISTS = ["products", "campaigns", "rivals"];
const LABELS: Record<string, string> = { "run.simulated_people": "Simulated people" };

/** What the reader chose differently, each value as the setup shows it. */
export function differences(a: PlanFile, b: PlanFile, controls: ControlInfo[]): Difference[] {
  const both = new Set<string>(), found: Difference[] = [];
  for (const kind of LISTS) {
    const most = Math.max(items(a, kind).length, items(b, kind).length);
    const least = Math.min(items(a, kind).length, items(b, kind).length);
    for (let i = least; i < most; i++) {
      const about = (file: PlanFile) => {
        if (!items(file, kind)[i]) return "None";
        const cost = get(file, `campaigns.${i}.budget_minor`), of = itemName(file, "products", Number(get(file, `campaigns.${i}.product`) ?? 0));
        return kind === "campaigns" ? `${typeof cost === "number" ? amount(cost, String(file.currency)) : "No budget"} for ${of}` : itemName(file, kind, i);
      };
      found.push({ label: `${{ products: "Product", campaigns: "Campaign" }[kind] ?? "Rival"} ${i + 1}`, a: about(a), b: about(b) });
    }
    if (most > 1) both.add(kind);
  }
  for (const c of controls) {
    if (["name", "run.random_seed", "run.repeat_check"].includes(c.path)) continue;       // these change no result, or only by chance
    for (const path of placesOf(a, c.path).filter((p) => placesOf(b, c.path).includes(p))) {
      const value = (file: PlanFile) => get(file, path) ?? c.default ?? undefined;
      if (JSON.stringify(value(a)) === JSON.stringify(value(b))) continue;
      const [kind = "", i] = path.split(".");
      const words = (file: PlanFile) => (c.path === "campaigns[].product" ? itemName(file, "products", Number(value(file) ?? 0))
        : say(c, value(file), String(file.currency), amount));
      found.push({ label: (LABELS[c.path] ?? c.label) + (both.has(kind) ? `, ${itemName(b, kind, Number(i))}` : ""), a: words(a), b: words(b), ...(c.looks && { ad: true }) });
    }
  }
  return found;
}

/** All that a plan would spend. */
export const plannedSpend = (file: PlanFile): number => items(file, "campaigns").reduce((sum, c) =>
  sum + Number(c.budget_minor) * (c.budget_is === "per_day" ? Number(c.weeks) * 7 : 1), 0);

/** Sales are worked out from rates, so there can be 3.4 of them. */
export const salesOf = (n: number): string => count(n, n > 0 && n < 10 ? 1 : 0);

export const copyOf = (file: PlanFile): PlanFile =>
  ({ ...file, name: `${String(file.name || "New plan").slice(0, 95)} copy` });

/* ---- How long a run takes ---- */

export const minutesInWords = (minutes: number): string => {
  if (minutes < 0.5) return "Under a minute";
  const n = Math.max(1, Math.round(minutes));
  return `About ${count(n)} ${n === 1 ? "minute" : "minutes"}`;
};

/** At first from what we expect, later from how fast it goes. */
export function timeLeft({ progress, elapsed_s, expected_s }: Pick<Job, "progress" | "elapsed_s" | "expected_s">): string {
  const left = (elapsed_s + (1 - progress) * expected_s) * (1 - progress);
  if (left < 5) return "Almost done.";
  if (left < 55) return `About ${Math.ceil(left / 10 - 0.01) * 10} seconds left.`;
  return `${minutesInWords(left / 60)} left.`;
}

/* ---- A real test ---- */

/** Real people to compare, a share `kept` of them ad-free, to see a share `base` who buy anyway rise
 * by `lift`: with a 1 in 20 risk of a false alarm, a true rise shows 4 times in 5. */
export function peopleNeeded(base: number, lift: number, kept: number): number {
  const rise = base * lift, with_ads = base + rise;
  return 7.849 * (with_ads * (1 - with_ads) / (1 - kept) + base * (1 - base) / kept) / (rise * rise);
}

/** The smallest rise this many people would show. Infinite if even everyone buying would not. */
export function smallestLift(base: number, kept: number, people: number): number {
  let low = 0, high = (1 - base) / base;
  if (peopleNeeded(base, high, kept) > people) return Infinity;
  for (let i = 0; i < 60; i++) {
    const half = (low + high) / 2;
    if (peopleNeeded(base, half, kept) > people) low = half; else high = half;
  }
  return high;
}
