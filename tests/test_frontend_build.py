"""The built page is committed and shipped, so nobody needs Node to use SocioSim."""

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
BUILT = ROOT / "socio_sim" / "web" / "static" / "app"


def test_types_match_the_models():
    done = subprocess.run([sys.executable, "scripts/build_types.py", "--check"], cwd=ROOT,
                          capture_output=True, text=True)
    assert done.returncode == 0, done.stdout + done.stderr


def test_a_changed_model_is_noticed(tmp_path):
    from scripts import build_types
    old = tmp_path / "api.gen.ts"
    old.write_text(build_types.typescript().replace("minutes: number", "minutes: string"), encoding="utf-8")
    assert build_types.main(["--check"], old) == 1
    assert build_types.main([], old) == 0
    assert build_types.main(["--check"], old) == 0


def test_built_page_only_loads_its_own_files_and_ships_licenses(live):
    page = (BUILT / "index.html").read_text(encoding="utf-8")
    loaded = re.findall(r'(?:src|href)="([^"]+)"', page)
    assert loaded and all(re.fullmatch(r"/static/app/[\w.-]+", path) for path in loaded), loaded
    css = (BUILT / "style.css").read_text(encoding="utf-8")
    assert re.findall(r"url\(([^)]+)\)", css) == ["/static/app/SchibstedGrotesk.woff2"]
    for path in (*loaded, "/static/app/SchibstedGrotesk.woff2", "/static/app/licenses.txt"):
        assert live.raw("GET", path, headers={})[0] == 200, path
    licenses = (BUILT / "licenses.txt").read_text(encoding="utf-8")
    for owner in ("React", "React DOM", "Scheduler", "Copyright (c) Meta Platforms",
                  "Copyright 2023 The Schibsted-Grotesk Project Authors", "SIL OPEN FONT LICENSE Version 1.1"):
        assert owner in licenses, owner


def test_only_known_code_is_built_in():
    """A new package in the page needs its licence in public/licenses.txt."""
    lock = json.loads((ROOT / "frontend" / "package-lock.json").read_text(encoding="utf-8"))
    shipped = {name for name, p in lock["packages"].items() if name and not p.get("dev") and not p.get("devOptional")}
    assert shipped == {"node_modules/react", "node_modules/react-dom", "node_modules/scheduler"}


@pytest.mark.parametrize("name, kind", [
    ("app.js", "text/javascript"), ("style.css", "text/css"), ("SchibstedGrotesk.woff2", "font/woff2"),
    ("licenses.txt", "text/plain")])
def test_files_are_sent_as_what_they_are(live, name, kind):
    import http.client
    conn = http.client.HTTPConnection("127.0.0.1", live.server.port)
    conn.request("GET", f"/static/app/{name}")
    assert conn.getresponse().getheader("Content-Type").startswith(kind)
    conn.close()


def test_both_systems_build_the_same_bytes():
    """Git must not turn line ends around in what the bundler reads or writes."""
    for path, wanted in (("frontend/src/app.tsx", "eol: lf"), ("socio_sim/web/static/app/app.js", "text: unset")):
        told = subprocess.run(["git", "check-attr", "text", "eol", "--", path], cwd=ROOT,
                              capture_output=True, text=True).stdout
        assert wanted in told, told


def test_ci_rebuilds_the_page_and_compares():
    jobs = yaml.safe_load((ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8"))["jobs"]
    runs = "\n".join(step.get("run", "") for step in jobs["interface"]["steps"])
    for command in ("npm ci", "npx tsc", "node --test", "npx vite build", "npm audit",
                    "git diff --exit-code"):
        assert command in runs, command


def test_words_only_experts_know_stay_out_of_the_interface():
    words = re.compile(r"\b(agents?|ticks?|holdouts?|CPM|CTR|ROAS)\b", re.I)
    for path in (ROOT / "frontend" / "src").rglob("*.ts*"):
        if ".test." in path.name or path.name == "api.gen.ts":
            continue
        for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            assert not words.search(line), f"{path.name}:{n}: {line.strip()}"
