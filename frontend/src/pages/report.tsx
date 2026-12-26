// The whole result on paper: every page below the other, each picture as it ends.
import { type MouseEvent, type ReactNode, useId } from "react";
import { count, moment } from "../format.ts";
import { Icon, Paper, Title } from "../ui.tsx";
import { Evidence } from "./evidence.tsx";
import { Feed } from "./feed.tsx";
import { Marketing } from "./marketing.tsx";
import type { ResultProps } from "./run.tsx";
import { Summary } from "./summary.tsx";

export function Printed(page: ResultProps) {
  const { run, report } = page, { campaigns } = report, id = useId(), whole = { ...page, actions: null };
  const chapters: [string, ReactNode][] = [
    ["Summary", <Summary {...whole} />],
    ...campaigns.flatMap((c, i): [string, ReactNode][] => {
      const of = campaigns.length > 1 ? `, campaign ${i + 1}, ${c.product}` : "";
      return [[`Feed${of}`, <Feed {...whole} campaign={i} />], [`Marketing${of}`, <Marketing {...whole} campaign={i} />]];
    }),
    ["Evidence", <Evidence {...whole} />],
  ];
  // Links, so that they also work in a PDF. Here "#" is the address of the page.
  const jump = (e: MouseEvent, n: number) => {
    e.preventDefault();
    const heading = document.getElementById(`${id}-${n}`);
    heading?.scrollIntoView();
    heading?.focus({ preventScroll: true });
  };
  return (
    <>
      <div className="row above">
        <button className="btn main" type="button" onClick={() => print()}><Icon name="print" />Print or save as PDF</button>
        <a href={`#/runs/${run.id}/summary`}>Back to the results</a>
      </div>
      <article className="paper">
        <Title name={`Report, ${run.name}`}>{run.name}</Title>
        <p className="lede">Simulated with SocioSim on {moment(run.created_at)}, with {count(report.simulated_people)} simulated people and random seed {run.headline?.random_seed}. It shows what follows from the plan. It is not a forecast.</p>
        <nav aria-label="Contents">
          <ol>{chapters.map(([name], n) => <li key={name}><a href={`#${id}-${n}`} onClick={(e) => jump(e, n)}>{name}</a></li>)}</ol>
        </nav>
        <Paper value={true}>
          {chapters.map(([name, contents], n) => <section className="chapter" key={name}><h1 id={`${id}-${n}`} tabIndex={-1}>{name}</h1>{contents}</section>)}
        </Paper>
      </article>
    </>
  );
}
