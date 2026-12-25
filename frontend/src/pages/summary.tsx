// Should I do this? The answer, 50 possible launches, and what would change them.
import { type ReactNode, useEffect, useLayoutEffect, useRef, useState } from "react";
import { get, told } from "../api.ts";
import type { CampaignReport, Launches, Move, Outcome, Report, Verdict, WhatIf } from "../api.gen.ts";
import { AsTable, LaunchLine, useOpening, usePlaying, useStill } from "../charts.tsx";
import { count, day, money, oneOf, percent, plain, range, rate, roughly, second } from "../format.ts";
import { ORDER } from "../launches.ts";
import { amount, salesOf } from "../model.ts";
import { Drawer, Picks, Title, Trouble, useStudio } from "../ui.tsx";
import type { ResultProps } from "./run.tsx";
import { back } from "./runs.tsx";

type Key = Move["lever"];
type Measure = Launches["measure"];
/** Which campaign, null for all of them, and what the levers are set to. */
interface Asked { campaign: number | null; set: Partial<Record<Key, number>> }

const LEVERS: Record<Key, string> = {
  click: "Views that get a click", buy: "Clicks that lead to a sale", price: "Price", cost: "Cost of one sale",
};

const SIGN_UPS: Record<string, string> = { sale: "sign-up", Sale: "Sign-up", buyer: "sign-up", bought: "signed up", Bought: "Signed up", buy: "sign up", Buy: "Sign up" };
/** The same text for a plan that wants sign-ups. */
export const wording = (report: Report) => (text: string): string =>
  (report.scenario.goal === "sign_ups" ? text.replace(/[Ss]ale|buyer|[Bb]ought|[Bb]uy/g, (word) => SIGN_UPS[word] ?? word) : text);

/** What came of it, in the figure that this plan is about. */
function outcome(measure: Measure, value: number | null, currency: string, about = false): string {
  const lead = about ? "About " : "", n = about ? roughly(value ?? 0) : value ?? 0;
  if (measure === "sales") return `${lead}${salesOf(n)} ${n === 1 ? "sale" : "sales"} from ads`;
  if (measure === "cost_per_sale") return value === null ? "No sales from ads" : `${lead}${amount(n, currency)} in ads for each sale`;
  return `${lead}${about ? amount(Math.abs(n), currency) : money(Math.abs(n), currency, 0)} ${n < 0 ? "short" : "left"} after product and ads`;
}
const of = (measure: Measure, o: Outcome): number | null =>
  ({ kept: o.kept_minor, sales: o.sales, cost_per_sale: o.cost_per_sale_minor })[measure];

/** One question at a time, always about where the levers are now. What is shown is always one whole answer. */
function useWhatIf(run: string, start: Asked) {
  const { say } = useStudio();
  const [now, setNow] = useState(start), [shown, setShown] = useState<{ asked: Asked; answer: WhatIf } | null>(null);
  const [problem, setProblem] = useState<unknown>();
  const wanted = useRef(start), last = useRef(shown), asking = useRef(false);
  const ask = async () => {
    if (asking.current) return;
    asking.current = true;
    for (let done: Asked | null = null; done !== wanted.current;) {
      const asked = done = wanted.current;
      const to = new URLSearchParams(asked.campaign === null ? {} : { campaign: String(asked.campaign) });
      for (const [key, value] of Object.entries(asked.set)) to.set(key, plain(value));
      try {
        last.current = { asked, answer: await get<WhatIf>(`/api/runs/${run}/what-if?${to}`) };
        setShown(last.current);
        setProblem(undefined);
      } catch (e) {
        if (wanted.current !== asked) continue;
        if (last.current) {
          say(`That change could not be worked out. ${told(e)}`);
          setNow(done = wanted.current = last.current.asked);
        } else setProblem(e);
      }
    }
    asking.current = false;
  };
  const change = (next: Asked) => { wanted.current = next; setNow(next); void ask(); };
  useEffect(() => { void ask(); }, []);
  return { now, shown, problem, wanted, change, again: () => void ask() };
}

