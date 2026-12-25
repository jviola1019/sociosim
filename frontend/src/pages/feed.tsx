// What happened, day by day, and three visits from the run.
import { type CSSProperties, useId, useRef, useState } from "react";
import type { CampaignReport, Exposure, Report, Visit, VisitItem } from "../api.gen.ts";
import { AsTable, Replay, useReplay, useWidth } from "../charts.tsx";
import { count, money, percent } from "../format.ts";
import { axis } from "../launches.ts";
import { amount, salesOf } from "../model.ts";
import { Group, Picks, Title, Wide, useStudio } from "../ui.tsx";
import type { ResultProps } from "./run.tsx";
import { NotRun, wording } from "./summary.tsx";

export const WEEKS = ["", "week", "two weeks", "three weeks", "four weeks"];
const sum = (all: number[]) => all.reduce((a, b) => a + b, 0);

/** The names of ages, topics and harmful posts, as the setup writes them. */
export function useNames() {
  const { controls } = useStudio().controls;
  const names = (path: string) => controls.find((c) => c.path === path)?.choices ?? [];
  return { ages: names("audience.ages"), topics: names("audience.interests"), harms: names("platform.harmful_shares") };
}

export function Feed({ run, report, actions, edit }: ResultProps) {
  const { campaigns } = report;
  const [i, setI] = useState(() => Math.max(0, campaigns.findIndex((c) => c.views > 0)));
  const one = campaigns[i], x = one?.exposure, days = x?.views.length ?? 0, ran = Boolean(one?.views);
  const replay = useReplay(days, "feed", ran);
  if (!one || !x) return null;
  return (
    <div className={replay.smooth ? "result feed smooth" : "result feed"}>
      <div className="lead">
        <Title name={`Feed, ${run.name}`}>{ran ? heading(x) : "The ads did not run"}</Title>
        {ran ? <p className="lede">{story(report, i, x)}</p> : <NotRun report={report} campaign={i} edit={edit} />}
        {actions}
      </div>
      {campaigns.length > 1 && (
        <Picks legend="Show" value={String(i)} onChange={(v) => { replay.stop(); setI(Number(v)); }}
          options={campaigns.map((c, n) => [String(n), `Campaign ${n + 1}, ${c.product}`] as const)} />
      )}
      {ran && <Days report={report} one={one} replay={replay} />}
      {report.visits.length > 0 && <Visits report={report} go={ran ? (day) => replay.go(day, true) : undefined} />}
    </div>
  );
}

/** The one day on which anyone saw the ads, if there was only one. */
function onlyDay({ views }: Exposure): number | null {
  const first = views.findIndex((v) => v > 0);
  return views.findLastIndex((v) => v > 0) === first ? first + 1 : null;
}

function heading(x: Exposure): string {
  const only = onlyDay(x);
  return only ? `The ads ran on day ${only} only`
    : `Three in four people who saw the ad had seen it by ${x.most_by_day === 1 ? "the end of " : ""}day ${x.most_by_day}`;
}

function story({ inputs, weeks_simulated }: Report, i: number, x: Exposure): string {
  const weeks = Number(inputs.find((n) => n.path === `campaigns.${i}.weeks`)?.value), shown = WEEKS[weeks_simulated];
  return [
    onlyDay(x) ? "Nobody saw them on any other day."
      : x.repeats_after !== null && `From then on, ${count(100 * x.repeats_after)} of 100 views went to someone who had already seen it.`,
    `Play the ${shown}, or drag to any day.`,
    weeks > weeks_simulated && `These are the first ${shown?.replace(" weeks", "")} of ${weeks} weeks. The rest was not simulated but scaled up from them.`,
  ].filter(Boolean).join(" ");
}

/* ---- The replay ---- */

function Days({ report, one, replay }: { report: Report; one: CampaignReport; replay: ReturnType<typeof useReplay> }) {
  const { currency } = report.scenario, w = wording(report), { day } = replay, x = one.exposure, i = day - 1, days = x.views.length;
  const running = (all: number[]) => all.map((_, n) => sum(all.slice(0, n + 1)));
  const reached = running(x.first), views = running(x.views), spent = running(x.spend_minor), so = (all: number[]) => all[i] ?? 0;
  const again = Math.round(100 * (so(x.first) / so(x.views)));
  const whole = (minor: number) => money(minor, currency, 0);
  const sales = (n: number) => salesOf(one.verdict.expected.sales * (n / one.views));
  const figures = [["Views so far", views, count], ["Spent so far", spent, whole], [w("Expected sales so far"), views, sales]] as const;
  return (
    <>
      <Replay replay={replay} days={days} name={`the ${WEEKS[days / 7] ?? `${days} days`}`}>
        {/* As wide as on the last day, so nothing moves while the days pass. */}
        <dl>{figures.map(([name, all, write]) => <div key={name}><dt>{name}</dt><dd data-end={write(all.at(-1) ?? 0)}>{write(so(all))}</dd></div>)}</dl>
      </Replay>
      <div className="pair">
        <section aria-labelledby="reached">
          <h2 id="reached">{count(so(reached))} people had seen the ad by day {day}</h2>
          <Reach reached={reached} could={one.could_see} day={day} />
        </section>
        <section className="tall" aria-labelledby="repeats">
          <h2 id="repeats">{so(x.views) ? `On day ${day}, ${100 - again} of 100 views were repeats` : `Nobody saw the ad on day ${day}`}</h2>
          <EachDay x={x} day={day} />
        </section>
      </div>
      <AsTable label="Every day">
        <table>
          <thead><tr>{["Day", "Had seen it", "Views", "First views", "Spent"].map((name) => <th scope="col" key={name}>{name}</th>)}</tr></thead>
          <tbody>
            {x.views.map((v, n) => (
              <tr key={n}><th scope="row">{n + 1}</th><td>{count(reached[n] ?? 0)}</td><td>{count(v)}</td><td>{count(x.first[n] ?? 0)}</td><td>{whole(x.spend_minor[n] ?? 0)}</td></tr>
            ))}
          </tbody>
        </table>
      </AsTable>
      <p className="note">{w("Expected sales are spread evenly over the views, because the run does not record the chance behind each view.")}</p>
      <ByAge x={x} day={day} />
    </>
  );
}

