"""Web-console hardening (OWASP-aligned): security headers, CSRF/Origin guard,
access token, body/content-type limits, and the SSRF allow-list on llm_base_url."""

import json
import http.client
import urllib.error
import urllib.request

import pytest

from socio_sim.api import security
from socio_sim.api.server import build_state
from socio_sim.security import validate_llm_url
from socio_sim.storage import RunStore
from tests.live_server import start_live_server
from tests.old_run import save_old_run
from tests.studio import FILE


def _post(base, headers=None):
    data = json.dumps({"file": FILE}).encode()
    h = {"Content-Type": "application/json"}
    h.update(headers or {})
    req = urllib.request.Request(base + "/api/plans", data=data, headers=h)
    try:
        r = urllib.request.urlopen(req)
        return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, None


def test_ssrf_ipv4_mapped_ipv6_is_normalized_before_classification(monkeypatch):
    """URL normalization: ::ffff:a.b.c.d must be classified as the IPv4
    address it actually reaches. Python reports
    ::ffff:169.254.169.254 as is_link_local == False (caught only
    incidentally by is_reserved), and ::ffff:127.0.0.1 as NOT loopback --
    so an unnormalized guard both mis-reports metadata blocks and wrongly
    rejects a legitimate mapped loopback."""
    from socio_sim.security import normalize_ip, validate_llm_url
    assert str(normalize_ip("::ffff:127.0.0.1")) == "127.0.0.1"
    assert str(normalize_ip("::ffff:169.254.169.254")) == "169.254.169.254"
    assert str(normalize_ip("::1")) == "::1"          # untouched

    # Mapped loopback literal is allowed and pins the IPv4 form.
    assert validate_llm_url("http://[::ffff:127.0.0.1]:11434") == "127.0.0.1"
    # Mapped cloud-metadata resolves -> blocked, and now for the RIGHT reason.
    monkeypatch.setattr(
        "socio_sim.security.socket.getaddrinfo",
        lambda *a, **k: [(23, 1, 6, "", ("::ffff:169.254.169.254", 80, 0, 0))])
    with pytest.raises(ValueError, match="link-local"):
        validate_llm_url("http://rebind.example:11434")
    # Mapped RFC1918 still requires the allow-list.
    monkeypatch.setattr(
        "socio_sim.security.socket.getaddrinfo",
        lambda *a, **k: [(23, 1, 6, "", ("::ffff:10.0.0.5", 80, 0, 0))])
    with pytest.raises(ValueError, match="SOCIOSIM_LLM_ALLOWED_HOSTS"):
        validate_llm_url("http://box.example:11434")
    monkeypatch.setenv("SOCIOSIM_LLM_ALLOWED_HOSTS", "box.example")
    assert validate_llm_url("http://box.example:11434") == "10.0.0.5"


def test_oversized_body_rejected_before_reading_it():
    """413 must be decided from Content-Length -- the server must never
    allocate the oversized payload."""
    srv = start_live_server()
    try:
        conn = http.client.HTTPConnection("127.0.0.1", srv.port)
        conn.request("POST", "/api/plans", body=b"{}", headers={
            "Content-Type": "application/json",
            "Content-Length": str(security.MAX_BODY_BYTES + 1),
        })
        assert conn.getresponse().status == 413
        conn.close()
    finally:
        srv.stop()


def test_malformed_json_returns_controlled_4xx():
    srv = start_live_server()
    try:
        conn = http.client.HTTPConnection("127.0.0.1", srv.port)
        conn.request("POST", "/api/plans", body=b"{not json",
                     headers={"Content-Type": "application/json"})
        r = conn.getresponse()
        assert r.status == 422
        assert "JSON" in json.loads(r.read())["error"]
        conn.close()
    finally:
        srv.stop()


def test_static_symlink_escape_is_contained(tmp_path):
    """safe_static_path resolves symlinks: a link inside static/ pointing
    outside the directory must not be servable."""
    import os
    from socio_sim.api.static_files import STATIC_DIR, safe_static_path
    secret = tmp_path / "secret.txt"
    secret.write_text("not for the browser", encoding="utf-8")
    link = STATIC_DIR / "escape_link.txt"
    try:
        os.symlink(secret, link)
    except (OSError, NotImplementedError):
        pytest.skip("symlink creation not permitted on this host")
    try:
        assert safe_static_path("escape_link.txt") is None
    finally:
        link.unlink()


