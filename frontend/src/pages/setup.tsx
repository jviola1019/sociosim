// The guided setup of a plan, one step a page.
import { type ReactNode, type SubmitEvent, useEffect, useId, useMemo, useRef, useState, useSyncExternalStore } from "react";
import { flushSync } from "react-dom";
import { get as ask, send, told } from "../api.ts";
import type { Card, Check, ControlInfo, Plan, Problem as Wrong } from "../api.gen.ts";
import { AdCard } from "../card.tsx";
import { Control, type Editing, EditingContext, Guesses, useEditing } from "../control.tsx";
import { Crowd } from "../crowd.tsx";
import { Draft } from "../draft.ts";
import { count, currencyName, money } from "../format.ts";
import { type PlanFile, asTyped, controlPath, copyOf, filledIn, get, inAudience, inCurrency, itemName, items, newId, placesOf, removeProduct, set, whatItBuys } from "../model.ts";
import { Picture, PictureButton, useTries } from "../picture.tsx";
import { STEPS, go } from "../router.ts";
import { Around, Field, Icon, Menu, More, Picks, Problem, Title, ToFix, Trouble, afterPress, currencyOptions, useStudio } from "../ui.tsx";
import { ExchangeRate } from "./preferences.tsx";
import { Review } from "./review.tsx";
import { saveToFile } from "./runs.tsx";

type Step = (typeof STEPS)[number];
const NAMES: Record<Step, string> = { product: "Product", audience: "Audience", advertising: "Advertising", review: "Review and run" };
/** The step a control is on, as the server numbers them. Money, the fourth, comes later. */
const NUMBER: Record<Step, number> = { product: 1, audience: 2, advertising: 3, review: 5 };
const MOST = 20;                // products, campaigns or rivals in one plan
/** The field to start with on the next step. */
const aim = { current: "" };
const stepOf = (path: string, controls: ControlInfo[]): Step | undefined => {
  const number = controls.find((c) => c.path === controlPath(path))?.step;
  return STEPS.find((s) => NUMBER[s] === number);
};

/** Open a plan at one of its fields, or at the start. */
export function openPlan(id: string, path: string, controls: ControlInfo[]) {
  aim.current = path;
  go(`/plans/${id}/${stepOf(path, controls) ?? "product"}`);
}

export function Setup({ id, step }: { id: string; step: Step }) {
  const [opened, setOpened] = useState<{ draft: Draft; time: number } | null>(null);
  const [problem, setProblem] = useState<unknown>(null);
  const [asked, setAsked] = useState(0);

  useEffect(() => {
    let here = true;
    ask<Plan>(`/api/plans/${id}`).then(({ file, check }) => {
      const put = (file: PlanFile, seen: number) => send<Check>("PUT", `/api/plans/${id}`, { file, seen });
      if (here) setOpened({ draft: new Draft(file, check, put), time: asked });
    }, (e) => { if (here) setProblem(e); });
    return () => { here = false; };
  }, [id, asked]);

  if (problem) return <Trouble title="This plan didn't open" problem={problem} again={() => { setProblem(null); setAsked(asked + 1); }} />;
  return opened && <Editor key={opened.time} id={id} step={step} draft={opened.draft} reload={() => setAsked(asked + 1)} />;
}