const TOP = 30, FLOOR = 230, TALL = 256;       // pixels

/** People who had seen the ad by each day, against everyone who could. */
function Reach({ reached, could, day }: { reached: number[]; could: number; day: number }) {
  const svg = useRef<SVGSVGElement>(null), all = useWidth(svg), days = reached.length, clip = useId();
  const marks = axis(0, could, 5), right = all - 16 - 8 * count(marks.at(-1) ?? 0).length;
  const at = (d: number) => 4 + (d / days) * (right - 4), up = (n: number) => FLOOR - (n / could) * (FLOOR - TOP);
  const line = [0, ...reached].map((n, d) => `${at(d)},${up(n)}`).join(" "), place = at(day);
  return (
    <svg className="reach" ref={svg} role="img" height={TALL} viewBox={`0 0 ${all || 1} ${TALL}`}
      aria-label={`${count(reached[day - 1] ?? 0)} of the ${count(could)} people who could see the ad had seen it by day ${day}. The table has every day.`}>
      {all > 0 && <>
        <clipPath id={clip}><rect width={all} height={TALL} style={{ transform: `scaleX(${place / all})` }} /></clipPath>
        {marks.map((n) => <g key={n}><path className="grid" d={`M4,${up(n)}H${right}`} /><text x={right + 10} y={up(n) + 4}>{count(n)}</text></g>)}
        {[1, 7, 14, 21, 28].filter((d) => d <= days).map((d) => <text key={d} x={at(d)} y={TALL - 6} textAnchor="middle">{d === 1 ? "Day 1" : d}</text>)}
        <path className="limit" d={`M4,${TOP}H${right}`} />
        <polyline className="ghost" points={line} />
        <g clipPath={`url(#${clip})`}>
          <polygon className="under-line" points={`${line} ${at(days)},${FLOOR}`} />
          <polyline className="line" points={line} />
        </g>
        <g className="cur" style={{ transform: `translateX(${place}px)` }}>
          <path d={`M0,${FLOOR}V${TOP - 14}`} />
          <circle r="6" style={{ transform: `translateY(${up(reached[day - 1] ?? 0)}px)` }} />
        </g>
        <text className="key" x="8" y={TOP - 8}>Everyone who could see it: {count(could)}</text>
      </>}
    </svg>
  );
}

const when = (n: number, day: number) => (n >= day ? "later" : n === day - 1 ? "now" : undefined);

/** Views on each day: how many were someone's first. */
function EachDay({ x, day }: { x: Exposure; day: number }) {
  const most = Math.max(...x.views), days = x.views.length;
  return (
    <>
      <div className="cols" role="img" aria-label="Views on each day, split into first views and repeats. The table has every day.">
        {x.views.map((v, n) => (
          <i key={n} className={when(n, day)} style={{ height: `${(v / most) * 100}%` }}><u style={{ height: `${v ? ((x.first[n] ?? 0) / v) * 100 : 0}%` }} /></i>
        ))}
      </div>
      <p className="ends"><span>Day 1</span><span>{Math.round(days / 2)}</span><span>{days}</span></p>
      <ul className="legend"><li><i className="s4" />Seeing it for the first time</li><li><i className="s2" />Had already seen it</li></ul>
    </>
  );
}