export function Summary({ run, report, actions, edit }: ResultProps) {
  const { scenario: s } = report, { currency } = s, several = report.campaigns.length > 1;
  const { now, shown, problem, wanted, change, again } = useWhatIf(run.id, { campaign: several ? null : 0, set: {} });
  const { at, play, stop } = usePlaying(), opening = useOpening("summary"), w = wording(report);
  const [letGo, setLetGo] = useState<Asked | null>(null);         // read out once its answer is here
  if (problem !== undefined) return <Trouble title="The possible launches didn't load" problem={problem} again={again} />;
  if (!shown) return null;

  const { asked: { campaign }, answer: { verdict, launches, moves } } = shown;
  const one = campaign === null ? undefined : report.campaigns[campaign];
  const measure = launches?.measure ?? "kept", people = s.goal === "known";
  const k = at === null ? null : ORDER[at] ?? 0, playing = k === null ? undefined : launches?.shown[k];
  const main = w(outcome(measure, of(measure, verdict.expected), currency, true));
  const heading = !launches ? "The ads did not run"
    : playing ? w(outcome(measure, playing.value, currency))
      : people ? `About ${count(roughly(one?.saw ?? report.saw))} people saw an ad` : main;
  const costless = s.campaigns.map((c) => c.product ?? 0).filter((_, i) => campaign === null || i === campaign)
    .find((p) => s.products[p]?.unit_cost_minor == null);
  const enterCost = () => edit(`products.${costless ?? 0}.unit_cost_minor`);
  const go = (next: Asked, done = true) => { stop(); change(next); setLetGo(done ? next : null); };

  return (
    <div className={opening ? "result drop" : "result"}>
      <div className="lead">
        <Title name={`Summary, ${run.name}`}>{heading}</Title>
        {!launches ? <NotRun report={report} campaign={campaign} edit={edit} /> : playing ? (
          <p className="lede">Launch {(at ?? 0) + 1} of {ORDER.length}: <b>{percent(playing.click_rate, 2)} of views click, {percent(playing.purchase_rate, 1)} of those {w("buy")}, {salesOf(playing.sales)} {w("sales")}.</b></p>
        ) : (
          <p className="lede">
            {people && `${main}. `}
            {verdict.tone === "unknown" ? <button className="link" type="button" onClick={enterCost}>{verdict.text}</button> : verdict.text}.{" "}
            {launches.text && <b>{launches.text}.</b>}
          </p>
        )}
        {actions}
      </div>
      <p className="sr" role="status">{letGo === shown.asked && [heading, launches?.text].filter(Boolean).map((x) => `${x}. `)}</p>
      {several && (
        <Picks legend="Show" value={String(now.campaign ?? "all")} onChange={(v) => go({ campaign: v === "all" ? null : Number(v), set: {} })}
          options={[["all", "All ads"], ...report.campaigns.map((c, i) => [String(i), `Campaign ${i + 1}, ${c.product}`] as const)]} />
      )}
      {launches && <>
        <Figures report={report} one={one} campaign={campaign} set={shown.asked.set} verdict={verdict} enterCost={enterCost} />
        <section className="launches" aria-labelledby="possible">
          <div className="side">
            <h2 id="possible">50 possible launches</h2>
            <p>Each dot is 1 of 50 equally likely results. We assume each real rate lands between your low and high guess half of the time. The dots follow from your guesses. They are not a forecast.</p>
            <button className="btn" type="button" onClick={at === null ? play : stop}>{at === null ? "Play them one by one" : "Show all 50"}</button>
          </div>
          <div>
            <LaunchLine data={[launches]} currency={currency} target={s.target_cost_minor ?? undefined} playing={k}
              label={`50 possible launches. ${launches.low !== null && launches.high !== null ? `8 in 10 land between ${[launches.low, launches.high].map((v) => (measure === "sales" ? salesOf(v) : money(v, currency, 0))).join(" and ")}. ` : ""}${launches.text && `${launches.text}.`}`} />
            <LaunchTable launches={launches} currency={currency} w={w} />
          </div>
          {campaign !== null && one
            ? <Levers report={report} campaign={campaign} plan={one.verdict} now={now} verdict={verdict} w={w}
                move={(set) => go({ campaign, set }, false)} letGo={() => setLetGo(wanted.current)} reset={() => go({ campaign, set: {} })} />
            : <p className="note levers">Choose one of your ads to change its rates, price or cost.</p>}
        </section>
        <div className="steer">
          {moves.length > 0 && <Moves moves={moves} measure={measure} now={of(measure, verdict.expected) ?? 0} currency={currency} w={w} />}
          <Risks run={run.id} report={report} campaign={campaign} w={w} />
        </div>
      </>}
    </div>
  );
}