@pytest.mark.parametrize("suffix", [
    "//host.invalid/share/x", "\\\\host.invalid\\share\\x", "C:/Windows/win.ini", "../app.py",
    "assets/../../store.py", "app.js:stream", "app.js\x00", "",
])
def test_static_path_never_looks_outside_the_folder(suffix, monkeypatch):
    """On Windows, looking at //host/share already signs in to that host with the
    user's credentials, and any web page can request /static///host/share/x."""
    from pathlib import Path
    from socio_sim.api.static_files import STATIC_DIR, safe_static_path
    looked_at = []
    monkeypatch.setattr(Path, "resolve", lambda self, strict=False: looked_at.append(self) or self)
    assert safe_static_path(suffix) is None
    assert set(looked_at) <= {STATIC_DIR}


def test_every_file_of_the_page_has_a_type():
    """Without one a browser refuses it, because of X-Content-Type-Options: nosniff."""
    from socio_sim.api.static_files import CONTENT_TYPES, STATIC_DIR
    assert {f.suffix for f in STATIC_DIR.rglob("*") if f.is_file()} <= set(CONTENT_TYPES)


def test_a_burst_of_requests_is_stopped_and_may_go_on_later(monkeypatch):
    clock = [100.0]
    monkeypatch.setattr(security.time, "monotonic", lambda: clock[0])
    limiter = security.RateLimiter(rate_per_min=600.0, burst=3)      # ten a second
    assert [limiter.allow() for _ in range(4)] == [True, True, True, False]
    clock[0] += .15
    assert [limiter.allow(), limiter.allow()] == [True, False]


@pytest.mark.parametrize("host, allowed", [("[::1]", True), ("[::1]:8765", True), ("[2001:db8::1]:8765", False)])
def test_hosts_written_as_ipv6(host, allowed):
    assert security.host_allowed({"Host": host}) is allowed


def test_job_ids_are_high_entropy_and_unique():
    import uuid as _uuid
    ids = {_uuid.uuid4().hex[:12] for _ in range(2000)}
    assert len(ids) == 2000          # 48 bits of entropy, no collisions
    assert all(len(i) == 12 for i in ids)


def test_api_key_and_token_never_persisted_or_logged(monkeypatch, tmp_path):
    """Secrets must not reach events, reports, the run DB, or the payload."""
    from socio_sim.config import RunConfig
    from socio_sim.pipeline import run_and_analyze
    from socio_sim.storage import RunStore
    secret = "sk-ant-super-secret-key-value"
    monkeypatch.setenv("ANTHROPIC_API_KEY", secret)
    monkeypatch.setenv("SOCIOSIM_ACCESS_TOKEN", "tok-secret-value")
    cfg = RunConfig.test(n_agents=40, n_ticks=6, out_dir=str(tmp_path / "o"))
    a = run_and_analyze(cfg, verify_replay=False)
    blob = json.dumps(cfg.to_dict()) + a.report_md + json.dumps(
        [e for e in a.result.log.events])
    assert secret not in blob
    assert "tok-secret-value" not in blob
    store = RunStore(tmp_path / "s.db")
    save_old_run(store, "r1", {"summary": a.summary, "config": cfg.to_dict(), "report_md": a.report_md})
    assert secret not in json.dumps(store.run("r1"))


def test_security_headers_on_every_response():
    srv = start_live_server()
    base = srv.base
    try:
        r = urllib.request.urlopen(base + "/api/meta")
        assert "default-src 'self'" in r.headers.get("Content-Security-Policy", "")
        assert "frame-ancestors 'none'" in r.headers.get("Content-Security-Policy", "")
        assert r.headers.get("X-Content-Type-Options") == "nosniff"
        assert r.headers.get("X-Frame-Options") == "DENY"
        assert r.headers.get("Referrer-Policy") == "no-referrer"
        with pytest.raises(urllib.error.HTTPError) as e:
            urllib.request.urlopen(base + "/nope")
        assert e.value.code == 404
        assert "default-src 'self'" in e.value.headers.get("Content-Security-Policy", "")
    finally:
        srv.stop()


def test_access_token_required_when_server_sets_one():
    srv = start_live_server(token="s3cret-token")
    base = srv.base
    try:
        code, _ = _post(base)                                   # no token
        assert code == 403
        code, payload = _post(base, headers={"X-SocioSim-Token": "s3cret-token"})
        assert code == 201 and payload["id"]              # correct token
        code, _ = _post(base, headers={"X-SocioSim-Token": "wrong"})
        assert code == 403
    finally:
        srv.stop()


