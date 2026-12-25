import assert from "node:assert/strict";
import { test } from "node:test";
import { route } from "./router.ts";

test("addresses name a page", () => {
  assert.deepEqual(route(""), { page: "runs" });
  assert.deepEqual(route("#/"), { page: "runs" });
  assert.deepEqual(route("#/plans/ab12/money"), { page: "none" });
  assert.deepEqual(route("#/plans/ab12/audience"), { page: "plan", id: "ab12", step: "audience" });
  assert.deepEqual(route("#/jobs/ab12"), { page: "job", id: "ab12" });
  assert.deepEqual(route("#/runs/ab12/report"), { page: "run", id: "ab12", tab: "report" });
  assert.deepEqual(route("#/compare/ab12/cd34"), { page: "compare", a: "ab12", b: "cd34" });
  assert.deepEqual(route("#/runs/ab12"), { page: "none" });
  assert.deepEqual(route("#/runs/../x/summary"), { page: "none" });
});