/* ---- The five figures ---- */

function Figures({ report, one, campaign, set, verdict: { low, expected, high, needed_return }, enterCost }: {
  report: Report;
  one: CampaignReport | undefined;
  campaign: number | null;
  set: Asked["set"];
  verdict: Verdict;
  enterCost: () => void;
}) {
  const { preferences: p } = useStudio(), { scenario: s, campaigns } = report, { currency } = s, w = wording(report);
  const [asked, setAsked] = useState(0), [open, setOpen] = useState(false);
  const add = (pick: (c: CampaignReport) => number) => (one ? [one] : campaigns).reduce((sum, c) => sum + pick(c), 0);
  const whole = (minor: number) => money(minor, currency, 0);
  const spend = add((c) => c.spend_minor), views = count(add((c) => c.views)), saw = one?.saw ?? report.saw;
  const product = s.products[s.campaigns[campaign ?? 0]?.product ?? 0];
  const price = set.price ?? product?.price_minor ?? 0, cost = set.cost ?? product?.unit_cost_minor ?? 0;
  const ours = report.inputs.some((i) => i.path.endsWith(".market_cpm_minor") && i.path.startsWith(`campaigns.${campaign ?? ""}`) && i.source !== "entered");
  const between = ["The range", "Both rates at your low guess, then both at your high guess"];
  const figures: { name: string; value: string; second?: string | null; small: string; means: string; rows: string[][] }[] = [
    {
      name: "Spent on ads", value: whole(spend), second: second(spend, currency, p, 0),
      small: `of a ${amount(add((c) => c.budget_minor), currency)} budget`,
      means: "What the ad views cost.",
      rows: [["How", one?.price_per_thousand_minor ? `${views} views at ${money(one.price_per_thousand_minor, currency)} for each 1,000` : `${views} views in all`],
        ["Comes from", `The simulation, from your budget and ${ours ? "our assumption for the market price" : "your market price"}`]],
    }, {
      name: "People who saw an ad", value: count(saw),
      small: one ? `of ${count(one.match)} who match your choices` : `of ${count(s.audience.people)} in your audience`,
      means: "How many people saw an ad at least once.",
      rows: [["How", `${count(saw / report.people_each)} of ${count(report.simulated_people)} simulated people, each standing for about ${count(report.people_each)}`],
        ...(one ? [["Not counted", `${count(one.kept_ad_free)} kept ad-free to compare, and ${count(one.never_came_across)} who never came across it`]] : []),
        ["Comes from", "The simulation"]],
    }, {
      name: "Sales from ads", value: salesOf(expected.sales), small: range(low.sales, high.sales, salesOf),
      means: "Sales that would not have happened without the ads. Your normal sales are not included.",
      rows: [["How", `${views} views, ${count(expected.clicks)} clicks, and ${rate(roughly(expected.purchase_rate))} of clicks buy`], between,
        ["Comes from", "The simulation adds up each person's chance to click and buy"]],
    }, {
      name: `${report.scenario.goal === "sign_ups" ? "Value of sales" : "Sales"} for each ${oneOf(currency)} spent`,
      value: back(expected.return_on_spend ?? 0, currency), small: range(low.return_on_spend ?? 0, high.return_on_spend ?? 0, (n) => back(n, currency)),
      means: "Sales value from ads divided by what the ads cost. Marketers call it return on ad spend.",
      rows: [["How", `${whole(expected.sales_value_minor)} divided by ${whole(spend)}`],
        ...(needed_return ? [["Worth knowing", `You need ${back(needed_return, currency)} or more to cover the product and the ads`]] : []), between],
    }, {
      name: "Left after product and ads", value: expected.kept_minor === null ? "" : whole(expected.kept_minor),
      second: expected.kept_minor === null ? null : second(expected.kept_minor, currency, p, 0),
      small: low.kept_minor === null || high.kept_minor === null ? "" : range(low.kept_minor, high.kept_minor, whole),
      means: "What the extra sales earn once the product and the ads are paid for.",
      rows: [["How", one ? `${salesOf(expected.sales)} sales, ${amount(price - cost, currency)} kept from each, less ${whole(spend)} of ads` : "All your ads together. Choose one of them to see its sums"],
        ["Not taken off yet", "Returns, card fees, shipping and running costs"], between],
    }];
  const about = figures[asked], used = p.also_show && p.rates[`${currency}/${p.also_show}`];
  return (
    <>
      <dl className="figures">
        {figures.map((f, i) => (
          <div key={f.name}>
            <dt>{w(f.name)}</dt>
            <dd>
              {f.value ? <button className="why" type="button" aria-haspopup="dialog" aria-label={`${w(f.name)}: ${f.value}. What is this?`}
                onClick={() => { setAsked(i); setOpen(true); }}><b>{f.value}</b></button>
                : <button className="link" type="button" onClick={enterCost}>{w("Needs what one sale costs you")}</button>}
              {f.second && <small>{f.second}</small>}
              {f.small && <small>{f.small}</small>}
            </dd>
          </div>
        ))}
      </dl>
      <p className="note under">
        The small figures under the last {expected.kept_minor === null ? "two" : "three"} are for both rates at your low guess, and both at your high guess.
        {used && ` Amounts in ${p.also_show} use 1 ${currency} = ${plain(Number(used.value))} ${p.also_show}. ${used.source === "ECB" ? `European Central Bank, ${day(used.as_of ?? "")}` : "Typed in by you"}.`}
      </p>
      <Drawer title={w(about?.name ?? "")} open={open} onClose={() => setOpen(false)}>
        <p>{w(about?.means ?? "")}</p>
        <dl className="how">{about?.rows.map(([name = "", text = ""]) => <div key={name}><dt>{name}</dt><dd>{w(text)}</dd></div>)}</dl>
      </Drawer>
    </>
  );
}

