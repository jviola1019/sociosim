// Every number, amount and date on the page, written the way the reader's browser
// is set. The words around them stay English.
import { DECIMALS, type Preferences } from "./api.gen.ts";

export const LOCALE = new Intl.NumberFormat().resolvedOptions().locale;
const WORDS = LOCALE.startsWith("en") ? LOCALE : "en";

const formats = new Map<string, Intl.NumberFormat>();

function show(n: number, options: Intl.NumberFormatOptions): string {
  const key = JSON.stringify(options);
  let format = formats.get(key);
  if (!format) {
    format = new Intl.NumberFormat(LOCALE, { signDisplay: "negative", numberingSystem: "latn", ...options });
    formats.set(key, format);
  }
  return format.format(n).replace("-", "−");
}

const exactly = (digits: number) => ({ minimumFractionDigits: digits, maximumFractionDigits: digits });

/** Amounts are whole cents, yen or fils. Never ask the browser how many go into
 * one: it says 1 for forints, and the server 100. */
export const decimals = (currency: string): number => DECIMALS[currency] ?? 2;

export const money = (minor: number, currency: string, digits = decimals(currency)): string =>
  show(minor / 10 ** decimals(currency), { style: "currency", currency, ...exactly(digits) });

/** "$1" */
export const oneOf = (currency: string): string => money(10 ** decimals(currency), currency, 0);

export const count = (n: number, digits = 0): string => show(n, exactly(digits));

export const size = (bytes: number): string => (bytes >= 1e9 ? `${count(bytes / 1e9, 1)} GB` : `${count(bytes / 1e6, bytes < 1e7 ? 1 : 0)} MB`);

/** Two digits that count, for an "about": 9,690 is 9,700. */
export const roughly = (n: number): number => Number(n.toPrecision(2));

export const percent = (share: number, digits = 0): string => show(share, { style: "percent", ...exactly(digits) });

/** A share with the decimals it needs: 0.76%, 5% */
export const rate = (share: number): string => show(share, { style: "percent", maximumFractionDigits: 4 });

export function range(a: number, b: number, write: (n: number) => string): string {
  const from = write(a), to = write(b);
  return from === to ? from : `${from} to ${to}`;
}

/** The amount in the reader's other currency, or null without a rate for it. */
export function second(minor: number, currency: string, p: Preferences, digits?: number): string | null {
  const rate = p.rates[`${currency}/${p.also_show}`];
  if (!p.also_show || !rate) return null;
  const amount = (minor / 10 ** decimals(currency)) * Number(rate.value);
  return `about ${money(amount * 10 ** decimals(p.also_show), p.also_show, digits)}`;
}

/** "US dollars", or for one of them "US dollar" */
export function currencyName(code: string, n = 2): string {
  const parts = new Intl.NumberFormat(WORDS, { style: "currency", currency: code, currencyDisplay: "name" }).formatToParts(n);
  const name = parts.find((p) => p.type === "currency")?.value ?? code;
  return name.charAt(0).toUpperCase() + name.slice(1);
}

/** An hour of a run, counted from its start. */
export const clock = (hour: number): string =>
  `day ${Math.floor(hour / 24) + 1}, ${String(hour % 24).padStart(2, "0")}:00`;

export const day = (date: string): string =>
  new Intl.DateTimeFormat(WORDS, { dateStyle: "long", timeZone: "UTC" }).format(new Date(date));

/** When something was saved, in the reader's own time. */
export const moment = (seconds: number, timeStyle: "short" | "medium" = "short"): string =>
  new Intl.DateTimeFormat(WORDS, { dateStyle: "medium", timeStyle }).format(new Date(seconds * 1000));

/** For the server, and for a field someone types in: no groups, no "5.7e-5". */
export const plain = (n: number, locale = "en-US"): string =>
  n.toLocaleString(locale, { useGrouping: false, maximumFractionDigits: 12, numberingSystem: "latn" });

const grouped = (digits: string, mark: string) =>
  new RegExp(`^[1-9]\\d{0,2}(\\${mark}\\d{2,3})*\\${mark}\\d{3}$`).test(digits);

/** A number as people write it: "1,200.50", "1.200,50", "$1,200", "1 200". Null
 * if it cannot be read, or could be read in two ways that this does not settle. */
export function readNumber(text: string, locale: string): number | null {
  const bare = text.replace("−", "-").replace(/[\p{Sc}\s'’%]/gu, "").replace(/^(-?)[A-Z]{2,3}|[A-Z]{3}$/g, "$1");
  const [, sign = "", digits = ""] = /^([+-]?)(\d[\d.,]*|[.,]\d+)$/.exec(bare) ?? [];
  if (!digits) return null;
  const at = Math.max(digits.lastIndexOf("."), digits.lastIndexOf(","));
  if (at < 0) return Number(sign + digits);
  const mark = digits.charAt(at), other = mark === "." ? "," : ".";
  const localDecimal = (1.5).toLocaleString(locale, { numberingSystem: "latn" }).charAt(1);
  const threeAfterOne = !digits.includes(other) && grouped(digits, mark);
  if (digits.indexOf(mark) < at || (threeAfterOne && mark !== localDecimal))
    return grouped(digits, mark) ? Number(sign + digits.replaceAll(mark, "")) : null;
  const whole = digits.slice(0, at);
  if (whole.includes(other) && !grouped(whole, other)) return null;
  return Number(`${sign}${whole.replaceAll(other, "") || 0}.${digits.slice(at + 1) || 0}`);
}

/** An exchange rate. "1.085" is 1,085 to a German reader, or a rate copied from an English page: null. */
export function readRate(text: string, locale: string): number | null {
  const n = readNumber(text, locale);
  return n !== null && n >= 1000 && /^\s*\d{1,3}[.,]\d{3}\s*$/.test(text) ? null : n;
}

/** Whole cents, yen or fils. Null with more decimals than the currency has. */
export function toMinor(n: number, currency: string): number | null {
  const digits = decimals(currency);
  return (plain(n).split(".")[1] ?? "").length > digits ? null : Math.round(n * 10 ** digits);
}

/** In a field someone types in: grouped, with only the decimals it needs. */
export const inField = (n: number, digits = 0): string =>
  n.toLocaleString(LOCALE, { minimumFractionDigits: digits, maximumFractionDigits: 12, numberingSystem: "latn" });

export function amountInField(minor: number, currency: string): string {
  const one = 10 ** decimals(currency);
  return inField(minor / one, minor % one ? decimals(currency) : 0);
}

/** "$", "€", "CHF" */
export const symbol = (currency: string): string =>
  new Intl.NumberFormat(LOCALE, { style: "currency", currency }).formatToParts(0)
    .find((p) => p.type === "currency")?.value ?? currency;
