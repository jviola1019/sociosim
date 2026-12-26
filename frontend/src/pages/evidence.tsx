// How far can I trust this? Guesses against luck, what the figures rest on, and what a run can't tell.
import type { CSSProperties } from "react";
import { get } from "../api.ts";
import type { Evidence as Found, Launches, Report, RunDetail, RunRow, WhatIf } from "../api.gen.ts";
import { AsTable, LaunchLine, useOpening } from "../charts.tsx";
import { SOURCES } from "../export.ts";
import { clock, count, moment, money, percent, range } from "../format.ts";
import { doubt } from "../launches.ts";
import { type Basis, basis, basisInWords, minutesInWords, salesOf } from "../model.ts";
import { Block, More, Press, Title, Trouble, useAnswer, usePaper, useStudio } from "../ui.tsx";
import { useNames } from "./feed.tsx";
import type { ResultProps } from "./run.tsx";
import { NotRun, of, wording } from "./summary.tsx";

const ENOUGH = 3, FEW = 10;         // runs before luck can be told, and posts before a share can
const NUMBERS = ["No", "One", "Two"];

/** This run and the saved ones that differ from it only by their seed, each seed once. */
export function repeatsOf(run: RunDetail): RunRow[] {
  const seeds = new Set<number>();
  return [run, ...run.same_plan].filter(({ headline: h }) =>
    h && h.simulated_people === run.headline?.simulated_people && !seeds.has(h.random_seed) && seeds.add(h.random_seed));
}

export function Evidence({ run, report, actions, edit, another }: ResultProps) {
  const { answer, problem, again } = useAnswer(() => get<WhatIf>(`/api/runs/${run.id}/what-if${report.campaigns.length > 1 ? "" : "?campaign=0"}`));
  const opening = useOpening("evidence");
  if (problem !== undefined) return <Trouble title="The possible launches didn't load" problem={problem} again={again} />;
  if (!answer) return null;
  return (
    <div className={opening ? "result evidence drop" : "result evidence"}>
      {answer.launches ? <Doubt run={run} report={report} launches={answer.launches} actions={actions} edit={edit} another={another} /> : (
        <div className="lead">
          <Title name={`Evidence, ${run.name}`}>The ads did not run</Title>
          <NotRun report={report} campaign={null} edit={edit} />
          {actions}
        </div>
      )}
      <RestsOn report={report} />
      <Removed report={report} />
      <Block title="What this can't tell you">
        <p>The people are simulated. The run shows what follows from your numbers and ours. It is not a forecast of what real customers will do, and nobody has compared it with a real campaign.</p>
      </Block>
      <ForACheck run={run} found={report.evidence} />
    </div>
  );
}

/* ---- Guesses against luck ---- */

