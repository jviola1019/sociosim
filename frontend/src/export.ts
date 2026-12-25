// The figures of a run as a spreadsheet.
import type { CampaignReport, ControlInfo, Input, Outcome, Preferences, Report, RunDetail, Verdict } from "./api.gen.ts";
import { day, decimals, oneOf } from "./format.ts";
import { basis, basisInWords } from "./model.ts";

type Cell = string | number | null;
/** Figure, Value, Unit, Low, High, Where it comes from */
export type Row = [figure: string, value: Cell, unit: string, low: Cell, high: Cell, from: string];

/** A spreadsheet runs text that starts like this as a formula. A quote mark in front stops that. */
const START = /^(?=\s*[=+\-@]|[\t\r\n])/, AFTER = /([;\t\r\n]\s*)(?=[=+\-@])/g;     // some Excels also split at ";"
// shortcut: columns are split at commas, which Excel shows as one column where it expects ";". Write .xlsx if people there ask.
const cell = (c: Cell) => (typeof c === "string" ? `"${c.replace(AFTER, "$1'").replace(START, "'").replaceAll('"', '""')}"` : c ?? "");

/** Text in quotes, numbers without, as RFC 4180 has it. */
export const toCsv = (rows: Cell[][]): string => rows.map((r) => `${r.map(cell).join(",")}\r\n`).join("");

export const SOURCES: Record<Input["source"], string> = { entered: "Entered by you", study: "Published study", assumption: "Our assumption" };

/** Where the rate for the reader's other currency is from. */
export const rateFrom = ({ source, as_of }: Preferences["rates"][string]): string =>
  (source === "ECB" ? `European Central Bank, ${day(as_of ?? "")}` : "Typed in by you");

const tidy = (n: number) => Number(n.toPrecision(12));          // 0.0076 * 100 is 0.7599999999999999

export function figureRows(report: Report, { run, controls = [], preferences: p, w = (text) => text }: {
  run?: RunDetail;
  controls?: ControlInfo[];
  preferences?: Preferences;
  w?: (text: string) => string;           // sales, or sign-ups
} = {}): Row[] {
  const { scenario: s, campaigns } = report, { currency } = s, several = campaigns.length > 1;
  const other = p?.also_show ?? "", rate = p?.rates[`${currency}/${other}`];
  const rows: Row[] = [];
  const add = (figure: string, value: Cell, unit: string, from: string, low: Cell = null, high: Cell = null) => { rows.push([w(figure), value, unit, low, high, w(from)]); };
  /** In whole units, not cents; and again in the other currency. */
  const money = (figure: string, minor: number, from: string, low: number | null = null, high: number | null = null) => {
    const ways = [[currency, 1], ...(rate ? [[other, Number(rate.value)] as const] : [])] as const;
    for (const [unit, times] of ways) {
      const write = (n: number | null) => (n === null ? null : Number(((n / 10 ** decimals(currency)) * times).toFixed(decimals(unit))));
      add(figure, write(minor), unit, from, write(low), write(high));
    }
  };
  const sum = (pick: (c: CampaignReport) => number) => campaigns.reduce((all, c) => all + pick(c), 0);

  const SIMULATED = "The simulation", RATES = "The simulation, with the click and purchase rates below";
  const result = ({ low, expected, high }: Verdict, spend: number, views: number, saw: number, whose = "") => {
    const three = (figure: string, of: (o: Outcome) => number | null, from: string, put: typeof money | typeof add) => {
      const [value, a, b] = [expected, low, high].map(of);
      if (value == null) return;
      if (put === money) money(figure + whose, value, from, a, b); else add(figure + whose, value, "", from, a, b);
    };
    money(`Spent on ads${whose}`, spend, SIMULATED);
    add(`Ad views${whose}`, views, "", SIMULATED);
    add(`People who saw an ad${whose}`, Math.round(saw), "people", SIMULATED);
    three("Clicks", (o) => o.clicks, RATES, add);
    three("Sales from ads", (o) => o.sales, RATES, add);
    three("Sales value", (o) => o.sales_value_minor, "Sales from ads times the price", money);
    three("Product cost", (o) => (o.kept_minor === null ? null : o.sales_value_minor - spend - o.kept_minor), "Sales from ads times the cost of one sale", money);
    three("Left after product and ads", (o) => o.kept_minor, "Sales value less product cost and ads", money);
    three(`${s.goal === "sign_ups" ? "Value of sales" : "Sales"} for each ${oneOf(currency)} spent`, (o) => o.return_on_spend, "Sales value divided by what the ads cost", add);
    three("Ads for each sale", (o) => o.cost_per_sale_minor, "What the ads cost divided by sales from ads", money);
  };

  add("Plan", run?.name ?? s.name, "", "");
  add("Simulated people", report.simulated_people, "people", "Entered by you, or our starting value");
  if (run?.headline) add("Random seed", run.headline.random_seed, "", "Entered by you, or our starting value");
  if (rate) add(`${other} for 1 ${currency}`, Number(rate.value), other, rateFrom(rate));
  result(report.plan, sum((c) => c.spend_minor), sum((c) => c.views), report.saw);
  campaigns.forEach((c, i) => {
    const whose = several ? `, Campaign ${i + 1}` : "";
    if (several) result(c.verdict, c.spend_minor, c.views, c.saw, whose);
    add(`Ads the middle person saw${whose}`, c.median_seen, "ads", SIMULATED);
    add(`Most ads one person saw${whose}`, c.most_seen, "ads", SIMULATED);
    if (c.top_fifth_share !== null) add(`Views that went to the top fifth of people${whose}`, tidy(c.top_fifth_share * 100), "%", SIMULATED);
  });

  for (const b of basis(report)) {
    const from = [SOURCES[b.source] + (b.notes.length ? "." : ""), ...b.notes].join(" "), number = typeof b.value === "number";
    const guess = (v: Input["value"] | undefined) => (typeof v === "number" ? tidy(v * 100) : null);
    if (b.unit === "money" && number) money(b.label, b.value as number, from);
    else if (b.unit.startsWith("%") && number) add(b.label, guess(b.value), b.unit, from, guess(b.low), guess(b.high));
    else if (number && !b.path.endsWith(".product")) add(b.label, b.value as number, b.unit, from);
    else add(b.label, basisInWords(b, b.value, s, controls), b.unit, from);
  }
  return [["Figure", "Value", "Unit", "Low", "High", "Where it comes from"], ...rows];
}