const LaunchTable = ({ launches, currency, w }: { launches: Launches; currency: string; w: (text: string) => string }) => (
  <AsTable label="50 possible launches">
    <table>
      <thead>
        <tr>
          <th scope="col">Launch</th><th scope="col">{LEVERS.click}</th><th scope="col">{w(LEVERS.buy)}</th><th scope="col">{w("Sales")}</th>
          {launches.measure !== "sales" && <th scope="col">{launches.measure === "kept" ? "Left after product and ads" : w("Ads for each sale")}</th>}
        </tr>
      </thead>
      <tbody>
        {launches.shown.map((x, i) => (
          <tr key={i}>
            <th scope="row">{i + 1}</th><td>{percent(x.click_rate, 2)}</td><td>{percent(x.purchase_rate, 1)}</td><td>{count(x.sales)}</td>
            {launches.measure !== "sales" && <td>{x.value === null ? w("No sale") : money(x.value, currency, launches.measure === "kept" ? 0 : undefined)}</td>}
          </tr>
        ))}
      </tbody>
    </table>
  </AsTable>
);

/* ---- The levers ---- */

/** A slider in whole steps, with the plan's own value exactly on one of them. */
interface Lever { key: Key; from: number; to: number; at: (step: number) => number; of: (value: number) => number; write: (value: number) => string; part?: [number, number] }

