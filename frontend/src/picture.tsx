// The picture of a product: which one is in use, and the dialog that chooses it. A person draws one, takes a
// photo of their own, or shows the name.
import { type CSSProperties, type ReactNode, useEffect, useId, useRef, useState } from "react";
import { createPortal } from "react-dom";
import type { Card, PartsState, PictureData, Tries, Try } from "./api.gen.ts";
import { get, send, told } from "./api.ts";
import { size } from "./format.ts";
import { Group, Icon, Problem, useAnswer, useStudio } from "./ui.tsx";

export const ASK_AGAIN = 2000;  // ms, while something is being drawn or downloaded
/** Sent to the whole page after a picture was drawn, added, chosen or deleted. */
export const PICTURES_CHANGED = "pictures-changed";

/** The pictures kept under a name, asked for again as long as one is being drawn. */
export function useTries(of: string, asked: string) {
  const all = useAnswer(() => get<Tries>(`/api/pictures/of/${of}?asked=${asked}`), `${of} ${asked}`), { answer, problem, again } = all;
  useEffect(() => {
    if (!answer || (answer.drawing === null && !answer.waiting)) return;
    const next = window.setTimeout(() => void again(), ASK_AGAIN);
    return () => window.clearTimeout(next);
  }, [answer, problem]);
  useEffect(() => {
    const now = () => void again();
    addEventListener(PICTURES_CHANGED, now);
    return () => removeEventListener(PICTURES_CHANGED, now);
  }, [of, asked]);
  return all;
}

/** Whether it can be used, once somebody has looked at it. */
export const isReady = (t: Try): boolean => t.made !== "ours" && t.fine && !t.earlier;

const fetched = new Map<string, string>();         // a picture never changes, so each is fetched once

/** As an address for an image. Undefined until it is here, and if it cannot be had. */
export function useImage(id: string | null | undefined): string | undefined {
  const [, setHave] = useState("");
  useEffect(() => {
    if (!id || fetched.has(id)) return;
    let left = false;
    get<PictureData>(`/api/pictures/${id}`).then(({ image }) => {
      fetched.set(id, image);
      if (!left) setHave(id);
    }, () => undefined);                           // the name stands in its place
    return () => { left = true; };
  }, [id]);
  return id ? fetched.get(id) : undefined;
}

export const nameOf = (card: Card): string => card.ask?.name ?? card.by;

export const describe = (made: Try["made"] | undefined, name: string): string =>
  (made === "own" ? `Your photo of ${name}` : `Picture of ${name}, drawn by SocioSim${made === "scene" ? " around your photo" : ""}`);

/** How large a name can be in a picture, in hundredths of its width: all of it fits, and long words stay whole. */
function sizeOf(name: string): number {
  const wide = (text: string) => [...text].reduce((sum, c) => sum + (c > "\u1100" ? 1 : /[A-Z@%&MWmw]/.test(c) ? .78 : .56), 0);
  const word = Math.max(...name.split(/\s+/).map(wide));
  return Math.min(13, Math.sqrt(5000 / wide(name)), Math.max(6.5, 80 / word));
}

/** What stands where nothing was drawn: the name, set large, or an app on a phone. */
export const NameOnly = ({ card, price }: { card: Card; price?: string | null }) => (card.kind === "app" ? (
  <div className="phone"><b>{nameOf(card)}</b><p>{card.headline}</p><i>{card.button}</i></div>
) : (
  <div className="typeset" style={{ "--size": `${sizeOf(nameOf(card))}cqi` } as CSSProperties}>
    <small>{price}</small><b>{nameOf(card)}</b>
  </div>
));

const waits = (tries: Tries) => !tries.show && !tries.chosen && tries.tries.some(isReady);

/** The picture in use for what an ad is about. One that arrives while you look comes into focus. */
export function Picture({ card, price, now: { answer: tries, problem } }: { card: Card; price?: string | null; now: ReturnType<typeof useTries> }) {
  const image = useImage(tries?.show);
  const first = useRef<string | null>(undefined);
  if (tries && first.current === undefined) first.current = tries.show;
  const made = tries?.tries.find((t) => t.id === tries.show)?.made;
  if (image) return <div className="pic"><img key={tries?.show} className={tries?.show === first.current ? undefined : "fresh"} src={image} alt={describe(made, nameOf(card))} /></div>;
  return (
    <div className="pic">
      {(problem !== undefined || (tries && !tries.show)) && <NameOnly card={card} price={price} />}
      {tries && (tries.drawing !== null || tries.waiting ? <span className="over">Drawing a picture</span>
        : waits(tries) && <span className="over">A picture is ready</span>)}
    </div>
  );
}

/** The button that opens the dialog with all pictures of what an ad is about. */
export function PictureButton({ card, now: { answer: tries } }: { card: Card; now: ReturnType<typeof useTries> }) {
  const [open, setOpen] = useState(false);
  return (
    <>
      <button className="btn" type="button" aria-haspopup="dialog" onClick={() => setOpen(true)}>
        {tries && waits(tries) ? "Look at the picture" : "Change picture"}<span className="sr"> of {nameOf(card)}</span>
      </button>
      {open && <ChangePicture card={card} onClose={() => setOpen(false)} />}
    </>
  );
}