function Editor({ id, step, draft, reload }: { id: string; step: Step; draft: Draft; reload: () => void }) {
  useSyncExternalStore(draft.watch, () => draft.version);
  const { controls, say } = useStudio();
  const { file, check } = draft;
  // Where someone has been. Only there is it time to say what is wrong.
  const [left, setLeft] = useState<ReadonlySet<string>>(() =>
    new Set(check.problems.map((p) => p.path).filter((path) => get(file, path) !== undefined)));
  const [shown, setShown] = useState<Shown>(() => shownFor(aim.current, { products: 0, campaigns: 0 }));

  useEffect(() => {
    const save = () => void draft.save();
    const warn = (e: BeforeUnloadEvent) => { if (draft.trouble && !draft.saved) e.preventDefault(); };
    addEventListener("pagehide", save);
    addEventListener("beforeunload", warn);
    return () => { removeEventListener("pagehide", save); removeEventListener("beforeunload", warn); save(); };
  }, [draft]);

  // The name can wait until the product has one.
  const product = get(file, "products.0.name");
  useEffect(() => {
    if (step !== "product" && !draft.file.name && typeof product === "string") draft.set(set(draft.file, "name", product));
  }, [step, draft, product]);

  const known = useMemo(() => new Map(controls.controls.map((c) => [c.path, c])), [controls]);
  const editing = useMemo<Editing>(() => {
    const assumed = new Map(check.assumed.map((i) => [i.path, i]));
    const info = (path: string) => {
      const found = known.get(controlPath(path));
      if (!found) throw new Error(`no control for ${path}`);
      return found;
    };
    const put = (path: string, value: unknown, wait?: number) => {
      say("");                        // a change to undo is no longer the last one
      draft.set(set(draft.file, path, value), wait);
    };
    const visit = (path: string, been: boolean) => setLeft((all) => {
      if (all.has(path) === been) return all;
      const next = new Set(all);
      if (been) next.add(path); else next.delete(path);
      return next;
    });
    return {
      file, info,
      currency: String(file.currency),
      ours: (path) => assumed.get(path)?.value ?? known.get(controlPath(path))?.default ?? undefined,
      note: (path) => assumed.get(path)?.note || undefined,
      change: (path, value) => { visit(path, false); put(path, value); },
      choose: (path, value) => { visit(path, true); put(path, value, 300); },
      leave: (path) => { void draft.save(); afterPress(() => visit(path, true)); },
      error: (path) => (left.has(path) && get(file, path) === get(draft.checked, path)
        && check.problems.find((p) => p.path === path)?.message) || "",
    };
  }, [file, check, left, known, draft, say]);

  const copy = async () => {
    const plan = await send<Plan>("POST", "/api/plans", { file: copyOf(file) });
    go(`/plans/${plan.id}/${step}`);
  };
  const show = (path: string) => {
    const there = stepOf(path, controls.controls) ?? step;
    const turn = () => setShown((now) => shownFor(path, now));
    if (there === step) { flushSync(turn); return reveal(path); }
    turn();
    aim.current = path;
    go(`/plans/${id}/${there}`);
  };
  const page: StepProps = {
    id, step, draft, shown, setShown, show, aim,
    warn: (paths) => setLeft((all) => new Set([...all, ...paths])),
  };
  const name = typeof file.name === "string" && file.name ? file.name : "New plan";
  return (
    <EditingContext value={editing}>
      <Around
        bar={<>
          <Menu className="plan" items={[
            { text: "Rename", icon: "edit", act: () => show("name") },
            { text: "Duplicate", icon: "copy", act: () => { copy().then(() => say("Duplicated. This is the copy."), (e) => say(told(e))); } },
            { text: "Save to a file", icon: "file", act: () => saveToFile(file) },
          ]}><span>{name}</span><Icon name="down" /></Menu>
          <span className="state soft small">{draft.trouble ? "" : draft.saved ? "Saved" : "Saving"}</span>
          <span className="small" role="status">{draft.trouble && (draft.trouble === "offline" ? "Not saved. Trying again" : "Not saved")}</span>
        </>}
        tabs={<Steps id={id} step={step} wrong={new Set(check.problems.map((p) => known.get(controlPath(p.path))?.step))} />} />
      {(draft.trouble === "newer" || draft.trouble === "deleted") &&
        <TwoVersions deleted={draft.trouble === "deleted"} reload={reload} copy={copy} />}
      {step === "product" ? <Product {...page} key={step} />
        : step === "audience" ? <Audience {...page} key={step} />
          : step === "advertising" ? <Advertising {...page} key={step} />
            : <Review {...page} key={step} />}
    </EditingContext>
  );
}

function Steps({ id, step, wrong }: { id: string; step: Step; wrong: Set<number | undefined> }) {
  const at = STEPS.indexOf(step);
  return (
    <nav className="tabs" aria-label="Setup steps">
      <ol>
        {STEPS.map((s, i) => {
          const done = i < at && !wrong.has(NUMBER[s]);
          return (
            <li key={s} className={done ? "done" : ""}>
              <a href={`#/plans/${id}/${s}`} aria-current={s === step ? "step" : undefined}>
                <span className="n">{done ? <Icon name="check" /> : i + 1}</span>
                <span className="t">{NAMES[s]}</span>
              </a>
            </li>
          );
        })}
      </ol>
    </nav>
  );
}

