# Security Posture & Threat Model — SocioSim Studio

SocioSim is a **single-user, localhost research tool**. The studio is a React page,
built ahead of time and committed, served by a FastAPI application on Uvicorn
(`socio_sim/api/`) over a JSON API. One outer layer, `Guard` (`socio_sim/api/guard.py`), wraps the whole
application: every request passes its checks before any route runs, and every
response, including a crash, leaves through it. This document states what is protected, how, and what is explicitly out of scope.
Grounded in OWASP Top 10 (2021), OWASP ASVS, the OWASP Secure Headers & SSRF
Prevention cheat sheets, and MDN security-header guidance (framework names
cited inline below; this repo bundles no copies of those documents).

## Assets
- Plans, runs, pictures and preferences in `SocioSim/sociosim.db` in the user's folder; the served pages (HTML/JS/CSS).
- The optional local LLM endpoint (`llm_base_url`) and the host on which it runs.
- The host filesystem reachable by the process; process availability.

## Trust boundaries
1. Browser ↔ loopback HTTP server.
2. Server ↔ user-supplied `llm_base_url` (outbound request).
3. Server ↔ filesystem (static assets, saved plans and runs).
4. Server ↔ European Central Bank, only when someone presses "Get today's rate".
5. Server ↔ GitHub, Hugging Face and the Python Package Index, only when someone starts a download under
   Preferences, Pictures. What arrives includes a program that SocioSim then runs.

## Controls (implemented)
| # | Control | What it stops | Where |
|---|---------|---------------|-------|
| 1 | **Bind `127.0.0.1`** by default; require explicit token + allowed hosts on non-loopback bind | LAN/internet exposure (OWASP A05) | `build_state` (`api/server.py`) / `run.py --bind` |
| 2 | **Per-session access token** (`secrets.token_urlsafe(32)`), required on state-changing POST/DELETE and protected GETs whenever the auto-token is not exposed, constant-time compare; served via same-origin `/api/meta` **only when bound to loopback AND no `SOCIOSIM_ACCESS_TOKEN` is configured** — setting the env var means the operator supplies the token out-of-band (e.g. a reverse-tunneled loopback console) and it is never auto-revealed; remote exports use headers, not query-token URLs | Browser CSRF / forged mutation / token leakage (A01) | `Guard._token_ok`, `build_state` `expose_token` |
| 3 | **Host allow-list on every route** plus Origin/Referer allow-list on mutations (loopback by default; foreign Host/Origin → 403) | CSRF & **DNS-rebinding** (loopback is reachable from a browser page) | `host_allowed` (`api/security.py`), `Guard._origin_ok` |
| 4 | **Security headers** on every response: CSP (`default-src 'self'`, no inline scripts or styles, `frame-ancestors 'none'`, `base-uri 'none'`, `object-src 'none'`), `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer` | XSS blast-radius, MIME sniffing, clickjacking (CWE-79/1021) | `SECURITY_HEADERS` (`api/security.py`), added by `Guard` |
| 5 | **JSON body-size limit** (2 MB), a stated `Content-Length` (chunked uploads → 411), and `Content-Type: application/json` required; a refused upload is discarded for at most 2 seconds | Oversized-body DoS, malformed-body hangs/crashes, type confusion (ASVS V5) | `Guard._refusal` |
| 6 | **SSRF allow-list with IP pinning** on `llm_base_url`: http(s) only; loopback by default; private/RFC1918 hosts require explicit `SOCIOSIM_LLM_ALLOWED_HOSTS`; block link-local incl. cloud-metadata `169.254.169.254`, multicast, reserved. The allow-list check runs on every transport call and returns the exact IP it checked; the TCP connection is made to **that pinned IP** (original hostname kept for the Host header and TLS SNI/certificate checks), so no second DNS lookup exists for a rebinding server to exploit. Any 3xx response is a hard error, never followed | SSRF to internal/metadata services incl. DNS-rebind TOCTOU (A10 / CWE-918) | `validate_llm_url`, `_PinnedHTTP(S)Connection` |
| 7 | **Path jail** on `/static/`: only plain names separated by single slashes are looked up at all, then canonicalize + contain to dir | Path traversal / symlink escape (CWE-22); a web page making Windows sign in to a remote host through `/static///host/share` (CWE-73) | `safe_static_path` (`api/static_files.py`) |
| 8 | No client input reflected into response headers | CRLF/header injection | `socio_sim/api/routes/` |
| 9 | **Token-bucket rate limit on POST and PUT** (60/min, burst 20 → HTTP 429). A local DoS guard against runaway scripts/browser loops — NOT authentication and not an enterprise WAF | Runaway-request DoS on the single-user server | `RateLimiter` (`api/security.py`), `Guard._refusal` |
| 10 | **No internal detail in errors**: a crash answers `{"error": "internal error"}`; the traceback goes to the server's own log. FastAPI's interactive docs and schema pages are off | Information disclosure (A05) | `api/app.py` |
| 11 | **Names are only ever text.** The studio puts them on the page through React, never as HTML. In the spreadsheet, a cell that would start a formula, also after a semicolon, tab or line break, gets an apostrophe in front | Script injection (A03); formulas run by a spreadsheet (CWE-1236) | `frontend/src/export.ts` |
| 12 | **Outside requests only on a button.** "Get today's rate" fetches one fixed address, `https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml`, with certificate checks, a 10-second limit, a size limit and no redirects. Nothing about plans or runs is sent | Data leaving the computer; a planted answer (only a date and numbers are read from it) | `api/exchange.py` |
| 13 | **Newer work is not overwritten in silence.** A change to a plan names the version it started from; a different one is refused (409) | Lost work when a plan is open twice | `RunStore.save_plan`, `routes/plans.py` |
| 14 | **Downloaded parts are pinned.** Each has a fixed address (https only, also after a redirect) and a SHA-256 in `data/picture_parts.json`. A file that differs is deleted and never used. An archive's files land in one folder under their bare names | A swapped or damaged program or model (A08); paths in an archive that lead elsewhere (CWE-22) | `pictures/parts.py` |
| 15 | **The drawing program gets words, never a command.** It is started directly, without a shell, in a new empty folder that is deleted afterwards. Names lose every sign with a meaning to it, such as `<lora:…>`. It is ended after a time limit | Command and prompt injection (CWE-78, CWE-88) | `pictures/draw.py`, `plain()` in `pictures/ask.py` |
| 16 | **An uploaded photo is drawn anew.** Only JPEG, PNG and WebP are opened, at most 40 megapixels, checked before anything is decoded. Only the picture itself is stored, so place, time and device are gone | Damaged or oversized pictures (CWE-400, CWE-409); a person's location kept by accident | `_upright` in `pictures/album.py` |

