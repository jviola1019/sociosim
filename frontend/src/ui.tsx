// The pieces every page is made of.
import { type ComponentProps, type KeyboardEvent, type ReactNode, type Ref, type ToggleEvent, createContext, useContext, useEffect, useId, useRef, useState } from "react";
import { createPortal } from "react-dom";
import type { Controls, Currency, Preferences } from "./api.gen.ts";
import { ApiError, told } from "./api.ts";
import { currencyName } from "./format.ts";
import { moved } from "./router.ts";

export type Change = (change: (p: Preferences) => Preferences) => void;

/** What every page can use. */
export interface Studio {
  controls: Controls;
  preferences: Preferences;
  change: Change;
  openPreferences: (at?: "pictures") => void;
  /** Show a message for a moment. With `undo` it has a button, and stays longer. */
  say: (text: string, undo?: () => void) => void;
  bar: HTMLElement | null;
  tabs: HTMLElement | null;
}
export const StudioContext = createContext<Studio | null>(null);
export const useStudio = (): Studio => {
  const studio = useContext(StudioContext);
  if (!studio) throw new Error("used outside of the studio");
  return studio;
};

/** Whether this is the report to print: everything stands still, and nothing can be pressed. */
export const Paper = createContext(false);
export const usePaper = () => useContext(Paper);

/** A button that is part of the text. On paper only its words are left. */
export const Press = ({ children, ...button }: ComponentProps<"button">) =>
  (usePaper() ? <>{children}</> : <button type="button" {...button}>{children}</button>);

/** A part of a page, named by its heading. */
export function Block({ title, className, children }: { title: ReactNode; className?: string; children: ReactNode }) {
  const id = useId();
  return <section className={className} aria-labelledby={id}><h2 id={id}>{title}</h2>{children}</section>;
}

/** What a page adds to the header, and to the row below it. */
export function Around({ bar, tabs }: { bar: ReactNode; tabs: ReactNode }) {
  const studio = useStudio();
  return <>{studio.bar && createPortal(bar, studio.bar)}{studio.tabs && createPortal(tabs, studio.tabs)}</>;
}

// Something that appears while the mouse button is down moves the page, and the
// click then misses its button. So it waits for the release.
let held: (() => void)[] | null = null;
addEventListener("pointerdown", () => { held = []; }, true);
for (const end of ["pointerup", "pointercancel"])
  addEventListener(end, () => window.setTimeout(() => {
    const all = held ?? [];
    held = null;
    for (const now of all) now();
  }), true);
export const afterPress = (now: () => void) => { if (held) held.push(now); else now(); };

const PATHS = {
  check: "M4 12.5l5 5L20 6.5",
  close: "M6 6l12 12M18 6L6 18",
  plus: "M12 5v14M5 12h14",
  gear: "M4 7h10M18 7h2M4 17h2M10 17h10M14 4.5v5M10 14.5v5",
  right: "M9 6l6 6-6 6",
  warn: "M12 4L2.5 20h19L12 4zM12 10v4.5M12 17.4v.1",
  down: "M6 9l6 6 6-6",
  more: "M5 12h.1M12 12h.1M19 12h.1",
  edit: "M4 20l1-4L16 5l3 3L8 19z",
  copy: "M9 9h11v11H9zM5 15H4V4h11v1",
  file: "M6 3h8l4 4v14H6zM14 3v4h4",
  print: "M7 9V4h10v5M7 17H4V9h16v8h-3M7 14h10v6H7z",
  sheet: "M4 5h16v14H4zM4 10h16M10 5v14",
  trash: "M5 7h14M10 7V4h4v3M7 7l1 13h8l1-13",
  heart: "M12 20s-7-4.4-7-9.6A4.1 4.1 0 0 1 12 7.6a4.1 4.1 0 0 1 7 2.8C19 15.6 12 20 12 20z",
  share: "M17 3l4 4-4 4M21 7H9a5 5 0 0 0-5 5v1M7 21l-4-4 4-4M3 17h12a5 5 0 0 0 5-5v-1",
  eye: "M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12zM12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6z",
  person: "M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM4 21a8 8 0 0 1 16 0",
};

