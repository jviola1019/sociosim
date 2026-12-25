import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import type { Exposure, Often, People, Report } from "./api.gen.ts";
import { type Gathered, type Question, ease, groupsFor, layOut, middle } from "./gather.ts";

const REPORT = JSON.parse(readFileSync(new URL("../../tests/data/trail_report.json", import.meta.url), "utf8")) as Report;
const ONE = REPORT.campaigns[0]!;
const AGES = ["13 to 17", "18 to 24", "25 to 34", "35 to 49", "50 to 64", "65 and over"];
const QUESTIONS: Question[] = ["who", "often", "ages", "acted"];

/** The stored run with this many people, by repeating them. `few`: only so many are in the audience. */
function crowd(n: number, few = n): [Exposure, People, Often[]] {
  const e = ONE.exposure, take = <T>(all: T[]) => Array.from({ length: n }, (_, i) => all[i % all.length]!);
  const people = { age: take(REPORT.people.age), interest: take(REPORT.people.interest) };
  const only = <T>(all: T[], out: T) => take(all).map((x, i) => (i < few ? x : out));
  return [{ ...e, group: only(e.group, "out"), seen: only(e.seen, 0), clicked: only(e.clicked, 0), bought: only(e.bought, 0) }, people, ONE.often];
}
const ask = (q: Question, [e, people, often] = crowd(300)): Gathered => groupsFor(q, e, people, often, AGES);
const everyone = (g: Gathered) => [...g.groups, ...(g.rest ? [g.rest] : [])].flatMap((x) => x.people);
const counts = (g: Gathered) => g.groups.map((x) => x.people.length);

test("every person is in one place", () => {
  for (const n of [100, 1000, 3000])
    for (const q of QUESTIONS)
      assert.deepEqual(everyone(ask(q, crowd(n))).sort((a, b) => a - b), Array.from({ length: n }, (_, i) => i), `${q}, ${n}`);
});

test("groups count what the report counts", () => {
  const { group, could_by_age, clicked, bought } = ONE.exposure, of = (name: string) => group.filter((g) => g === name).length;
  assert.deepEqual(ask("who").groups.map((g) => [g.name, g.people.length]), [
    ["Saw the ad", of("saw")], ["Never came across it", of("none")], ["Kept ad-free to compare", of("free")], ["Not in your audience", of("out")]]);
  assert.deepEqual(counts(ask("often")), ONE.often.map((b) => b.people));
  assert.deepEqual(ask("often").groups.map((g) => g.name), ["None", "1 to 4", "5 to 9", "10 to 19", "20 to 39", "40 to 79", "80 or more"]);
  assert.deepEqual(ask("ages").groups.map((g) => [g.name, g.people.length]), AGES.map((name, a) => [name, could_by_age[a]]).slice(1));
  const acted = bought.filter(Boolean).length;
  assert.deepEqual(counts(ask("acted")), [of("saw") - clicked.filter(Boolean).length, clicked.filter(Boolean).length - acted, acted]);
  assert.equal(ask("ages").rest?.people.length, of("free") + of("out"));
  assert.equal(ask("acted").rest?.people.length, 300 - of("saw"));
});

test("a group nobody is in is left out, unless its absence is the answer", () => {
  const [e, people, often] = crowd(300), all = { ...e, group: e.group.map(() => "saw" as const), clicked: e.clicked.map(() => 0), bought: e.bought.map(() => 0) };
  assert.deepEqual(ask("who", [all, people, often]).groups.map((g) => g.name), ["Saw the ad"]);
  assert.equal(ask("ages", [all, people, often]).rest, null);
  assert.deepEqual(counts(ask("acted", [all, people, often])), [300, 0, 0]);
});

test("whoever saw the most stands first", () => {
  const { seen } = ONE.exposure, [first] = ask("who").groups;
  const views = first!.people.map((i) => seen[i]!);
  assert.deepEqual(views, [...views].sort((a, b) => b - a));
  assert.equal(views[0], ONE.most_seen);
});

test("the middle person", () => {
  assert.equal(middle(everyone(ask("often")).filter((i) => ["saw", "none"].includes(ONE.exposure.group[i]!)).map((i) => ONE.exposure.seen[i]!)), ONE.median_seen);
  assert.equal(middle([3, 1, 2, 10]), 2.5);
  assert.equal(middle([]), 0);
});

test("dots stay inside the picture and do not overlap", () => {
  for (const [n, few] of [[100, 100], [300, 300], [1000, 1000], [3000, 3000], [3000, 60]] as const)
    for (const [width, height] of [[288, 460], [358, 460], [600, 420], [900, 600]] as const)
      for (const q of QUESTIONS) {
        const about = `${q}, ${n} people, ${few} of them reached, ${width} by ${height}`, { x, y, r, step, labels } = layOut(ask(q, crowd(n, few)), width, height);
        assert.ok(r >= 1, `${about}: too small, ${r}`);
        const taken = new Set<string>();
        for (let i = 0; i < n; i++) {
          assert.ok(x[i]! - r >= -0.01 && x[i]! + r <= width + 0.01 && y[i]! - r >= -0.01 && y[i]! + r <= height + 0.01, `${about}: ${i} is outside, at ${x[i]}, ${y[i]}`);
          taken.add(`${Math.round(x[i]! / step * 4)},${Math.round(y[i]! / step * 4)}`);
        }
        assert.equal(taken.size, n, `${about}: two in one place`);
        const near = [...x.keys()].sort((a, b) => x[a]! - x[b]!);
        near.forEach((a, k) => { for (let m = k + 1; m < n && x[near[m]!]! - x[a]! < 2 * r; m++) assert.ok(Math.hypot(x[a]! - x[near[m]!]!, y[a]! - y[near[m]!]!) >= 2 * r, `${about}: ${a} touches ${near[m]}`); });
        for (const l of labels) assert.ok(l.x >= 0 && l.y >= 0 && l.x + (l.width ?? 0) <= width + 0.01 && l.y <= height - 14, `${about}: "${l.text}" is outside`);
      }
});

test("no dot stands on a label", () => {
  for (const [width, height] of [[288, 460], [900, 600]] as const)
    for (const q of QUESTIONS) {
      const { x, y, r, labels } = layOut(ask(q, crowd(1000)), width, height);
      for (const l of labels.filter((one) => one.count !== undefined))
        for (let i = 0; i < 1000; i++)
          assert.ok(!(x[i]! + r > l.x && x[i]! - r < l.x + 20 && y[i]! + r > l.y && y[i]! - r < l.y + 18), `${q}, ${width}: ${i} on "${l.text}"`);
    }
});

test("a move starts and ends at rest, and never goes back", () => {
  assert.deepEqual([ease(-1), ease(0), ease(0.5), ease(1), ease(2)], [0, 0, 0.5, 1, 1]);
  const all = Array.from({ length: 101 }, (_, i) => ease(i / 100));
  assert.ok(all.every((v, i) => i === 0 || v >= all[i - 1]!));
});