## What a shared server exposes

There is one token and there are no accounts. Whoever has the token can read, change,
download and delete **every** plan and run, sees the folder they are kept in, and can start
runs that use the computer's memory and processor. Without the token, only
`/api/health`, `/api/ready`, `/api/meta` and the page itself are readable.
The page asks for the token and keeps it until the browser tab is closed.

The drawing program is code from another project. SocioSim checks it when it arrives, not before every drawing,
and does not lock it in: it runs with your rights, like any program you install. Leave the download out if that is
not acceptable. SocioSim works without it.

Two properties of the server software to know about:
- A request so malformed that Uvicorn cannot read it as HTTP gets Uvicorn's own
  plain-text 400, without the security headers. It never reaches the application.
- FastAPI depends on `opentelemetry-api`. That package only defines interfaces
  and sends nothing unless a separate SDK and exporter are installed and set up.
  SocioSim installs neither.

## LLM response-cache trust model (summary)

Cached LLM responses are tamper-evident records: `record_hash` binds
text + status + reason codes + guard version, and both adapters share one
decision module (`socio_sim/content/llm_cache.py`). A `status: "blocked"`
entry is never served as content; an `accepted` entry is served only while
its stored guard version matches the current one, so tightening the
semantic guard re-screens previously accepted text too. Legacy entries
(pre-schema) are treated as cache misses and re-screened. Full rules in
the module docstring.

## Threats → mitigations (STRIDE)
- **Spoofing / Elevation (CSRF, DNS-rebinding):** access token + Origin/Host check + loopback bind (controls 1–3).
- **Tampering / Info disclosure (XSS, traversal, MIME):** CSP + `nosniff` + output escaping in the JS + path jail (4, 7).
- **SSRF via `llm_base_url`:** scheme/host allow-list, resolve-then-validate, metadata block (6).
- **DoS:** body-size limit + content-type gate (5) + POST token-bucket rate limit (9); runs execute in background threads.
- **Clickjacking:** `frame-ancestors 'none'` / `X-Frame-Options: DENY` (4).

## Explicitly out of scope (single-user localhost research tool)
Row-level security / tenant isolation: **NOT APPLICABLE — there are no
rows to isolate.** This is a local single-user research tool with one
operator and one local SQLite run-history cache; no tenant-isolation
architecture exists, and none is claimed.
Multi-tenant authN/authZ, TLS/cert management (loopback only), enterprise
rate-limiting/WAF (the built-in 429 bucket is a local DoS guard only),
secrets-vault integration, full audit-logging/SIEM, and
dependency supply-chain attestation. Running with `--bind 0.0.0.0` exposes the
console beyond loopback and is supported only with `SOCIOSIM_ACCESS_TOKEN`,
`SOCIOSIM_ALLOWED_HOSTS`, and trusted network controls. The built-in token is not
a substitute for enterprise authentication, and **there is no TLS in this
stack: on any non-loopback bind the token travels as a cleartext HTTP
header — put a TLS-terminating reverse proxy in front on untrusted
networks** (the server prints this warning at startup).

## Verification (Sprint 9)
- **No committed secrets** — full tracked-tree scan (api keys / tokens / passwords
  / private keys / AWS / `sk-`/`ghp_` patterns) finds only parameter names, env
  reads, and docs. The web access token is **runtime-generated**
  (`secrets.token_urlsafe(32)`), the Anthropic key is read from `ANTHROPIC_API_KEY`
  env only (never stored/committed), and no `.env`/`.pem`/credential files are
  tracked.
- **Accessibility** is covered in `docs/ACCESSIBILITY.md`.

## Reporting
This is research software (not production). For issues, open a GitHub issue;
do not include sensitive data (the simulator stores none — synthetic only).