export const Icon = ({ name }: { name: keyof typeof PATHS }) => (
  <svg className="i" viewBox="0 0 24 24" aria-hidden="true"><path d={PATHS[name]} /></svg>
);

/** A small crowd, like the one on the pages. */
export const Mark = () => (
  <svg viewBox="0 0 26 26" aria-hidden="true">
    {Array.from({ length: 19 }, (_, i) => {
      const far = 2.75 * Math.sqrt(i), turn = i * 2.39996;
      return <circle key={i} cx={13 + far * Math.cos(turn)} cy={13 + far * Math.sin(turn)} r={i < 7 ? 1.7 : i < 13 ? 1.3 : 0.9} />;
    })}
  </svg>
);

/** The heading of a page. Coming from another page, the reader starts here. */
export function Title({ name, children = name }: { name: string; children?: ReactNode }) {
  const heading = useRef<HTMLHeadingElement>(null), paper = usePaper();
  useEffect(() => { if (!paper) document.title = `${name} | SocioSim Studio`; }, [name]);
  useEffect(() => {
    if (paper || !moved()) return;
    scrollTo(0, 0);
    heading.current?.focus({ preventScroll: true });
  }, []);
  if (paper) return <p className="finding">{children}</p>;          // its chapter has the heading
  return <h1 ref={heading} tabIndex={-1}>{children}</h1>;
}

/** What has to be fixed, each a way to its field. */
export function ToFix({ title, problems, show, ref }: {
  title: string;
  problems: { path: string; message: string }[];
  show: (path: string) => void;
  ref?: Ref<HTMLDivElement>;
}) {
  const heading = useId();
  if (!problems.length) return null;
  return (
    <div className="problems" role="group" aria-labelledby={heading} tabIndex={-1} ref={ref}>
      <h2 id={heading}>{title}</h2>
      <ul>{problems.map((p) => <li key={p.path}><button className="link" type="button" onClick={() => show(p.path)}>{p.message}</button></li>)}</ul>
    </div>
  );
}

export const Missing = () => (
  <>
    <Title name="Nothing here" />
    <p className="lede">The address may be wrong, or what it showed was deleted.</p>
    <p><a href="#/">Go to your runs</a></p>
  </>
);

/** What the server answers. Asked again by `again`, and whenever `when` changes. */
export function useAnswer<T>(load: () => Promise<T>, when = ""): { answer?: T; problem?: unknown; again: () => Promise<void> } {
  const [now, setNow] = useState<{ answer?: T; problem?: unknown }>({}), asked = useRef(0);
  const again = async () => {
    const mine = ++asked.current;
    const next = await load().then((answer) => ({ answer, problem: undefined }), (problem: unknown) => ({ problem }));
    if (mine === asked.current) setNow((last) => ({ ...last, ...next }));
  };
  useEffect(() => { void again(); return () => { asked.current++; }; }, [when]);
  return { ...now, again };
}

/** A page whose contents did not come. */
export const Trouble = ({ title, problem, again }: { title: string; problem: unknown; again: () => void }) =>
  (problem instanceof ApiError && problem.status === 404 ? <Missing /> : (
    <>
      <Title name={title} />
      <Problem>{told(problem)}</Problem>
      <button className="btn" type="button" onClick={again}>Try again</button>
    </>
  ));

export interface FieldInput {
  id: string;
  "aria-describedby": string | undefined;
  "aria-invalid": true | undefined;
}

export function Field({ id: given, label, beside, help, error, children }: {
  id?: string;
  label: ReactNode;
  beside?: ReactNode;           // at the end of the label's line
  help?: ReactNode;
  error?: string;
  children: (input: FieldInput) => ReactNode;
}) {
  const own = useId(), id = given ?? own;
  const about = [help && `${id}-help`, error && `${id}-error`].filter(Boolean).join(" ");
  return (
    <div className="field">
      {beside}
      <label htmlFor={id}>{label}</label>
      {help && <p className="help" id={`${id}-help`}>{help}</p>}
      {children({ id, "aria-describedby": about || undefined, "aria-invalid": error ? true : undefined })}
      <Problem id={`${id}-error`}>{error}</Problem>
    </div>
  );
}

