// The results of one run.
import { get } from "../api.ts";
import type { RunDetail } from "../api.gen.ts";
import { Missing, Title, Trouble, useAnswer } from "../ui.tsx";

export function Run({ id }: { id: string }) {
  const { answer: run, problem, again } = useAnswer(() => get<RunDetail>(`/api/runs/${id}`));
  if (problem !== undefined) return <Trouble title="This run didn't open" problem={problem} again={again} />;
  if (!run) return null;
  if (run.report) return <Missing />;
  return (
    <>
      <p className="up"><a href="#/">Back to runs</a></p>
      <Title name={run.name} />
      <p className="lede">Saved before SocioSim kept plans, so it can be read but not run again or compared.</p>
      <pre className="old">{run.text || "Nothing was written down for this run."}</pre>
    </>
  );
}
