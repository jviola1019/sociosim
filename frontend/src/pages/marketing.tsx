// Who saw the ads, how often, and who acted: the crowd answers.
import { type ReactNode, useId, useMemo, useRef, useState } from "react";
import type { CampaignReport, Report } from "../api.gen.ts";
import { AsTable, GatherPlot, useWidth } from "../charts.tsx";
import { LOCALE, count, inField, percent, readNumber, roughly } from "../format.ts";
import { type Group as Gathering, type Question, groupsFor, middle } from "../gather.ts";
import { axis } from "../launches.ts";
import { peopleNeeded, salesOf, smallestLift } from "../model.ts";
import { Block, Field, Group, Picks, Title, usePaper } from "../ui.tsx";
import { WEEKS, useNames } from "./feed.tsx";
import type { ResultProps } from "./run.tsx";
import { NotRun, wording } from "./summary.tsx";

const QUESTIONS: [Question, string][] = [["who", "Who saw the ads?"], ["often", "How often?"], ["ages", "Which ages?"], ["acted", "Who acted?"]];
const sum = (all: number[]) => all.reduce((a, b) => a + b, 0);
const half = (n: number) => count(n, n % 1 ? 1 : 0);
const times = (n: number) => (n === 1 ? "once" : n === 2 ? "twice" : `${half(n)} times`);

export function Marketing({ run, report, actions, edit, campaign }: ResultProps) {
  const { campaigns } = report;
  const [i, setI] = useState(() => campaign ?? Math.max(0, campaigns.findIndex((c) => c.views > 0)));
  const one = campaigns[i];
  if (!one) return null;
  const ran = one.views > 0, pick = campaigns.length > 1 && (
    <Picks legend="Show" value={String(i)} onChange={(v) => setI(Number(v))}
      options={campaigns.map((c, n) => [String(n), `Campaign ${n + 1}, ${c.product}`] as const)} />
  );
  const lead = (
    <div className="lead">
      <Title name={`Marketing, ${run.name}`}>{ran ? heading(one) : "The ads did not run"}</Title>
      {!ran && <NotRun report={report} campaign={i} edit={edit} />}
      {actions}
    </div>
  );
  if (!ran) return <div className="result marketing">{lead}{pick}</div>;
  const beside = one.beside_harmful;
  return (
    <div className="result marketing">
      <Asking report={report} one={one} lead={<>{lead}{pick}</>} />
      <div className="pair">
        <Cause report={report} one={one} />
        <RealTest key={i} report={report} campaign={i} />
      </div>
      {beside && (
        <Block title={`${beside.views ? percent(beside.share, 1) : "None"} of ${beside.views ? "" : "the "}ad views were beside a harmful post`}>
          {beside.views > 0 && <p>That is about {count(beside.views)} of {count(one.views)}. Better flagging and faster review lower it.</p>}
        </Block>
      )}
    </div>
  );
}

/** Twice what an equal split would give the top fifth, and more, is uneven. */
function heading({ exposure: { group }, top_fifth_share }: CampaignReport): string {
  const of = (name: string) => group.filter((g) => g === name).length, saw = of("saw"), share = saw / (saw + of("none"));
  if (share < 0.5) return `Only ${percent(share)} of the people who could see the ad saw it`;
  return `Most people ${2 * saw < group.length ? "you aimed at " : ""}saw the ad, ${(top_fifth_share ?? 0) >= 0.4 ? "but not evenly" : "about equally often"}`;
}

/* ---- The crowd ---- */

const FEW = 30;         // people. Below this, one more or less changes a lot