function ByAge({ x, day }: { x: Exposure; day: number }) {
  const { ages } = useNames(), views = x.views_by_age[day - 1] ?? [], all = sum(views);
  const bar = (share: number) => <><span>{percent(share)}</span><b><i style={{ transform: `scaleX(${share})` }} /></b></>;
  return (
    <section aria-labelledby="by-age">
      <h2 id="by-age">By age, day by day</h2>
      <Wide label="By age, day by day">
        <table className="byage" aria-labelledby="by-age">
          <thead>
            <tr><th scope="col">Age</th><th scope="col" className="days-of">Had seen it, day by day</th><th scope="col">Had seen it</th><th scope="col">Ads per person so far</th><th scope="col">Share of views</th></tr>
          </thead>
          <tbody>
            {x.could_by_age.map((could, a) => could > 0 && (
              <tr key={a}>
                <th scope="row">{ages[a]?.name}</th>
                <td className="days-of">
                  <div className="heat" aria-hidden="true">
                    {x.saw_by_age.map((saw, n) => <i key={n} className={when(n, day)} style={{ "--part": `${Math.round(((saw[a] ?? 0) / could) * 100)}%` } as CSSProperties} />)}
                  </div>
                </td>
                <td className="part">{bar((x.saw_by_age[day - 1]?.[a] ?? 0) / could)}</td>
                <td>{count((views[a] ?? 0) / could, 1)}</td>
                <td className="part">{bar(all ? (views[a] ?? 0) / all : 0)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </Wide>
    </section>
  );
}

/* ---- Three visits ---- */

const NUMBERS = ["", "One visit", "Two visits", "Three visits"];
const WHY: Record<Visit["why"], string> = {
  middle: ", about as many as the middle person", bought: ", clicked one and bought", clicked: " and clicked one", most: ", the most of anyone",
};
const MEDIA: Record<string, string> = { text: "Text", image: "Photo", video: "Video" };

function Visits({ report, go }: { report: Report; go: ((day: number) => void) | undefined }) {
  const { visits, shares } = report, w = wording(report), names = useNames(), group = useId();
  const [chosen, setChosen] = useState(() => Math.max(0, visits.findIndex((v) => v.why === "bought" || v.why === "clicked")));
  const visit = visits[chosen], dayOf = (v: Visit) => Math.floor(v.hour / 24) + 1, title = NUMBERS[visits.length] ?? "Visits";
  return (
    <section className="visits" aria-labelledby="visits">
      <div>
        <h2 id="visits">{title} from the run</h2>
        <p className="note">{go && "Choosing one moves the slider to its day. "}Who saw what, the order and the likes are from the run. SocioSim does not write the posts, so no wording is shown.</p>
        <Group legend={<span className="sr">Whose visit?</span>} className="asks">
          {visits.map((v, n) => (
            <label key={v.person}>
              <input type="radio" name={group} checked={n === chosen} onChange={() => { setChosen(n); go?.(dayOf(v)); }} />
              <span>
                <b>Person {v.person}, day {dayOf(v)}</b>
                <small>{names.ages[v.age]?.name}, follows {names.topics[v.interest]?.value} most. Saw {count(v.ads_seen_in_run)} {v.ads_seen_in_run === 1 ? "ad" : "ads"}{w(WHY[v.why])}.</small>
              </span>
            </label>
          ))}
        </Group>
        <p className="note">
          {title} {visits.length === 1 ? "is" : "are"} not the average: in the whole run, {percent(shares.ads)} of what people saw was ads, {percent(shares.harmful)} was harmful and {percent(shares.ai_made)} was made with AI.
        </p>
      </div>
      {visit && (
        <div>
          <ol className="stream" aria-label={`What person ${visit.person} saw, in order`}>{visit.items.map((p) => <Item key={p.id} item={p} report={report} />)}</ol>
          {visit.shown > visit.items.length && <p className="note">The first {visit.items.length} of {visit.shown} in this visit.</p>}
        </div>
      )}
    </section>
  );
}

const hours = (n: number) => (n === 0 ? "new" : n < 48 ? `${n} ${n === 1 ? "hour" : "hours"} old` : `${Math.floor(n / 24)} days old`);
const some = (n: number, one: string) => `${count(n)} ${one}${n === 1 ? "" : "s"}`;

function Item({ item: p, report }: { item: VisitItem; report: Report }) {
  const { scenario: s, campaigns, inputs } = report, { topics, harms } = useNames();
  if (p.kind !== "post") {
    const labeled = inputs.find((i) => i.path === "ads.label_ads")?.value === false ? "not labeled as an ad" : "labeled Sponsored";
    const price = s.products[s.campaigns[p.by]?.product ?? 0]?.price_minor;
    return p.kind === "rival"
      ? <li><b>{s.rivals?.[p.by]?.name}</b><span>A rival's ad, {labeled}</span></li>
      : <li className="ad"><b>{campaigns[p.by]?.product}</b><span>Your ad, {labeled}</span>{price ? <em>{amount(price, s.currency)}</em> : null}</li>;
  }
  if (p.harm) return <li className="cover"><b>Covered: {(harms.find((h) => h.value === p.harm)?.name ?? p.harm).toLowerCase()}</b><span>Marked as harmful in the simulation</span></li>;
  return (
    <li>
      <b>{topics[p.topic ?? 0]?.name}</b>
      <span>{MEDIA[p.media ?? ""] ?? "Post"} by person {p.by}, {hours(p.hours_ago ?? 0)}{p.ai_made && ", made with AI"}</span>
      <em>{some(p.likes ?? 0, "like")}, {some(p.views ?? 0, "view")}</em>
    </li>
  );
}
