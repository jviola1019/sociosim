"""Which version of the code is running."""

from __future__ import annotations

from pathlib import Path

_UNSET = object()

_COMMIT_SHA: object = _UNSET


def commit_sha() -> str | None:
    """Commit SHA of the running tree, or None when unknown (installed
    wheel, no git). Never guessed -- an honest None beats a wrong SHA."""
    global _COMMIT_SHA
    if _COMMIT_SHA is _UNSET:
        _COMMIT_SHA = None
        try:
            import subprocess
            root = Path(__file__).resolve().parents[2]
            if (root / ".git").exists():
                out = subprocess.run(  # nosec B603,B607 - fixed argv, no shell
                    ["git", "rev-parse", "HEAD"], cwd=root, capture_output=True,
                    text=True, timeout=5, check=False)
                if out.returncode == 0:
                    _COMMIT_SHA = out.stdout.strip() or None
        except Exception:
            _COMMIT_SHA = None
    return _COMMIT_SHA
