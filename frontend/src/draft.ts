// A plan being edited. It is saved a moment after each change, and the server
// answers with what is still wrong in it.
import type { Check } from "./api.gen.ts";
import { ApiError } from "./api.ts";
import type { PlanFile } from "./model.ts";

type Put = (file: PlanFile, seen: number) => Promise<Check>;

export class Draft {
  file: PlanFile;
  /** The answer for `checked`, the file as last saved. */
  check: Check;
  checked: PlanFile;
  /** newer, deleted: by another window. Nothing is sent until the reader decides. */
  trouble: "" | "offline" | "newer" | "deleted" = "";
  version = 0;
  readonly #put: Put;
  readonly #retry: number;
  readonly #watchers = new Set<() => void>();
  #timer: ReturnType<typeof setTimeout> | undefined;
  #saving: Promise<boolean> | null = null;

  constructor(file: PlanFile, check: Check, put: Put, retry = 5000) {
    this.file = this.checked = file;
    this.check = check;
    this.#put = put;
    this.#retry = retry;
  }

  get saved() { return this.file === this.checked; }

  readonly watch = (changed: () => void) => {
    this.#watchers.add(changed);
    return () => { this.#watchers.delete(changed); };
  };

  set(file: PlanFile, wait = 1500) {
    this.file = file;
    this.#later(wait);
    this.#tell();
  }

  /** True once the server has the newest file. */
  save(): Promise<boolean> {
    clearTimeout(this.#timer);
    return (this.#saving ??= this.#send().finally(() => { this.#saving = null; }));
  }

  async #send(): Promise<boolean> {
    while (!this.saved && this.trouble !== "newer" && this.trouble !== "deleted") {
      const sent = this.file;
      try {
        this.check = await this.#put(sent, this.check.updated_at);
        this.checked = sent;
        this.trouble = "";
      } catch (e) {
        const status = e instanceof ApiError ? e.status : 0;
        this.trouble = status === 409 ? "newer" : status === 404 ? "deleted" : "offline";
        if (this.trouble === "offline") this.#later(this.#retry);
        this.#tell();
        return false;
      }
      this.#tell();
    }
    return this.saved;
  }

  #later(wait: number) {
    clearTimeout(this.#timer);
    this.#timer = setTimeout(() => void this.save(), wait);
  }

  #tell() {
    this.version++;
    for (const changed of this.#watchers) changed();
  }
}
