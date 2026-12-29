// Two runs side by side: what was chosen differently, and what came of it.
import type { ReactNode } from "react";
import { get } from "../api.ts";
import type { Against, Headline, Launches, Report, RunDetail } from "../api.gen.ts";
import { AsTable, LaunchLine, useOpening, usePlaying } from "../charts.tsx";
import { count, currencyName, moment, money, oneOf, percent, roughly } from "../format.ts";
import { ORDER } from "../launches.ts";
import { type Difference, type PlanFile, amount, differences, filledIn, plannedSpend, salesOf } from "../model.ts";
import { Title, Trouble, Wide, useAnswer, useStudio } from "../ui.tsx";
import { back } from "./runs.tsx";
import { wording } from "./summary.tsx";

interface Side { name: string; id: string; file: PlanFile; report: Report; headline: Headline }

export function Compare({ a, b }: { a: string; b: string }) {
  const { controls } = useStudio().controls;
  const { answer, problem, again } = useAnswer(async () => {
    const runs = (await Promise.all([a, b].map((id) => get<RunDetail>(`/api/runs/${id}`)))).sort((x, y) => x.created_at - y.created_at);
    const [x, y] = runs, known = x?.headline && y?.headline && x.headline.currency === y.headline.currency;
    return { runs, against: known ? await get<Against | null>(`/api/runs/${x.id}/against/${y.id}`) : null };
  });
  if (problem !== undefined) return <Trouble title="These runs didn't open" problem={problem} again={again} />;
  if (!answer) return null;

  const { runs, against } = answer, alike = runs[0]?.name === runs[1]?.name;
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
  const all = differences(first.file, second.file, controls), different = all.filter((d) => !d.ad), ad = all.filter((d) => d.ad);
  const table = (rows: Difference[], id: string) => (
    <table className="cmp" aria-labelledby={id}>
      <thead><tr><th scope="col">Setting</th><Names a={first} b={second} /></tr></thead>
      <tbody>{rows.map((d, i) => <tr key={i}><th scope="row">{d.label}</th><td>{d.a}</td><td>{d.b}</td></tr>)}</tbody>
    </table>
  );
  const reseeded = first.headline.random_seed !== second.headline.random_seed;
  return (
    <>
      <p className="up"><a href="#/">Back to runs</a></p>
      <Finding a={first} b={second} against={against} oneplan={different.length === 0} />
      {against && <Pairs a={first} b={second} against={against} />}
      <section aria-labelledby="different">
        <h2 id="different">What is different</h2>
        {different.length > 0 ? table(different, "different")
          : <p>{reseeded ? "Only the random seed. The gaps below are chance." : ad.length ? "Nothing that changes a result." : "Nothing. These are two runs of the same plan."}</p>}
        {ad.length > 0 && <>
          <h3 id="ad">Ad</h3>
          <p className="note">These change the ad, not its results.</p>
          {table(ad, "ad")}
        </>}
      </section>
      <section aria-labelledby="happened">
        <h2 id="happened">What happened</h2>
        <Results a={first} b={second} against={against} />
      </section>
      {first.headline.currency === second.headline.currency && plannedSpend(first.file) !== plannedSpend(second.file) && (
        <section className="caution">
          <h2>Read the bigger budget as a best case</h2>
          <p>SocioSim does not yet tire people of an ad over the weeks, so doubling a budget about doubles the sales. Real campaigns usually gain less from each extra {coin(first.headline.currency)}.</p>
        </section>
      )}
    </>
  );
}

const coin = (currency: string) => (currency === "USD" ? "dollar" : currencyName(currency, 1));

const Names = ({ a, b }: { a: Side; b: Side }) => <>
  {[a, b].map((s) => <th scope="col" key={s.id}><a href={`#/runs/${s.id}/summary`}>{s.name}</a></th>)}
</>;

/** "sales" in the words of both plans. */
const words = (a: Side, b: Side) => (a.report.scenario.goal === b.report.scenario.goal ? wording(a.report) : (text: string) => text);