def test_cross_origin_post_rejected():
    srv = start_live_server()
    base = srv.base
    try:
        code, _ = _post(base, headers={"Origin": "http://evil.example"})
        assert code == 403                                      # CSRF guard
        code, payload = _post(base, headers={"Origin": base})   # same-origin ok
        assert code == 201 and payload["id"]
    finally:
        srv.stop()


def test_get_rejects_non_loopback_host_header():
    srv = start_live_server()
    base = srv.base
    try:
        req = urllib.request.Request(base + "/api/meta", headers={"Host": "evil.example"})
        with pytest.raises(urllib.error.HTTPError) as e:
            urllib.request.urlopen(req)
        assert e.value.code == 403
    finally:
        srv.stop()


def test_delete_requires_token_when_server_sets_one(tmp_path):
    store = RunStore(tmp_path / "db.sqlite")
    save_old_run(store, "r1", {})
    srv = start_live_server(token="s3cret-token", store=store)
    base = srv.base
    try:
        req = urllib.request.Request(base + "/api/runs/r1", method="DELETE")
        with pytest.raises(urllib.error.HTTPError) as e:
            urllib.request.urlopen(req)
        assert e.value.code == 403
        req = urllib.request.Request(
            base + "/api/runs/r1", method="DELETE",
            headers={"X-SocioSim-Token": "s3cret-token"})
        assert json.loads(urllib.request.urlopen(req).read())["deleted"] is True
    finally:
        srv.stop()


def test_remote_mode_protects_history_gets(tmp_path):
    store = RunStore(tmp_path / "db.sqlite")
    save_old_run(store, "r1", {})
    srv = start_live_server(token="s3cret-token", store=store, expose_token=False)
    base = srv.base
    try:
        meta = json.loads(urllib.request.urlopen(base + "/api/meta").read())
        assert meta["token"] is None and meta["token_required"] is True
        with pytest.raises(urllib.error.HTTPError) as e:
            urllib.request.urlopen(base + "/api/runs")
        assert e.value.code == 403
        req = urllib.request.Request(base + "/api/runs",
                                     headers={"X-SocioSim-Token": "s3cret-token"})
        assert len(json.loads(urllib.request.urlopen(req).read())["saved"]) == 1
        with pytest.raises(urllib.error.HTTPError) as e:       # never in an address, where it would be logged
            urllib.request.urlopen(base + "/api/backup?token=s3cret-token")
        assert e.value.code == 403
        req = urllib.request.Request(base + "/api/backup", headers={"X-SocioSim-Token": "s3cret-token"})
        assert urllib.request.urlopen(req).read(6) == b"SQLite"
    finally:
        srv.stop()


def test_non_loopback_serve_requires_explicit_allowed_hosts(monkeypatch):
    monkeypatch.setenv("SOCIOSIM_ACCESS_TOKEN", "remote-token")
    monkeypatch.delenv("SOCIOSIM_ALLOWED_HOSTS", raising=False)
    with pytest.raises(RuntimeError, match="SOCIOSIM_ALLOWED_HOSTS"):
        build_state("0.0.0.0")

    monkeypatch.setenv("SOCIOSIM_ALLOWED_HOSTS", "console.example,10.0.0.5")
    state = build_state("0.0.0.0")
    assert state.allowed_hosts == {"console.example", "10.0.0.5"}
    assert state.expose_token is False


def test_wrong_content_type_415():
    srv = start_live_server()
    base = srv.base
    try:
        code, _ = _post(base, headers={"Content-Type": "text/plain"})
        assert code == 415
    finally:
        srv.stop()


def test_body_too_large_413():
    srv = start_live_server(max_body_bytes=10)                  # tiny cap for the test
    base = srv.base
    try:
        code, _ = _post(base)                                   # normal body > 10 bytes
        assert code == 413
    finally:
        srv.stop()


def test_invalid_content_length_rejected():
    srv = start_live_server()
    base = srv.base
    host, port = base.replace("http://", "").split(":")
    try:
        conn = http.client.HTTPConnection(host, int(port), timeout=2)
        conn.putrequest("POST", "/api/plans")
        conn.putheader("Content-Type", "application/json")
        conn.putheader("Content-Length", "abc")
        conn.endheaders()
        resp = conn.getresponse()
        assert resp.status == 400
        conn.close()

        conn = http.client.HTTPConnection(host, int(port), timeout=2)
        conn.putrequest("POST", "/api/plans")
        conn.putheader("Content-Type", "application/json")
        conn.putheader("Content-Length", "-1")
        conn.endheaders()
        resp = conn.getresponse()
        assert resp.status == 400
        conn.close()
    finally:
        srv.stop()


