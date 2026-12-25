// The pictures of a result, and what they share.
import { type CSSProperties, type ReactNode, type RefObject, useEffect, useLayoutEffect, useRef, useState } from "react";
import type { Launches } from "./api.gen.ts";
import { amount, salesOf } from "./model.ts";
import { EDGE, NONE, ORDER, axis, endOf, pile } from "./launches.ts";
import { Wide, useStudio } from "./ui.tsx";

const opened = new Set<string>();

/** Whether anything may move without being asked. */
export function useStill(): boolean {
  const { preferences } = useStudio();
  return preferences.motion === "reduced" || matchMedia("(prefers-reduced-motion: reduce)").matches;
}

/** True once for each page and visit: its picture then builds up in front of the reader. */
export function useOpening(page: string): boolean {
  const still = useStill(), [first] = useState(() => !still && !opened.has(page));
  useEffect(() => { opened.add(page); }, [page]);
  return first;
}

/** How wide something is now. 0 until it is on the page. */
export function useWidth(box: RefObject<Element | null>): number {
  const [width, setWidth] = useState(0);
  useLayoutEffect(() => {
    const look = () => setWidth(box.current?.clientWidth ?? 0);
    look();
    const watch = new ResizeObserver(look);
    if (box.current) watch.observe(box.current);
    return () => watch.disconnect();
  }, [box]);
  return width;
}

/** The same numbers as the picture above it. */
export const AsTable = ({ label, children }: { label: string; children: ReactNode }) => (
  <details className="as-table">
    <summary>Show as a table</summary>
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
  return (
    <section className="play" aria-label="Replay the run">
      <button className="go" type="button" aria-label={playing ? "Pause" : `Play ${name}`} onClick={playing ? stop : play}>
        <svg viewBox="0 0 24 24" aria-hidden="true"><path d={playing ? "M7 5h4v14H7zM13 5h4v14h-4z" : "M8 5l11 7-11 7z"} /></svg>
      </button>
      <p className="when"><b>Day {day}</b><span>of {days}</span></p>
      <div className="scrub">
        <div className="cells" aria-hidden="true">{Array.from({ length: days }, (_, n) => <i key={n} className={n >= day ? "later" : n === day - 1 ? "now" : undefined} />)}</div>
        <input type="range" min="1" max={days} step="1" value={day} aria-label="Day" aria-valuetext={`Day ${day}`}
          style={{ "--days": days } as CSSProperties} onChange={(e) => go(Number(e.target.value))} />
      </div>
      {children}
    </section>
  );
}

const LEFT = 16, TOP = 30;        // pixels
/** Dots that show first are the ones that fall first. */
const WAIT = ORDER.map((_, k) => Math.round(260 * Math.sqrt(ORDER.indexOf(k) / ORDER.length)));

const cut = (text: string, most: number) => (text.length > most ? `${text.slice(0, most - 1).trimEnd()}…` : text);

/** A row of 50 dots for every entry, all on one line. `playing` lights one launch, and
 * joins it to the same launch in the next row. */
export function LaunchLine({ data, names, currency, target, playing = null, label }: {
  data: Launches[];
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
  const most = Math.max(...known, 0), least = Math.min(...known, 0);
  // Nine in ten fit; the rest pile up at the end.
  const end = endOf(Math.max(...data.map((d) => d.high ?? most), (target ?? 0) * 1.25, -least / 5, measure === "sales" ? 10 : 1));
  const low = measure === "kept" ? Math.min(-0.12 * end, 1.1 * least) : 0;
  const missing = known.length < values.flat().length, width = all - (missing ? NONE : 0);
  const at = (v: number) => LEFT + ((Math.min(v, end) - low) / (end - low)) * (width - EDGE - LEFT);
  const origin = measure === "cost_per_sale" ? target ?? 0 : 0, zero = at(origin);
  // A name has its own line: above the first row, and between the others.
  const top = names ? TOP + 24 : TOP, room = names ? 150 : 200;
  const base = (row: number) => top + room + row * (room + 36), floor = base(data.length - 1);
  const beyond = most > end, marks = axis(low, end, all < 620 ? 3 : 6).filter((v) => !beyond || at(v) < width - 145);
  const bracket = one?.low != null && one.high !== null ? [at(one.low), at(one.high)] as const : null;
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
      </>}
    </svg>
  );
}
