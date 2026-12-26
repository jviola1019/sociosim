import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import type { Preferences, Report } from "./api.gen.ts";
import { type Row, figureRows, toCsv } from "./export.ts";
import { basis } from "./model.ts";

const stored = (): Report => JSON.parse(readFileSync(new URL("../../tests/data/trail_report.json", import.meta.url), "utf-8"));
const EURO: Preferences = {
  new_currency: "USD", also_show: "EUR", theme: "system", motion: "system",
  rates: { "USD/EUR": { value: "0.92", as_of: "2026-12-24", source: "ECB" } },
};
const row = (rows: Row[], figure: string, unit?: string): Row => {
  const found = rows.filter((r) => r[0] === figure && (!unit || r[2] === unit));
  assert.equal(found.length, 1, `${figure}: ${found.length} rows`);
  return found[0] as Row;
};
const cents = (cell: string | number | null | undefined) => Math.round(Number(cell) * 100);

test("text cannot become a formula", () => {
  assert.equal(toCsv([["=1+1", -5, 'a "b", c']]), `"'=1+1",-5,"a ""b"", c"\r\n`);
  for (const start of ["=", "+", "-", "@", "\t", "\r", "\n"]) assert.equal(toCsv([[`${start}x`]]), `"'${start}x"\r\n`);
  assert.equal(toCsv([["a-b", "", null, 0, 0.5]]), `"a-b","",,0,0.5\r\n`);
});

test("rows add up", () => {
  const rows = figureRows(stored());
  for (const part of [1, 3, 4]) {               // the value, at the low guesses, at the high ones
    const of = (figure: string) => cents(row(rows, figure)[part]);
    assert.equal(of("Sales value") - of("Product cost") - cents(row(rows, "Spent on ads")[1]), of("Left after product and ads"));
  }
  assert.ok(Math.abs(cents(row(rows, "Product cost")[1]) - 5400 * Number(row(rows, "Sales from ads")[1])) < 1);
});

test("each input is one row, with its guesses and where it comes from", () => {
  const rows = figureRows(stored());
  assert.deepEqual(rows[0], ["Figure", "Value", "Unit", "Low", "High", "Where it comes from"]);
  assert.deepEqual(row(rows, "Price").slice(1), [129, "USD", null, null, "Entered by you"]);
  const click = row(rows, "Views that get a click");
  assert.deepEqual(click.slice(1, 5), [0.76, "%", 0.38, 1.14]);
  assert.match(String(click[5]), /^Published study\. 0\.76% of views get a click\..+Low and high guesses for clicks/);
  assert.match(String(row(rows, "Market price for 1,000 views")[5]), /^Our assumption\. /);
  assert.ok(rows.every((r) => r.length === 6));
});

test("without a product cost nothing is made up", () => {
  const report = stored();
  for (const o of [report.plan.low, report.plan.expected, report.plan.high]) o.kept_minor = null;
  const names = figureRows(report).map((r) => r[0]);
  assert.ok(names.includes("Sales value") && !names.includes("Product cost") && !names.includes("Left after product and ads"));
});

test("a second currency doubles the amounts and gives the rate", () => {
  const rows = figureRows(stored(), { preferences: EURO });
  const [dollars, euros] = ["USD", "EUR"].map((unit) => row(rows, "Left after product and ads", unit));
  assert.equal(cents(euros?.[1]), Math.round(cents(dollars?.[1]) * 0.92));
  assert.equal(cents(euros?.[3]), Math.round(cents(dollars?.[3]) * 0.92));
  assert.deepEqual(row(rows, "EUR for 1 USD").slice(1), [0.92, "EUR", null, null, "European Central Bank, December 24, 2026"]);
  assert.equal(row(rows, "Clicks")[2], "");
  assert.ok(figureRows(stored()).every((r) => r[2] !== "EUR"));
});

test("several campaigns are told apart", () => {
  const report = stored(), [one] = report.campaigns;
  assert.ok(one);
  report.campaigns.push({ ...one, product: "Sock" });
  report.scenario.campaigns.push({ ...report.scenario.campaigns[0], product: 1 } as Report["scenario"]["campaigns"][number]);
  report.scenario.products.push({ name: "Sock", price_minor: 1500 } as Report["scenario"]["products"][number]);
  report.inputs.push({ path: "products.1.price_minor", label: "Price", value: 1500, unit: "money", source: "entered", note: "" });
  const rows = figureRows(report);
  for (const name of ["Ad views", "Ad views, Campaign 1", "Ad views, Campaign 2", "Price, Trail shoe", "Price, Sock"]) row(rows, name);
  assert.equal(row(rows, "Ad views")[1], 2 * one.views);
});

test("a guess is shown beside its input, not as another one", () => {
  const found = basis(stored()), click = found.find((b) => b.path === "campaigns.0.click_rate");
  assert.deepEqual([click?.low, click?.high, click?.notes.length], [0.0038, 0.0114, 2]);
  assert.ok(found.every((b) => !/_(low|high)$/.test(b.path)));
  assert.equal(found.length, stored().inputs.length - 4);
});

test("a name with a semicolon starts no formula where Excel splits at semicolons", () => {
  const text = toCsv([["Product name", "Shoe;=1+1; +2\n-3, -4", "", null, null, ""]]);
  assert.equal(text, `"Product name","Shoe;'=1+1; '+2\n'-3, -4","",,,""\r\n`);
});