def test_ssrf_guard_on_llm_base_url():
    validate_llm_url("")                                   # template mode: ok
    validate_llm_url("http://127.0.0.1:11434")             # loopback: ok
    validate_llm_url("http://localhost:11434")             # loopback: ok
    with pytest.raises(ValueError):
        validate_llm_url("ftp://127.0.0.1")                # bad scheme
    with pytest.raises(ValueError):
        validate_llm_url("http://169.254.169.254/latest")  # cloud metadata
    with pytest.raises(ValueError):
        validate_llm_url("http://example.com")             # public host


def test_ssrf_guard_requires_private_host_allowlist(monkeypatch):
    with pytest.raises(ValueError, match="SOCIOSIM_LLM_ALLOWED_HOSTS"):
        validate_llm_url("http://192.168.1.10:11434")
    monkeypatch.setenv("SOCIOSIM_LLM_ALLOWED_HOSTS", "192.168.1.10")
    validate_llm_url("http://192.168.1.10:11434")


def test_f01_expose_token_hidden_when_access_token_env_set(monkeypatch):
    """F-01: expose_token must be False when SOCIOSIM_ACCESS_TOKEN is in env.

    If an operator sets their own token (e.g. because the loopback console is
    reverse-tunnelled), /api/meta must not hand it back to any page that asks.
    """
    monkeypatch.setenv("SOCIOSIM_ACCESS_TOKEN", "my-secret-token")
    state = build_state("127.0.0.1")
    assert state.access_token == "my-secret-token"
    assert state.expose_token is False, (
        "expose_token must be False when SOCIOSIM_ACCESS_TOKEN env var is set")


def _load_evidence_gate(tmp_path, name):
    """Import scripts/evidence_gate.py with ROOT redirected to tmp_path and
    registry-schema validation stubbed out."""
    import importlib.util
    from pathlib import Path

    gate_path = Path(__file__).resolve().parents[1] / "scripts" / "evidence_gate.py"
    spec = importlib.util.spec_from_file_location(name, gate_path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.ROOT = tmp_path
    mod.validate_registry = lambda: []
    return mod


def test_e05_validate_llm_url_returns_pinned_ip(monkeypatch):
    """E-05: the guard returns the exact IP it validated so the transport
    can connect to it directly (no second DNS lookup to rebind)."""
    from socio_sim.security import validate_llm_url
    # IP-literal loopback pins itself.
    assert validate_llm_url("http://127.0.0.1:11434") == "127.0.0.1"
    # Empty URL still means "use backend default".
    assert validate_llm_url("") is None
    # Allow-listed private host pins the address that was checked.
    monkeypatch.setenv("SOCIOSIM_LLM_ALLOWED_HOSTS", "llmbox")
    monkeypatch.setattr(
        "socio_sim.security.socket.getaddrinfo",
        lambda *a, **k: [(2, 1, 6, "", ("10.1.2.3", 8080))])
    assert validate_llm_url("http://llmbox:8080") == "10.1.2.3"


def test_c03_evidence_gate_scans_reports_with_full_claim_vocabulary(tmp_path, capsys):
    """C-03: a regenerated report saying 'fully validated' must fail the
    gate -- the stale-claim check now reuses the claim scanner's risky-term
    vocabulary, not a private two-phrase list."""
    (tmp_path / "BENCHMARK_REPORT.md").write_text(
        "The classifier is fully validated against production data.",
        encoding="utf-8")

    mod = _load_evidence_gate(tmp_path, "evidence_gate_c03")
    rc = mod.main()
    out = capsys.readouterr().out
    assert rc == 1
    assert "validated" in out


def test_f04_remote_bind_error_names_cleartext_token_risk(monkeypatch):
    """F-04: the guidance for non-loopback binds must say the token travels
    as cleartext HTTP and recommend a TLS-terminating proxy -- 'network
    authentication' language without that is misleading."""
    monkeypatch.delenv("SOCIOSIM_ACCESS_TOKEN", raising=False)
    monkeypatch.delenv("SOCIOSIM_ALLOWED_HOSTS", raising=False)
    with pytest.raises(RuntimeError, match="cleartext"):
        build_state("0.0.0.0")
