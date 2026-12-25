// The results of one run: four pages with the same name, tabs and actions.
import { type ReactNode, useRef } from "react";
import { download, get, send, told } from "../api.ts";
import type { Plan, Report, RunDetail } from "../api.gen.ts";
import { TABS } from "../router.ts";
import { Around, Icon, Menu, Missing, Title, Trouble, useAnswer, useStudio } from "../ui.tsx";
import { Feed } from "./feed.tsx";
import { Marketing } from "./marketing.tsx";
import { openPlan } from "./setup.tsx";
import { Summary } from "./summary.tsx";

type Tab = (typeof TABS)[number];
const NAMES: [Tab, string][] = [["summary", "Summary"], ["feed", "Feed"], ["marketing", "Marketing"], ["evidence", "Evidence"]];

export interface ResultProps {
  run: RunDetail;
  report: Report;
  actions: ReactNode;
  /** Make a new plan from this run and open it, at this field if there is one. */
  edit: (field?: string) => void;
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
  const { controls, say } = useStudio(), busy = useRef(false);
  const edit = async (field = "") => {
    if (busy.current) return;
    busy.current = true;
    try {
      const plan = await send<Plan>("POST", "/api/plans", { file: { ...run.plan, name: run.name } });
      openPlan(plan.id, field, controls.controls);
    } catch (e) {
      say(told(e));
      busy.current = false;
    }
  };
  const everything = () => download(`${run.name}, everything.json`,
    new Blob([JSON.stringify({ plan: run.plan, report }, null, 2)], { type: "application/json" }));
  const actions = (
    <div className="row">
      <button className="btn main" type="button" onClick={() => void edit()}>Edit and run again</button>
      <Menu className="btn" label="Save report" items={[{ text: "Everything, for a check", icon: "file", act: everything }]}>Save report<Icon name="down" /></Menu>
    </div>
  );
  const page = { run, report, actions, edit: (field?: string) => void edit(field) };
  return (
    <>
      <Around bar={<span className="plan">{run.name}</span>} tabs={(
        <nav className="tabs results" aria-label="Results">
          <ol>{NAMES.map(([t, name]) => <li key={t}><a href={`#/runs/${run.id}/${t}`} aria-current={t === tab ? "page" : undefined}>{name}</a></li>)}</ol>
        </nav>
      )} />
      {tab === "summary" ? <Summary {...page} /> : tab === "feed" ? <Feed {...page} /> : tab === "marketing" ? <Marketing {...page} /> : <Missing />}
    </>
  );
}