function answer(question: Question, one: CampaignReport, groups: Gathering[], w: (text: string) => string): string {
  const { group, seen, bought } = one.exposure, people = (n: number) => groups[n]?.people.length ?? 0;
  const saw = group.filter((g) => g === "saw").length, never = group.filter((g) => g === "none").length;
  if (question === "who")
    return `${count(saw)} of ${count(group.length)} simulated people saw your ad. ${never ? `${count(never)} could have, but never came across it.` : "Everyone who could see it did."}`;
  if (question === "often")
    return `The top fifth of people got ${percent(one.top_fifth_share ?? 0)} of the views. One person saw the ad ${times(one.most_seen)}; the middle person ${one.median_seen ? `saw it ${times(one.median_seen)}` : "never saw it"}.`;
  if (question === "acted") {
    const buyers = people(2), clicked = people(1) + buyers;
    if (!clicked) return `None of the ${count(saw)} who saw the ad clicked. ${w("The expected sales come from your click and purchase rates.")}`;
    return w(`${count(clicked)} of the ${count(saw)} who saw the ad clicked, and ${buyers ? count(buyers) : "none"} of them bought. ${sum(bought) < FEW
      ? "That is too few buyers to judge from, so the" : "The"} expected sales come from your click and purchase rates.`);
  }
  const each = groups.map((g) => ({ name: g.name, n: g.people.length, seen: middle(g.people.map((p) => seen[p] ?? 0)) }));
  const [most, least] = [Math.max, Math.min].map((of) => each.find((a) => a.seen === of(...each.map((x) => x.seen)))), few = each.filter((a) => a.n < FEW);
  const said = !most || !least ? "" : each.length === 1 ? `Everyone who could see the ad is ${most.name}. The middle person saw it ${times(most.seen)}.`
    : most.seen === least.seen ? `At every age, the middle person saw the ad ${times(most.seen)}.`
      : `The middle person aged ${most.name} saw the ad ${times(most.seen)}, the most of any age. Aged ${least.name}, it was ${least.seen ? times(least.seen) : "never"}.`;
  const caution = few.length === 1 ? ` Only ${count(few[0]?.n ?? 0)} ${few[0]?.n === 1 ? "dot is" : "dots are"} aged ${few[0]?.name}, so chance plays a part.`
    : few.length ? ` ${count(few.length)} of the ages have fewer than ${FEW} dots, so chance plays a part.` : "";
  return said + caution;
}

function Asking({ report, one, lead }: { report: Report; one: CampaignReport; lead: ReactNode }) {
  const [question, setQuestion] = useState<Question>("who"), [followed, setFollowed] = useState<number | null>(null);
  const w = wording(report), name = useId(), { ages } = useNames(), { exposure: x } = one, { people } = report, paper = usePaper();
  const gather = (question: Question) => {
    const g = groupsFor(question, x, people, one.often, ages.map((a) => a.name));
    return { ...g, groups: g.groups.map((each) => ({ ...each, name: w(each.name) })) };
  };
  const gathered = useMemo(() => gather(question), [question, one, ages]);
  const seen = (i: number) => x.seen[i] ?? 0, { expected } = one.verdict;
  const most = x.seen.indexOf(Math.max(...x.seen)), ring = followed ?? most;
  const saw = x.seen.flatMap((n, i) => (n ? [i] : [])), all = gathered.rest ? [...gathered.groups, gathered.rest] : gathered.groups;
  const views = sum(x.seen), said = answer(question, one, gathered.groups, w), asked = QUESTIONS.find(([q]) => q === question)?.[1];
  const did = (i: number) => (x.clicked[i] ? ` and clicked ${times(x.clicked[i])}${x.bought[i] ? `, then ${w("bought")}` : ""}` : "");
  const about = (i: number) => ({
    out: "is not in your audience", free: "was kept ad-free to compare", none: "never came across the ad", saw: `saw the ad ${times(seen(i))}${did(i)}`,
  })[x.group[i] ?? "out"];
  const aged = (i: number) => `aged ${ages[people.age[i] ?? 0]?.name}`;
  return (
    <section className="asking" aria-label="The crowd">
      <div>
        {lead}
        <dl className="figs">
          {[["Ad views", count(one.views)], ["Clicks", count(expected.clicks)], [w("Sales from ads"), salesOf(expected.sales)]].map(([term, value]) => <div key={term}><dt>{term}</dt><dd>{value}</dd></div>)}
        </dl>
        {paper ? <dl className="answers">{QUESTIONS.map(([q, text]) => <div key={q}><dt>{text}</dt><dd>{answer(q, one, gather(q).groups, w)}</dd></div>)}</dl> : (
          <Group legend={<span className="sr">Ask the crowd</span>} className="asks">
            {QUESTIONS.map(([q, text]) => (
              <label key={q}><input type="radio" name={name} checked={q === question} onChange={() => setQuestion(q)} /><span>{text}</span></label>
            ))}
          </Group>
        )}
      </div>
      <div>
        {!paper && <p className="say" aria-live="polite">{said}</p>}
        <GatherPlot gathered={gathered} exposure={x} ring={ring} onPick={setFollowed}
          caption={question === "often" ? `Ads seen in ${WEEKS[report.weeks_simulated]}` : "Age, and how many ads the middle person saw"}
          label={`${asked} ${all.map((g) => `${g.name}: ${count(g.people.length)}`).join(", ")}.`}
          tell={(i) => <><b>Person {i}, {aged(i)}</b><br />{about(i).replace(/^./, (c) => c.toUpperCase())}</>} />
        <ul className="legend dotted">
          {["Saw none", "1 to 4 ads", "5 to 19", "20 to 39", "40 or more"].map((text, n) => <li key={text}><i className={`s${n}`} />{text}</li>)}
          <li><i className="ck" />Clicked</li>
        </ul>
        <p className="note follow">
          Each dot is one simulated person and stands for {report.people_each % 1 ? "about " : ""}{count(report.people_each)} real {Math.round(report.people_each) === 1 ? "one" : "ones"}. The ring follows person {ring}, {aged(ring)}, who {about(ring)}.{" "}
          {saw.length > 1 && !paper && <button className="link" type="button" onClick={() => setFollowed(saw.find((i) => i > ring) ?? saw[0] ?? ring)}>Follow someone else</button>}
        </p>
        <AsTable label={asked ?? ""}>
          <table>
            <thead><tr><th scope="col">{question === "often" ? "Ads seen" : question === "ages" ? "Age" : "Group"}</th>{["Simulated people", "Share of people", "Share of views", "Ads the middle person saw"].map((h) => <th scope="col" key={h}>{h}</th>)}</tr></thead>
            <tbody>
              {all.map((g) => {
                const each = g.people.map(seen);
                return <tr key={g.name}><th scope="row">{g.name}</th><td>{count(each.length)}</td><td>{percent(each.length / x.group.length)}</td><td>{percent(sum(each) / views)}</td><td>{half(middle(each))}</td></tr>;
              })}
            </tbody>
          </table>
        </AsTable>
      </div>
    </section>
  );
}

