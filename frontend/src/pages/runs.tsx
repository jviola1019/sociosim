// Where everything starts: a new plan, plans that were left, and the finished runs.
import { type ReactNode, type SubmitEvent, useEffect, useRef, useState } from "react";
import { ApiError, download, get, send, told } from "../api.ts";
import type { Headline, Plan, PlanRow, Plans, RunDetail, RunRow, Runs } from "../api.gen.ts";
import { count, decimals, moment, money, range } from "../format.ts";
import { type PlanFile, copyOf } from "../model.ts";
import { go } from "../router.ts";
import { Icon, type Item, Menu, Problem, Title, useAnswer, useStudio } from "../ui.tsx";

const FEW = 5;                          // plans shown before "Show all"
const BIGGEST = 2_000_000;              // what the server takes
const CHANGED = "sociosim-list";        // an undo can come after the reader has left this page and come back

export const saveToFile = (file: PlanFile) =>
  download(`${file.name || "New plan"}.json`, new Blob([JSON.stringify(file, null, 2)], { type: "application/json" }));

async function readPlan(from: File): Promise<PlanFile> {
  if (!from.size) throw new Error("This file is empty.");
  if (from.size > BIGGEST) throw new Error("This file is too big to be a plan.");
  const read = await from.text().then(JSON.parse).catch(() => null);
  const plan: unknown = read?.report ? read.plan : read;              // from "Everything, for a check"
  if (!plan || typeof plan !== "object" || Array.isArray(plan)) throw new Error("This is not a plan SocioSim can open.");
  return plan as PlanFile;
}

/** The plan of a run, by the name the run has now. */
const planOf = async (run: string): Promise<PlanFile> => {
  const { plan, name } = await get<RunDetail>(`/api/runs/${run}`);
  return { ...plan, name };
};
const focus = (id: string) => window.setTimeout(() => document.getElementById(id)?.focus());

export function RunsPage({ going, folder }: { going: string | undefined; folder: string }) {
  const { controls, preferences, say } = useStudio();
  const { answer, problem, again } = useAnswer(
    () => Promise.all([get<Plans>("/api/plans"), get<Runs>("/api/runs")]), going);
  const [refused, setRefused] = useState(""), [picked, setPicked] = useState<string[]>([]);
  const busy = useRef(false);

  useEffect(() => {
    const changed = () => void again();
    addEventListener(CHANGED, changed);
    return () => removeEventListener(CHANGED, changed);
  }, []);

  /** Make a plan and open it. A second press while it is being made does nothing. */
  const start = async (file: PlanFile | Promise<PlanFile>, tell: (text: string) => void = setRefused) => {
    if (busy.current) return;
    busy.current = true;
    tell("");
    try {
      go(`/plans/${(await send<Plan>("POST", "/api/plans", { file: await file })).id}/product`);
    } catch (e) {
      tell(told(e));
    }
    busy.current = false;
  };
  const act = async (what: () => Promise<void>) => {
    try {
      await what();
    } catch (e) {
      const gone = e instanceof ApiError && e.status === 404;
      say(gone ? "This was deleted in another window." : told(e));
      if (gone) void again();
    }
  };
  const duplicate = (file: PlanFile | Promise<PlanFile>) => act(async () => {
    const copy = copyOf(await file);
    await send("POST", "/api/plans", { file: copy });
    await again();
    say(`${copy.name} is under Not run yet`);
  });
  const remove = (kind: "plans" | "runs", id: string, name: string) => act(async () => {
    await send("DELETE", `/api/${kind}/${id}`);
    setPicked((all) => all.filter((x) => x !== id));
    await again();
    say(`${name} deleted`, () => {
      send("POST", `/api/${kind}/${id}/restore`).then(() => { dispatchEvent(new Event(CHANGED)); window.setTimeout(() => focus(id), 100); },
        (e) => say(e instanceof ApiError && e.status === 404 ? "Too late to bring it back." : told(e)));
    });
  });

  const plans = answer?.[0].plans ?? [], runs = answer?.[1].saved ?? [];
  const blank = { currency: preferences.new_currency, products: [{}], audience: {}, campaigns: [{}] };
  return (
    <>
      <div className="lead">
        <Title name="Runs">Plan an ad campaign before you pay for it</Title>
        <p className="lede">Describe what you sell and what you want to spend. SocioSim shows your ads to simulated people and works out what might come back.</p>
      </div>
      <section aria-labelledby="start">
        <h2 id="start" className="sr">Start a plan</h2>
        <div className="starts">
          <button className="start blank" type="button" onClick={() => void start(blank)}>
            <Icon name="plus" /><b>Blank plan</b><small>Start from nothing</small>
          </button>
          {controls.starters.map((s) => (
            <button className="start" type="button" key={s.id} onClick={() => void start(s.file)}><b>{s.name}</b><small>{s.help}</small></button>
          ))}
        </div>
        <p className="from-file">
          Saved a plan before?{" "}
          <label className="btn">
            Open a file
            <input className="sr" type="file" accept=".json,application/json" onChange={(e) => {
              const chosen = e.target.files?.[0];
              e.target.value = "";              // so the same file can be chosen again
              if (chosen) void start(readPlan(chosen));
            }} />
          </label>
        </p>
        <Problem>{refused}</Problem>
      </section>
      {problem !== undefined && (
        <section>
          <Problem>{told(problem)}</Problem>
          <button className="btn" type="button" onClick={() => void again()}>Try again</button>
        </section>
      )}
      {plans.length > 0 && <Waiting plans={plans} open={(p) => planFile(p.id)} act={act} duplicate={duplicate} remove={remove} />}
      {answer && (
        <Finished runs={runs} picked={picked} setPicked={setPicked}
          edit={(id) => void start(planOf(id), say)} items={(run, rename) => [
            { text: "Rename", icon: "edit", act: rename },
            ...(run.headline ? [
              { text: "Duplicate as a new plan", icon: "copy", act: () => void duplicate(planOf(run.id)) },
              { text: "Save plan to a file", icon: "file", act: () => void act(async () => saveToFile(await planOf(run.id))) },
            ] satisfies Item[] : []),
            { text: "Delete", icon: "trash", bad: true, act: () => void remove("runs", run.id, run.name) },
          ]}
          rename={(id, name) => act(async () => { await send("PUT", `/api/runs/${id}`, { name }); await again(); focus(id); })} />
      )}
      {answer && !plans.length && !runs.length && (
        <p className="note">Plans and runs are read from <span className="path">{folder}</span>. If yours are missing, start SocioSim once from the folder you used before. They are then copied here.</p>
      )}
    </>
  );
}

