// Where the page is: the part of the address after "#".
import { useMemo, useSyncExternalStore } from "react";

export const STEPS = ["product", "audience", "advertising", "review"] as const;
export const TABS = ["summary", "feed", "marketing", "evidence", "report"] as const;

export type Route =
  | { page: "runs" }
  | { page: "plan"; id: string; step: (typeof STEPS)[number] }
  | { page: "job"; id: string }
  | { page: "run"; id: string; tab: (typeof TABS)[number] }
  | { page: "compare"; a: string; b: string }
  | { page: "none" };

export function route(hash: string): Route {
  const [first = "", a = "", b = "", ...more] = hash.replace(/^#?\//, "").split("/");
  const id = (x: string) => /^\w+$/.test(x);
  const step = STEPS.find((s) => s === b), tab = TABS.find((t) => t === b);
  if (!first && !a) return { page: "runs" };
  if (!id(a) || more.length) return { page: "none" };
  if (first === "plans" && step) return { page: "plan", id: a, step };
  if (first === "jobs" && !b) return { page: "job", id: a };
  if (first === "runs" && tab) return { page: "run", id: a, tab };
  if (first === "compare" && id(b)) return { page: "compare", a, b };
  return { page: "none" };
}

const watch = (changed: () => void) => {
  addEventListener("hashchange", changed);
  return () => removeEventListener("hashchange", changed);
};

export function useRoute(): Route {
  const hash = useSyncExternalStore(watch, () => location.hash);
  return useMemo(() => route(hash), [hash]);
}

export const go = (path: string) => { location.hash = path; };

/** The same, but the back button skips the page that was left. */
export const goInstead = (path: string) => location.replace(`#${path}`);

let first = true;
globalThis.addEventListener?.("hashchange", () => { first = false; });

/** Whether the reader has gone from one page to another since opening SocioSim. */
export const moved = () => !first;
