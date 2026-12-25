// Asking the server. What it takes and answers is in api.gen.ts.
const KEY = "sociosim-token";
let token = "";

export class ApiError extends Error {
  readonly status: number;            // 0: no answer at all
  readonly body: { error: string };

  constructor(status: number, body: { error: string }) {
    super(body.error);
    this.status = status;
    this.body = body;
  }
}

async function ask(method: string, path: string, body?: unknown, again = false): Promise<Response> {
  const writes = method === "POST" || method === "PUT";
  const sent = writes ? JSON.stringify(body ?? {}) : null;
  let r: Response;
  try {
    r = await fetch(path, {
      method,
      body: sent,
      headers: { ...(token && { "X-SocioSim-Token": token }), ...(writes && { "Content-Type": "application/json" }) },
      // Finishes even if the page is closed; browsers allow this up to 64 kB.
      keepalive: writes && sent !== null && sent.length < 16_000,
    });
  } catch {
    throw new ApiError(0, { error: "SocioSim isn't answering. Check that it is still running, then try again." });
  }
  if (r.ok) return r;
  if (r.status === 403 && !again) {
    const old = token;                // SocioSim was started again, with a new token
    await connect();
    if (token !== old) return ask(method, path, body, true);
  }
  const told = await r.json().catch(() => null);
  throw new ApiError(r.status, told ?? { error: `SocioSim answered with error ${r.status}.` });
}

export const told = (e: unknown): string => (e instanceof Error ? e.message : String(e));

export const get = async <T,>(path: string): Promise<T> => (await ask("GET", path)).json();

export const send = async <T,>(method: "POST" | "PUT" | "DELETE", path: string, body?: unknown): Promise<T> =>
  (await ask(method, path, body)).json();

/** Fetch the token that every change needs. False on a shared server, where
 * someone has to type it, until they have. */
export async function connect(): Promise<boolean> {
  const r = await ask("GET", "/api/meta", undefined, true);
  const meta: { token: string | null; token_required: boolean } = await r.json();
  token = meta.token ?? sessionStorage.getItem(KEY) ?? "";
  return token !== "" || !meta.token_required;
}

export const keepToken = (typed: string) => sessionStorage.setItem(KEY, typed);

/** A link could not carry the token, so files are fetched and then saved. */
export async function getFile(path: string): Promise<{ name: string; blob: Blob }> {
  const r = await ask("GET", path);
  const name = /filename="([^"]+)"/.exec(r.headers.get("Content-Disposition") ?? "")?.[1];
  return { name: name ?? "sociosim", blob: await r.blob() };
}

export function download(name: string, blob: Blob) {
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = name;
  link.click();
  window.setTimeout(() => URL.revokeObjectURL(link.href), 60_000);
}
