import assert from "node:assert/strict";
import { test } from "node:test";
import type { Check } from "./api.gen.ts";
import { ApiError } from "./api.ts";
import { Draft } from "./draft.ts";

const check = (updated_at: number): Check => ({ problems: [], minutes: 1, gigabytes: 1, size_minutes: [], can_repeat: true, assumed: [], cards: [], updated_at });
const soon = () => new Promise((done) => setTimeout(done, 5));

test("a change made while saving is saved too, one at a time", async () => {
  const sent: unknown[] = [];
  let going = 0;
  const draft = new Draft({ name: "A" }, check(1), async (file, seen) => {
    assert.equal(++going, 1);
    await soon();
    going--;
    sent.push([file.name, seen]);
    return check(seen + 1);
  });
  assert.ok(draft.saved);
  draft.set({ name: "B" });
  assert.ok(!draft.saved);
  const first = draft.save();
  draft.set({ name: "C" });
  assert.deepEqual(await Promise.all([first, draft.save()]), [true, true]);
  assert.deepEqual(sent, [["B", 1], ["C", 2]]);
  await draft.save();
  assert.equal(sent.length, 2);                       // nothing new, nothing sent
});

test("a newer copy elsewhere is never replaced", async () => {
  let asked = 0;
  const draft = new Draft({ name: "A" }, check(1), async () => { asked++; throw new ApiError(409, { error: "changed" }); });
  draft.set({ name: "B" });
  assert.equal(await draft.save(), false);
  draft.set({ name: "C" });
  assert.equal(await draft.save(), false);
  assert.deepEqual([draft.trouble, asked, draft.file], ["newer", 1, { name: "C" }]);
});

test("what could not be saved is tried again", async () => {
  let up = false;
  const draft = new Draft({ name: "A" }, check(1), async () => {
    if (!up) throw new ApiError(0, { error: "no answer" });
    return check(2);
  }, 5);
  draft.set({ name: "B" });
  assert.equal(await draft.save(), false);
  assert.equal(draft.trouble, "offline");
  up = true;
  await new Promise((done) => setTimeout(done, 60));
  assert.deepEqual([draft.trouble, draft.saved], ["", true]);
});