/* ---- The dialog ---- */

const WIDE = 896, HIGH = 1120;  // as SocioSim keeps a picture

/** A photo as SocioSim needs it, turned upright, and small enough to send. */
async function smaller(file: File): Promise<string> {
  const image = await createImageBitmap(file).catch(() => null);
  // The server says why it can't be used. Its first bytes are enough for that.
  if (!image) return `data:;base64,${btoa(String.fromCharCode(...new Uint8Array(await file.slice(0, 4096).arrayBuffer())))}`;
  const scale = Math.min(1, Math.max(WIDE / image.width, HIGH / image.height), 4096 / Math.max(image.width, image.height));
  const canvas = document.createElement("canvas");
  canvas.width = Math.max(1, Math.round(image.width * scale));
  canvas.height = Math.max(1, Math.round(image.height * scale));
  canvas.getContext("2d")?.drawImage(image, 0, 0, canvas.width, canvas.height);
  return canvas.toDataURL("image/webp", 0.92);
}

/** What each picture is called, in the order they were made. */
function names(tries: Try[]): Map<string, string> {
  const many: Partial<Record<Try["made"], number>> = {};
  return new Map(tries.map(({ id, made }) => {
    const n = many[made] = (many[made] ?? 0) + 1;
    return [id, `${{ drawn: "Drawn", own: "Your photo", ours: "From the example", scene: "Drawn around your photo" }[made]}${n > 1 || made === "drawn" ? ` ${n}` : ""}`];
  }));
}

/** What to know about a picture before it is used. */
function about(t: Try | undefined, card: Card): { text: string; bad?: boolean } {
  if (!t) return { text: card.kind === "app" ? "An app is shown on a phone, with your own words." : "Shows the name, set large." };
  if (t.made === "own") return { text: "Your photo, fitted to the shape of an ad. SocioSim changes nothing else in it." };
  if (t.made === "ours") return { text: "Comes with this example. It was drawn too." };
  if (!t.fine) return {
    bad: true, text: t.made === "scene" ? `The lettering differs: ${t.letters}.`
      : t.letters ? `Lettering found on it: “${t.letters}”. It may be nonsense or another brand's name.` : "The words you asked for were not found on it.",
  };
  if (t.made === "scene") return { text: "No different lettering found. Compare it closely with your photo: small letters, colors and parts can change." };
  const clean = t.letters ? `Found on it, as you asked: “${t.letters}”.` : "No lettering found.";
  return { text: `${t.earlier ? "Drawn from an earlier description. " : ""}${clean} Look closely yourself: the check can miss small letters, and shapes that look like a brand.` };
}

const Mini = ({ id }: { id: string }) => {
  const image = useImage(id);
  return <div className="pic">{image && <img src={image} alt="" />}</div>;
};

export function ChangePicture({ card, onClose }: { card: Card; onClose: () => void }) {
  const { answer: tries, problem, again } = useTries(card.picture, card.asked);
  const box = useRef<HTMLDialogElement>(null), id = useId();
  useEffect(() => {
    box.current?.showModal();
    return () => { dispatchEvent(new Event(PICTURES_CHANGED)); };
  }, []);
  const close = () => box.current?.close();
  const title = <div><h2 id={id}>Picture of {nameOf(card)}</h2><p className="note">Used wherever this product is shown. It never changes a result.</p></div>;
  // Outside of the setup's form, which would take the Enter key for "Next".
  return createPortal(
    <dialog ref={box} className="choose" aria-labelledby={id} onClose={onClose} onClick={(e) => { if (e.target === e.currentTarget) close(); }}>
      {tries ? <Choices card={card} tries={tries} again={again} close={close}>{title}</Choices>
        : <div className="inside"><div className="pic" /><div className="fields">{title}<Problem>{problem !== undefined && told(problem)}</Problem></div></div>}
      <button className="icon" type="button" aria-label="Close" onClick={close}><Icon name="close" /></button>
    </dialog>, document.body);
}

