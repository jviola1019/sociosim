// A field of the plan. What it is called, accepts and says comes from the server.
import { type ChangeEvent, type ReactNode, createContext, useContext, useId, useState } from "react";
import type { ControlInfo } from "./api.gen.ts";
import { LOCALE, amountInField, decimals, inField, plain, readNumber, symbol, toMinor } from "./format.ts";
import { type PlanFile, get } from "./model.ts";
import { Field, type FieldInput, Group, PickMany, Picks, Problem } from "./ui.tsx";

export interface Editing {
  file: PlanFile;
  currency: string;
  info: (path: string) => ControlInfo;
  /** Our starting value for a place where nothing was entered. */
  ours: (path: string) => unknown;
  note: (path: string) => string | undefined;
  change: (path: string, value: unknown) => void;
  /** A complete answer, such as a pressed button: nothing more will be typed. */
  choose: (path: string, value: unknown) => void;
  leave: (path: string) => void;
  /** What is wrong there, once it is time to say so. */
  error: (path: string) => string;
}
export const EditingContext = createContext<Editing | null>(null);
export function useEditing(): Editing {
  const editing = useContext(EditingContext);
  if (!editing) throw new Error("used outside of a plan");
  return editing;
}

type Kind = ControlInfo["kind"];

function write(value: unknown, kind: Kind, unit: string, currency: string): string {
  if (typeof value !== "number") return typeof value === "string" ? value : "";
  if (kind === "money") return amountInField(value, currency);
  if (kind === "percent") return inField(Number((value * 100).toPrecision(12)));
  return unit ? inField(value) : plain(value, LOCALE);
}

/** For the file: a number, or the text itself if it cannot be read as one. */
function read(text: string, kind: Kind, currency: string): number | string | undefined {
  if (!text.trim()) return undefined;
  if (kind === "text") return text;
  const n = readNumber(text, LOCALE);
  if (n === null) return text;
  if (kind === "money") return toMinor(n, currency) ?? text;
  return kind === "percent" ? Number((n / 100).toPrecision(12)) : n;
}

/** The server cannot tell "12.5" yen from "abc". */
export function whyNot(message: string, value: unknown, kind: Kind, currency: string): string {
  if (!message || kind !== "money" || typeof value !== "string" || readNumber(value, LOCALE) === null) return message;
  const digits = decimals(currency);
  return digits ? `Amounts in ${currency} have at most ${digits} decimals.` : `Amounts in ${currency} have no decimals.`;
}

/** Shows what is typed while it is typed, and what it was read as afterwards. */
function Typed({ path, kind, unit = "", owner = path, input, disabled = false }: {
  path: string;
  kind: Kind;
  unit?: string;
  owner?: string;               // the control to check, for one part of it
  input: FieldInput;
  disabled?: boolean;
}) {
  const { file, currency, info, ours, change, leave } = useEditing();
  const [typing, setTyping] = useState<string | null>(null);
  const id = useId();
  const entered = get(file, path), start = entered ?? ours(path);
  const isOurs = typing === null && (entered ?? null) === null && typeof start === "number";
  const about = [input["aria-describedby"], unit && `${id}-unit`, isOurs && `${id}-ours`].filter(Boolean).join(" ");
  const { looks, max_length: most } = info(owner);
  const same = {
    ...input, "aria-describedby": about || undefined, disabled, autoComplete: "off",
    className: [kind === "text" && "text", isOurs && "ours"].filter(Boolean).join(" ") || undefined,
    value: typing ?? write(start, kind, unit, currency),
    onChange: (e: ChangeEvent<HTMLInputElement | HTMLTextAreaElement>) => { setTyping(e.target.value); change(path, read(e.target.value, kind, currency)); },
    onBlur: () => { setTyping(null); leave(owner); },
  };
  // The wording of an ad is often pasted. It is not cut, so nothing is lost without a word.
  const box = looks && (most ?? 0) > 100 ? <textarea {...same} rows={3} />
    : <input {...same} inputMode={kind === "text" ? undefined : "decimal"} maxLength={looks ? undefined : most ?? undefined} />;
  if (kind === "text") return box;
  return (
    <div className="box">
      {kind === "money" && <span id={`${id}-unit`}>{symbol(currency)}</span>}
      {box}
      {kind !== "money" && unit && <span id={`${id}-unit`}>{unit}</span>}
      {isOurs && <span className="sr" id={`${id}-ours`}>Our starting value</span>}
    </div>
  );
}

