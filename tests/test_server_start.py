"""Starting and stopping the console: what a person sees when the port is taken,
and that closing it never waits for a running simulation."""

import os
import socket
import subprocess
import sys
import time
from pathlib import Path

from socio_sim.api.server import serve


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


# Runs in its own process: a real console, a real simulation, a real interrupt.
_START_A_RUN_THEN_INTERRUPT = """
import json, signal, sys, threading, time, urllib.request
from socio_sim.api.server import serve

port = int(sys.argv[1])
base = f"http://127.0.0.1:{port}"

def call(path, body=None, **headers):
    data = body and json.dumps(body).encode()
    return json.load(urllib.request.urlopen(urllib.request.Request(base + path, data, headers)))

def use_then_interrupt():
    while True:
        try:
            token = call("/api/meta")["token"]
            break
        except OSError:
            time.sleep(0.1)
    job = call("/api/run", {"profile": "quick", "verify_replay": False},
               **{"Content-Type": "application/json", "X-SocioSim-Token": token})["job_id"]
    print("job", call("/api/job/" + job)["status"])
    print("interrupted at", time.time(), flush=True)
    signal.raise_signal(signal.SIGINT)

threading.Thread(target=use_then_interrupt, daemon=True).start()
sys.exit(serve(port=port, open_browser=False))
"""


def test_ctrl_c_is_quick_and_clean_while_a_simulation_runs(tmp_path):
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    env = {k: v for k, v in os.environ.items() if not k.startswith("SOCIOSIM_")}
    done = subprocess.run(
        [sys.executable, "-c", _START_A_RUN_THEN_INTERRUPT, str(port)], cwd=tmp_path,
        env=env | {"PYTHONPATH": str(Path(__file__).parents[1])},
        capture_output=True, text=True, timeout=60)
    ended = time.time()
    assert "job running" in done.stdout, done.stderr
    assert (done.returncode, done.stderr) == (0, "")
    assert done.stdout.rstrip().endswith("Stopped.")
    assert ended - float(done.stdout.split("interrupted at ")[1].split()[0]) < 6