function TwoVersions({ deleted, reload, copy }: { deleted: boolean; reload: () => void; copy: () => Promise<void> }) {
  const [problem, setProblem] = useState("");
  return (
    <div className="ask two-versions" role="alert">
      <p><b>This plan was {deleted ? "deleted" : "changed"} in another window.</b> What you just typed is not saved.</p>
      <div className="row">
        {!deleted && <button className="btn" type="button" onClick={reload}>Load the newer version</button>}
        <button className="btn" type="button" onClick={() => { copy().catch((e) => setProblem(told(e))); }}>Keep mine as a copy</button>
      </div>
      {problem && <p>{problem}</p>}
    </div>
  );
}

type Shown = { products: number; campaigns: number };
/** The product or campaign that this field belongs to. */
const shownFor = (path: string, now: Shown): Shown => {
  const [kind = "", i] = path.split(".");
  return kind === "products" || kind === "campaigns" ? { ...now, [kind]: Number(i) } : now;
};

export interface StepProps {
  id: string;
  step: Step;
  draft: Draft;
  shown: Shown;                 // which product and which campaign
  setShown: (how: (now: Shown) => Shown) => void;
  warn: (paths: string[]) => void;
  show: (path: string) => void;         // go to a field, on whichever step it is
  aim: { current: string };             // the field to start with on the next step
}

/** Open what hides a field, and go there. */
function reveal(path: string) {
  const field = document.getElementById(path), section = field?.closest("details");
  if (section) section.open = true;
  (field?.matches("fieldset") ? field.querySelector("input") : field)?.focus();
}

/** Start at the field that led to this step. */
export const useAim = (aim: { current: string }) => useEffect(() => {
  if (aim.current) reveal(aim.current);
  aim.current = "";
}, []);

export function goTo(box: HTMLElement | null) {
  box?.focus({ preventScroll: true });
  box?.scrollIntoView({ block: "center" });
}

/** Why it could not be saved, or nothing. */
export async function saveNow(draft: Draft): Promise<string> {
  if (await draft.save()) return "";
  return draft.trouble === "offline" ? "SocioSim isn't answering. Check that it is still running, then try again."
    : "Choose which version to keep, at the top of the page.";
}

export const things = (all: unknown[]) => (all.length === 1 ? "1 thing" : `${all.length} things`);

/** For a list: with the product or campaign in front if there are several, and
 * with the field in front if the message alone does not say which. */
export const named = (problems: Wrong[], { file, info }: Pick<Editing, "file" | "info">): Wrong[] => problems.map((p) => {
  const [kind = "", i] = p.path.split(".");
  const front = [
    items(file, kind).length > 1 && i && itemName(file, kind, Number(i)),
    /^(Enter a percent|Choose)|leave it empty/.test(p.message) && info(p.path).label,
  ].filter(Boolean).join(", ");
  return front ? { ...p, message: `${front}: ${p.message}` } : p;
});

function Frame({ id, step, draft, shown, warn, show, aim, title, lede, aside, children }: StepProps & {
  title: string;
  lede: string;
  aside: ReactNode;
  children: ReactNode;
}) {
  const editing = useEditing(), { info } = editing;
  const [listed, setListed] = useState<Wrong[]>([]);
  const [stuck, setStuck] = useState("");
  const box = useRef<HTMLDivElement>(null), opened = useRef(new Set<string>());
  const at = STEPS.indexOf(step), back = STEPS[at - 1], next = STEPS[at + 1];
  const mine = () => draft.check.problems.filter((p) => info(p.path).step === NUMBER[step]);

  useAim(aim);
  // A closed section must not hide what has to be fixed.
  useEffect(() => afterPress(() => {
    const wrong = draft.check.problems.map((p) => p.path);
    for (const path of opened.current) if (!wrong.includes(path)) opened.current.delete(path);
    for (const path of wrong) {
      const section = document.getElementById(path)?.closest("details");
      if (!section || opened.current.has(path)) continue;
      section.open = true;
      opened.current.add(path);
    }
    setListed((now) => (now.length ? mine() : now));
  }), [draft.check, shown]);

  const forward = async (e: SubmitEvent) => {
    e.preventDefault();
    setStuck(await saveNow(draft));
    if (!draft.saved) return;
    const wrong = mine();
    if (!wrong.length) return go(`/plans/${id}/${next}`);
    warn(wrong.map((p) => p.path));
    flushSync(() => setListed(wrong));
    goTo(box.current);
  };
  return (
    <div className="setup">
      <div>
        <ToFix title={`Fix ${things(listed)} to continue`} problems={named(listed, editing)} show={show} ref={box} />
        <Title name={NAMES[step]}>{title}</Title>
        <p className="lede">{lede}</p>
        <form noValidate onSubmit={(e) => void forward(e)}>
          <div className="fields">{children}</div>
          <Problem>{stuck}</Problem>
          <div className="actions">
            {back ? <a className="btn" href={`#/plans/${id}/${back}`}>Back</a> : <span />}
            {next && <button className="btn main" type="submit">Next: {next === "review" ? "Review" : NAMES[next]}</button>}
          </div>
        </form>
      </div>
      <aside className="aside">{aside}</aside>
    </div>
  );
}

