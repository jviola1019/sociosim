// The last step: the whole plan in words, how big a run, and the button that starts it.
import { type SubmitEvent, useId, useRef, useState } from "react";
import { ApiError, send } from "../api.ts";
import type { Job, RunRefused } from "../api.gen.ts";
import { Control, useEditing } from "../control.tsx";
import { count } from "../format.ts";
import { type Section, get, inWords, minutesInWords } from "../model.ts";
import { go } from "../router.ts";
import { Group, Icon, More, Problem, Title, ToFix, useStudio } from "../ui.tsx";
import { type StepProps, goTo, named, saveNow, things, useAim, useFilledIn } from "./setup.tsx";

const LONG = 10;                // minutes

export function Review({ id, draft, warn, show, aim }: StepProps) {
  const { controls } = useStudio().controls, editing = useEditing(), { file, info } = editing, full = useFilledIn();
  const [asked, setAsked] = useState(false);
  const [refused, setRefused] = useState<{ why: string; job?: Job | null } | null>(null);
  const box = useRef<HTMLDivElement>(null), starting = useRef(false);
  const { check } = draft;
  useAim(aim);
  // What is typed on this page is named at its field, until Run is pressed.
  const wrong = check.problems.filter((p) => asked || info(p.path).step < 5);
  const notes = [...new Set(check.assumed.map((i) => i.note).filter(Boolean))];

  const run = async (e: SubmitEvent) => {
    e.preventDefault();
    if (starting.current) return;
    starting.current = true;
    try {
      const why = await saveNow(draft);
      setRefused(why ? { why } : null);
      if (why) return;
      if (draft.check.problems.length) {
        warn(draft.check.problems.map((p) => p.path));
        setAsked(true);
        window.setTimeout(() => goTo(box.current));
        return;
      }
      go(`/jobs/${(await send<Job>("POST", `/api/plans/${id}/run`)).id}`);
    } catch (e) {
      const body = e instanceof ApiError ? e.body as Partial<RunRefused> : {};
      setRefused({ why: body.error ?? String(e), job: body.job });
    } finally {
      starting.current = false;
    }
  };
  const size = `${count(check.gigabytes, 1)} GB of memory`, time = minutesInWords(check.minutes);
  return (
    <div className="setup">
      <div>
        <ToFix title={`Fix ${things(wrong)} before you run this`} problems={named(wrong, editing)} show={show} ref={box} />
        <Title name="Review and run">Check it, then run it</Title>
        <p className="lede">Everything you chose, in plain words.</p>
        <div className="review">
          {inWords(file, controls, full).map((part) => <Part key={part.title} id={id} part={part} show={show} />)}
          {notes.length > 0 && (
            <section aria-labelledby="assumed">
              <h2 id="assumed">What we assumed</h2>
              <ul>{notes.map((note) => <li key={note}>{note}</li>)}</ul>
            </section>
          )}
        </div>
        <div className="actions"><a className="btn" href={`#/plans/${id}/advertising`}>Back</a></div>
      </div>
      <form className="aside fields" noValidate onSubmit={(e) => void run(e)}>
        <h2 className="sr">Run</h2>
        <Control path="name" />
        <Sizes minutes={check.size_minutes} chosen={get(full, "run.simulated_people")} />
        <More title="Advanced" hint="exact size, random seed, repeat check">
          <Control path="run.simulated_people" />
          <Control path="run.random_seed" />
          <Control path="run.repeat_check" off={!check.can_repeat} />
        </More>
        <div>
          <button className="btn main wide" type="submit">Run simulation</button>
          {check.minutes >= LONG
            ? <p className="verdict note"><Icon name="warn" /><span>This is a long run: {time.toLowerCase()} and {size}. You can stop it at any time.</span></p>
            : <p className="note">{time} and {size}. You can stop it at any time.</p>}
          <Problem>{refused?.why}</Problem>
          {refused?.job && <p><a href={`#/jobs/${refused.job.id}`}>See how it is going</a></p>}
        </div>
      </form>
    </div>
  );
}

function Part({ id, part, show }: { id: string; part: Section; show: (path: string) => void }) {
  const heading = useId();
  return (
    <section aria-labelledby={heading}>
      <h2>
        <span id={heading}>{part.title}</span>
        {part.step && <a href={`#/plans/${id}/${part.step}`}>Edit<span className="sr"> {part.title.toLowerCase()}</span></a>}
      </h2>
      <dl>
        {part.rows.map(({ name, words, path }, i) => (
          <div key={i}>
            <dt>{path ? <a href={`#/plans/${id}/review`} onClick={(e) => { e.preventDefault(); show(path); }}>{name}</a> : name}</dt>
            <dd>{words}</dd>
          </div>
        ))}
      </dl>
    </section>
  );
}

function Sizes({ minutes, chosen }: { minutes: number[]; chosen: unknown }) {
  const { run_sizes } = useStudio().controls, { choose } = useEditing(), name = useId();
  return (
    <Group legend="How big a run?" help="A bigger crowd is steadier and takes longer." className="choices">
      {run_sizes.map((size, i) => (
        <label className="choice" key={size.people}>
          <input type="radio" name={name} aria-label={size.name} aria-describedby={`${name}-${i}`} checked={chosen === size.people}
            onChange={() => choose("run.simulated_people", size.people)} />
          <span><b>{size.name}</b><span id={`${name}-${i}`}><i>{minutesInWords(minutes[i] ?? 0)}</i> <small>{size.help}</small></span></span>
        </label>
      ))}
    </Group>
  );
}
