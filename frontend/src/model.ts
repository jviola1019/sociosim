// What the pages work out about a plan. A plan is kept exactly as typed, finished
// or not, so any value in it can be missing or be text nobody could read.
import type { ControlInfo } from "./api.gen.ts";
import { decimals } from "./format.ts";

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

/** Takes the product's own campaigns with it. One is always left. */
export function removeProduct<T extends { products: unknown[]; campaigns: { product?: number }[] }>(file: T, index: number): T {
  const left = file.campaigns.filter((c) => (c.product ?? 0) !== index)
    .map((c) => ({ ...c, product: (c.product ?? 0) - ((c.product ?? 0) > index ? 1 : 0) }));
  const last = { ...file.campaigns.at(-1), product: 0 };
  return { ...file, products: file.products.filter((_, i) => i !== index), campaigns: left.length ? left : [last] };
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
