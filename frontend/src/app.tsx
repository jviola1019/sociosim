// Opening SocioSim, and what surrounds every page.
import { Component, type ReactNode, type SubmitEvent, useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import { ApiError, connect, get, keepToken, send, told } from "./api.ts";
import type { Controls, Preferences, Settings } from "./api.gen.ts";
import { Compare } from "./pages/compare.tsx";
import { PreferencesPanel } from "./pages/preferences.tsx";
import { Run } from "./pages/run.tsx";
import { Running, useGoing } from "./pages/running.tsx";
import { RunsPage } from "./pages/runs.tsx";
import { Setup } from "./pages/setup.tsx";
import { percent } from "./format.ts";
import { go, useRoute } from "./router.ts";
import { type Change, Field, Icon, Mark, type Message, Missing, StudioContext, Title, Toast } from "./ui.tsx";

interface Opened { settings: Settings; controls: Controls }

export function App() {
  const [studio, setStudio] = useState<Opened | null>(null);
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
      else setProblem(told(e));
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

function Shell({ settings, controls }: Opened) {
  const route = useRoute();
  const [preferences, change, unsaved, startAgain] = usePreferences(settings.preferences);
  const [panel, setPanel] = useState<boolean | "pictures">(false);      // open, and where
  const [emptied, setEmptied] = useState(0);      // how often everything was deleted
  const [message, setMessage] = useState<Message | null>(null);
  const [bar, setBar] = useState<HTMLElement | null>(null), [tabs, setTabs] = useState<HTMLElement | null>(null);
  const main = useRef<HTMLElement>(null);
  const say = useCallback((text: string, undo?: () => void) =>
    setMessage((last) => (text ? { text, undo, n: (last?.n ?? 0) + 1 } : null)), []);
  const gone = useCallback(() => setMessage(null), []), openPreferences = useCallback((at?: "pictures") => setPanel(at ?? true), []);
  const studio = useMemo(() => ({ controls, preferences, change, openPreferences, say, bar, tabs }), [controls, preferences, change, openPreferences, say, bar, tabs]);

  const going = useGoing(route, say);

  return (
    <StudioContext value={studio}>
      <a className="skip" href="#main" onClick={(e) => { e.preventDefault(); main.current?.focus(); }}>Skip to the page</a>
      <header className="top">
        <a className="brand" href="#/" aria-label="SocioSim, all runs"><Mark /><b>SocioSim</b></a>
        <div className="bar" ref={setBar} />
        <nav className="push" aria-label="Main">
          {going && <a href={`#/jobs/${going.id}`}>Running {percent(going.progress)}</a>}
          <a href="#/" aria-current={route.page === "runs" ? "page" : undefined}>Runs</a>
        </nav>
        <button className="icon prefs" type="button" aria-haspopup="dialog" onClick={() => openPreferences()}>
          <Icon name="gear" /><span>Preferences</span>
        </button>
      </header>
      <div ref={setTabs} />
      <main id="main" ref={main} tabIndex={-1}>
        <Caught key={`${emptied} ${route.page === "plan" || route.page === "run" ? route.id : location.hash}`}>
          {route.page === "runs" ? <RunsPage going={going?.id} folder={settings.folder} />
            : route.page === "plan" ? <Setup id={route.id} step={route.step} />
              : route.page === "job" ? <Running id={route.id} />
                : route.page === "run" ? <Run id={route.id} tab={route.tab} />
                  : route.page === "compare" ? <Compare a={route.a} b={route.b} />
                    : <Missing />}
        </Caught>
      </main>
      <PreferencesPanel open={panel} onClose={() => setPanel(false)} preferences={preferences} change={change}
        folder={settings.folder} currencies={controls.currencies} unsaved={unsaved}
        onCleared={() => { void startAgain(); setEmptied((n) => n + 1); go("/"); }} />
      <Toast message={message} onGone={gone} />
    </StudioContext>
  );
}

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
      setProblem(`Your preferences were not saved. ${told(e)}`);
    }
  }, []);
  const show = (p: Preferences) => { latest.current = p; setNow(p); };
  const change = useCallback<Change>((how) => {
    show(how(latest.current));
    window.clearTimeout(timer.current);
    timer.current = window.setTimeout(save, 400);
  }, [save]);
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