/** A table that scrolls sideways on a small screen, also by keyboard. */
export const Wide = ({ label, children }: { label: string; children: ReactNode }) => (
  <div className="scroll" tabIndex={0} role="region" aria-label={label}>{children}</div>
);

/** Read out as soon as it has something to say. */
export const Problem = ({ id, children }: { id?: string; children?: ReactNode }) => (
  <div className="err" id={id} role="alert">{children && <><Icon name="warn" /><span>{children}</span></>}</div>
);

/** Several inputs under one question. */
export function Group({ id, legend, help, error, className = "picks", children }: {
  id?: string;
  legend: ReactNode;
  help?: ReactNode;
  error?: string;
  className?: string;
  children: ReactNode;
}) {
  const own = useId(), at = id ?? own;
  const about = [help && `${at}-help`, error && `${at}-error`].filter(Boolean).join(" ");
  return (
    <fieldset className="field" id={id} aria-describedby={about || undefined}>
      <legend>{legend}</legend>
      {help && <p className="help" id={`${at}-help`}>{help}</p>}
      <div className={className}>{children}</div>
      <Problem id={`${at}-error`}>{error}</Problem>
    </fieldset>
  );
}

type Options<T> = readonly (readonly [T, string])[];
interface Asked { id?: string; legend: ReactNode; help?: ReactNode; error?: string }

/** Pick one. */
export function Picks<T extends string>({ value, options, onChange, ...asked }: Asked & {
  value: T;
  options: Options<T>;
  onChange: (value: T) => void;
}) {
  const name = useId();
  if (usePaper()) return null;
  return (
    <Group {...asked}>
      {options.map(([option, text]) => (
        <label className="pick" key={option}>
          <input type="radio" name={name} checked={option === value} onChange={() => onChange(option)} />
          <span><Icon name="check" />{text}</span>
        </label>
      ))}
    </Group>
  );
}

/** Pick any number. They keep the order of the options. */
export function PickMany<T extends string>({ value, options, onChange, ...asked }: Asked & {
  value: T[];
  options: Options<T>;
  onChange: (value: T[]) => void;
}) {
  const toggle = (one: T) => onChange(options.map(([o]) => o).filter((o) => (o === one) !== value.includes(o)));
  return (
    <Group {...asked}>
      {options.map(([option, text]) => (
        <label className="pick" key={option}>
          <input type="checkbox" checked={value.includes(option)} onChange={() => toggle(option)} />
          <span><Icon name="check" />{text}</span>
        </label>
      ))}
    </Group>
  );
}

/** A section that starts closed. */
export const More = ({ title, hint, children }: { title: string; hint: string; children: ReactNode }) => (
  <details className="more">
    <summary><Icon name="right" /><span>{title} <small>{hint}</small></span></summary>
    <div className="fields">{children}</div>
  </details>
);

export const currencyOptions = (currencies: Currency[]) =>
  currencies.map(({ code }) => ({ code, name: currencyName(code) }))
    .sort((a, b) => a.name.localeCompare(b.name))
    .map(({ code, name }) => <option key={code} value={code}>{name} ({code})</option>);

export interface Item { text: string; icon: keyof typeof PATHS; act: () => void; bad?: boolean }

const WIDEST = 262;             // a menu, with room beside it