const planFile = async (id: string) => (await get<Plan>(`/api/plans/${id}`)).file as PlanFile;

function Waiting({ plans, open, act, duplicate, remove }: {
  plans: PlanRow[];
  open: (plan: PlanRow) => Promise<PlanFile>;
  act: (what: () => Promise<void>) => Promise<void>;
  duplicate: (file: Promise<PlanFile>) => Promise<void>;
  remove: (kind: "plans", id: string, name: string) => Promise<void>;
}) {
  const [all, setAll] = useState(false);
  return (
    <section aria-labelledby="waiting">
      <h2 id="waiting">Not run yet</h2>
      <ul className="waiting">
        {(all ? plans : plans.slice(0, FEW)).map((p) => {
          const name = p.name || "New plan";
          return (
            <li key={p.id}>
              <span>{name}<small>Changed {moment(p.updated_at)}</small></span>
              <span className="do">
                <a className="btn quiet" id={p.id} href={`#/plans/${p.id}/product`}>Continue<span className="sr"> {name}</span></a>
                <More name={name} items={[
                  { text: "Duplicate", icon: "copy", act: () => void duplicate(open(p)) },
                  { text: "Save to a file", icon: "file", act: () => void act(async () => saveToFile(await open(p))) },
                  { text: "Delete", icon: "trash", bad: true, act: () => void remove("plans", p.id, name) },
                ]} />
              </span>
            </li>
          );
        })}
      </ul>
      {!all && plans.length > FEW && <button className="link" type="button" onClick={() => setAll(true)}>Show all {plans.length}</button>}
    </section>
  );
}

const More = ({ name, items }: { name: string; items: Item[] }) => (
  <Menu className="icon" label={`More for ${name}`} items={items}><Icon name="more" /></Menu>
);

