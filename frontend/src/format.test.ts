import assert from "node:assert/strict";
import { test } from "node:test";
import type { Preferences } from "./api.gen.ts";
import { amountInField, clock, count, day, decimals, inField, money, percent, plain, range, readNumber, readRate, roughly, second, toMinor } from "./format.ts";

const withRate = (pair: string, value: string): Preferences => ({
  new_currency: "USD", also_show: "EUR", theme: "system", motion: "system",
  rates: { [pair]: { value, as_of: null, source: "typed" } },
});

test("money follows the currency", () => {
  assert.equal(money(500000, "USD"), "$5,000.00");
  assert.equal(money(5000, "JPY"), "¥5,000");
  assert.equal(money(1234567, "KWD", 3).replace(/\s/, " "), "KWD 1,234.567");
  assert.equal(money(499949, "USD", 0), "$4,999");
  assert.equal(money(129000, "CAD"), "CA$1,290.00");        // "$" alone would read as US dollars
});
test("below zero has a real minus sign, and zero has none", () => {
  assert.equal(money(-150, "USD"), "−$1.50");
  assert.equal(money(-20, "USD", 0), "$0");
});
test("decimals are the server's: a browser would say none for forints and rupiah", () => {
  assert.deepEqual(["USD", "JPY", "KWD", "HUF", "IDR"].map(decimals), [2, 0, 3, 2, 2]);
  assert.equal(money(500000, "HUF").replace(/\s/, " "), "HUF 5,000.00");
});
test("about keeps two digits", () =>
  assert.deepEqual([968979, 1004100, -59252, 2553, 7, 0].map(roughly), [970000, 1000000, -59000, 2600, 7, 0]));
test("counts, shares and ranges", () => {
  assert.equal(count(38000), "38,000");
  assert.equal(count(2.26, 1), "2.3");
  assert.equal(percent(0.0076, 2), "0.76%");
  assert.equal(range(3, 5, count), "3 to 5");
  assert.equal(range(3.1, 3.2, count), "3");
});
test("no rate, no second amount", () => {
  assert.equal(second(500000, "JPY", withRate("USD/EUR", "0.935")), null);
  assert.equal(second(500000, "EUR", withRate("USD/EUR", "0.935")), null);
  assert.equal(second(500000, "USD", { ...withRate("USD/EUR", "0.935"), also_show: null }), null);
});
test("a second amount says it is about", () => {
  assert.equal(second(500000, "USD", withRate("USD/EUR", "0.935")), "about €4,675.00");
  assert.equal(second(500000, "USD", withRate("USD/EUR", "0.935"), 0), "about €4,675");
});
test("hours and dates", () => {
  assert.equal(clock(62), "day 3, 14:00");
  assert.equal(day("2026-12-24"), "December 24, 2026");
});

const typed: [string, string, number | null][] = [
  ["1,200.50", "en-US", 1200.5], ["1.200,50", "de-DE", 1200.5], ["1.200,50", "en-US", 1200.5], ["1,200", "en-US", 1200],
  ["1.200", "de-DE", 1200], ["1.200", "en-US", 1.2], ["12,5", "en-US", 12.5], ["1.200.000", "en-US", 1200000], ["$1,200", "en-US", 1200],
  ["1 200", "fr-FR", 1200], ["1'200", "de-CH", 1200], ["-5", "en-US", -5], ["", "en-US", null], ["12,x", "en-US", null],
  // India groups by two. Nobody groups like the next ones, so they are not guessed at.
  ["1,00,000.50", "en-IN", 100000.5], ["1,2.3", "en-US", null], ["24.12.26", "de-DE", null], ["1,200.5.5", "en-US", null],
  ["0.500", "de-DE", 0.5], ["1234.567", "de-DE", 1234.567], [".5", "en-US", 0.5], ["5.", "en-US", 5], ["5 %", "en-US", 5],
  ["CA$1,290.00", "en-US", 1290], ["1,200 USD", "en-US", 1200], ["−$1.50", "en-US", -1.5], ["1e5", "en-US", null], [".", "en-US", null],
];
test("a rate that could be read two ways is not guessed", () => {
  for (const [text, locale] of [["1.085", "de-DE"], ["1,085", "en-US"], [" 1.712 ", "de-DE"]] as const) assert.equal(readRate(text, locale), null, text);
  for (const [text, locale, value] of [["1,085", "de-DE", 1.085], ["1.085", "en-US", 1.085], ["1085", "de-DE", 1085], ["0.935", "de-DE", 0.935],
    ["1.085,50", "de-DE", 1085.5], ["1,234,567", "en-US", 1234567], ["1.08", "de-DE", 1.08], ["x", "en-US", null]] as const) assert.equal(readRate(text, locale), value, text);
});

for (const [text, locale, value] of typed)
  test(`"${text}" typed by a reader of ${locale} is ${value}`, () => assert.equal(readNumber(text, locale), value));

test("every amount this page writes can be read back", () => {
  for (const code of ["USD", "KWD", "JPY", "CAD", "EUR"])
    assert.equal(readNumber(money(-123456, code), "en-US"), -123456 / 10 ** decimals(code), code);
});
test("a plain number has no groups and no exponent", () => {
  assert.equal(plain(0.0000571026), "0.0000571026");
  assert.equal(plain(16374.3), "16374.3");
});

test("minor units", () => {
  assert.equal(toMinor(12.5, "JPY"), null);
  assert.equal(toMinor(1.234, "KWD"), 1234);
  assert.equal(toMinor(1.15, "USD"), 115);
  assert.equal(toMinor(1234567.89, "USD"), 123456789);
  assert.equal(toMinor(1.005, "USD"), null);
});
test("a field shows what was typed, tidied", () => {
  assert.equal(inField(50000), "50,000");
  assert.equal(inField(12.5), "12.5");
  assert.equal(amountInField(12900, "USD"), "129");
  assert.equal(amountInField(12950, "USD"), "129.50");
  assert.equal(amountInField(500, "JPY"), "500");
});
