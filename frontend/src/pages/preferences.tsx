import { type SubmitEvent, useEffect, useId, useRef, useState } from "react";
import { download, get, getFile, send, told } from "../api.ts";
import type { Cleared, Currency, PartsState, PicturesSaved, Preferences, Rate, Settings } from "../api.gen.ts";
import { LOCALE, count, day, decimals, money, plain, readNumber, readRate, second, size } from "../format.ts";
import { ASK_AGAIN, PICTURES_CHANGED } from "../picture.tsx";
import { type Change, Drawer, Field, Icon, Picks, Problem, currencyOptions } from "../ui.tsx";

type Code = Preferences["new_currency"];

export function PreferencesPanel({ open, onClose, preferences: p, change, folder, currencies, unsaved, onCleared }: {
  open: boolean | "pictures";
  onClose: () => void;
  preferences: Preferences;
  change: Change;
  folder: Settings["folder"];
  currencies: Currency[];
  unsaved: string;
  onCleared: () => void;
}) {
  const base = p.new_currency;
  const options = currencyOptions(currencies);
  return (
    <Drawer title="Preferences" open={open !== false} onClose={onClose}>
      <div>
        <p className="soft">These change how things look. They never change a result.</p>
        <Problem>{unsaved}</Problem>
      </div>
      <section>
        <h2>Currency</h2>
        <Field label="New plans use">
          {(input) => (
            <select {...input} value={base} onChange={(e) => { const code = e.target.value as Code; change((p) => ({ ...p, new_currency: code })); }}>
              {options}
            </select>
          )}
        </Field>
        <Field label="Also show amounts in">
          {(input) => (
            <select {...input} value={p.also_show ?? ""} onChange={(e) => { const code = (e.target.value || null) as Code | null; change((p) => ({ ...p, also_show: code })); }}>
              <option value="">Nothing else</option>
              {options.filter((option) => option.key !== base)}
            </select>
          )}
        </Field>
        {p.also_show && p.also_show !== base &&
          <ExchangeRate key={`${base}/${p.also_show}`} base={base} quote={p.also_show} preferences={p} change={change} />}
      </section>
      <section>
        <h2>Appearance</h2>
        <Picks legend="Theme" value={p.theme} onChange={(theme) => change((p) => ({ ...p, theme }))}
          options={[["system", "Match device"], ["light", "Light"], ["dark", "Dark"]]} />
        <Picks legend="Motion" value={p.motion} onChange={(motion) => change((p) => ({ ...p, motion }))}
          options={[["system", "Match device"], ["reduced", "Less motion"]]} />
      </section>
      <Pictures open={open} />
      <YourData folder={folder} onCleared={onCleared} />
      <p className="small row"><a href="/old">The old page, with its picture feed</a><a href={`${import.meta.env.BASE_URL}licenses.txt`}>Licenses</a></p>
    </Drawer>
  );
}

export function ExchangeRate({ base, quote, preferences: p, change }: {
  base: string;
  quote: string;
  preferences: Preferences;
  change: Change;
}) {
  const pair = `${base}/${quote}`, rate = p.rates[pair];
  const [text, setText] = useState(rate ? plain(Number(rate.value), LOCALE) : "");
  const [error, setError] = useState("");
  const [asking, setAsking] = useState(false);

  const keep = (now?: Rate) => change((p) => {
    const { [pair]: _, ...others } = p.rates;
    return { ...p, rates: now ? { ...others, [pair]: now } : others };
  });
  const read = (typed: string) => {
    const n = readRate(typed, LOCALE);
    const value = n !== null && n > 0 && n < 1e12 ? plain(n) : "0";
    return value === "0" ? null : value;
  };
  const type = (typed: string) => {
    const value = read(typed);
    setText(typed);
    if (value || !typed) setError("");
    if (value) keep({ value, as_of: null, source: "typed" });
    else if (!typed) keep();
  };
  const fetchRate = async () => {
    setAsking(true);
    setError("");
    try {
      const now = await send<Rate>("POST", "/api/preferences/rate", { base, quote });
      setText(plain(Number(now.value), LOCALE));
      keep(now);
    } catch (e) {
      setError(told(e));
    }
    setAsking(false);
  };

  const example = 5000 * 10 ** decimals(base), other = p.also_show === quote && second(example, base, p);
  return (
    <div>
      <Field label={<>Rate<span className="sr">, {quote} for 1 {base}</span></>} error={error}>
        {(input) => (
          <div className="box">
            <span>1 {base} =</span>
            <input {...input} value={text} inputMode="decimal" autoComplete="off" onChange={(e) => type(e.target.value)}
              onBlur={() => {
                if (!text || read(text)) return;
                const n = readNumber(text, LOCALE);         // read as thousands, but it may be a decimal
                setError(n && n > 0 && n < 1e12 ? `This could be ${plain(n / 1000, LOCALE)} or ${n}. Type it one of these ways.` : "Enter a rate above 0, such as 0.93.");
              }} />
            <span>{quote}</span>
          </div>
        )}
      </Field>
      <p className="note">
        <span role="status">
          {!rate ? "No rate yet." : rate.as_of ? `European Central Bank, ${day(rate.as_of)}. For information only.` : "Typed in by you."}
        </span>{" "}
        <button className="link" type="button" aria-disabled={asking} onClick={() => { if (!asking) void fetchRate(); }}>
          {asking ? "Getting today's rate" : "Get today's rate"}
        </button>
      </p>
      {other && <p className="small">{money(example, base)} is {other}.</p>}
    </div>
  );
}