function Finished({ runs, picked, setPicked, edit, items, rename }: {
  runs: RunRow[];
  picked: string[];
  setPicked: (how: (all: string[]) => string[]) => void;
  edit: (id: string) => void;
  items: (run: RunRow, rename: () => void) => Item[];
  rename: (id: string, name: string) => Promise<void>;
}) {
  const { say } = useStudio();
  const [naming, setNaming] = useState("");
  const kept = runs.filter((r) => r.headline), both = picked.length === 2;
  const currencies = new Set(kept.map((r) => r.headline?.currency));
  const shared = currencies.size === 1 && scaleFor(kept.flatMap((r) => (r.headline ? [r.headline] : [])));
  const pick = (id: string, on: boolean) => setPicked((all) => (on ? [...all, id].slice(-2) : all.filter((x) => x !== id)));
  return (
    <section aria-labelledby="runs">
      <div className="head">
        <h2 id="runs">Your runs</h2>
        {kept.length > 1 && (
          <button className="btn" type="button" aria-disabled={!both}
            onClick={() => (both ? go(`/compare/${picked.join("/")}`) : say("Choose two runs first."))}>
            {both ? "Compare 2 runs" : "Choose 2 runs to compare"}
          </button>
        )}
      </div>
      {!runs.length ? <p>No runs yet. Start a plan above.</p> : <>
        <table className="runs stack" aria-labelledby="runs">
          <thead>
            <tr>
              <th scope="col">Run</th><th scope="col">Spent</th><th scope="col" className="land">{LANDS}</th>
              <th scope="col">Expected</th><th scope="col">Lose money</th><th scope="col"><span className="sr">Actions</span></th>
            </tr>
          </thead>
          <tbody>
            {runs.map((r) => {
              const h = r.headline;
              return (
                <tr key={r.id}>
                  <th scope="row" className="wide">
                    <span className="name">
                      {kept.length > 1 && (h ? (
                        <label className="hit"><input type="checkbox" aria-label={`Compare ${r.name}`} checked={picked.includes(r.id)} onChange={(e) => pick(r.id, e.target.checked)} /></label>
                      ) : <span className="hit" />)}
                      {naming === r.id
                        ? <Naming name={r.name} done={(name) => { setNaming(""); if (name) void rename(r.id, name); else focus(r.id); }} />
                        : (
                          <span>
                            {h ? <a id={r.id} href={`#/runs/${r.id}/summary`}>{r.name}</a> : r.name}
                            <small>{h ? `${count(h.simulated_people)} people, ${moment(r.created_at)}` : "Saved before plans existed, so it can be read but not run again"}</small>
                          </span>
                        )}
                    </span>
                  </th>
                  {h ? <>
                    <Cell label="Spent">{money(h.spend_minor, h.currency, 0)}</Cell>
                    <Cell label={LANDS} className="land wide"><Lands h={h} shared={shared} /></Cell>
                    <Cell label="Expected">{h.views && h.kept_minor !== null ? money(h.kept_minor, h.currency, 0) : null}</Cell>
                    <Cell label="Lose money">{h.losing === null ? null : `${h.losing} of 50`}</Cell>
                  </> : <td colSpan={4} className="wide" />}
                  <td className="wide">
                    <span className="do">
                      {h ? <button className="btn quiet" type="button" onClick={() => edit(r.id)}>Edit and run again</button>
                        : <a className="btn quiet" id={r.id} href={`#/runs/${r.id}/summary`}>Read<span className="sr"> {r.name}</span></a>}
                      <More name={r.name} items={items(r, () => setNaming(r.id))} />
                    </span>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
        {shared && <p className="note">The mark on each bar is the expected result, and the thin line is break even. All runs share one scale, so their bars can be compared.</p>}
      </>}
    </section>
  );
}

const LANDS = "Left after product and ads, 8 in 10 launches";
const Cell = ({ label, className, children }: { label: string; className?: string; children: ReactNode }) => <td data-label={label} className={className}>{children}</td>;

/** Where an amount stands, in percent of one scale that holds every run. False: no run has a bar. */
function scaleFor(all: Headline[]) {
  const ends = all.flatMap((h) => [h.low_minor, h.high_minor, h.low_minor === null ? null : h.kept_minor]).filter((v) => v !== null);
  const low = Math.min(0, ...ends), size = Math.max(0, ...ends) - low;
  return ends.length > 0 && size > 0 && ((v: number) => ((v - low) / size) * 100);
}

function Lands({ h, shared }: { h: Headline; shared: false | ((minor: number) => number) }) {
  if (h.low_minor === null || h.high_minor === null)
    return <small>{!h.views ? "The ads did not run" : h.kept_minor === null ? "Cost not entered" : "Not worked out"}</small>;
  const says = range(h.low_minor, h.high_minor, (v) => money(v, h.currency, 0));
  return !shared ? says : (
    <div role="img" aria-label={says}>
      <u style={{ left: `${shared(0)}%` }} />
      <i style={{ left: `${shared(h.low_minor)}%`, right: `${100 - shared(h.high_minor)}%` }} />
      <b style={{ left: `${shared(h.kept_minor ?? 0)}%` }} />
    </div>
  );
}

/** What came back for each dollar, euro or yen. */
export const back = (share: number, currency: string) => money(share * 10 ** decimals(currency), currency);

function Naming({ name, done }: { name: string; done: (name: string) => void }) {
  const [typed, setTyped] = useState(name);
  const keep = (e: SubmitEvent) => { e.preventDefault(); if (typed.trim()) done(typed.trim() === name ? "" : typed.trim()); };
  return (
    <form className="naming" onSubmit={keep} onKeyDown={(e) => { if (e.key === "Escape") done(""); }}>
      <input className="text" aria-label="Name of this run" autoFocus required maxLength={100} value={typed}
        onFocus={(e) => e.target.select()} onChange={(e) => setTyped(e.target.value)} />
      <button className="btn" type="submit">Save</button>
      <button className="btn quiet" type="button" onClick={() => done("")}>Cancel</button>
    </form>
  );
}