const NEW = { products: "Add another product", campaigns: "Add another campaign" };

/** Which product or campaign is shown, if there are several. */
function Which({ kind, shown, setShown }: StepProps & { kind: keyof Shown }) {
  const { file } = useEditing();
  const all = items(file, kind);
  if (all.length < 2) return null;
  return (
    <Picks legend={kind === "products" ? "Which product?" : "Which campaign?"} value={String(shown[kind])}
      options={all.map((_, i) => [String(i), itemName(file, kind, i)] as const)}
      onChange={(i) => setShown((now) => ({ ...now, [kind]: Number(i) }))} />
  );
}

function AddOrRemove({ kind, draft, shown, setShown, fresh, first }: StepProps & {
  kind: keyof Shown;
  fresh: () => PlanFile;
  first: string;                // the field to start with in a new one
}) {
  const { file } = useEditing(), { say } = useStudio(), id = useId();
  const all = items(file, kind), at = shown[kind], name = itemName(file, kind, at);
  const ads = items(file, "campaigns"), theirs = kind === "products" ? ads.filter((c) => (c.product ?? 0) === at).length : 0;
  const one = theirs === 1, its = one ? "campaign" : `${theirs} campaigns`;
  const heir = theirs === ads.length ? itemName(file, "products", at ? 0 : 1) : "";      // a plan keeps at least one campaign
  const open = (i: number) => flushSync(() => setShown((now) => ({ ...now, [kind]: i })));
  const add = () => {
    draft.set({ ...file, [kind]: [...all, fresh()] });
    open(all.length);
    document.getElementById(`${kind}.${all.length}.${first}`)?.focus();
  };
  const remove = () => {
    const { products, campaigns } = file;
    draft.set(kind === "products"
      ? removeProduct(file as PlanFile & { products: unknown[]; campaigns: { product?: number }[] }, at)
      : { ...file, campaigns: all.filter((_, i) => i !== at) }, 300);
    setShown((now) => ({ products: 0, campaigns: 0, [kind]: Math.min(now[kind], all.length - 2) }));
    say(!theirs ? `${name} removed` : heir ? `${name} removed. Its ${its} now ${one ? "advertises" : "advertise"} ${heir}.`
      : `${name} and its ${its} removed`, () => {
      draft.set({ ...draft.file, products, campaigns }, 300);
      setShown((now) => ({ ...now, [kind]: at }));
    });
  };
  return (
    <div className="row">
      {all.length < MOST && <button className="btn" type="button" onClick={add}><Icon name="plus" />{NEW[kind]}</button>}
      {all.length > 1 && <button className="btn quiet" type="button" onClick={remove} aria-describedby={theirs ? id : undefined}>Remove {name}</button>}
      {all.length > 1 && theirs > 0 && <p className="note" id={id}>Its {its} {heir ? `will advertise ${heir} instead` : one ? "goes with it" : "go with it"}.</p>}
    </div>
  );
}

/** Everything in force: entered, or our starting value. */
export function useFilledIn(): PlanFile {
  const { controls } = useStudio().controls, { file, ours } = useEditing();
  return useMemo(() => filledIn(file, controls, controls.flatMap((c) => placesOf(file, c.path))
    .map((path) => ({ path, value: ours(path) }))), [file, controls, ours]);
}

