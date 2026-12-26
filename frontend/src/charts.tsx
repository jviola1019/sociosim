// The pictures of a result, and what they share.
import { type CSSProperties, type ReactNode, type RefObject, useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import type { Exposure, Launches } from "./api.gen.ts";
import { count } from "./format.ts";
import { type Gathered, ease, layOut } from "./gather.ts";
import { amount, salesOf } from "./model.ts";
import { EDGE, NONE, ORDER, axis, endOf, pile } from "./launches.ts";
import { Wide, usePaper, useStudio } from "./ui.tsx";

const opened = new Set<string>();

/** Whether anything may move without being asked. */
export function useStill(): boolean {
  const { preferences } = useStudio(), paper = usePaper();
  return paper || preferences.motion === "reduced" || matchMedia("(prefers-reduced-motion: reduce)").matches;
}

/** True once for each page and visit: its picture then builds up in front of the reader. */
export function useOpening(page: string): boolean {
  const still = useStill(), paper = usePaper(), [first] = useState(() => !still && !opened.has(page));
  useEffect(() => { if (!paper) opened.add(page); }, [page]);
  return first;
}

/** How wide and high something is now. 0 until it is on the page. */
function useSize(box: RefObject<Element | null>): [number, number] {
  const [width, setWidth] = useState(0), [height, setHeight] = useState(0);
  useLayoutEffect(() => {
    const look = () => { setWidth(box.current?.clientWidth ?? 0); setHeight(box.current?.clientHeight ?? 0); };
    look();
    const watch = new ResizeObserver(look);
    if (box.current) watch.observe(box.current);
    return () => watch.disconnect();
  }, [box]);
  return [width, height];
}
export const useWidth = (box: RefObject<Element | null>): number => useSize(box)[0];

/** The same numbers as the picture above it. */
export const AsTable = ({ label, name = "Show as a table", children }: { label: string; name?: string; children: ReactNode }) => (
  <details className="as-table">
    <summary>{name}</summary>
    <Wide label={label}>{children}</Wide>
  </details>
);

/** One launch after the other. `at` is a place in ORDER, null when all are shown. */
export function usePlaying(each = 800): { at: number | null; play: () => void; stop: () => void } {
  const [at, setAt] = useState<number | null>(null);
  useEffect(() => {
    if (at === null) return;
    const next = window.setTimeout(() => setAt((at + 1) % ORDER.length), each);
    return () => window.clearTimeout(next);
  }, [at, each]);
  return { at, play: () => setAt(0), stop: () => setAt(null) };
}

const DAY = 260, FIRST = 700;       // milliseconds for a day of the replay, and before it opens by itself

/** The day that is shown, moved by hand or by playing. It starts at the last one; a page's
 * first visit then plays from the start. Whatever the reader does stops that. */
export function useReplay(days: number, page: string, ran: boolean) {
  const opening = useOpening(page) && ran, [at, setAt] = useState({ day: days, playing: opening, smooth: false });
  useEffect(() => {
    if (!at.playing) return;
    const day = at.day === days ? 1 : at.day + 1;
    const next = window.setTimeout(() => setAt({ day, playing: day < days, smooth: day > 1 }), day === 1 ? FIRST : DAY);
    return () => window.clearTimeout(next);
  }, [at, days]);
  return {
    ...at,
    play: () => setAt({ day: at.day === days ? 1 : at.day, playing: true, smooth: false }),
    stop: () => setAt({ ...at, playing: false }),
    go: (day: number, smooth = false) => setAt({ day, playing: false, smooth }),
  };
}

/** Play, pause and a slider over the days of a run. `name` is what it plays: "the four weeks". */
export function Replay({ replay: { day, playing, play, stop, go }, days, name, children }: {
  replay: ReturnType<typeof useReplay>;
  days: number;
  name: string;
  children: ReactNode;
}) {
  const when = <p className="when"><b>Day {day}</b><span>of {days}</span></p>;
  if (usePaper()) return <section className="play" aria-label={`Day ${day}`}>{when}{children}</section>;
  return (
    <section className="play" aria-label="Replay the run">
      <button className="go" type="button" aria-label={playing ? "Pause" : `Play ${name}`} onClick={playing ? stop : play}>
        <svg viewBox="0 0 24 24" aria-hidden="true"><path d={playing ? "M7 5h4v14H7zM13 5h4v14h-4z" : "M8 5l11 7-11 7z"} /></svg>
      </button>
      {when}
      <div className="scrub">
        <div className="cells" aria-hidden="true">{Array.from({ length: days }, (_, n) => <i key={n} className={n >= day ? "later" : n === day - 1 ? "now" : undefined} />)}</div>
        <input type="range" min="1" max={days} step="1" value={day} aria-label="Day" aria-valuetext={`Day ${day}`}
          style={{ "--days": days } as CSSProperties} onChange={(e) => go(Number(e.target.value))} />
      </div>
      {children}
    </section>
  );
}

const LEFT = 16, TOP = 30, UNDER = 62;        // pixels. The last: between the dots and the axis, for repeated runs
/** Dots that show first are the ones that fall first. */
const WAIT = ORDER.map((_, k) => Math.round(260 * Math.sqrt(ORDER.indexOf(k) / ORDER.length)));

const cut = (text: string, most: number) => (text.length > most ? `${text.slice(0, most - 1).trimEnd()}…` : text);

/** A row of 50 dots for every entry, all on one line. `playing` lights one launch, and
 * joins it to the same launch in the next row. */
export function LaunchLine({ data, repeats, names, currency, target, playing = null, label }: {
  data: Launches[];
  repeats?: { values: number[]; name: string };          // the same plan run again, as lines below the dots
  names?: string[];                      // of the rows
  currency: string;
  target?: number | undefined;            // for cost per sale
  playing?: number | null;
  label: string;
}) {
  const svg = useRef<SVGSVGElement>(null), all = useWidth(svg);
  const measure = data[0]?.measure ?? "kept", one = data.length === 1 ? data[0] : undefined;
  const write = (v: number) => (measure === "sales" ? salesOf(v) : amount(v, currency));
  const values = data.map((d) => d.shown.map((x) => x.value)), known = values.flat().filter((v) => v !== null);
  const again = repeats?.values ?? [], most = Math.max(...known, ...again, 0), least = Math.min(...known, ...again, 0);
  // Nine in ten fit; the rest pile up at the end.
  const end = endOf(Math.max(...data.map((d) => d.high ?? most), ...again, (target ?? 0) * 1.25, -least / 5, measure === "sales" ? 10 : 1));
  const low = measure === "kept" ? Math.min(-0.12 * end, 1.1 * least) : 0;
  const missing = known.length < values.flat().length, width = all - (missing ? NONE : 0);
  const at = (v: number) => LEFT + ((Math.min(v, end) - low) / (end - low)) * (width - EDGE - LEFT);
  const origin = measure === "cost_per_sale" ? target ?? 0 : 0, zero = at(origin);
  // A name has its own line: above the first row, and between the others.
  const top = names ? TOP + 24 : TOP, room = names ? 150 : 200;
  const base = (row: number) => top + room + row * (room + 36), floor = base(data.length - 1) + (repeats ? UNDER : 0);
  const beyond = most > end, marks = axis(low, end, all < 620 ? 3 : 6).filter((v) => !beyond || at(v) < width - 145);
  const bracket = !repeats && one?.low != null && one.high !== null ? [at(one.low), at(one.high)] as const : null;
  const height = floor + (bracket ? 62 : 30), late = zero > all - 130;
  const rows = data.map((d) => pile(d.shown.map((x) => (x.value === null ? null : x.value - origin)), { width, zero, end: end - origin, room }));
  const pair = playing === null ? [] : rows.flatMap((spots, row) => { const s = spots[playing]; return s ? [`${s.x},${base(row) - s.y}`] : []; });
  const red = (d: Launches, v: number | null, k: number) =>
    (measure === "kept" ? (v ?? 0) < 0 : measure === "cost_per_sale" && k >= d.shown.length - (d.failing ?? 0));
  return (
    <svg className={playing === null ? "dots" : "dots one"} role="img" aria-label={label} ref={svg} height={height} viewBox={`0 0 ${all || 1} ${height}`}>
      {all > 0 && <>
        {marks.map((v) => <text key={v} x={at(v)} y={floor + 20} textAnchor="middle">{write(v)}</text>)}
        {beyond && <text x={width} y={floor + 20} textAnchor="end">{write(end)} or more</text>}
        {missing && <text x={width + NONE / 2} y={floor + 20} textAnchor="middle">No sale</text>}
        {measure !== "sales" && <>
          <path className="zero" d={`M${zero},${top - 16}V${floor + 5}`} />
          <text className="key" x={late ? zero - 8 : zero + 8} y={top - 6} textAnchor={late ? "end" : "start"}>
            {measure === "kept" ? "Break even" : `Your target, ${write(origin)}`}
          </text>
        </>}
        {bracket && <g className="span">
          <path d={`M${bracket[0]},${floor + 30}v7H${bracket[1]}v-7`} />
          <text className="key" x={Math.min(Math.max((bracket[0] + bracket[1]) / 2, 68), all - 68)} y={floor + 54} textAnchor="middle">8 in 10 land here</text>
        </g>}
        {data.map((d, row) => (
          <g key={row}>
            <path className="base" d={`M0,${base(row)}H${all}`} />
            {names?.[row] && <text className="key name" x={all} y={row ? base(row - 1) + 24 : 16} textAnchor="end">{cut(names[row], Math.floor(all / 8))}</text>}
            {rows[row]?.map((s, k) => (
              <circle key={k} r={s.r} className={[red(d, d.shown[k]?.value ?? null, k) && "neg", k === playing && "on"].filter(Boolean).join(" ")}
                style={{ transform: `translate(${s.x}px,${base(row) - s.y}px)`, "--w": `${WAIT[k]}ms` } as CSSProperties} />
            ))}
          </g>
        ))}
        {pair.length > 1 && <path className="join" d={`M${pair.join("L")}`} />}
        {repeats && again.length > 0 && <>
          <path className="base" d={`M0,${floor}H${all}`} />
          <g className="rug">
            {again.map((v, i) => <path key={i} d="M0,-18V18" style={{ transform: `translate(${at(v)}px,${floor - 26}px)`, "--w": `${130 + Math.min(i * 10, 120)}ms` } as CSSProperties} />)}
          </g>
          {at(Math.max(...again)) + 12 + 8 * repeats.name.length < all
            ? <text className="key" x={at(Math.max(...again)) + 12} y={floor - 22}>{repeats.name}</text>
            : <text className="key" x={at(Math.min(...again)) - 12} y={floor - 22} textAnchor="end">{repeats.name}</text>}
        </>}
      </>}
    </svg>
  );
}

const MOVE = 850, SPREAD = 200, PAUSE = 500;    // milliseconds: one dot's way, from the first to start to the last, and before the opening
const EDGES = 8;                                // pixels around the picture, for the ring
const COLORS = ["s0", "s1", "s2", "s3", "s4", "ck", "ink"];
const shade = (seen: number) => (seen < 1 ? 0 : seen < 5 ? 1 : seen < 20 ? 2 : seen < 40 ? 3 : 4);

/** Everyone simulated is a dot. A new question sends each to its group, from wherever it is now. */
export function GatherPlot({ gathered, exposure, caption, label, ring, onPick, tell }: {
  gathered: Gathered;
  exposure: Exposure;
  caption: string;                       // under columns
  label: string;
  ring: number;                          // the person with the ring
  onPick: (person: number) => void;
  tell: (person: number) => ReactNode;
}) {
  const box = useRef<HTMLDivElement>(null), canvas = useRef<HTMLCanvasElement>(null), [width, height] = useSize(box);
  const still = useStill(), opening = useOpening("marketing"), [over, setOver] = useState(-1), n = exposure.seen.length;
  const placed = useMemo(() => (width > 40 && height > 40 ? layOut(gathered, width, height) : null), [gathered, width, height]);
  const now = useRef({ x: new Float32Array(n), y: new Float32Array(n), r: 0, size: "" }), ink = useRef<Record<string, string>>({});
  // The labels wait until most dots are there. Not on the first picture, unless that one opens.
  const wait = useMemo(() => (now.current.size ? MOVE - SPREAD : opening ? PAUSE + MOVE - SPREAD : null), [gathered]);

  const draw = useRef(() => {});
  draw.current = () => {
    const c = canvas.current?.getContext("2d"), { x, y, r } = now.current, { seen, clicked } = exposure, color = ink.current;
    if (!c || !r) return;                                   // nobody has a place yet
    c.clearRect(-EDGES, -EDGES, width + 2 * EDGES, height + 2 * EDGES);
    const outside = new Set(gathered.rest?.people), dots: number[][] = [[], [], [], [], []], faint: number[] = [], clicks: number[] = [];
    seen.forEach((s, i) => { if (outside.has(i)) faint.push(i); else { dots[shade(s)]?.push(i); if (clicked[i]) clicks.push(i); } });
    const circles = (people: number[], size: number) => {
      c.beginPath();
      for (const i of people) { const [cx, cy] = [x[i] ?? 0, y[i] ?? 0]; c.moveTo(cx + size, cy); c.arc(cx, cy, size, 0, 2 * Math.PI); }
    };
    const rings = (people: number[], size: number, line: number, name: string) => { c.lineWidth = line; c.strokeStyle = color[name] ?? ""; circles(people, size); c.stroke(); };
    c.globalAlpha = 0.45;
    rings(faint, Math.max(r * 0.6, 1), 1, "s0");
    c.globalAlpha = 1;
    const thin = Math.max(1, r * 0.24);
    rings(dots[0] ?? [], r - thin / 2, thin, "s0");
    dots.forEach((people, s) => { if (s) { c.fillStyle = color[`s${s}`] ?? ""; circles(people, r); c.fill(); } });
    rings(clicks, r * 0.86, Math.max(1.5, r * 0.42), "ck");
    rings(over < 0 ? [ring] : [ring, over], r + 4, 2, "ink");
  };

  // The canvas can't use the page's colors by name, so they are looked up whenever they change.
  useLayoutEffect(() => {
    const look = () => {
      const at = canvas.current;
      if (!at) return;
      for (const name of COLORS) { at.style.color = `var(--${name})`; ink.current[name] = getComputedStyle(at).color; }
      draw.current();
    };
    look();
    const theme = new MutationObserver(look), dark = matchMedia("(prefers-color-scheme: dark)");
    theme.observe(document.documentElement, { attributeFilter: ["data-theme"] });
    const all = [dark, matchMedia("print")];                 // paper is white, whatever the theme
    for (const m of all) m.addEventListener("change", look);
    return () => { theme.disconnect(); for (const m of all) m.removeEventListener("change", look); };
  }, []);

  useLayoutEffect(() => {
    const at = canvas.current, me = now.current, dense = devicePixelRatio || 1, size = `${width} ${height} ${dense}`;
    if (!placed || !at) return;
    const first = !me.size, resized = me.size !== size, quiet = still || document.documentElement.classList.contains("instant");
    if (resized) {
      me.size = size;
      at.width = (width + 2 * EDGES) * dense;
      at.height = (height + 2 * EDGES) * dense;
      at.getContext("2d")?.setTransform(dense, 0, 0, dense, EDGES * dense, EDGES * dense);
    }
    let frame = 0, timer = 0;
    const move = () => {
      const from = { x: me.x.slice(), y: me.y.slice(), r: me.r }, start = performance.now();
      const step = (time: number) => {
        for (let i = 0; i < n; i++) {
          const to = placed.x[i] ?? 0, part = ease((time - start - (SPREAD * to) / width) / MOVE);         // they settle from left to right
          me.x[i] = (from.x[i] ?? 0) * (1 - part) + to * part;
          me.y[i] = (from.y[i] ?? 0) * (1 - part) + (placed.y[i] ?? 0) * part;
        }
        me.r = from.r + (placed.r - from.r) * ease((time - start) / MOVE);
        draw.current();
        if (time - start < MOVE + SPREAD) frame = requestAnimationFrame(step); else arrive();
      };
      frame = requestAnimationFrame(step);
    };
    const arrive = () => { me.x.set(placed.x); me.y.set(placed.y); me.r = placed.r; draw.current(); };
    if (first && opening) {              // one crowd, before the first question
      const far = (Math.min(width, height) / 2 / Math.sqrt(n)) * 0.92;
      for (let i = 0; i < n; i++) { me.x[i] = width / 2 + far * Math.sqrt(i + 0.5) * Math.cos(i * 2.39996); me.y[i] = height / 2 + far * Math.sqrt(i + 0.5) * Math.sin(i * 2.39996); }
      me.r = Math.min(placed.r, far * 0.8);
      draw.current();
      timer = window.setTimeout(move, PAUSE);
    } else if (resized || quiet) arrive(); else move();
    return () => { cancelAnimationFrame(frame); window.clearTimeout(timer); };
  }, [placed]);
  useLayoutEffect(() => draw.current(), [ring, over, exposure]);
  useEffect(() => {
    if (over < 0) return;
    const gone = (e: KeyboardEvent) => { if (e.key === "Escape") setOver(-1); };
    addEventListener("keydown", gone);
    return () => removeEventListener("keydown", gone);
  }, [over]);

  const nearest = (e: { clientX: number; clientY: number }) => {
    const at = box.current?.getBoundingClientRect(), { x, y } = now.current;
    let best = -1, far = 16 ** 2;
    if (at) for (let i = 0; i < n; i++) {
      const d = ((x[i] ?? 0) - e.clientX + at.x) ** 2 + ((y[i] ?? 0) - e.clientY + at.y) ** 2;
      if (d < far) { far = d; best = i; }
    }
    return best;
  };
  const tip = over < 0 ? null : { x: now.current.x[over] ?? 0, y: now.current.y[over] ?? 0 };
  return (
    <div className="plot" ref={box}>
      <canvas ref={canvas} role="img" aria-label={label} onPointerMove={(e) => setOver(nearest(e))} onPointerLeave={() => setOver(-1)}
        onClick={(e) => { const who = nearest(e); if (who >= 0) onPick(who); }} />
      {placed && (
        <div className={wait === null ? "marks" : "marks late"} style={{ "--wait": `${wait ?? 0}ms` } as CSSProperties} key={label} aria-hidden="true">
          {placed.labels.map((l, k) => (
            <p key={k} className={l.soft ? "soft" : undefined} style={{ left: l.x, top: l.y, width: l.width }}>
              {l.count !== undefined && <b>{count(l.count)}</b>} {l.text}{l.note && <small>{l.note}</small>}
            </p>
          ))}
          {placed.foot !== null && <p className="soft" style={{ left: 0, top: placed.foot }}>{caption}</p>}
        </div>
      )}
      {tip && <p className="tip" style={{ transform: `translate(${Math.min(Math.max(tip.x - 100, 0), width - 200)}px,${tip.y > 120 ? `calc(${tip.y - 14}px - 100%)` : `${tip.y + 14}px`})` }}>{tell(over)}</p>}
    </div>
  );
}
