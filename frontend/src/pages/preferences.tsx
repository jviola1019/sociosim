import { type SubmitEvent, useState } from "react";
import { download, getFile, send, told } from "../api.ts";
import type { Cleared, Currency, Preferences, Rate, Settings } from "../api.gen.ts";
import { LOCALE, day, decimals, money, plain, readNumber, readRate, second } from "../format.ts";
import { type Change, Drawer, Field, Icon, Picks, Problem, currencyOptions } from "../ui.tsx";

type Code = Preferences["new_currency"];


export function PreferencesPanel({ open, onClose, preferences: p, change, folder, currencies, unsaved, onCleared }: {
  open: boolean;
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
    <Drawer title="Preferences" open={open} onClose={onClose}>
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
      onCleared();
    } catch (e) {
      setRefused(told(e));
    }
  };
  return (
    <section>
      <h2>Your data</h2>
      <p>Your plans and runs are kept on the computer that runs SocioSim, in <span className="path">{folder}</span></p>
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
            help="Deletes every plan, run and preference. This can't be undone.">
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
