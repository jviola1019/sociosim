"""What the outer security layer promises whatever the route behind it does:
headers on every answer, no internal detail in errors, no unread uploads."""

import asyncio
import http.client
import json
import time

import pytest

from socio_sim.api.guard import Guard
from tests.live_server import start_live_server
from tests.studio import FILE

JSON = {"Content-Type": "application/json"}


@pytest.fixture
def request_():
    """request_(method, path, headers, body) -> (status, headers, parsed body)"""
    servers = []

    def send(method, path, headers=None, body=None, **server_options):
        if not servers:
            servers.append(start_live_server(**server_options))
        conn = http.client.HTTPConnection("127.0.0.1", servers[0].port, timeout=10)
        try:
            conn.request(method, path, body=body, headers=headers or {})
            r = conn.getresponse()
            return r.status, r.headers, json.loads(r.read())
        finally:
            conn.close()

    yield send
    for s in servers:
        s.stop()


def test_crash_hides_detail_and_keeps_headers(request_, monkeypatch):
    def boom():
        raise RuntimeError("secret detail")

    monkeypatch.setattr("socio_sim.api.routes.meta.commit_sha", boom)
    status, headers, body = request_("GET", "/api/health")
    assert (status, body) == (500, {"error": "internal error"})
    assert headers["X-Frame-Options"] == "DENY"


@pytest.mark.parametrize("framing", [
    {"Transfer-Encoding": "chunked"},
    {"Transfer-Encoding": "chunked", "Content-Length": "2"},   # the size is a lie
])
def test_upload_without_a_trustworthy_size_is_refused(request_, framing):
    status, headers, body = request_("POST", "/api/plans", JSON | framing, b"2\r\n{}\r\n0\r\n\r\n")
    assert status in (400, 411)
    assert (status, body) == (411, {"error": "Content-Length required"})
    assert headers["X-Frame-Options"] == "DENY"


@pytest.mark.parametrize("method,path,status,error", [
    ("GET", "/nope", 404, "not found"),
    ("GET", "/static/nope.js", 404, "not found"),
    ("GET", "/static/../app.py", 404, "not found"),
    ("GET", "/static/..%2f..%2fconfig.py", 404, "not found"),
    ("GET", "/api/runs/", 404, "not found"),
    ("GET", "/api/runs/none", 404, "unknown run"),
    ("GET", "/api/job/none", 404, "unknown job"),
    ("GET", "/api/plans/x/run", 405, "method not allowed"),
])
def test_wrong_addresses_get_a_plain_json_error(request_, method, path, status, error):
    got, headers, body = request_(method, path)
    assert (got, body) == (status, {"error": error})
    assert headers["X-Content-Type-Options"] == "nosniff"


@pytest.mark.parametrize("host", ["localhost", "[::1]"])
def test_other_loopback_names_can_read_and_write(request_, host):
    h = {"Host": f"{host}:8765", "Origin": f"http://{host}:8765"}
    assert request_("GET", "/api/health", h)[0] == 200
    assert request_("POST", "/api/plans", h | JSON, json.dumps({"file": FILE}))[0] == 201


@pytest.mark.parametrize("path", ["/docs", "/redoc", "/openapi.json"])
def test_interactive_docs_are_off(request_, path):
    assert request_("GET", path)[0] == 404


@pytest.mark.parametrize("path", ["/api/runs", "/api/%72uns", "/api/job/x", "/api/pictures/x"])
def test_private_reads_need_the_token_however_the_path_is_spelled(request_, path):
    status, _, body = request_("GET", path, token="s3cret", expose_token=False)
    assert (status, body) == (403, {"error": "missing or invalid access token"})


@pytest.mark.parametrize("method", ["POST", "PUT", "PATCH", "DELETE", "OPTIONS"])
def test_every_changing_method_is_guarded(request_, method):
    evil = JSON | {"Origin": "http://evil.example"}
    status, _, body = request_(method, "/api/runs/x", evil, b"{}", token="s3cret")
    assert (status, body) == (403, {"error": "cross-origin request rejected"})


def test_a_token_with_odd_characters_is_wrong_not_a_crash(request_):
    status, _, _ = request_("POST", "/api/plans", JSON | {"X-SocioSim-Token": "caf\xe9"}, b"{}",
                            token="s3cret")
    assert status == 403


@pytest.mark.parametrize("body, status", [(b"{not json", 422), (b"\xff\xfe", 422), (b"[" * 100_000, 400)],
                         ids=["cut short", "not text", "nested too deep"])
def test_unreadable_json_is_the_senders_problem(request_, body, status):
    got, _, answer = request_("POST", "/api/plans", JSON, body)
    assert got == status and list(answer) == ["error"] and "Traceback" not in answer["error"]


@pytest.mark.parametrize("path, headers, status", [
    ("/api/plans", {"Content-Type": "text/plain"}, 415),
    ("/api/nowhere", JSON, 404),
])
def test_the_answer_survives_an_upload_nobody_wanted(path, headers, status):
    # Closing while the upload is still arriving reaches the client as a dropped
    # connection, not as the answer. The pause makes the upload arrive late.
    server = start_live_server()
    conn = http.client.HTTPConnection("127.0.0.1", server.port, timeout=10)
    try:
        conn.putrequest("POST", path)
        for name, value in {**headers, "Content-Length": "100000", "Connection": "close"}.items():
            conn.putheader(name, value)
        conn.endheaders()
        time.sleep(0.3)
        conn.send(b" " * 50_000)
        time.sleep(0.1)
        conn.send(b" " * 50_000)
        assert conn.getresponse().status == status
    finally:
        conn.close()
        server.stop()


def test_websockets_are_refused_before_any_route_sees_them():
    """No route uses them, and the checks above only read ordinary requests.
    Called directly: the server has no websocket support installed today."""
    async def no_route(scope, receive, send):
        raise AssertionError("a websocket reached the application")

    sent = []

    async def receive():
        return {"type": "websocket.connect"}

    async def send(message):
        sent.append(message["type"])

    asyncio.run(Guard(no_route, state=None)(
        {"type": "websocket", "path": "/api/runs", "headers": []}, receive, send))
    assert sent == ["websocket.close"]