const stepFor = (size: number) => 10 ** Math.floor(Math.log10(size / 50));

function rateLever(key: Key, low: number, plan: number, high: number): Lever {
  const most = Math.min(1, 1.75 * high) || 0.01, step = stepFor(most), to = Math.floor(most / step + 1e-9), home = Math.round(plan / step);
  const digits = Math.max(0, -Math.round(Math.log10(step)) - 2);
  return {
    key, from: 0, to, at: (n) => (n === home ? plan : n * step), of: (v) => Math.round(v / step),
    write: (v) => percent(v, digits), part: [low / step / to, Math.min(high / step / to, 1)],
  };
}

function moneyLever(key: Key, plan: number, currency: string): Lever {
  const step = Math.max(1, stepFor(plan)), half = Math.floor(plan / 2 / step);
  return { key, from: -half, to: half, at: (n) => plan + n * step, of: (v) => Math.round((v - plan) / step), write: (v) => amount(v, currency) };
}

function Levers({ report, campaign, plan, now, verdict, w, move, letGo, reset }: {
  report: Report;
  campaign: number;
  plan: Verdict;                  // as the run ended, before any lever moved
  now: Asked;
  verdict: Verdict;
  w: (text: string) => string;
  move: (set: Asked["set"]) => void;
  letGo: () => void;
  reset: () => void;
}) {
  const { scenario: s } = report, product = s.products[s.campaigns[campaign]?.product ?? 0], box = useRef<HTMLFieldSetElement>(null);
  const price = product?.price_minor ?? 0, cost = product?.unit_cost_minor, off = !plan.expected.click_rate;
  const { low, expected, high } = plan, set = now.campaign === campaign ? now.set : {};
  const levers = [
    rateLever("click", low.click_rate, expected.click_rate, high.click_rate),
    rateLever("buy", low.purchase_rate, expected.purchase_rate, high.purchase_rate),
    moneyLever("price", price, s.currency),
    ...(cost ? [moneyLever("cost", cost, s.currency)] : []),
  ];
  const own: Record<Key, number> = { click: expected.click_rate, buy: expected.purchase_rate, price, cost: cost ?? 0 };
  // React hears every move of a slider; the browser's own "change" comes when it is let go.
  const done = useRef(letGo);
  done.current = letGo;
  useEffect(() => {
    const heard = () => done.current(), all = box.current;
    all?.addEventListener("change", heard);
    return () => all?.removeEventListener("change", heard);
  }, []);
  const even = verdict.break_even_purchase_rate;
  const pays = s.worth_it_if === "target" || cost == null || off ? ""
    : verdict.needed_return === null ? "At this price the ads can't pay for themselves."
      : even === null ? "" : even > 1 ? "At this price and click rate the ads can't pay for themselves."
        : w(`The ads pay for themselves once ${percent(even, 1)} of clicks buy.`);
  return (
    <fieldset className="levers" ref={box} disabled={off}>
      <legend>Move what you are unsure about</legend>
      <div className="levs">
        {levers.map((l) => {
          const value = set[l.key] ?? own[l.key], id = `lever-${l.key}`;
          return (
            <div className="lev" key={l.key}>
              <label htmlFor={id}>{w(LEVERS[l.key])}</label>
              <output htmlFor={id}>{l.write(value)}</output>
              <div className="rail">
                {l.part && <i style={{ left: `${l.part[0] * 100}%`, right: `${100 - l.part[1] * 100}%` }} />}
                <input id={id} type="range" min={l.from} max={l.to} step="1" value={l.of(value)} aria-valuetext={l.write(value)}
                  disabled={(l.key === "buy" && !own.buy) || undefined}
                  onChange={(e) => move({ ...set, [l.key]: l.at(Number(e.target.value)) })} />
              </div>
            </div>
          );
        })}
      </div>
      <p className="note">
        {off ? "With a click rate of 0 there is nothing to work out here. Edit the plan to try another one." : <>
          The colored part runs from your low to your high guess. {pays}{" "}
          <button className="link" type="button" onClick={reset}>Back to your plan</button>
        </>}
      </p>
    </fieldset>
  );
}

