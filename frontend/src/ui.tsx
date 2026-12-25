// The pieces every page is made of.
import { type ReactNode, useEffect, useId, useRef } from "react";
import { moved } from "./router.ts";

const PATHS = {
  check: "M4 12.5l5 5L20 6.5",
  close: "M6 6l12 12M18 6L6 18",
  gear: "M4 7h10M18 7h2M4 17h2M10 17h10M14 4.5v5M10 14.5v5",
  right: "M9 6l6 6-6 6",
  warn: "M12 4L2.5 20h19L12 4zM12 10v4.5M12 17.4v.1",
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
  const heading = useRef<HTMLHeadingElement>(null);
  useEffect(() => { document.title = `${name} | SocioSim Studio`; }, [name]);
  useEffect(() => {
    if (!moved()) return;
    scrollTo(0, 0);
    heading.current?.focus({ preventScroll: true });
  }, []);
  return <h1 ref={heading} tabIndex={-1}>{children}</h1>;
}

interface FieldInput {
  id: string;
  "aria-describedby": string | undefined;
  "aria-invalid": true | undefined;
}

export function Field({ label, help, error, children }: {
  label: ReactNode;
  help?: ReactNode;
  error?: string;
  children: (input: FieldInput) => ReactNode;
}) {
  const id = useId();
  const about = [help && `${id}-help`, error && `${id}-error`].filter(Boolean).join(" ");
  return (
    <div className="field">
      <label htmlFor={id}>{label}</label>
      {help && <p className="help" id={`${id}-help`}>{help}</p>}
      {children({ id, "aria-describedby": about || undefined, "aria-invalid": error ? true : undefined })}
      <Problem id={`${id}-error`}>{error}</Problem>
    </div>
  );
}

/** Read out as soon as it has something to say. */
export const Problem = ({ id, children }: { id?: string; children?: ReactNode }) => (
  <div className="err" id={id} role="alert">{children && <><Icon name="warn" /><span>{children}</span></>}</div>
);

export function Picks<T extends string>({ legend, value, options, onChange }: {
  legend: string;
  value: T;
  options: readonly (readonly [T, string])[];
  onChange: (value: T) => void;
}) {
  const name = useId();
  return (
    <fieldset className="field">
      <legend>{legend}</legend>
      <div className="picks">
        {options.map(([option, text]) => (
          <label className="pick" key={option}>
            <input type="radio" name={name} checked={option === value} onChange={() => onChange(option)} />
            <span><Icon name="check" />{text}</span>
          </label>
        ))}
      </div>
    </fieldset>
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
    <dialog ref={dialog} className="drawer" aria-labelledby={id} onClose={onClose}
      onClick={(e) => { if (e.target === e.currentTarget) onClose(); }}>
      <header>
        <h2 id={id}>{title}</h2>
        <button className="icon" type="button" aria-label={`Close ${title.toLowerCase()}`} onClick={onClose}><Icon name="close" /></button>
      </header>
      <div>{children}</div>
    </dialog>
  );
}
