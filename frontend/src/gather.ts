// The crowd answers a question: who stands together, and where each dot goes.
import type { Exposure, Often, People } from "./api.gen.ts";
import { count } from "./format.ts";

export type Question = "who" | "often" | "ages" | "acted";
/** People are their places in the report's lists. */
export interface Group { name: string; people: number[]; note?: string }
/** `rest`: the people the question is not about. */
export interface Gathered { kind: "bars" | "columns"; groups: Group[]; rest: Group | null }

export const middle = (all: number[]): number => {
  const s = [...all].sort((a, b) => a - b), n = s.length;
  return n ? ((s[(n - 1) >> 1] ?? 0) + (s[n >> 1] ?? 0)) / 2 : 0;
};

export function groupsFor(question: Question, e: Exposure, people: People, often: Often[], ages: string[]): Gathered {
  const everyone = e.group.map((_, i) => i), seen = (i: number) => e.seen[i] ?? 0;
  const who = (name: string, is: (i: number) => unknown): Group =>
    ({ name, people: everyone.filter(is).sort((a, b) => seen(b) - seen(a) || a - b) });
  const could = (i: number) => e.group[i] === "saw" || e.group[i] === "none", saw = (i: number) => e.group[i] === "saw";
  const others = (name: string, is: (i: number) => boolean) => { const g = who(name, (i) => !is(i)); return g.people.length ? g : null; };
  if (question === "who") {
    const names = { saw: "Saw the ad", none: "Never came across it", free: "Kept ad-free to compare", out: "Not in your audience" };
    return { kind: "bars", rest: null, groups: Object.entries(names).map(([key, name]) => who(name, (i) => e.group[i] === key)).filter((g) => g.people.length) };
  }
  if (question === "acted")
    return {
      kind: "bars", rest: others("Did not see the ad", saw), groups: [
        who("Saw it, did not click", (i) => saw(i) && !e.clicked[i] && !e.bought[i]),
        who("Clicked", (i) => saw(i) && e.clicked[i] && !e.bought[i]),
        who("Bought", (i) => saw(i) && e.bought[i])],
    };
  const rest = others("Could not see the ads", could);
  if (question === "often")
    return {
      kind: "columns", rest, groups: often.map(({ low, high }) => who(
        high === 0 ? "None" : high === null ? `${low} or more` : `${low} to ${high}`,
        (i) => could(i) && seen(i) >= low && (high === null || seen(i) <= high))),
    };
  const each = ages.map((name, a) => who(name, (i) => could(i) && people.age[i] === a)).filter((g) => g.people.length);
  return {
    kind: "columns", rest, groups: each.map((g) => {
      const n = middle(g.people.map(seen));
      return { ...g, note: `${count(n, n % 1 ? 1 : 0)} ${n === 1 ? "ad" : "ads"}` };
    }),
  };
}

/** `count`: how many stand here. A label with a `width` breaks into lines. */
export interface Label { x: number; y: number; width?: number; count?: number; text: string; note?: string; soft?: boolean }
/** Where everyone stands, all in pixels. `foot`: where the columns' caption goes. */
export interface Placed { x: Float32Array; y: Float32Array; r: number; step: number; labels: Label[]; foot: number | null }

const HEAD = 30, UNDER = 18, BESIDE = 30;       // pixels: a bar's label, below a bar, right of a bar
const BIG = 22, LETTER = 8.4;                   // the largest step from dot to dot, and about how wide a letter is

/** As large as the dots can be with everyone in the picture. */
export function layOut({ kind, groups, rest }: Gathered, width: number, height: number): Placed {
  const all = rest ? [...groups, rest] : groups, n = all.reduce((sum, g) => sum + g.people.length, 0);
  const x = new Float32Array(n), y = new Float32Array(n), labels: Label[] = [];
  const most = Math.max(1, ...(kind === "bars" ? all : groups).map((g) => g.people.length));
  let best = { step: 0, by: 1 };
  /** Try the dots in lines of `by`, as large as they fit. */
  const attempt = (by: number, largest: number, high: (step: number) => number) => {
    let step = largest;
    while (step > best.step && high(step) > height) step -= 0.125;
    if (step > best.step) best = { step, by };
  };

  if (kind === "bars") {            // all equally tall, so a bar's length is its count; they flow like words
    const flow = (step: number, rows: number) => {
      let left = 0, top = 0;
      const at = all.map(({ name, people }) => {
        const wide = Math.max(Math.ceil(people.length / rows) * step, (String(people.length).length + 1 + name.length) * LETTER);
        if (left && left + wide > width) { left = 0; top += HEAD + rows * step + UNDER; }
        const here = { x: left, y: top };
        left += wide + BESIDE;
        return here;
      });
      return { at, high: top + HEAD + rows * step };
    };
    for (let rows = 4; rows <= 100; rows++) attempt(rows, Math.min(BIG, width / Math.ceil(most / rows)), (step) => flow(step, rows).high);
    const { step, by: rows } = best, { at } = flow(step, rows);
    all.forEach((g, b) => {
      const { x: left, y: top } = at[b] ?? { x: 0, y: 0 };
      labels.push({ x: left, y: top, count: g.people.length, text: g.name, soft: g === rest });
      g.people.forEach((who, i) => { x[who] = left + step * (Math.floor(i / rows) + 0.5); y[who] = top + HEAD + step * ((i % rows) + 0.5); });
    });
    return { x, y, step, r: step * 0.4, labels, foot: null };
  }

  // One column of dots for each group; its height is the count. Everyone else lies below.
  const each = width / groups.length, room = each - (width < 560 ? 6 : 18), names = groups.some((g) => g.note) ? 78 : 60;
  const across = (step: number) => Math.floor(width / step);
  const below = (step: number) => (rest ? HEAD + Math.ceil(rest.people.length / across(step)) * step : 0);
  for (let by = 1; by <= 60; by++) attempt(by, Math.min(BIG, room / by), (step) => HEAD + Math.ceil(most / by) * step + names + below(step));
  const { step, by } = best, under = height - below(step), base = under - names;
  groups.forEach((g, k) => {
    const left = each * k;
    g.people.forEach((who, i) => { x[who] = left + step * ((i % by) + 0.5); y[who] = base - step * (Math.floor(i / by) + 0.5); });
    labels.push({ x: left, y: base - step * Math.ceil(g.people.length / by) - 24, count: g.people.length, text: "" },
      { x: left, y: base + 6, width: each - 6, text: g.name, note: g.note });
  });
  rest?.people.forEach((who, i) => { x[who] = step * ((i % across(step)) + 0.5); y[who] = under + HEAD + step * (Math.floor(i / across(step)) + 0.5); });
  if (rest) labels.push({ x: 0, y: under + 4, count: rest.people.length, text: rest.name, soft: true });
  return { x, y, step, r: step * 0.4, labels, foot: under - 20 };
}

/** Slow, fast, slow: the same as --inout in style.css. */
export const ease = (part: number): number => {
  const t = Math.min(Math.max(part, 0), 1);
  return t < 0.5 ? 8 * t ** 4 : 1 - (2 - 2 * t) ** 4 / 2;
};
