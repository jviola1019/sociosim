// Opening SocioSim, and what surrounds every page.
import { Component, type ReactNode, type SubmitEvent, useCallback, useEffect, useLayoutEffect, useRef, useState } from "react";
import { ApiError, connect, get, keepToken, send } from "./api.ts";
import type { Controls, Preferences, Settings } from "./api.gen.ts";
import { type Change, PreferencesPanel } from "./pages/preferences.tsx";
import { go, useRoute } from "./router.ts";
import { Field, Icon, Mark, Title } from "./ui.tsx";

interface Studio { settings: Settings; controls: Controls }

export function App() {
  const [studio, setStudio] = useState<Studio | null>(null);
  const [locked, setLocked] = useState<"" | "asked" | "refused">("");
  const [problem, setProblem] = useState("");

  const open = useCallback(async () => {
    setProblem("");
    try {
      if (!(await connect())) return setLocked("asked");
      const [settings, controls] = await Promise.all([get<Settings>("/api/preferences"), get<Controls>("/api/controls")]);
      setStudio({ settings, controls });
    } catch (e) {
      if (e instanceof ApiError && e.message.includes("token")) setLocked("refused");
      else setProblem(e instanceof ApiError ? e.message : String(e));
    }
  }, []);
  useEffect(() => { void open(); }, [open]);

  if (studio) return <Shell {...studio} />;
  if (problem) return (
    <main className="alone">
      <Title name="SocioSim isn't open" />
      <p role="alert">{problem}</p>
      <button className="btn main" type="button" onClick={() => void open()}>Try again</button>
    </main>
  );
  return locked ? <Locked refused={locked === "refused"} open={open} /> : null;
}

function Locked({ refused, open }: { refused: boolean; open: () => Promise<void> }) {
  const [typed, setTyped] = useState("");
  const submit = (e: SubmitEvent) => {
    e.preventDefault();
    keepToken(typed.trim());
    void open();
  };
  return (
    <main className="alone">
      <Title name="This SocioSim is shared" />
      <form onSubmit={submit}>
        <Field label="Access token" help="The person who runs it can give you one."
          error={refused ? "That token was not accepted. Check it, or ask for a new one." : ""}>
          {(input) => <input {...input} className="text" type="password" autoComplete="off" required value={typed} onChange={(e) => setTyped(e.target.value)} />}
        </Field>
        <button className="btn main" type="submit">Open SocioSim</button>
      </form>
    </main>
  );
}

function Shell({ settings, controls }: Studio) {
  const route = useRoute();
  const [preferences, change, unsaved, startAgain] = usePreferences(settings.preferences);
  const [panel, setPanel] = useState(false);
  const [emptied, setEmptied] = useState(0);      // how often everything was deleted
  const main = useRef<HTMLElement>(null);

  return (
    <>
      <a className="skip" href="#main" onClick={(e) => { e.preventDefault(); main.current?.focus(); }}>Skip to the page</a>
      <header className="top">
        <a className="brand" href="#/" aria-label="SocioSim, all runs"><Mark /><b>SocioSim</b></a>
        <nav className="push" aria-label="Main">
          <a href="#/" aria-current={route.page === "runs" ? "page" : undefined}>Runs</a>
        </nav>
        <button className="icon prefs" type="button" aria-haspopup="dialog" onClick={() => setPanel(true)}>
          <Icon name="gear" /><span>Preferences</span>
        </button>
      </header>
      <main id="main" ref={main} tabIndex={-1}>
        <Caught key={`${emptied} ${location.hash}`}>
          {route.page === "runs" ? <Title name="Runs" /> : <Missing />}
        </Caught>
      </main>
      <PreferencesPanel open={panel} onClose={() => setPanel(false)} preferences={preferences} change={change}
        folder={settings.folder} currencies={controls.currencies} unsaved={unsaved}
        onCleared={() => { void startAgain(); setEmptied((n) => n + 1); go("/"); }} />
    </>
  );
}

const Missing = () => (
  <>
    <Title name="Nothing here" />
    <p className="lede">The address may be wrong, or what it showed was deleted.</p>
    <p><a href="#/">Go to your runs</a></p>
  </>
);

/** Used at once, and saved a moment after the last change. */
function usePreferences(saved: Preferences): [Preferences, Change, string, () => Promise<void>] {
  const [now, setNow] = useState(saved);
  const [problem, setProblem] = useState("");
  const latest = useRef(saved), timer = useRef(0);

  const save = useCallback(async () => {
    if (!timer.current) return;
    window.clearTimeout(timer.current);
    timer.current = 0;
    try {
      await send("PUT", "/api/preferences", latest.current);
      setProblem("");
    } catch (e) {
      setProblem(`Your preferences were not saved. ${e instanceof ApiError ? e.message : e}`);
    }
  }, []);
  const show = (p: Preferences) => { latest.current = p; setNow(p); };
  const change: Change = (how) => {
    show(how(latest.current));
    window.clearTimeout(timer.current);
    timer.current = window.setTimeout(save, 400);
  };
  const startAgain = async () => {
    window.clearTimeout(timer.current);
    timer.current = 0;
    show((await get<Settings>("/api/preferences")).preferences);
  };

  useEffect(() => {
    addEventListener("pagehide", save);
    return () => removeEventListener("pagehide", save);
  }, [save]);
  useLayoutEffect(() => {
    const page = document.documentElement;
    if (now.theme === "system") delete page.dataset.theme;
    else page.dataset.theme = now.theme;
    page.dataset.motion = now.motion;
  }, [now.theme, now.motion]);
  return [now, change, problem, startAgain];
}

/** One broken page must not take the others with it. */
class Caught extends Component<{ children: ReactNode }, { error: Error | null }> {
  override state = { error: null as Error | null };
  static getDerivedStateFromError = (error: Error) => ({ error });
  override render() {
    if (!this.state.error) return this.props.children;
    return (
      <>
        <Title name="This page stopped working" />
        <p className="lede">Your plans and runs are safe. For a bug report: {String(this.state.error)}</p>
        <button className="btn" type="button" onClick={() => location.reload()}>Load it again</button>
      </>
    );
  }
}
