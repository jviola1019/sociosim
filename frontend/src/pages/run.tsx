// The results of one run: four pages with the same name, tabs and actions.
import { type ReactNode, useRef, useState } from "react";
import { download, get, send, told } from "../api.ts";
import type { Job, Plan, Report, RunDetail } from "../api.gen.ts";
import { figureRows, toCsv } from "../export.ts";
import { set } from "../model.ts";
import { TABS, go } from "../router.ts";
import { Around, Icon, Menu, Title, Trouble, useAnswer, useStudio } from "../ui.tsx";
import { Evidence } from "./evidence.tsx";
import { Feed } from "./feed.tsx";
import { Marketing } from "./marketing.tsx";
import { Printed } from "./report.tsx";
import { openPlan } from "./setup.tsx";
import { Summary, wording } from "./summary.tsx";

type Tab = (typeof TABS)[number];
const NAMES: [Tab, string][] = [["summary", "Summary"], ["feed", "Feed"], ["marketing", "Marketing"], ["evidence", "Evidence"]];

type View = "posts" | "days";

export interface ResultProps {
  run: RunDetail;
  report: Report;
  actions: ReactNode;
  /** Make a new plan from this run and open it, at this field if there is one. */
  edit: (field?: string) => void;
  /** Run the same plan with a seed that no saved run of it has. */
  another: () => void;
  /** What Feed shows. It stays while the run is open. */
  view: [View, (view: View) => void];
  /** Show only this one. The report has a part for each. */
  campaign?: number;
}

export function Run({ id, tab }: { id: string; tab: Tab }) {
  const { answer: run, problem, again } = useAnswer(() => get<RunDetail>(`/api/runs/${id}`));
  if (problem !== undefined) return <Trouble title="This run didn't open" problem={problem} again={again} />;
  if (!run) return null;
  if (run.report) return <Result run={run} report={run.report} tab={tab} />;
  return (
    <>
      <p className="up"><a href="#/">Back to runs</a></p>
      <Title name={run.name} />
      <p className="lede">Saved before SocioSim kept plans, so it can be read but not run again or compared.</p>
      <pre className="old">{run.text || "Nothing was written down for this run."}</pre>
    </>
  );
}

function Result({ run, report, tab }: { run: RunDetail; report: Report; tab: Tab }) {
  const { controls, preferences, say } = useStudio(), busy = useRef(false), file = { ...run.plan, name: run.name };
  const view = useState<View>("posts");
  /** A new plan from this run. A second press while it is being made does nothing. */
  const make = async (from: typeof file, then: (plan: Plan) => Promise<void> | void) => {
    if (busy.current) return;
    busy.current = true;
    try {
      await then(await send<Plan>("POST", "/api/plans", { file: from }));
    } catch (e) {
      say(told(e));
      busy.current = false;
    }
  };
  const edit = (field = "") => make(file, (plan) => openPlan(plan.id, field, controls.controls));
  const another = () => {
    const used = new Set([run, ...run.same_plan].map((r) => r.headline?.random_seed));
    let seed = run.headline?.random_seed ?? 0;
    while (used.has(seed)) seed = (seed + 1) % 2 ** 53;
    return make(set(file, "run.random_seed", seed), async ({ id }) => {
      try {
        go(`/jobs/${(await send<Job>("POST", `/api/plans/${id}/run`)).id}`);
      } catch (e) {
        await send("DELETE", `/api/plans/${id}`);
        throw e;
      }
    });
  };
  const everything = () => download(`${run.name}, everything.json`,
    new Blob([JSON.stringify({ plan: file, report }, null, 2)], { type: "application/json" }));
  const sheet = () => download(`${run.name}.csv`, new Blob(["\ufeff",          // or Excel reads "€" as "â‚¬"
    toCsv(figureRows(report, { run, controls: controls.controls, preferences, w: wording(report) }))], { type: "text/csv" }));
  const actions = (
    <div className="row">
      <button className="btn main" type="button" onClick={() => void edit()}>Edit and run again</button>
      <Menu className="btn" label="Save report" items={[
        { text: "Report to print", icon: "print", act: () => go(`/runs/${run.id}/report`) },
        { text: "Spreadsheet", icon: "sheet", act: sheet },
        { text: "Everything, for a check", icon: "file", act: everything },
      ]}>Save report<Icon name="down" /></Menu>
    </div>
  );
  const page: ResultProps = { run, report, actions, view, edit: (field) => void edit(field), another: () => void another() };
  const Shown = { summary: Summary, feed: Feed, marketing: Marketing, evidence: Evidence, report: Printed }[tab];
  return (
    <>
      <Around bar={<span className="plan">{run.name}</span>} tabs={(
        <nav className="tabs results" aria-label="Results">
          <ol>{NAMES.map(([t, name]) => <li key={t}><a href={`#/runs/${run.id}/${t}`} aria-current={t === tab ? "page" : undefined}>{name}</a></li>)}</ol>
        </nav>
      )} />
      <Shown {...page} />
    </>
  );
}