/** The answer first: which plan leaves more, and in how many of the same 50 launches. */
function Finding({ a, b, against: x, oneplan }: { a: Side; b: Side; against: Against | null; oneplan: boolean }) {
  const { currency } = a.headline;
  if (currency !== b.headline.currency) return (
    <Lead title="Two currencies, so amounts are left out">
      {currencyName(currency)} and {currencyName(b.headline.currency).replace(/^(?!US)./, (c) => c.toLowerCase())} can't be set side by side. To compare amounts, use one currency in both plans.
    </Lead>
  );
  if (!x) return (
    <Lead title={`${a.name} and ${b.name}, side by side`}>
      No ads were shown in {a.headline.views || b.headline.views ? (a.headline.views ? b.name : a.name) : "either run"}, so there is nothing to compare launch by launch.
    </Lead>
  );
  const w = words(a, b), kept = x.measure === "kept";
  if (x.same || oneplan) return (
    <Lead title={x.same ? w(kept ? "Both plans leave about the same" : "Both plans bring in about the same sales") : "Two runs of one plan, with only chance between them"}>
      {x.same ? "What they spend and what they bring in are close. " : ""}Eight runs of one plan with 300 people, changing only the random seed, differed by up to {percent(x.seed_spread)}.{x.same ? " So a gap this small may be chance." : ""}
    </Lead>
  );
  const second = x.b_better >= x.a_better, [more, less] = second ? [b, a] : [a, b];
  const [often, loss, other] = second ? [x.b_better, x.b_loss, x.a_loss] : [x.a_better, x.a_loss, x.b_loss];
  const about = (minor: number) => `about ${amount(roughly(minor), currency)}`;
  const costless = [a, b].filter((s) => s.headline.kept_minor === null).map((s) => s.name).join(" and ");
  return (
    <Lead title={w(`${more.name} ${kept ? "leaves more" : "brings in more sales"} in ${often} of 50 possible launches`)}>
      {!kept ? w(`What one sale costs is not entered for ${costless}, so this counts sales instead of money.`)
        : loss === null ? (other === null ? "Neither plan loses money in any possible launch." : `It never loses money in a possible launch. ${less.name} does, ${about(other)} on average when a launch goes wrong.`)
          : other === null ? `But it can lose money: ${about(loss)} on average when a launch goes wrong. ${less.name} never does.`
            : roughly(loss) === roughly(other) ? `When a launch goes wrong, both lose ${about(loss)} on average.`
              : `When a launch goes wrong, it also loses ${loss > other ? "more" : "less"}: ${about(loss)} on average, against ${amount(roughly(other), currency)}.`}
    </Lead>
  );
}

const Lead = ({ title, children }: { title: string; children: ReactNode }) => (
  <div className="lead"><Title name="Compare">{title}</Title><p className="lede">{children}</p></div>
);

/** The same 50 launches under each plan, one row of dots for each. */
function Pairs({ a, b, against: x }: { a: Side; b: Side; against: Against }) {
  const { at, play, stop } = usePlaying(1000), opening = useOpening("compare"), w = words(a, b);
  const { currency } = a.headline, kept = x.measure === "kept", k = at === null ? null : ORDER[at] ?? 0;
  const write = (v: number | null | undefined) => (kept ? money(v ?? 0, currency, 0) : `${salesOf(v ?? 0)} ${w("sales")}`);
  const says = (s: Side, l: Launches) => `${s.name}: ${kept ? l.text : `${salesOf(l.low ?? 0)} to ${salesOf(l.high ?? 0)} ${w("sales")} in 8 of 10 possible launches`}.`;
  return (
    <section className={opening ? "launches drop" : "launches"} aria-labelledby="pairs">
      <div className="side">
        <h2 id="pairs">The same 50 launches, under each plan</h2>
        <p className="pair-said">{k === null ? "Both plans meet the same luck, so each dot above has a partner below."
          : `Launch ${(at ?? 0) + 1} of 50: ${write(x.a.shown[k]?.value)} with ${a.name}, ${write(x.b.shown[k]?.value)} with ${b.name}.`}</p>
        <button className="btn" type="button" onClick={at === null ? play : stop}>{at === null ? "Play them one by one" : "Show all 50"}</button>
      </div>
      <div>
        <LaunchLine data={[x.a, x.b]} names={[a, b].map((s) => `${s.name}, ${money(s.headline.spend_minor, currency, 0)}`)}
          currency={currency} playing={k} label={`${says(a, x.a)} ${says(b, x.b)}`} />
        <AsTable label="The same 50 launches">
          <table aria-labelledby="pairs">
            <thead><tr><th scope="col">Launch</th>{[a, b].map((s) => <th scope="col" key={s.id}>{s.name}</th>)}</tr></thead>
            <tbody>{x.a.shown.map((l, i) => <tr key={i}><th scope="row">{i + 1}</th><td>{write(l.value)}</td><td>{write(x.b.shown[i]?.value)}</td></tr>)}</tbody>
          </table>
        </AsTable>
      </div>
    </section>
  );
}

function Results({ a, b, against }: { a: Side; b: Side; against: Against | null }) {
  const w = words(a, b), { currency } = a.headline, inMoney = currency === b.headline.currency;
  const minor = (n: number) => money(n, currency, 0);
  const most = (s: Side) => Math.max(0, ...s.report.campaigns.map((c) => c.most_seen));
  const line = (name: string, x: number | null, y: number | null, write: (n: number) => string, none = "") => (
    <tr>
      <th scope="row" className="name">{w(name)}</th>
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
            {line("Left after product and ads", a.headline.kept_minor, b.headline.kept_minor, minor, "Cost not entered")}
            {against?.measure === "kept" && (
              <tr><th scope="row" className="name">Launches that lose money</th><td>{against.a.failing} of 50</td><td>{against.b.failing} of 50</td><td /></tr>
            )}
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