function Doubt({ run, report, launches, actions, edit, another }: Omit<ResultProps, "campaign" | "view"> & { launches: Launches }) {
  const { currency, target_cost_minor } = report.scenario, { measure } = launches, w = wording(report);
  const write = (v: number | null) => (measure === "sales" ? salesOf(v ?? 0) : v === null ? w("no sale") : money(v, currency, measure === "kept" ? 0 : undefined));
  const same = repeatsOf(run), n = same.length, uncounted = run.same_plan.some((r) => r.headline?.simulated_people !== run.headline?.simulated_people);
  const runs = same.flatMap(({ id, created_at, headline: h }) => {
    const value = !h ? null : measure === "kept" ? h.kept_minor : measure === "sales" ? h.sales : h.sales ? h.spend_minor / h.sales : null;
    return h && value !== null ? [{ id, created_at, seed: h.random_seed, value }] : [];
  });
  const values = runs.map((r) => r.value), [low, high] = [report.plan.low, report.plan.high].map((o) => of(measure, o)) as [number | null, number | null];
  const paper = usePaper(), enough = values.length >= ENOUGH, wider = enough ? doubt(values, low, high) : null;
  const between = `Changing the two rates between your guesses moves ${wider ? "it" : { kept: "what is left", sales: w("the sales"), cost_per_sale: w("the cost of a sale") }[measure]} from ${write(low)} to ${write(high)}.`;
  const span = values.length ? range(Math.min(...values), Math.max(...values), write) : "";
  const name = n === 1 ? "This run" : `${n} repeat runs`, all = `The same plan, run ${n} times`;
  return (
    <>
      <div className="lead">
        <Title name={`Evidence, ${run.name}`}>
          {wider === "far" ? "Your guesses matter far more than luck in the simulation" : wider === "guesses" ? "Your guesses matter more than luck in the simulation"
            : wider === "luck" ? "Luck in the simulation matters more than your guesses" : wider ? "Neither your guesses nor luck change this result"
              : `${NUMBERS[Math.min(n, 2)]} ${n === 1 ? "run" : "runs"} can't show how much is luck`}
        </Title>
        <p className="lede">
          {wider ? w(`${n} runs of this plan, changing only the random seed, ${{ kept: `left ${span}`, sales: `brought in ${span} sales`, cost_per_sale: `cost ${span} in ads for each sale` }[measure]}. ${between}`)
            : `${between} To see how much is luck, run the same plan ${ENOUGH} times or more, each with another random seed.`}
          {wider === "luck" && <> A bigger crowd is steadier. <Press className="link" onClick={() => edit("run.simulated_people")}>Choose more simulated people</Press></>}
        </p>
        {actions}
      </div>
      <section className="launches" aria-labelledby="doubt">
        <div className="side">
          <h2 id="doubt">One plan, two kinds of doubt</h2>
          <p>The dots spread because your two rates are guesses. {n === 1 ? "The line below them is this run." : `The lines below them are the same plan run ${n} times.`}</p>
          <p>{n > 1 && "How close the lines sit shows how steady the simulator is, not how close it is to real life. "}{uncounted && "Runs with another number of simulated people are not counted."}</p>
          {!enough && !paper && <>
            <button className="btn" type="button" onClick={another}>Run again with another seed</button>
            {run.elapsed_s !== null && <p>This one took {minutesInWords(run.elapsed_s / 60).replace(/^./, (c) => c.toLowerCase())}.</p>}
          </>}
        </div>
        <div>
          <LaunchLine data={[launches]} names={["50 possible launches"]} repeats={{ values, name }} currency={currency} target={target_cost_minor ?? undefined}
            label={`50 possible launches. ${launches.low !== null && launches.high !== null ? `8 in 10 land between ${write(launches.low)} and ${write(launches.high)}. ` : ""}${name}: ${span || w("no sale")}.`} />
          {n > 1 && (
            <AsTable label={all}>
              <table aria-label={all}>
                <thead><tr><th scope="col">Random seed</th><th scope="col">Saved</th><th scope="col">{{ kept: "Left after product and ads", sales: w("Sales from ads"), cost_per_sale: w("Ads for each sale") }[measure]}</th></tr></thead>
                <tbody>{runs.map((r) => <tr key={r.id}><th scope="row">{r.seed}</th><td>{moment(r.created_at)}</td><td>{write(r.value)}</td></tr>)}</tbody>
              </table>
            </AsTable>
          )}
        </div>
      </section>
    </>
  );
}

/* ---- What the results rest on ---- */

const RANK = { assumption: 0, study: 1, entered: 2 };

function RestsOn({ report }: { report: Report }) {
  const { controls } = useStudio().controls, w = wording(report), paper = usePaper(), { scenario } = report;
  const all = basis(report).sort((a, b) => RANK[a.source] - RANK[b.source]);
  const untouched = (b: Basis) => b.source === "assumption" && !b.notes.length, rest = all.filter(untouched);
  const say = (b: Basis, value: Basis["value"]) => basisInWords(b, value, scenario, controls);
  return (
    <Block title="What the results rest on">
      <table className="rest stack" aria-label="What the results rest on">
        <thead><tr><th scope="col">Input</th><th scope="col" className="is">Value</th><th scope="col">Where it comes from</th></tr></thead>
        <tbody>
          {all.filter((b) => !untouched(b)).map((b, i) => (
            <tr key={i}>
              <th scope="row">{w(b.label)}</th>
              <td>{say(b, b.value)}{b.low !== undefined && b.high !== undefined && <small>{range(0, 1, (end) => say(b, (end ? b.high : b.low) ?? ""))}</small>}</td>
              <td className="wide"><i className={b.source === "assumption" ? "tag own" : "tag"} />{SOURCES[b.source]}{b.notes.length > 0 && <small>{w(b.notes.join(" "))}</small>}</td>
            </tr>
          ))}
        </tbody>
      </table>
      {rest.length > 0 && !paper && (
        <More title="Settings nobody changed" hint={`${rest.length} starting values of ours`}>
          <table className="rest" aria-label="Settings nobody changed">
            <thead><tr><th scope="col">Setting</th><th scope="col">Value</th></tr></thead>
            <tbody>{rest.map((b, i) => <tr key={i}><th scope="row">{w(b.label)}</th><td>{say(b, b.value)}</td></tr>)}</tbody>
          </table>
        </More>
      )}
      {rest.length > 0 && paper && <p className="note">Settings nobody changed: {rest.map((b) => `${w(b.label).replace(/\?$/, "")}: ${say(b, b.value)}`).join("; ")}.</p>}
    </Block>
  );
}

