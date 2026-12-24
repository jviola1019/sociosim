"""Starting and stopping the console: what a person sees when the port is taken,
and that closing it never waits for a running simulation."""

import json
import socket
import time
import urllib.request

from socio_sim.api.server import serve
from tests.live_server import start_live_server


def test_busy_port_is_explained(capsys):
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        s.listen()
        port = s.getsockname()[1]
        assert serve(port=port, open_browser=False) == 1
    out = capsys.readouterr().out
    assert f"Port {port} is already in use" in out and f"--port {port + 1}" in out


def test_an_address_this_computer_does_not_have_is_not_called_busy(monkeypatch, capsys):
    monkeypatch.setenv("SOCIOSIM_ACCESS_TOKEN", "token")
    monkeypatch.setenv("SOCIOSIM_ALLOWED_HOSTS", "console.example")
    assert serve(host="192.0.2.1", port=8765, open_browser=False) == 1
    out = capsys.readouterr().out
    assert "Could not start on 192.0.2.1:8765" in out and "in use" not in out


def test_stop_is_quick_while_a_simulation_runs():
    srv = start_live_server()
    request = urllib.request.Request(
        srv.base + "/api/run", headers={"Content-Type": "application/json"},
        data=json.dumps({"profile": "quick", "verify_replay": False}).encode())
    job = json.loads(urllib.request.urlopen(request).read())["job_id"]
    status = json.loads(urllib.request.urlopen(f"{srv.base}/api/job/{job}").read())
    assert status["status"] == "running"
    t = time.monotonic()
    srv.stop()
    assert time.monotonic() - t < 6
