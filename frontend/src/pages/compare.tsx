// Two runs side by side: what was chosen differently, and what came of it.
import type { ReactNode } from "react";
import { get } from "../api.ts";
import type { Headline, Report, RunDetail } from "../api.gen.ts";
import { count, currencyName, moment, money, oneOf, percent } from "../format.ts";
import { type PlanFile, SPREAD, differences, filledIn, gapOf, plannedSpend, sameResult, salesOf } from "../model.ts";
import { Icon, Title, Trouble, useAnswer, useStudio } from "../ui.tsx";
import { back } from "./runs.tsx";

interface Side { name: string; id: string; file: PlanFile; report: Report; headline: Headline }

export function Compare({ a, b }: { a: string; b: string }) {
  const { controls } = useStudio().controls;
  const { answer, problem, again } = useAnswer(() => Promise.all([a, b].map((id) => get<RunDetail>(`/api/runs/${id}`))));
  if (problem !== undefined) return <Trouble title="These runs didn't open" problem={problem} again={again} />;
  if (!answer) return null;

  const runs = [...answer].sort((x, y) => x.created_at - y.created_at), alike = runs[0]?.name === runs[1]?.name;
  const [first, second] = runs.flatMap(({ id, name, created_at, plan, report, headline }): Side[] => (plan && report && headline ? [{
    id, report, headline, file: filledIn(plan, controls, report.inputs),
    name: alike ? `${name} (${moment(created_at, "medium")})` : name,
  }] : []));
  if (!first || !second) return (
    <>
      <Title name="These two can't be compared" />
      <p className="lede">One of them was saved before SocioSim kept plans, so it can only be read.</p>
      <p><a href="#/">Back to runs</a></p>
    </>
  );
  const different = differences(first.file, second.file, controls);
  const reseeded = first.headline.random_seed !== second.headline.random_seed;
  return (
    <>
      <p className="up"><a href="#/">Back to runs</a></p>
      <Finding a={first} b={second} />
      <section aria-labelledby="different">
        <h2 id="different">What is different</h2>
        {different.length > 0 ? (
          <table className="cmp" aria-labelledby="different">
            <thead><tr><th scope="col">Setting</th><Names a={first} b={second} /></tr></thead>
            <tbody>{different.map((d, i) => <tr key={i}><th scope="row">{d.label}</th><td>{d.a}</td><td>{d.b}</td></tr>)}</tbody>
          </table>
        ) : <p>{reseeded ? "Only the random seed. The gaps below are chance." : "Nothing. These are two runs of the same plan."}</p>}
      </section>
      <section aria-labelledby="happened">
        <h2 id="happened">What happened</h2>
        <Results a={first} b={second} />
        {first.headline.currency === second.headline.currency && plannedSpend(first.file) !== plannedSpend(second.file) && (
          <div className="caution">
            <p className="verdict"><Icon name="warn" /><span>Read the bigger budget as a best case</span></p>
            <p>SocioSim does not yet tire people of an ad over the weeks, so doubling a budget about doubles the sales. Real campaigns usually gain less from each extra {coin(first.headline.currency)}.</p>
          </div>
        )}
      </section>
    </>
  );
}

const coin = (currency: string) => (currency === "USD" ? "dollar" : currencyName(currency, 1));

const Names = ({ a, b }: { a: Side; b: Side }) => <>
  {[a, b].map((s) => <th scope="col" key={s.id}><a href={`#/runs/${s.id}/summary`}>{s.name}</a></th>)}
</>;

/** The answer first: which run gives more for each dollar, if it is not chance. */
function Finding({ a, b }: { a: Side; b: Side }) {
  const x = a.headline.return_on_spend, y = b.headline.return_on_spend, one = coin(a.headline.currency);
  if (a.headline.currency !== b.headline.currency) return (
    <>
      <Title name="Compare">Two currencies, so amounts are left out</Title>
      <p className="lede">{currencyName(a.headline.currency)} and {currencyName(b.headline.currency).replace(/^(?!US)./, (c) => c.toLowerCase())} can't be set side by side. To compare amounts, use one currency in both plans.</p>
    </>
  );
  if (x === null || y === null) return (
    <>
      <Title name="Compare">{a.name} and {b.name}, side by side</Title>
      <p className="lede">No ads were shown in {x === y ? "either run" : `${x === null ? a.name : b.name}`}, so there is no return to compare.</p>
    </>
  );
  const gap = gapOf(x, y), spread = percent(SPREAD);
  return sameResult(x, y) ? (
    <>
      <Title name="Compare">Each {one} brings back about the same in both</Title>
      <p className="lede">The gap is {percent(gap, 1)}. Eight runs of one plan with 300 people, changing only the random seed, differed by up to {spread}. So a gap this small may be chance.</p>
    </>
  ) : (
    <>
      <Title name="Compare">{(y > x ? b : a).name} brings back more for each {one}</Title>
      <p className="lede">{Number.isFinite(gap) ? `The gap is ${percent(gap)}, more than the ${spread} seen between eight runs of one plan.` : "The other brought back nothing."}</p>
    </>
  );
}

function Results({ a, b }: { a: Side; b: Side }) {
  const { currency } = a.headline, inMoney = currency === b.headline.currency;
  const minor = (n: number) => money(n, currency, 0);
  const most = (s: Side) => Math.max(0, ...s.report.campaigns.map((c) => c.most_seen));
  const line = (name: string, x: number | null, y: number | null, write: (n: number) => string, none = "") => (
    <tr>
      <th scope="row" className="name">{name}</th>
      {[x, y].map((n, i) => <td key={i}>{n === null ? none : write(n)}</td>)}
      <td>{x !== null && y !== null && change(x, y, write)}</td>
    </tr>
  );
  return (
    <Wide label="What happened, side by side">
      <table className="sheet cmp" aria-labelledby="happened">
        <thead><tr><th scope="col" className="name">Result</th><Names a={a} b={b} /><th scope="col">Change</th></tr></thead>
        <tbody>
          {inMoney && line("Spent", a.headline.spend_minor, b.headline.spend_minor, minor)}
          {line("Ad views", a.headline.views, b.headline.views, count)}
          {line("People who saw an ad", a.headline.saw, b.headline.saw, count)}
          {line("Most times one person saw the same ad", most(a), most(b), count)}
          {line("Sales from ads", a.headline.sales, b.headline.sales, salesOf)}
          {inMoney && <>
            {line(`Sales for each ${oneOf(currency)} spent`, a.headline.return_on_spend, b.headline.return_on_spend, (n) => back(n, currency), "No ads shown")}
            {line("Left after costs and ads", a.headline.kept_minor, b.headline.kept_minor, minor, "Cost not entered")}
          </>}
        </tbody>
      </table>
    </Wide>
  );
}

/** In percent, or as an amount where a percent would mean nothing. */
function change(x: number, y: number, write: (n: number) => string): string {
  if (x === y || (x > 0 && Math.abs(y / x - 1) < 0.005)) return "Same";
  const by = x > 0 && y >= 0 ? percent(Math.abs(y / x - 1)) : write(Math.abs(y - x));
  return `${y > x ? "+" : "−"}${by}`;
}

/** A table that scrolls sideways on a small screen, also by keyboard. */
export const Wide = ({ label, children }: { label: string; children: ReactNode }) => (
  <div className="scroll" tabIndex={0} role="region" aria-label={label}>{children}</div>
);