/** The ad of a campaign, with what is typed right now. None for a moment after the campaign was added. */
function useCard(draft: Draft, which: (campaign: PlanFile) => boolean): Card | undefined {
  const { file, info } = useEditing(), place = items(file, "campaigns").findIndex(which);
  const card = draft.check.cards.find((c) => c.whose === "yours" && c.place === place);
  return card && asTyped(card, file, info(`campaigns.${place}.button`).choices);
}

/* ---- 1 Product ---- */

function Product(props: StepProps) {
  const { file, currency } = useEditing();
  const at = `products.${props.shown.products}`;
  const card = useCard(props.draft, (c) => (c.product ?? 0) === props.shown.products);
  /** An app is not drawn, so it needs no description. One that was typed stays in reach. */
  const drawn = (path: string) => get(file, `${at}.kind`) !== "app" || get(file, path) !== undefined;
  const price = get(file, `${at}.price_minor`), cost = get(file, `${at}.unit_cost_minor`);
  const aside = (
    <>
      <h2>Each sale</h2>
      {typeof price !== "number" || typeof cost !== "number"
        ? <p className="soft">Enter the price and what one sale costs you to see what you keep. Without the cost, the results can't say whether the ads pay for themselves.</p>
        : <>
          <p className="sum"><span>Price</span><b>{money(price, currency)}</b></p>
          <p className="sum"><span>Cost of one sale</span><b>{money(cost, currency)}</b></p>
          <p className="sum total"><span>{price < cost ? "You lose" : "You keep"}</span><b>{money(Math.abs(price - cost), currency)}</b></p>
          {price < cost
            ? <p className="verdict no"><Icon name="warn" /><span>The cost is higher than the price, so every sale loses money. Check both.</span></p>
            : <p className="note">Before returns, fees and ads.</p>}
        </>}
    </>
  );
  return (
    <Frame {...props} title="What are you selling?" lede="A few basics about the product and what one sale earns you." aside={aside}>
      <Control path="goal" />
      <Which {...props} kind="products" />
      <Control key={`${at}.name`} path={`${at}.name`} />
      <CurrencyField draft={props.draft} />
      <div className="pair" key={at}>
        <Control path={`${at}.price_minor`} />
        <Control path={`${at}.unit_cost_minor`} />
      </div>
      <Control key={`${at}.weekly_sales`} path={`${at}.weekly_sales`} />
      <section className="fields looks" aria-labelledby="feed">
        <div><h2 id="feed">How it looks in the feed</h2><p className="note">This changes the ad, not its results.</p></div>
        <Control path="business" />
        <Control path={`${at}.kind`} />
        {drawn(`${at}.looks`) && <Control key={`${at}.looks`} path={`${at}.looks`} />}
        {card ? <InUse key={at} card={card} /> : <p className="note">You can choose its picture once a campaign advertises it.</p>}
      </section>
      <More title="Category" hint="sets the starting click rate"><Control path={`${at}.category`} /></More>
      {drawn(`${at}.words`) && <More title="Lettering" hint="words printed on the product"><Control key={at} path={`${at}.words`} /></More>}
      <AddOrRemove {...props} kind="products" first="name" fresh={() => ({ picture: newId() })} />
    </Frame>
  );
}

const MADE = { drawn: "Drawn on this computer", own: "Your photo", ours: "Comes with this example", scene: "Drawn around your photo" };

/** The picture in use for a product, and the button that changes it. */
function InUse({ card }: { card: Card }) {
  const now = useTries(card.picture, card.asked), { answer: tries } = now;
  const made = tries?.tries.find((t) => t.id === tries.show)?.made;
  return (
    <div className="in-use" role="group" aria-label="Picture">
      <Picture card={card} now={now} />
      <div>
        <b>Picture</b>
        <p className="note">{made ? MADE[made] : card.kind === "app" ? "A phone with your own words" : "The name, set large"}</p>
        <PictureButton card={card} now={now} />
      </div>
    </div>
  );
}