/** A button with a short list of things to do. */
export function Menu({ className, label, items, children }: { className: string; label?: string; items: Item[]; children: ReactNode }) {
  const id = useId(), button = useRef<HTMLButtonElement>(null), list = useRef<HTMLDivElement>(null);
  const close = () => list.current?.hidePopover();
  const place = (e: ToggleEvent<HTMLElement>) => {
    const at = button.current?.getBoundingClientRect(), { style } = e.currentTarget;
    const { clientWidth, clientHeight } = document.documentElement;
    if (e.newState !== "open" || !at) return;
    e.currentTarget.querySelector("button")?.setAttribute("autofocus", "");       // the browser starts there
    const left = at.left + WIDEST < clientWidth || at.right < WIDEST, below = at.bottom + items.length * 44 + 24 < clientHeight || at.top < clientHeight / 2;
    style.left = left ? `${Math.max(12, Math.min(at.left, clientWidth - WIDEST))}px` : "auto";
    style.right = left ? "auto" : `${Math.max(12, clientWidth - at.right)}px`;
    style.top = below ? `${at.bottom + 6}px` : "auto";
    style.bottom = below ? "auto" : `${clientHeight - at.top + 6}px`;
    style.transformOrigin = `${left ? "left" : "right"} ${below ? "top" : "bottom"}`;
  };
  const opened = (e: ToggleEvent<HTMLElement>) => {
    if (e.newState === "open") for (const moves of ["scroll", "resize"]) addEventListener(moves, close, { once: true });
  };
  const keys = (e: KeyboardEvent<HTMLElement>) => {
    const all = [...e.currentTarget.querySelectorAll("button")], at = all.findIndex((b) => b === document.activeElement);
    const to = { ArrowDown: at + 1, ArrowUp: at - 1, Home: 0, End: -1 }[e.key];
    if (e.key === "Tab") close();
    if (to === undefined) return;
    e.preventDefault();
    all.at(to % all.length)?.focus();
  };
  return (
    <>
      <button className={className} type="button" aria-haspopup="menu" aria-label={label} popoverTarget={id} ref={button}>{children}</button>
      <div className="menu" role="menu" aria-label={label ?? "Plan"} popover="auto" id={id} ref={list} onBeforeToggle={place} onToggle={opened} onKeyDown={keys}>
        {items.map((i) => (
          <button className={i.bad ? "no" : undefined} type="button" role="menuitem" tabIndex={-1} key={i.text}
            onClick={() => { close(); i.act(); }}><Icon name={i.icon} />{i.text}</button>
        ))}
      </div>
    </>
  );
}

export interface Message { text: string; undo?: () => void; n: number }

/** Gone after a while, but never while someone is on it. */
export function Toast({ message, onGone }: { message: Message | null; onGone: () => void }) {
  const box = useRef<HTMLDivElement>(null), timer = useRef(0);
  const wait = () => {
    window.clearTimeout(timer.current);
    if (message) timer.current = window.setTimeout(onGone, message.undo ? 10_000 : 4000);
  };
  const stay = () => window.clearTimeout(timer.current);
  useEffect(() => {
    wait();
    // The button that led here is gone, so the next key press starts from Undo.
    const undo = box.current?.querySelector("button");
    undo?.focus({ preventScroll: true });
    if (undo?.matches(":focus-visible")) stay();
    return stay;
  }, [message?.n]);
  return (
    <div className="toast" role="status" ref={box} onPointerEnter={stay} onPointerLeave={wait} onBlur={wait}>
      {message && (
        <div key={message.n}>
          <span>{message.text}</span>
          {message.undo && <button className="link" type="button" onClick={() => { message.undo?.(); onGone(); }}>Undo</button>}
        </div>
      )}
    </div>
  );
}

/** A panel from the side. Escape, the button and a click beside it close it. */
export function Drawer({ title, open, onClose, children }: {
  title: string;
  open: boolean;
  onClose: () => void;
  children: ReactNode;
}) {
  const dialog = useRef<HTMLDialogElement>(null), id = useId();
  useEffect(() => {
    if (open && !dialog.current?.open) dialog.current?.showModal();
    if (!open) dialog.current?.close();
  }, [open]);
  return (
    // Escape sends "cancel" at once and "close" a moment later, when it may be open again.
    <dialog ref={dialog} className="drawer" aria-labelledby={id} onCancel={onClose} onClose={() => { if (!dialog.current?.open) onClose(); }}
      onClick={(e) => { if (e.target === e.currentTarget) onClose(); }}>
      <header>
        <h2 id={id}>{title}</h2>
        <button className="icon" type="button" aria-label={`Close ${title.toLowerCase()}`} onClick={onClose}><Icon name="close" /></button>
      </header>
      <div>{children}</div>
    </dialog>
  );
}