/** A button for what can't be undone. It asks first. */
function AskFirst({ label, of, question, yes, no, onYes }: { label: string; of?: string; question: string; yes: string; no: string; onYes: () => void }) {
  const [asked, setAsked] = useState<boolean>(), id = useId();
  return asked ? (
    <div className="ask" role="group" aria-labelledby={id}>
      <p id={id}>{question}</p>
      <div className="row">
        <button className="btn no" type="button" onClick={() => { setAsked(undefined); onYes(); }}>{yes}</button>
        <button className="btn" type="button" autoFocus onClick={() => setAsked(false)}>{no}</button>
      </div>
    </div>
  ) : <button className="btn" type="button" autoFocus={asked === false} onClick={() => setAsked(true)}>{label}{of && <span className="sr"> {of}</span>}</button>;
}

const PartsList = ({ of }: { of: PartsState }) => (
  <ul className="have">
    {of.parts.map((p) => <li key={p.what}><b>{p.what}</b><small>{p.made_of}</small><span>{p.there ? "Installed" : size(p.bytes)}</span></li>)}
  </ul>
);

/** Getting one set of parts, or removing it. `of` says which to a screen reader, where two buttons are alike. */
function Parts({ now, name, of, question, act }: { now: PartsState; name: string; of?: string; question: string; act: (method: "POST" | "DELETE", path: string) => void }) {
  const path = `/api/drawing/${name}`, { status, download_bytes: all, done_bytes: done } = now, extra = of && <span className="sr"> {of}</span>;
  if (status === "installing") return (
    <div>
      <p className="small">Downloading the {now.parts.find((p) => !p.there)?.what.toLowerCase()}, {size(done)} of {size(all)}</p>
      <progress aria-label="Download" value={done / all} />
      <button className="btn" type="button" onClick={() => act("POST", `${path}/stop`)}>Stop{extra}</button>
    </div>
  );
  if (status === "ready") return <AskFirst label={`Remove, frees ${size(now.disk_bytes)}`} of={of} question={question} yes="Remove" no="Keep them" onYes={() => act("DELETE", path)} />;
  return (
    <>
      <Problem>{now.error !== now.why_not && now.error}</Problem>
      {!now.why_not && (
        <button className="btn" type="button" onClick={() => act("POST", path)}>
          {done > 0 ? `Carry on with the download, ${size(all - done)} to go` : `${of ? "Download" : "Download and install"}, ${size(all)}`}{extra}
        </button>
      )}
      {done > 0 && <AskFirst label={`Throw away what has arrived, ${size(done)}`} of={of} question="Throw away what has arrived? You can download it again." yes="Throw it away" no="Keep it" onYes={() => act("DELETE", path)} />}
    </>
  );
}