function Choices({ card, tries, again, close, children }: { card: Card; tries: Tries; again: () => Promise<void>; close: () => void; children: ReactNode }) {
  const { openPreferences } = useStudio(), of = `/api/pictures/of/${card.picture}`, group = useId();
  const [pick, setPick] = useState(() => tries.show ?? (tries.chosen ? null : tries.tries.findLast(isReady)?.id ?? null));
  const [wrong, setWrong] = useState(""), [where, setWhere] = useState("");
  const [sending, setSending] = useState(false);     // a photo takes a moment, and is not in the list before
  const { answer: parts } = useAnswer(() => get<PartsState>("/api/drawing/pictures"));
  const { answer: scenes } = useAnswer(() => get<PartsState>("/api/drawing/scenes"));
  const called = names(tries.tries), picked = tries.tries.find((t) => t.id === pick), image = useImage(pick);
  const busy = tries.drawing !== null || tries.waiting, said = about(picked, card);

  const list = useRef<HTMLDivElement>(null);
  useEffect(() => list.current?.querySelector<HTMLElement>(":checked")?.focus({ preventScroll: true }), []);
  // The one that was asked for is looked at first, unless something else was picked in the meantime.
  const known = useRef(new Set(tries.tries.map((t) => t.id))), follow = useRef(false);
  useEffect(() => {
    const fresh = tries.tries.filter((t) => !known.current.has(t.id)).at(-1);
    for (const t of tries.tries) known.current.add(t.id);
    if (fresh && follow.current) setPick(fresh.id);
  }, [tries]);

  const ask = async (what: () => Promise<unknown>) => {
    follow.current = true;
    setWrong("");
    setSending(true);
    try {
      await what();
      await again();
      dispatchEvent(new Event(PICTURES_CHANGED));    // the page behind shows it too
    } catch (e) {
      setWrong(told(e));
    }
    setSending(false);
  };
  const around = (photo: string) => { if (!busy) void ask(() => send("POST", `${of}/scene`, { photo, where })); };
  const setUp = () => { close(); openPreferences("pictures"); };
  const use = async () => {
    if (sending) return;
    try {
      await send("PUT", of, { show: pick });
      close();
    } catch (e) {
      setWrong(told(e));
    }
  };

  const draw = parts?.status === "ready" ? card.ask && (
    <button className="btn" type="button" aria-disabled={busy} onClick={() => { if (!busy) void ask(() => send("POST", `${of}/draw`, card.ask)); }}>
      {tries.tries.some((t) => t.made === "drawn") ? "Draw another" : "Draw a picture"}
    </button>
  ) : parts && card.ask && !parts.why_not && <button className="btn" type="button" onClick={setUp}>Set up pictures, {size(parts.download_bytes)}</button>;
  let why: ReactNode = null;
  if (card.kind !== "app" && !card.ask) why = card.whose === "rival" ? "To draw one, say in the plan what this rival sells." : "To draw one, name or describe the product first.";
  else if (card.ask && parts?.status !== "ready") why = parts?.why_not;

  return (
    <div className="inside" ref={list}>
      <div className="pic">{pick === null ? <NameOnly card={card} /> : image && <img key={pick} src={image} alt={describe(picked?.made, nameOf(card))} />}</div>
      <div className="fields">
        {children}
        <Group legend="Choose one" className="tries">
          {[...tries.tries.map((t) => t.id), null].map((one) => (
            <label key={one ?? ""}>
              <input type="radio" name={group} checked={one === pick} onChange={() => { follow.current = false; setPick(one); }} />
              {one ? <Mini id={one} /> : <div className="pic" aria-hidden="true"><NameOnly card={card} /></div>}
              <span>{one ? called.get(one) : card.kind === "app" ? "On a phone" : "Name only"}</span>
            </label>
          ))}
        </Group>
        <p className={said.bad ? "verdict no" : "note"} role="status">{said.bad && <Icon name="warn" />}<span>{said.text}</span></p>
        <div>
          <div className="row">
            {draw}
            <label className="btn">
              Use my own photo
              <input className="sr" type="file" accept="image/jpeg,image/png,image/webp,image/heic" aria-describedby={`${group}-best`} onChange={(e) => {
                const file = e.target.files?.[0];
                e.target.value = "";              // so the same file can be chosen again
                if (file) void ask(async () => send("POST", `${of}/own`, { image: await smaller(file) }));
              }} />
            </label>
          </div>
          <p className="note" id={`${group}-best`}>{why && <>{why} </>}Best is a photo of the product alone, without people.</p>
          <div role="status">
            {busy && <>
              <p className="small">{tries.waiting ? "Waiting to draw" : "Drawing, about half a minute"}</p>
              <progress value={tries.drawing ?? 0} aria-label="Drawing" />
            </>}
          </div>
          <Problem>{wrong || tries.error}</Problem>
        </div>
        {picked?.made === "own" && scenes && (scenes.status === "ready" && parts?.status === "ready" ? (
          <div className="field">
            <label htmlFor={`${group}-where`}>Where should it be?</label>
            <p className="help" id={`${group}-help`}>SocioSim draws a new scene around your photo. For example: on a mossy rock by a stream.</p>
            <input className="text" id={`${group}-where`} aria-describedby={`${group}-help`} maxLength={200} value={where} onChange={(e) => setWhere(e.target.value)}
              onKeyDown={(e) => { if (e.key === "Enter") around(picked.id); }} />
            <button className="btn" type="button" aria-disabled={busy} onClick={() => around(picked.id)}>Draw a scene around it</button>
          </div>
        ) : !scenes.why_not && (
          <div>
            <button className="btn" type="button" onClick={setUp}>Set up scenes, {size(scenes.download_bytes)}</button>
            <p className="note">Then SocioSim can draw a new scene around your photo.</p>
          </div>
        ))}
        <div><button className="btn main" type="button" aria-disabled={sending} onClick={() => void use()}>Use this picture</button></div>
      </div>
    </div>
  );
}