export function Control({ path, label, help, only = () => true, off = false }: {
  path: string;
  only?: (choice: string) => boolean;
  label?: string;
  help?: ReactNode;
  off?: boolean;                // does not apply now
}) {
  const plan = useEditing(), info = plan.info(path);
  const value = get(plan.file, path) ?? plan.ours(path);
  const named = label ?? info.label;
  const about = off ? `Applies when ${info.when}.` : (help ?? (info.help || undefined));
  const error = whyNot(plan.error(path), get(plan.file, path), info.kind, plan.currency);
  const options = info.choices.filter((c) => only(c.value)).map((c) => [c.value, c.name] as const);

  if (info.kind === "one") return (
    <Picks id={path} legend={named} help={about} error={error} options={options} value={String(value)} onChange={(v) => plan.choose(path, v)} />
  );
  if (info.kind === "many") return (
    <PickMany id={path} legend={named} help={about} error={error} options={options} value={(value ?? []) as string[]} onChange={(v) => plan.choose(path, v)} />
  );
  if (info.kind === "each") return (
    <Group id={path} legend={named} help={about} error={error} className="two">
      {options.map(([one, name]) => (
        <Field key={one} label={name}>
          {(input) => <Typed path={`${path}.${one}`} owner={path} kind="percent" unit={info.unit} input={input} />}
        </Field>
      ))}
    </Group>
  );
  const long = info.looks && typeof value === "string" ? [...value].length : 0, most = info.max_length ?? 0;
  if (info.kind === "switch") return <Switch path={path} label={named} help={about} error={error} on={value === true && !off} off={off} />;
  return (
    <Field id={path} label={named} help={about} error={error}
      beside={long > 0 && <span className={long > most ? "count over-long" : "count"} id={`${path}-count`}>{long} of {most}</span>}>
      {(input) => {
        const described = [input["aria-describedby"], long > 0 && `${path}-count`].filter(Boolean).join(" ") || undefined;
        const typed = <Typed path={path} kind={info.kind} unit={info.unit} input={{ ...input, "aria-describedby": described }} disabled={off} />;
        if (info.kind !== "percent") return typed;
        return (
          <div className="slide">
            <input type="range" aria-label={named} disabled={off} min={(info.low ?? 0) * 100} max={(info.high ?? 1) * 100} step={1}
              value={typeof value === "number" ? Math.round(value * 100) : 0}
              onChange={(e) => plan.choose(path, Number(e.target.value) / 100)} />
            {typed}
          </div>
        );
      }}
    </Field>
  );
}

function Switch({ path, label, help, error, on, off }: { path: string; label: string; help: ReactNode; error: string; on: boolean; off: boolean }) {
  const { choose } = useEditing();
  return (
    <div className="field">
      <div className="switch">
        <span>
          <label htmlFor={path}>{label}</label>
          {help && <span className="help" id={`${path}-help`}>{help}</span>}
        </span>
        <input type="checkbox" role="switch" id={path} aria-describedby={help ? `${path}-help` : undefined} checked={on} disabled={off}
          onChange={(e) => choose(path, e.target.checked)} />
      </div>
      <Problem>{error}</Problem>
    </div>
  );
}

/** A rate as low guess, expected and high guess. */
export function Guesses({ path }: { path: string }) {
  const plan = useEditing(), info = plan.info(path);
  const all = [[`${path}_low`, "Low guess"], [path, "Expected"], [`${path}_high`, "High guess"]] as const;
  const wrong = all.map(([at]) => plan.error(at)).find(Boolean) ?? "";
  return (
    <Group legend={info.label} help={plan.note(path) ?? info.help} error={wrong} className="three">
      {all.map(([at, name]) => (
        <div key={at}>
          <label className="small soft" htmlFor={at}>{name}</label>
          <Typed path={at} kind="percent" unit="%" input={{ id: at, "aria-describedby": undefined, "aria-invalid": plan.error(at) ? true : undefined }} />
        </div>
      ))}
    </Group>
  );
}