/* ---- Did the ads cause the sales? ---- */

function Cause({ report, one }: { report: Report; one: CampaignReport }) {
  const w = wording(report), { people, buyers, low, high, can_tell } = one.ad_free, kept = one.kept_ad_free, known = low !== null && high !== null;
  const points = (share: number) => count(Math.abs(share) * 100, 1), more = (low ?? 0) > 0;
  const ends = known ? [low, high].map((v) => `${points(v)} points ${v < 0 ? "lower" : "higher"}`).join(" and ") : "";
  const how = !kept ? "Nobody was kept from seeing the ads, so there is nothing to compare."
    : !known ? `We kept ${count(kept)} simulated people from seeing the ads. None of them were online when an ad could have shown, so there is nothing to compare.`
      : `We kept ${count(kept)} simulated people from seeing the ads, ${people === kept ? "to compare with the rest" : `and ${count(people)} of them were online when an ad could have shown`}. ${can_tell
        ? `People who could see the ads bought ${more ? "more" : "less"} often than the ad-free ones, by ${[low, high].map(points).sort((a, b) => Number(a) - Number(b)).join(" to ")} points.`
        : `${buyers ? (buyers < FEW ? `Only ${count(buyers)}` : count(buyers)) : "None"} of them bought, so the difference could be chance.`}`;
  return (
    <Block className="cause" title={w("Did the ads cause the sales?")}>
      <p>{!can_tell ? "This run can't tell" : more ? "In this run, yes" : "In this run, no"}</p>
      {known && <Range low={low * 100} high={high * 100} label={w(`The share who bought is somewhere between ${ends} with ads than without.`)} />}
      <p>{w(`${how} The sales figures do not rest on this check.`)}</p>
    </Block>
  );
}