function CurrencyField({ draft }: { draft: Draft }) {
  const { controls, preferences, change } = useStudio(), { file, currency, info } = useEditing();
  const [before, setBefore] = useState<PlanFile | null>(null);       // as it was, until the question is answered
  const [asked, setAsked] = useState<PlanFile | null>(null);          // as it was when the question was asked
  const field = useRef<HTMLSelectElement>(null);

  const pick = (code: string) => {
    const from = before && asked === file ? before : file;
    const next = from.currency === code ? from : inCurrency(from, code, controls.controls);
    draft.set(next, 300);
    setBefore(from.currency === code ? null : from);
    setAsked(next);
  };
  const answer = (next?: PlanFile) => {
    if (next) draft.set(next, 300);
    setBefore(null);
    field.current?.focus();
  };
  const was = String(before?.currency);
  const amounts = before && asked === file ? controls.controls.filter((c) => c.kind === "money")
    .flatMap((c) => placesOf(before, c.path)).map((path) => get(before, path)).filter((v) => typeof v === "number" && v > 0) as number[] : [];
  const rate = Number(preferences.rates[`${was}/${currency}`]?.value ?? 0), sample = amounts[0];
  return (
    <div>
      <Field id="currency" label={info("currency").label}>
        {(input) => <select {...input} ref={field} value={currency} onChange={(e) => pick(e.target.value)}>{currencyOptions(controls.currencies)}</select>}
      </Field>
      {before && sample !== undefined && (
        <div className="ask" role="group" aria-label="Change of currency">
          <p role="status">Your amounts were in {currencyName(was)}. Keep the numbers, or convert them?
            {rate > 0 && ` ${money(sample, was)} would become ${money(get(inCurrency({ currency: was, products: [{ price_minor: sample }] }, currency, controls.controls, rate), "products.0.price_minor") as number, currency)}.`}
          </p>
          <ExchangeRate key={`${was}/${currency}`} base={was} quote={currency} preferences={preferences} change={change} />
          <div className="row">
            <button className="btn" type="button" onClick={() => answer()}>Keep the numbers</button>
            {rate > 0 && <button className="btn" type="button" onClick={() => answer(inCurrency(before, currency, controls.controls, rate))}>Convert</button>}
          </div>
        </div>
      )}
    </div>
  );
}

/* ---- 2 Audience ---- */

/** The 300 sample people, with their age and interest as the file writes them. */
function useCrowd() {
  const { controls, sample_people } = useStudio().controls;
  return useMemo(() => {
    const values = (path: string) => controls.find((c) => c.path === path)?.choices.map((c) => c.value) ?? [];
    const ages = values("audience.ages"), interests = values("audience.interests");
    return sample_people.map((p) => ({ ...p, person: { age: ages[p.age] ?? "", interest: interests[p.interest] ?? "" } }));
  }, [controls, sample_people]);
}

function Audience(props: StepProps) {
  const crowd = useCrowd(), full = useFilledIn();
  const eu = ((get(full, "audience.places") ?? []) as string[]).includes("EU");
  const audience = full.audience;
  const dots = useMemo(() => crowd.map(({ age, interest, person }) => ({ age, interest, matches: inAudience({ audience }, person) })), [crowd, audience]);
  const matching = dots.filter((d) => d.matches).length / dots.length, all = get(full, "audience.people");
  const each = typeof all === "number" ? all / dots.length : 0;
  const aside = (
    <>
      <h2>Your crowd</h2>
      <figure>
        <Crowd people={dots} label={`${dots.length} dots, one for each sample person. ${count(matching * dots.length)} are filled.`} />
      </figure>
      <p>
        {typeof all === "number"
          ? <b>About {count(Number((all * matching).toPrecision(2)))} of your {count(all)} people match.</b>
          : <b>About {count(matching * 100)} in 100 people match.</b>}
        {each >= 2 && ` Each of the ${dots.length} dots stands for about ${count(each)} of them.`} Filled dots match your ages and interests.
      </p>
    </>
  );
  return (
    <Frame {...props} title="Who could see your ads?" lede="Describe the people. SocioSim builds a small crowd that stands in for them." aside={aside}>
      <Control path="audience.places" />
      <Control path="audience.people" />
      <Control path="audience.ages" />
      <Control path="audience.interests" />
      <More title="Connections" hint="how people know each other">
        <Control path="audience.connection_style" />
        <Control path="audience.connections" />
        <Control path="audience.friends_know" />
        <Control path="audience.connection_change" />
        <Control path="audience.leaving_monthly" />
      </More>
      <More title="Posts and moderation" hint="harmful posts, reviewers, appeals">
        <Control path="platform.harmful_level" />
        <Control path="platform.harmful_shares" />
        <Control path="platform.ai_share" />
        <Control path="platform.flag_precision" />
        <Control path="platform.flag_recall" />
        <Control path="platform.reviewer_accuracy" />
        <Control path="platform.review_delay_hours" />
        <Control path="platform.appeals_reversed" />
      </More>
      <More title="The feed" hint="order and length">
        <Control path="platform.feed_order" />
        <Control path="platform.posts_per_visit" />
        <Control path="platform.eu_opt_out" off={!eu} />
      </More>
    </Frame>
  );
}

