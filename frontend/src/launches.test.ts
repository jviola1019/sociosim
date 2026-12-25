import assert from "node:assert/strict";
import { test } from "node:test";
import { ORDER, axis, doubt, endOf, pile } from "./launches.ts";

const LINE = { width: 1000, zero: 120, end: 50, room: 200 };
const spread = Array.from({ length: 50 }, (_, i) => i - 5);

/** Every dot inside the picture, and no two of them on top of each other. */
function fits(values: (number | null)[], line: typeof LINE, right = line.width) {
  const dots = pile(values, line);
  assert.equal(dots.length, values.length);
  for (const d of dots) {
    assert.ok(d.r >= 4, `too small to see: ${d.r}`);
    assert.ok(d.x - d.r >= 0 && d.x + d.r <= right, `outside: ${d.x}`);
    assert.ok(d.y - d.r >= 0 && d.y + d.r <= line.room, `too high: ${d.y}`);
  }
  dots.forEach((a, i) => dots.slice(i + 1).forEach((b) =>
    assert.ok(Math.hypot(a.x - b.x, a.y - b.y) >= a.r + b.r, `${JSON.stringify(a)} on ${JSON.stringify(b)}`)));
  return dots;
}

test("the line ends at a round number", () => {
  assert.equal(endOf(3581500), 5000000);
  assert.equal(endOf(900), 1000);
  assert.deepEqual([1, 2, 2.1, 5, 1000, 0.3].map(endOf), [1, 2, 5, 5, 1000, 0.5]);
});

test("a loss is never right of break even", () =>
  assert.ok(pile([-1, 0, 1], LINE).every((d, i) => (i === 0 ? d.x < LINE.zero : d.x >= LINE.zero))));

test("dots never overlap, and all 50 fit", () => {
  fits(spread, LINE);
  fits(spread, { ...LINE, width: 288, zero: 60 });
  for (const same of [-3, 0, 20, 900]) {
    fits(Array(50).fill(same), LINE);
    fits(Array(50).fill(same), { ...LINE, width: 288, zero: 60 });
  }
});

test("dots stand where their value is, lowest first", () => {
  const dots = fits(spread, LINE), wide = 1000 - 120;
  dots.forEach((d, i) => assert.ok(Math.abs(d.x - 120 - (spread[i] ?? 0) / 50 * wide) < 70, `${i}: ${d.x}`));
  assert.deepEqual([...dots].sort((a, b) => a.x - b.x || a.y - b.y), dots);
});

test("what is past the end stays at the end, and what has no value stands beyond it", () => {
  const dots = fits([1, 50, 80, 9000, null, null], LINE, LINE.width + 90);
  assert.equal(new Set(dots.slice(1, 4).map((d) => d.x)).size, 1);
  assert.ok(dots.slice(4).every((d) => d.x > LINE.width));
  fits(Array(50).fill(null), { ...LINE, width: 198 }, 288);
});

test("every launch is shown once, in a mixed order", () => {
  assert.deepEqual([...ORDER].sort((a, b) => a - b), Array.from({ length: 50 }, (_, i) => i));
  assert.ok(ORDER.every((k, i) => i === 0 || Math.abs(k - (ORDER[i - 1] ?? 0)) > 5));
});

test("the marks on the line are round, include 0 and are few", () => {
  assert.deepEqual(axis(-600000, 5000000, 6), [0, 1000000, 2000000, 3000000, 4000000, 5000000]);
  assert.deepEqual(axis(-4400000, 1000000, 6), [-4000000, -3000000, -2000000, -1000000, 0, 1000000]);
  assert.deepEqual(axis(0, 10, 3), [0, 5, 10]);
});

test("what spreads a result most", () => {
  assert.equal(doubt([100, 103, 98], 0, 300), "far");           // 60 times as wide
  assert.equal(doubt([100, 150, 90], 0, 300), "guesses");
  assert.equal(doubt([100, 900, 90], 0, 300), "luck");
  assert.equal(doubt([100, 150, 90], 300, 0), "guesses");       // a cost per sale is highest at the low guesses
  assert.equal(doubt([100, 150, 90], null, 40), "far");         // no sale at all at the low guesses
  assert.equal(doubt([5, 5, 5], 5, 5), "none");
});