/** Where a difference could lie, against no difference at all. In percentage points. */
function Range({ low, high, label }: { low: number; high: number; label: string }) {
  const svg = useRef<SVGSVGElement>(null), width = useWidth(svg), size = Math.max(high, 0) - Math.min(low, 0) || 1;
  const from = Math.min(low, 0) - size * 0.12, to = Math.max(high, 0) + size * 0.12, at = (v: number) => ((v - from) / (to - from)) * width;
  const marks = axis(from, to, width < 420 ? 3 : 5), digits = marks.some((v) => v % 1) ? 1 : 0, late = at(0) > width - 110;
  return (
    <svg ref={svg} role="img" aria-label={label} height="92" viewBox={`0 0 ${width || 1} 92`}>
      {width > 0 && <>
        <path className="zero" d={`M${at(0)},4V64`} />
        <text className="key" x={at(0) + (late ? -8 : 8)} y="15" textAnchor={late ? "end" : "start"}>No difference</text>
        <path className="between" d={`M${at(low)},44H${at(high)}`} />
        <path className="from-to" d={`M${at(low)},35v18M${at(high)},35v18`} />
        {marks.map((v) => <text key={v} x={at(v)} y="84" textAnchor={at(v) < 34 ? "start" : at(v) > width - 34 ? "end" : "middle"}>{count(v, digits)}{v ? "" : " points"}</text>)}
      </>}
    </svg>
  );
}

/* ---- Plan a real test ---- */

function RealTest({ report, campaign }: { report: Report; campaign: number }) {
  const w = wording(report), { scenario: s, inputs } = report, audience = s.audience.people;
  const weeks = Number(inputs.find((n) => n.path === `campaigns.${campaign}.weeks`)?.value ?? report.weeks);
  const normal = weeks * (s.products[s.campaigns[campaign]?.product ?? 0]?.weekly_sales ?? 0), usual = roughly((100 * normal) / audience);
  const known = usual > 0 && usual < 100, [typed, setTyped] = useState({ base: inField(known ? usual : 1), rise: "50", kept: "10" });
  const [base, rise, kept] = [typed.base, typed.rise, typed.kept].map((t) => (readNumber(t, LOCALE) ?? NaN) / 100) as [number, number, number];
  const share = "Enter a percent above 0 and below 100.", inside = (v: number) => v > 0 && v < 1;
  const wrong = {
    base: inside(base) ? "" : share,
    rise: !(rise > 0) ? "Enter a percent above 0." : inside(base) && base * (1 + rise) >= 1 ? `${typed.base}% can't rise by ${typed.rise}%. That would be more than everyone.` : "",
    kept: inside(kept) ? "" : share,
  };
  const fine = !wrong.base && !wrong.rise && !wrong.kept, need = fine ? peopleNeeded(base, rise, kept) : 0, step = need > 1000 ? 100 : 10;
  const least = fine ? smallestLift(base, kept, audience) : 0;
  return (
    <Block className="test" title="Plan a real test">
      <p>{w("Keep some real people from seeing the ads, then compare sales. This works out how many people you need.")}</p>
      <div className="three">
        {([["base", w("Buy without ads")], ["rise", "Smallest rise to spot"], ["kept", "Kept ad-free"]] as const).map(([key, label]) => (
          <Field key={key} label={label} error={wrong[key]}>
            {(input) => <div className="box"><input {...input} inputMode="decimal" autoComplete="off" value={typed[key]} onChange={(e) => setTyped({ ...typed, [key]: e.target.value })} /><span>%</span></div>}
          </Field>
        ))}
      </div>
      <div role="status">
        {fine && <>
          <p className="need">You need about {count(Math.ceil(need / step) * step)} people</p>
          <p>{need <= audience ? `Your audience of ${count(audience)} is large enough.`
            : least > 9 ? `Your audience has ${count(audience)}. With that few, ${w("even ten times the sales could go unseen.")}`
              : `Your audience has ${count(audience)}. With that many, the smallest rise you would spot is about ${count(Math.ceil(least * 100))}%.`}</p>
        </>}
      </div>
      <p className="note">
        A true rise then shows 4 times in 5, with a 1 in 20 risk of a false alarm.{" "}
        {known ? w(`${inField(usual)}% comes from your plan: ${count(normal)} normal sales in ${weeks} ${weeks === 1 ? "week" : "weeks"}, in an audience of ${count(audience)}.`)
          : w("1% is only an example, because your plan has no normal sales.")}
      </p>
    </Block>
  );
}
