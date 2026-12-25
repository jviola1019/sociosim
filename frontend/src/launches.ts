// Where the dots of "50 possible launches" stand. What they are worth is worked out by the server.

/** All distances in pixels, except `end`: the value at the right end. */
export interface Line { width: number; zero: number; end: number; room: number }
export interface Spot { x: number; y: number; r: number }      // y: how far above the line

export const EDGE = 44;         // right of `end`, for the pile of everything beyond it
export const NONE = 90;         // right of `width`, for launches without a value
const BIGGEST = 15, SMALLEST = 4;

/** One at a time, not from worst to best. */
export const ORDER = Array.from({ length: 50 }, (_, i) => (i * 21 + 13) % 50);

/** The next of 1, 2, 5, 10, 20 and so on that holds this. */
export function endOf(high: number): number {
  const ten = 10 ** Math.floor(Math.log10(high));
  return [1, 2, 5, 10].map((n) => n * ten).find((n) => n >= high) ?? 20 * ten;
}

/** Round marks from `low` to `end`, about `most` of them. */
export function axis(low: number, end: number, most: number): number[] {
  const step = endOf((end - low) / most), first = Math.ceil(low / step);
  return Array.from({ length: Math.floor(end / step) - first + 1 }, (_, i) => (first + i) * step || 0);
}

/** Dots piled in columns that start at `zero`, so none is on its wrong side. They are as large
 * as the tallest pile allows. One that finds its column full stands in the nearest with room. */
export function pile(values: (number | null)[], line: Line): Spot[] {
  const scale = (line.width - EDGE - line.zero) / line.end, known = [...values.keys()].filter((i) => values[i] !== null);
  const value = (i: number) => values[i] ?? 0, order = known.sort((a, b) => value(a) - value(b));
  const missing = values.length - known.length;
  for (let r = Math.min(BIGGEST, Math.max(6.5, line.width / 64)); ; r -= 0.5) {
    const step = 2 * r + 1, high = Math.floor(line.room / step), last = r <= SMALLEST;
    const column = (i: number) => Math.floor((Math.min(value(i), line.end) * scale) / step);
    const from = -Math.floor(line.zero / step), to = Math.floor((line.width - line.zero) / step) - 1;
    const heights = new Map<number, number>(), spots: Spot[] = [];
    const free = (b: number) => (heights.get(b) ?? 0) < high;
    const nearest = (b: number) => {
      const [low, top] = b < 0 ? [from, -1] : [0, to];
      const start = Math.min(Math.max(b, low), top);
      for (let far = 0; far <= top - low; far++)
        for (const c of [start - far, start + far]) if (c >= low && c <= top && free(c)) return c;
      return start;
    };
    const stand = (i: number, x: number, up: number) => { spots[i] = { x, y: r + 1 + up * step, r }; };
    const fits = order.every((i) => {
      const wanted = column(i);
      if (!last && !free(wanted)) return false;
      const b = nearest(wanted), up = heights.get(b) ?? 0;
      heights.set(b, up + 1);
      stand(i, line.zero + (b + 0.5) * step, up);
      return true;
    }) && (last || Math.ceil(missing / high) * step <= NONE);
    if (!fits) continue;
    let n = 0;
    values.forEach((v, i) => { if (v === null) { stand(i, line.width + (Math.floor(n / high) + 0.5) * step, n % high); n++; } });
    return spots;
  }
}

const FAR = 10;                 // times as wide. Three runs alone can lie close together by chance

/** Which spreads a result more: luck, seen in runs with other seeds, or the low and high guesses. */
export function doubt(runs: number[], low: number | null, high: number | null): "far" | "guesses" | "luck" | "none" {
  const luck = Math.max(...runs) - Math.min(...runs), guesses = low === null || high === null ? Infinity : Math.abs(high - low);
  if (!luck && !guesses) return "none";
  return guesses >= FAR * luck ? "far" : guesses >= luck ? "guesses" : "luck";
}
