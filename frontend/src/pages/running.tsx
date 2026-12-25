// A run that is going: how far it is, and the button that stops it.
import { useEffect, useRef, useState } from "react";
import { ApiError, get, send } from "../api.ts";
import type { Job, Runs } from "../api.gen.ts";
import { timeLeft } from "../model.ts";
import { type Route, goInstead } from "../router.ts";
import { Problem, type Studio, Title, useStudio } from "../ui.tsx";

type Going = { job: Job | null; trouble: "" | "offline" | "lost" };
const NOTHING: Going = { job: null, trouble: "" };

/** Asks how a run is going, once a second, until it is over. */
function useJob(id: string | null): Going {
  const [now, setNow] = useState(NOTHING);
  useEffect(() => {
    setNow(NOTHING);
    if (!id) return;
    let timer = 0, here = true;
    const ask = async () => {
      const next = await get<Job>(`/api/job/${id}`).then(
        (job): Partial<Going> => ({ job, trouble: "" }),
        (e): Partial<Going> => ({ trouble: e instanceof ApiError && e.status === 404 ? "lost" : "offline" }));
      if (!here) return;
      setNow((last) => ({ ...last, ...next }));
      if (next.trouble === "offline" || next.job?.status === "running") timer = window.setTimeout(() => void ask(), 1000);
    };
    void ask();
    return () => { here = false; window.clearTimeout(timer); };
  }, [id]);
  return now;
}

/** The run to show in the header of every other page. Says so when it ends. */
export function useGoing(route: Route, say: Studio["say"]): Job | null {
  const [id, setId] = useState<string | null>(null);
  const here = route.page === "job";
  useEffect(() => {
    if (here) return setId(null);
    let still = true;
    get<Runs>("/api/runs").then((r) => { if (still) setId(r.running?.id ?? null); }, () => {});     // the page itself says what is wrong
    return () => { still = false; };
  }, [route, here]);
  const { job } = useJob(id);
  useEffect(() => { if (job?.status === "done") say(`${job.name} has finished. It is under Runs.`); }, [job?.status, job?.name, say]);
  return job?.status === "running" ? job : null;
}

export function Running({ id }: { id: string }) {
  const { say } = useStudio(), { job, trouble } = useJob(id);
  const [lost, setLost] = useState(false), [stopping, setStopping] = useState(false), [problem, setProblem] = useState("");
  const setup = job?.plan_id ? `/plans/${job.plan_id}/review` : "/";

  useEffect(() => {
    if (job?.status === "done") {
      goInstead(`/runs/${job.run_id}/summary`);
      say("Run finished");
    } else if (job?.status === "stopped") {
      goInstead(setup);
      say("Run stopped. Your setup is kept.");
    }
  }, [job?.status]);
  useEffect(() => {
    // A finished run has the same id as its job.
    if (trouble === "lost") get(`/api/runs/${id}`).then(() => goInstead(`/runs/${id}/summary`), () => setLost(true));
  }, [trouble, id]);

  if (lost) return (
    <Ended title="This run was not finished" why="SocioSim was closed during this run, so it was not finished. Your setup is kept." setup={setup} />
  );
  if (job?.status === "error") return <Ended title="The run didn't finish" why={job.error ?? ""} setup={setup} />;
  if (!job) return trouble === "offline" ? <><Title name="Running" /><p role="alert">{AWAY}</p></> : null;

  const stop = async () => {
    setStopping(true);
    setProblem("");
    // Too late to stop once the result is being saved: the next answer says so.
    await send("POST", `/api/job/${id}/stop`).catch((e) => { setProblem(e instanceof ApiError ? e.message : String(e)); setStopping(false); });
  };
  const week = Math.ceil(job.day / 7), weeks = Math.ceil(job.days / 7);
  const where = job.phase === "saving" ? "Saving the results."
    : `${job.phase === "repeating" ? "Running it again to compare. " : ""}Week ${week} of ${weeks}`;
  return (
    <div className="running">
      <div>
        <Title name={`Running ${job.name}`} />
        <p className="lede">{where}{job.phase !== "saving" && `, day ${job.day}. ${timeLeft(job)}`}</p>
        <progress max={1} value={job.progress} aria-label="Progress" />
        <div className="row"><button className="btn" type="button" disabled={stopping} onClick={() => void stop()}>{stopping ? "Stopping" : "Stop run"}</button></div>
        <Problem>{trouble === "offline" ? AWAY : problem}</Problem>
        <Spoken text={where} />
        <p className="note">You can leave this page. The run carries on and appears under Runs when it is done. Keep SocioSim itself open.</p>
      </div>
      <Days job={job} weeks={weeks} />
    </div>
  );
}

const AWAY = "SocioSim isn't answering. Trying again.";

function Ended({ title, why, setup }: { title: string; why: string; setup: string }) {
  return (
    <>
      <Title name={title} />
      <p className="lede">{why}</p>
      <p><a className="btn main" href={`#${setup}`}>{setup === "/" ? "Go to your runs" : "Go to the setup"}</a></p>
    </>
  );
}

/** Read out by a screen reader: where the run is, at most once in ten seconds. */
function Spoken({ text }: { text: string }) {
  const [said, setSaid] = useState(""), last = useRef(-Infinity);
  useEffect(() => {
    const timer = window.setTimeout(() => { last.current = Date.now(); setSaid(text); }, Math.max(0, last.current + 10_000 - Date.now()));
    return () => window.clearTimeout(timer);
  }, [text]);
  return <p className="sr" role="status">{said}</p>;
}

/** A dot for each simulated day, a row for each week. */
const Days = ({ job, weeks }: { job: Job; weeks: number }) => (
  <svg className="days" viewBox={`0 0 280 ${weeks * 40}`} aria-hidden="true">
    {Array.from({ length: job.days }, (_, i) => (
      <circle key={i} cx={20 + 40 * (i % 7)} cy={20 + 40 * Math.floor(i / 7)} r={13}
        className={job.phase === "saving" || i < job.day - 1 ? "in" : i === job.day - 1 ? "now" : job.phase === "repeating" ? "once" : ""} />
    ))}
  </svg>
);