/** What draws, and the pictures it made. The download goes on when the panel is closed. */
function Pictures({ open }: { open: boolean | "pictures" }) {
  const [now, setNow] = useState<{ pictures: PartsState; scenes: PartsState; saved: PicturesSaved }>();
  const [lost, setLost] = useState(""), [wrong, setWrong] = useState(""), title = useRef<HTMLHeadingElement>(null), id = useId();
  const load = async () => {
    try {
      const [pictures, scenes, saved] = await Promise.all([
        get<PartsState>("/api/drawing/pictures"), get<PartsState>("/api/drawing/scenes"), get<PicturesSaved>("/api/pictures")]);
      setNow({ pictures, scenes, saved });
      setLost("");
    } catch (e) {
      setNow((last) => last && { ...last });           // and asks again
      setLost(told(e));
    }
  };
  useEffect(() => {
    if (!open) return;
    void load();
    addEventListener(PICTURES_CHANGED, load);
    return () => removeEventListener(PICTURES_CHANGED, load);
  }, [open]);
  useEffect(() => {
    if (!open || (now?.pictures.status !== "installing" && now?.scenes.status !== "installing")) return;
    const next = window.setTimeout(() => void load(), ASK_AGAIN);
    return () => window.clearTimeout(next);
  }, [open, now]);
  const here = now !== undefined;
  useEffect(() => {
    if (open !== "pictures" || !here) return;
    title.current?.scrollIntoView();
    title.current?.focus({ preventScroll: true });
  }, [open, here]);
  // The button that was pressed may be gone.
  useEffect(() => {
    if (open && document.activeElement === document.body) title.current?.focus({ preventScroll: true });
  }, [now]);
  const act = async (method: "POST" | "DELETE", path: string) => {
    setWrong("");
    try {
      await send(method, path);
      dispatchEvent(new Event(PICTURES_CHANGED));      // this panel listens too
    } catch (e) {
      setWrong(told(e));
    }
  };
  const { pictures, scenes, saved } = now ?? {}, n = saved?.count ?? 0;
  return (
    <section aria-labelledby={id}>
      <h2 id={id} ref={title} tabIndex={-1}>Pictures</h2>
      <Problem>{wrong || lost}</Problem>
      {pictures && scenes && saved && <>
        <p>SocioSim can draw a picture of each product on this computer. Nothing about your plan leaves it.</p>
        <PartsList of={pictures} />
        <div className="get">
          {pictures.status === "none" && <p className="note">
            {pictures.why_not ? <>{pictures.why_not} Your own photo works without it. With neither, an ad shows the product's name.</>
              : <>Takes {size(pictures.disk_bytes)} of disk space. Found: {pictures.card}.</>}
          </p>}
          <Parts now={pictures} name="pictures" question="Remove the parts that draw? Your pictures stay." act={act} />
        </div>
        {(!pictures.why_not || scenes.status === "ready") && <div className="get">
          <h3>Scenes around your photos</h3>
          <p>Puts your own photo of a product somewhere else, for example on a mossy rock.</p>
          <PartsList of={scenes} />
          {pictures.status === "ready" || scenes.done_bytes > 0
            ? <Parts now={scenes} name="scenes" of="for scenes around your photos" question="Remove the parts for scenes? Your pictures stay." act={act} />
            : <p className="note">Needs the parts above first.</p>}
        </div>}
        {n > 0 && <div className="get">
          <p className="note">{count(n)} picture{n === 1 ? "" : "s"} saved, {size(saved.bytes)}. {n === 1 ? "It is" : "They are"} in your backup.</p>
          <AskFirst label="Delete saved pictures" question={`Delete ${n === 1 ? "1 picture, even if it is your own photo" : `${count(n)} pictures, your own photos too`}? This can't be undone.`}
            yes={n === 1 ? "Delete it" : "Delete them"} no={n === 1 ? "Keep it" : "Keep them"} onYes={() => void act("DELETE", "/api/pictures")} />
        </div>}
      </>}
    </section>
  );
}

function YourData({ folder, onCleared }: { folder: string; onCleared: () => void }) {
  const [saved, setSaved] = useState("");
  const [problem, setProblem] = useState("");
  const [words, setWords] = useState("");
  const [refused, setRefused] = useState("");
  const [cleared, setCleared] = useState<Cleared | null>(null);

  const backUp = async () => {
    setProblem("");
    setSaved("");
    try {
      const { name, blob } = await getFile("/api/backup");
      download(name, blob);
      setSaved(`Saved as ${name}, in your downloads.`);
    } catch (e) {
      setProblem(told(e));
    }
  };
  const clear = async (e: SubmitEvent) => {
    e.preventDefault();
    setRefused("");
    try {
      setCleared(await send<Cleared>("POST", "/api/clear", { confirm: words.trim().toLowerCase() }));
      setWords("");
      dispatchEvent(new Event(PICTURES_CHANGED));
      onCleared();
    } catch (e) {
      setRefused(told(e));
    }
  };
  return (
    <section>
      <h2>Your data</h2>
      <p>Your plans and runs are kept on the computer that runs SocioSim, in <span className="path">{folder}</span></p>
      <p>SocioSim sends them nowhere. Only “Get today's rate” and the downloads under Pictures fetch something from the internet.</p>
      <div>
        <button className="btn" type="button" onClick={() => void backUp()}>Back up plans and runs</button>
        <p className="note" role="status">{saved}</p>
        <Problem>{problem}</Problem>
        <p className="note">To go back to a backup, close SocioSim and put the file in that folder as sociosim.db.</p>
      </div>
      <details className="more">
        <summary><Icon name="right" />Delete everything</summary>
        <form onSubmit={(e) => void clear(e)}>
          <Field label="Type “delete everything” to confirm" error={refused}
            help="Deletes every plan, run, picture and preference. This can't be undone.">
            {(input) => <input {...input} className="text" value={words} autoComplete="off" autoCapitalize="none" onChange={(e) => setWords(e.target.value)} />}
          </Field>
          <button className="btn no" type="submit">Delete everything</button>
        </form>
      </details>
      <div role="status">
        {cleared && <p>Everything is deleted.</p>}
        {cleared && cleared.still_there.length > 0 && <>
          <p>These files still hold older plans and runs. SocioSim leaves them alone, so delete them yourself if you don't need them:</p>
          <ul>{cleared.still_there.map((path) => <li className="path" key={path}>{path}</li>)}</ul>
        </>}
      </div>
    </section>
  );
}