/* ---- 3 Advertising ---- */

function Advertising(props: StepProps) {
  const { file, currency, info } = useEditing();
  const full = useFilledIn(), crowd = useCrowd();
  const at = `campaigns.${props.shown.campaigns}`, shown = items(file, "campaigns")[props.shown.campaigns];
  const card = useCard(props.draft, (c) => c === shown);
  const products = items(file, "products"), several = items(file, "campaigns").length > 1;
  /** Help for what all campaigns share, if there are several. */
  const shared = (path: string) => (several ? `${info(path).help} The same for every campaign.`.trim() : undefined);
  const buys = whatItBuys(full, useMemo(() => crowd.map((c) => c.person), [crowd]));
  const unused = () => {
    const has = new Set(items(file, "campaigns").map((c) => c.product ?? 0));
    const free = products.findIndex((_, i) => !has.has(i));
    return free > 0 ? { product: free } : {};
  };
  const lacks = (path: string) => typeof get(full, path) !== "number";
  const missing = [
    items(file, "campaigns").some((_, i) => lacks(`campaigns.${i}.budget_minor`)) && "a budget",
    lacks("audience.people") && "how many people you could reach",
    items(file, "campaigns").some((_, i) => lacks(`campaigns.${i}.market_cpm_minor`)) && "a market price",
  ].filter((what) => what !== false);
  const aside = (
    <>
      <h2>What this buys</h2>
      {!buys
        ? <p className="soft">{missing.length ? `Enter ${new Intl.ListFormat("en").format(missing)}` : "Fix what is marked"} to see what this buys.</p>
        : <>
          <p className="sum"><span>Total spend</span><b>{money(buys.spend, currency, 0)}</b></p>
          <p className="sum"><span>Ad views, up to</span><b>{count(buys.views)}</b></p>
          <p className="sum"><span>Views per person, on average</span><b>{count(buys.perPerson, 1)}</b></p>
          <p className="note">{buys.limited
            ? "Your daily limit stops the budget being spent. Raise the limit, or lower the budget."
            : "A quick sum from the budget and the market price. The run works out who sees them."}</p>
        </>}
    </>
  );
  return (
    <Frame {...props} title="What will you spend?" lede="Set the budget. We fill in the rest with starting values you can change." aside={aside}>
      <Which {...props} kind="campaigns" />
      {products.length > 1 && <WhichProduct path={`${at}.product`} names={products.map((_, i) => itemName(file, "products", i))} />}
      <div className="pair" key={at}>
        <Control path={`${at}.budget_minor`} label={get(file, `${at}.budget_is`) === "per_day" ? "Budget a day" : undefined} />
        <Control path={`${at}.budget_is`} />
      </div>
      <Control key={`${at}.weeks`} path={`${at}.weeks`} />
      <Control path="worth_it_if" help={shared("worth_it_if")} />
      {get(full, "worth_it_if") === "target" && <Control path="target_cost_minor" />}
      <YourAd key={`${at}.ad`} at={at} card={card} />
      <More title="Clicks and purchases" hint="low, expected and high guesses">
        <p className="small soft">Pick a low and a high that the real rate is as likely to land between as outside.</p>
        <Guesses key={`${at}.click`} path={`${at}.click_rate`} />
        <Guesses key={`${at}.buy`} path={`${at}.purchase_rate`} />
      </More>
      <More title="Ad prices and rivals" hint="what views cost, who bids against you">
        <div className="pair" key={at}>
          <Control path={`${at}.market_cpm_minor`} help={currency === "USD" ? undefined : `Needed in ${currency}. Our own starting price is in US dollars.`} />
          <Control path={`${at}.max_cpm_minor`} />
        </div>
        <Rivals draft={props.draft} />
      </More>
      <More title="Who sees the ads" hint="ages, interests, daily limit, comparison group">
        <Narrower path={`${at}.only_ages`} within="audience.ages" full={full} />
        <Narrower path={`${at}.only_interests`} within="audience.interests" full={full} />
        <Control path="ads.daily_limit" help={shared("ads.daily_limit")} />
        <Control path="ads.kept_ad_free" help={shared("ads.kept_ad_free")} />
        <Control path="ads.label_ads" help={shared("ads.label_ads")} />
      </More>
      <AddOrRemove {...props} kind="campaigns" first="budget_minor" fresh={unused} />
    </Frame>
  );
}