/* ---- What moves the result most ---- */

function Moves({ moves, measure, now, currency, w }: {
  moves: Move[];
  measure: Measure;
  now: number;
  currency: string;
  w: (text: string) => string;
}) {
  const body = useRef<HTMLTableSectionElement>(null), was = useRef({ order: "", tops: new Map<string, number>() }), still = useStill();
  // Rows that change places travel there, unless the keyboard moved them.
  useLayoutEffect(() => {
    const rows = [...(body.current?.rows ?? [])], order = moves.map((m) => m.lever).join(), { tops } = was.current;
    if (was.current.order && was.current.order !== order && !still && !document.documentElement.classList.contains("instant"))
      for (const row of rows) {
        const by = (tops.get(row.id) ?? row.offsetTop) - row.offsetTop;
        if (by) row.animate([{ transform: `translateY(${by}px)` }, { transform: "none" }], { duration: 260, easing: "cubic-bezier(.77,0,.175,1)" });
      }
    was.current = { order, tops: new Map(rows.map((row) => [row.id, row.offsetTop])) };
  });
  const ends = [now, ...moves.flatMap((m) => [m.lower, m.higher])], from = Math.min(...ends), size = Math.max(...ends) - from || 1;
  const place = (v: number) => (v - from) / size;
  const bar = (v: number) => ({ transform: `translateX(${Math.min(place(v), place(now)) * 100}%) scaleX(${Math.abs(place(v) - place(now))})` });
  const write = (v: number) => (measure === "sales" ? salesOf(v) : measure === "kept" ? money(v, currency, 0) : money(v, currency));
  return (
    <section className="moves" aria-labelledby="moves">
      <h2 id="moves">What moves the result most</h2>
      <table aria-labelledby="moves">
        <thead>
          <tr>
            <th scope="col">If this alone changes by a fifth</th><th scope="col" className="tor"><span className="sr">Range</span></th>
            <th scope="col"><i className="low" />A fifth lower</th><th scope="col"><i />A fifth higher</th>
          </tr>
        </thead>
        <tbody ref={body}>
          {moves.map((m) => (
            <tr key={m.lever} id={`move-${m.lever}`}>
              <th scope="row">{w(LEVERS[m.lever])}</th>
              <td className="tor"><div><i className="low" style={bar(m.lower)} /><i style={bar(m.higher)} /><u style={{ left: `${place(now) * 100}%` }} /></div></td>
              <td>{write(m.lower)}</td><td>{write(m.higher)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="note">A new budget or audience changes who sees the ads, so that needs another run. {w("Price does not change how many people buy here.")}</p>
    </section>
  );
}

/* ---- Before you spend ---- */

function Risks({ run, report, campaign, w }: { run: string; report: Report; campaign: number | null; w: (text: string) => string }) {
  const { scenario: { currency }, campaigns, inputs, weeks, weeks_simulated } = report;
  const chosen = campaign === null ? campaigns : campaigns.filter((_, i) => i === campaign), one = campaign === null ? undefined : chosen[0];
  const spend = chosen.reduce((sum, c) => sum + c.spend_minor, 0), budget = chosen.reduce((sum, c) => sum + c.budget_minor, 0);
  const notes = (field: string) => [...new Set(inputs.filter((i) => i.source !== "entered" && i.path.endsWith(`.${field}`)
    && (campaign === null || i.path.startsWith(`campaigns.${campaign}.`))).map((i) => i.note))].join(" ");
  const risks: [string, ReactNode][] = [];
  campaigns.forEach((c, i) => { if (campaign === null && c.why_no_views) risks.push([`Campaign ${i + 1} did not run`, "Its figures are all 0. Choose it above to see why."]); });
  for (const [field, name] of [["click_rate", "click rate"], ["purchase_rate", "purchase rate"]] as const) {
    const note = notes(field);
    if (note) risks.push([`Nobody entered the ${name}`, w(note)]);
  }
  if (one?.top_fifth_share && one.top_fifth_share > 0.5) risks.push(["A few people saw most of the ads",
    <>The top fifth got {percent(one.top_fifth_share)} of the views. One person saw {count(one.most_seen)}. <a href={`#/runs/${run}/marketing`}>See the spread</a></>]);
  if (one && !one.ad_free.can_tell) risks.push(["The comparison with ad-free people can't tell yet",
    <>{w("With so few buyers")}, the difference between the two groups could be chance. <a href={`#/runs/${run}/marketing`}>Plan a real test</a></>]);
  if (spend < 0.95 * budget) risks.push([`Only ${percent(spend / budget)} of the budget was spent`,
    `${money(spend, currency, 0)} of ${amount(budget, currency)}. The audience was too small for more ads at your daily limit, or others paid more.`]);
  if (weeks > weeks_simulated) risks.push([`Only the first ${weeks_simulated} of ${weeks} weeks were simulated`,
    "The rest is scaled up from them, as if people never tired of the ads."]);
  if (!risks.length) return null;
  return (
    <section aria-labelledby="risks">
      <h2 id="risks">Before you spend</h2>
      <ul className="risks">{risks.map(([name, text]) => <li key={name}><b>{name}</b><span>{text}</span></li>)}</ul>
    </section>
  );
}

/* ---- No ads at all ---- */

const WHY: Record<NonNullable<CampaignReport["why_no_views"]>, [why: string, fix: string, field: string]> = {
  "no budget": ["There was no money to spend.", "Enter a budget", "budget_minor"],
  "budget below the price of one view": ["The budget is less than one view costs.", "Raise the budget", "budget_minor"],
  "highest price below the market": ["The most you pay for 1,000 views is below the market price, so other ads were shown instead.", "Change the most you pay", "max_cpm_minor"],
  "too few simulated people for a budget this small": ["Each simulated person stands for many real ones, and your budget is too small to reach even one of them.", "Choose more simulated people", "run.simulated_people"],
  "no simulated person matches": ["Nobody in the simulation matches the ages and interests you chose.", "Widen your audience", "audience.ages"],
  "everyone who matches is kept ad-free": ["Few simulated people match your choices, and all of them were kept ad-free to compare.", "Widen your audience", "audience.ages"],
  "ads to these people are not allowed": ["The rules in this place do not allow these ads for the people you chose.", "Change your audience", "audience.ages"],
  "outbid by other ads": ["Other advertisers paid more every time.", "Change the most you pay", "max_cpm_minor"],
};

export function NotRun({ report, campaign, edit }: { report: Report; campaign: number | null; edit: (field: string) => void }) {
  const all = report.campaigns.flatMap((c, i) => (c.why_no_views && (campaign === null || i === campaign) ? [{ why: WHY[c.why_no_views], i }] : []));
  return (
    <div className="lede not-run">
      {all.map(({ why: [why, fix, field], i }) => (
        <p key={i}>
          {all.length > 1 && `Campaign ${i + 1}: `}{why}{" "}
          <button className="link" type="button" onClick={() => edit(field.includes(".") ? field : `campaigns.${i}.${field}`)}>{fix}</button>
        </p>
      ))}
    </div>
  );
}
