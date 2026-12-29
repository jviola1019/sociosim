"""Starting and stopping the console: what a person sees when the port is taken,
and that closing it never waits for a running simulation."""

import json
import os
import socket
import sqlite3
import subprocess
import sys
import time
from contextlib import closing
from pathlib import Path

import pytest

from socio_sim.api.server import bring_old_data, serve
from socio_sim.storage import SCHEMA_VERSION, RunStore
from tests.studio import FILE


def _has_ipv6_loopback() -> bool:
    try:
        with socket.socket(socket.AF_INET6) as s:
            s.bind(("::1", 0))
        return True
    except OSError:
        return False


both_loopbacks = pytest.mark.parametrize("host,family", [
    ("127.0.0.1", socket.AF_INET),
    pytest.param("::1", socket.AF_INET6, marks=pytest.mark.skipif(
        not _has_ipv6_loopback(), reason="this computer has no IPv6 loopback")),
])


@both_loopbacks
def test_busy_port_is_explained(host, family, capsys):
    with socket.socket(family) as s:
        s.bind((host, 0))
        s.listen()
        port = s.getsockname()[1]
        assert serve(host, port, open_browser=False) == 1
    out = capsys.readouterr().out
    assert f"Port {port} is already in use" in out and f"--port {port + 1}" in out


def test_an_address_this_computer_does_not_have_is_not_called_busy(monkeypatch, capsys):
    monkeypatch.setenv("SOCIOSIM_ACCESS_TOKEN", "token")
    monkeypatch.setenv("SOCIOSIM_ALLOWED_HOSTS", "console.example")
    assert serve(host="192.0.2.1", port=8765, open_browser=False) == 1
    out = capsys.readouterr().out
    assert "Could not start on 192.0.2.1:8765" in out and "in use" not in out


@pytest.mark.parametrize("token,missing", [
    ("", "SOCIOSIM_ACCESS_TOKEN"), ("token", "SOCIOSIM_ALLOWED_HOSTS")])
def test_a_public_address_without_its_settings_is_explained(token, missing, monkeypatch, capsys):
    monkeypatch.setenv("SOCIOSIM_ACCESS_TOKEN", token)
    monkeypatch.delenv("SOCIOSIM_ALLOWED_HOSTS", raising=False)
    assert serve(host="0.0.0.0", open_browser=False) == 1
    assert missing in capsys.readouterr().out


@pytest.mark.parametrize("trouble", ["damaged", "newer"])
def test_an_old_file_that_cannot_be_read_does_not_stop_sociosim(trouble, tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    old = tmp_path / "out" / "sociosim.db"
    RunStore(old).save_plan({"name": "Mine"})
    good = old.read_bytes()
    if trouble == "damaged":
        old.write_bytes(b"not a database" * 100)
    else:
        with closing(sqlite3.connect(old)) as cx:
            cx.execute(f"PRAGMA user_version = {SCHEMA_VERSION + 1}")
    store = RunStore(tmp_path / "data" / "sociosim.db")
    bring_old_data(store)
    said = capsys.readouterr().out
    assert said.count("\n") == 1 and str(old) in said and "could not be copied" in said
    assert store.plans() == [] and [p.name for p in store.path.parent.iterdir()] == ["sociosim.db"]
    old.write_bytes(good)
    bring_old_data(store)                           # tried again at the next start
    assert len(store.plans()) == 1 and "The old file stays" in capsys.readouterr().out
    bring_old_data(store)
    assert capsys.readouterr().out == ""


# Runs in its own process: a real console, a real simulation, a real interrupt.
_START_A_RUN_THEN_INTERRUPT = """
import json, signal, sys, threading, time, urllib.request
from socio_sim.api.server import serve

host, port = sys.argv[1], int(sys.argv[2])
base = f"http://[{host}]:{port}" if ":" in host else f"http://{host}:{port}"

def call(path, body=None, **headers):
    data = None if body is None else json.dumps(body).encode()
    return json.load(urllib.request.urlopen(urllib.request.Request(base + path, data, headers)))

def use_then_interrupt():
    while True:
        try:
            token = call("/api/meta")["token"]
            break
        except OSError:
            time.sleep(0.1)
    can = {"Content-Type": "application/json", "X-SocioSim-Token": token}
    plan = call("/api/plans", {"file": json.loads(sys.argv[3])}, **can)["id"]
    job = call(f"/api/plans/{plan}/run", {}, **can)["id"]
    print("job", call("/api/job/" + job)["status"])
    print("interrupted at", time.time(), flush=True)
    signal.raise_signal(signal.SIGINT)

threading.Thread(target=use_then_interrupt, daemon=True).start()
print("base", base)
sys.exit(serve(host, port, open_browser=False))
"""


@both_loopbacks
def test_ctrl_c_is_quick_and_clean_while_a_simulation_runs(host, family, tmp_path):
    with socket.socket(family) as s:
        s.bind((host, 0))
        port = s.getsockname()[1]
    env = {k: v for k, v in os.environ.items() if not k.startswith("SOCIOSIM_")}
    done = subprocess.run(
        [sys.executable, "-c", _START_A_RUN_THEN_INTERRUPT, host, str(port),
         json.dumps(FILE | {"run": {"simulated_people": 1000, "repeat_check": False}})], cwd=tmp_path,
        env=env | {"PYTHONPATH": str(Path(__file__).parents[1]), "SOCIOSIM_DATA": str(tmp_path / "data")},
        capture_output=True, text=True, timeout=60)
    ended = time.time()
    assert "job running" in done.stdout, done.stdout + done.stderr
    base = done.stdout.split("base ")[1].split()[0]
    assert f"running at {base}\n" in done.stdout
    assert (done.returncode, done.stderr) == (0, "")
    assert done.stdout.rstrip().endswith("Stopped.")
    assert ended - float(done.stdout.split("interrupted at ")[1].split()[0]) < 6