/* ---- Harmful posts ---- */

function Removed({ report: { evidence: { moderation: m, by_age }, inputs } }: { report: Report }) {
  const recall = inputs.find((i) => i.path === "platform.flag_recall"), share = percent(Number(recall?.value)), { ages } = useNames();
  const fewer = m.harmful >= FEW && m.removed_in_all < m.flagged, by = "By the writer's age";
  const steps = [["Harmful posts", m.harmful], ["Flagged", m.flagged], ["Removed at once", m.removed_at_once], ["Removed in all, with reviewers", m.removed_in_all]] as const;
  return (
    <div className="split">
      <Block title={fewer ? "Why fewer posts are removed than flagged" : "What happened to harmful posts"}>
        <p>
          {recall && (recall.source === "entered" ? `You set ${share} of harmful posts to be flagged. ` : `We assume that ${share} of harmful posts get flagged. `)}
          A post is removed at once only if its score is high enough. Some others go to a reviewer first.
        </p>
        <AsTable name={by} label={by}>
          <table aria-label={by}>
            <thead><tr><th scope="col">Age</th><th scope="col">Harmful posts</th><th scope="col">Never removed</th></tr></thead>
            <tbody>{by_age.map((a) => <tr key={a.age}><th scope="row">{ages[a.age]?.name}</th><td>{count(a.harmful)}</td><td>{a.missed === null ? "Too few posts to say" : percent(a.missed)}</td></tr>)}</tbody>
          </table>
        </AsTable>
      </Block>
      {m.harmful < FEW ? <p>{m.harmful ? `Only ${m.harmful} harmful ${m.harmful === 1 ? "post was" : "posts were"}` : "No harmful posts were"} written in this run. Too few posts to say.</p> : (
        <ul className="steps">
          {steps.map(([name, n]) => <li key={name}><span>{name}</span><b>{count(n)}</b><i style={{ "--part": n / m.harmful } as CSSProperties} /></li>)}
        </ul>
      )}
    </div>
  );
}

/* ---- For a check ---- */

const KINDS: Record<string, string> = {
  ad_opportunity: "Room for an ad", ad_auction: "An ad was chosen", ad_click: "Clicked an ad", ad_conversion: "Bought after an ad", organic_conversion: "Bought without an ad",
  post: "Wrote a post", impression: "Was shown something", engagement: "Reacted to it", classify: "A post was checked", flag: "A post was flagged", moderation: "The rules were applied",
};

function ForACheck({ run, found: { events, fingerprint, repeat, sample } }: { run: RunDetail; found: Found }) {
  const paper = usePaper(), title = "For a check", samples = "A sample of events";
  const facts = [
    ["Repeat check", !repeat.checked ? `Not done. ${repeat.why_not ?? ""}` : repeat.same ? "Passed. A second run with the same seed gave the same events."
      : "Failed. A second run with the same seed gave other events, so do not rely on this run."],
    ["Random seed", String(run.headline?.random_seed ?? "")], ["Events recorded", count(events)],
    ["Fingerprint of all events", fingerprint],
  ] as const;
  const list = <dl className="how check">{facts.map(([name, text]) => <div key={name}><dt>{name}</dt><dd>{text}</dd></div>)}</dl>;
  if (paper) return <Block title={title}>{list}</Block>;
  return (
    <More title={title} hint="repeat check, fingerprint, sample of events">
      {list}
      <p className="note">The same plan and seed on the same version of SocioSim give the same fingerprint.</p>
      <div className="scroll" tabIndex={0} role="region" aria-label={samples}>
        <table aria-label={samples}>
          <thead><tr>{["When", "What", "Who", "About", "Detail"].map((h) => <th scope="col" key={h}>{h}</th>)}</tr></thead>
          <tbody>
            {sample.map((e, i) => <tr key={i}><td>{clock(e.hour)}</td><td>{KINDS[e.kind] ?? e.kind}</td><td>{e.person === null ? "The platform" : `Person ${e.person}`}</td><td>{e.item}</td><td>{e.detail}</td></tr>)}
          </tbody>
        </table>
      </div>
    </More>
  );
}
