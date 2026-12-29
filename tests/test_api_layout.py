"""The simulation core must stay usable without any server code."""

import ast
import subprocess
from pathlib import Path

import pytest

import socio_sim


def _imported_modules(path: Path) -> set[str]:
    found = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            found |= {a.name for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module:
            found |= {f"{node.module}.{a.name}" for a in node.names}
    return found


def test_core_does_not_import_the_server():
    root = Path(socio_sim.__file__).parent
    files = [f for f in root.rglob("*.py")
             if f.relative_to(root).parts[0] not in {"api", "web"}]
    bad = {str(f): m for f in files for m in _imported_modules(f)
           if f"{m}.".startswith(("socio_sim.api.", "socio_sim.web."))}
    assert files and bad == {}


@pytest.mark.parametrize("method, path", [
    ("GET", "/old"), ("POST", "/api/run"), ("POST", "/api/compare"), ("GET", "/api/creative"),
    ("GET", "/api/runs/x/export"), ("GET", "/static/app.js"), ("GET", "/static/assets/v4/registry.json")])
def test_the_old_page_is_gone(method, path, start):
    assert start()(method, path, {} if method == "POST" else None) == (404, {"error": "not found"})


def test_nothing_still_points_to_the_old_page():
    """Only what was written about it at the time may name it."""
    root = Path(__file__).parents[1]
    named = subprocess.run(
        ["git", "grep", "-l", "-I", "-E", "assets/v4|[^a-z]/old[^a-z_-]|run_request|asset_qa"],
        cwd=root, capture_output=True, text=True).stdout.split()
    history = ("docs/superpowers/", "docs/audits/", "AUDIT_", "CHANGELOG.md", "HANDOFF.md", "SOURCE_LEDGER.md",
               "FABLE_AUDIT_LOG.md", "BASELINE_AUDIT_SNAPSHOT.md", "tests/test_api_layout.py")
    assert [f for f in named if not f.startswith(history)] == []