/** The words of an ad, beside the ad as people will see it. */
function YourAd({ at, card }: { at: string; card: Card | undefined }) {
  const { file, currency, info, choose, error } = useEditing();
  const button = `${at}.button`, { label, choices } = info(button);
  return (
    <section className="looks" aria-labelledby="your-ad">
      <h2 id="your-ad">Your ad</h2>
      <p className="note">These change the ad, not its results: SocioSim can't tell good wording from bad.</p>
      <div className="your-ad">
        <div className="fields">
          <Control path={`${at}.headline`} />
          <Control path={`${at}.text`} />
          <Picks id={button} legend={label} error={error(button)} options={choices.map((c) => [c.value, c.name] as const)}
            value={String(get(file, button) ?? choices.find((c) => c.name === card?.button)?.value)} onChange={(v) => choose(button, v)} />
        </div>
        <div role="group" aria-label="As people will see it">{card && <AdCard card={card} currency={currency} />}</div>
      </div>
    </section>
  );
}

function WhichProduct({ path, names }: { path: string; names: string[] }) {
  const { file, info, choose, error } = useEditing();
  return (
    <Field id={path} label={info(path).label} error={error(path)}>
      {(input) => (
        <select {...input} value={String(get(file, path) ?? 0)} onChange={(e) => choose(path, Number(e.target.value))}>
          {names.map((name, i) => <option key={i} value={i}>{name}</option>)}
        </select>
      )}
    </Field>
  );
}

function Rivals({ draft }: { draft: Draft }) {
  const { file } = useEditing(), { say } = useStudio();
  const rivals = items(file, "rivals");
  const put = (next: unknown[]) => draft.set({ ...draft.file, rivals: next }, 300);
  const add = () => {
    flushSync(() => put([...rivals, { name: `Rival ${rivals.length + 1}`, picture: newId() }]));
    document.getElementById(`rivals.${rivals.length}.budget_minor`)?.focus();
  };
  return (
    <>
      {rivals.map((_, i) => {
        const name = itemName(file, "rivals", i);
        return (
          <div className="rival fields" role="group" aria-label={name} key={i}>
            <Control path={`rivals.${i}.name`} label="Name" />
            <div className="pair">
              <Control path={`rivals.${i}.budget_minor`} help="Over the same weeks as your longest campaign." />
              <Control path={`rivals.${i}.max_cpm_minor`} />
            </div>
            <Control path={`rivals.${i}.sells`} />
            <div>
              <button className="btn quiet" type="button" onClick={() => {
                put(rivals.filter((_, j) => j !== i));
                say(`${name} removed`, () => put(rivals));
              }}>Remove {name}</button>
            </div>
          </div>
        );
      })}
      {rivals.length < MOST && <div><button className="btn" type="button" onClick={add}><Icon name="plus" />Add a rival</button></div>}
    </>
  );
}

/** Only what the audience has, and whatever is chosen already. */
function Narrower({ path, within, full }: { path: string; within: string; full: PlanFile }) {
  const audience = get(full, within), chosen = get(full, path);
  const has = (all: unknown, value: string) => Array.isArray(all) && all.includes(value);
  const everyone = !Array.isArray(audience) || !audience.length;
  return <Control path={path} only={(value) => everyone || has(audience, value) || has(chosen, value)} />;
}
