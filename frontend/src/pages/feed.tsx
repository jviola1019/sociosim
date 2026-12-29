// What people saw: the posts, and the run day by day.
import { type CSSProperties, useId, useRef, useState } from "react";
import type { CampaignReport, Exposure, Report } from "../api.gen.ts";
import { AsTable, Replay, useReplay, useWidth } from "../charts.tsx";
import { count, money, percent } from "../format.ts";
import { axis } from "../launches.ts";
import { salesOf } from "../model.ts";
import { Block, Picks, Title, Wide, usePaper, useStudio } from "../ui.tsx";
import { Posts, headline } from "./posts.tsx";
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

/** The posts, or the days. The report has only the days. */
export function Feed(page: ResultProps) {
  const { run, report, actions, edit, view: [chosen, setView] } = page, { campaigns, feed } = report, paper = usePaper();
  const posts = chosen === "posts" && !paper, nobody = !campaigns.some((c) => c.views > 0);
  const [i, setI] = useState(() => page.campaign ?? Math.max(0, campaigns.findIndex((c) => c.views > 0)));
  const one = campaigns[i], x = one?.exposure, ran = Boolean(one?.views);
  if (!one || !x) return null;
  const lede = posts
    ? !feed ? "This run was saved before SocioSim kept the posts. Run it again to see them."
      : nobody ? `Nobody saw your ${campaigns.length > 1 ? "ads" : "ad"}. The posts below are what they saw instead.`
        : "Scroll what people saw in this run. The run decided who posted, about what, the likes and who saw it. SocioSim wrote the words and drew the pictures afterwards, so they changed no result."
    : ran && story(report, i, x, paper);
  return (
    <div className="result feed">
      <div className="lead">
        <Title name={`Feed, ${run.name}`}>{posts ? headline(report, feed) : ran ? heading(x) : "The ads did not run"}</Title>
        {lede && <p className="lede">{lede}</p>}
        {(posts ? feed && nobody : !ran) && <NotRun report={report} campaign={posts ? null : i} edit={edit} />}
        {actions}
      </div>
      <Picks legend={<span className="sr">Show</span>} value={chosen} onChange={setView} options={[["posts", "The posts"], ["days", "Day by day"]]} />
      {posts ? feed && <Posts report={report} feed={feed} /> : <>
        {campaigns.length > 1 && (
          <Picks legend="Campaign" value={String(i)} onChange={(v) => setI(Number(v))}
            options={campaigns.map((c, n) => [String(n), `Campaign ${n + 1}, ${c.product}`] as const)} />
        )}
        {ran && <Days report={report} one={one} key={i} />}
      </>}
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

function story({ inputs, weeks_simulated }: Report, i: number, x: Exposure, paper: boolean): string {
  const weeks = Number(inputs.find((n) => n.path === `campaigns.${i}.weeks`)?.value), shown = WEEKS[weeks_simulated];
  return [
    onlyDay(x) ? "Nobody saw them on any other day."
      : x.repeats_after !== null && `From then on, ${count(100 * x.repeats_after)} of 100 views went to someone who had already seen it.`,
    !paper && `Play the ${shown}, or drag to any day.`,
    weeks > weeks_simulated && `These are the first ${shown?.replace(" weeks", "")} of ${weeks} weeks. The rest was not simulated but scaled up from them.`,
  ].filter(Boolean).join(" ");
}

/* ---- The replay ---- */

function Days({ report, one }: { report: Report; one: CampaignReport }) {
  const x = one.exposure, days = x.views.length, replay = useReplay(days, "feed", true), { day } = replay, i = day - 1;
  const { currency } = report.scenario, w = wording(report);
  const running = (all: number[]) => all.map((_, n) => sum(all.slice(0, n + 1)));
  const reached = running(x.first), views = running(x.views), spent = running(x.spend_minor), so = (all: number[]) => all[i] ?? 0;
  const again = Math.round(100 * (so(x.first) / so(x.views)));
  const whole = (minor: number) => money(minor, currency, 0);
  const sales = (n: number) => salesOf(one.verdict.expected.sales * (n / one.views));
  const figures = [["Views so far", views, count], ["Spent so far", spent, whole], [w("Expected sales so far"), views, sales]] as const;
  return (
    <div className={replay.smooth ? "by-day smooth" : "by-day"}>
      <Replay replay={replay} days={days} name={`the ${WEEKS[days / 7] ?? `${days} days`}`}>
        {/* As wide as on the last day, so nothing moves while the days pass. */}
        <dl>{figures.map(([name, all, write]) => <div key={name}><dt>{name}</dt><dd data-end={write(all.at(-1) ?? 0)}>{write(so(all))}</dd></div>)}</dl>
      </Replay>
      <div className="pair">
        <Block title={`${count(so(reached))} people had seen the ad by day ${day}`}>
          <Reach reached={reached} could={one.could_see} day={day} />
        </Block>
        <Block className="tall" title={so(x.views) ? `On day ${day}, ${100 - again} of 100 views were repeats` : `Nobody saw the ad on day ${day}`}>
          <EachDay x={x} day={day} />
        </Block>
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
    </div>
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
    <Block title="By age, day by day">
      <Wide label="Table by age">
        <table className="byage" aria-label="By age, day by day">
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
    </Block>
  );
}
