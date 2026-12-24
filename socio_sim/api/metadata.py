"""Facts about this installation that the console shows: registered pictures,
the seed-protocol status and the running commit."""

from __future__ import annotations

import json
from pathlib import Path

from socio_sim.api.static_files import STATIC_DIR
from socio_sim.validation import seed_protocol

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


def asset_web_path(rec) -> str | None:
    """Registry file_path -> web path. Normalizes separators BEFORE the
    split (H-01): a registry.json regenerated with Windows backslash paths
    previously raised IndexError here and 500'd /api/meta. A path without
    the socio_sim/web/ marker is skipped (None), not a crash."""
    p = str(rec.get("file_path", "")).replace("\\", "/")
    if "socio_sim/web/" not in p:
        return None
    return "/" + p.split("socio_sim/web/", 1)[1]


def asset_registry() -> dict:
    p = STATIC_DIR / "assets" / "v4" / "registry.json"
    if not p.is_file():
        return {"feed_covers": [], "ad_creatives": [], "editorial": []}
    data = json.loads(p.read_text(encoding="utf-8"))
    rows = data.get("assets", [])

    def paths(role):
        found = (asset_web_path(r) for r in rows if r.get("role") == role)
        return [x for x in found if x]

    return {
        "feed_covers": paths("feed_cover"),
        "ad_creatives": paths("ad_creative"),
        "editorial": paths("editorial_system"),
        "human_review": data.get("human_review", {}),
        "evidence_id": "ev.synthetic_engineering.assets_v4",
    }


def seed_protocol_status(root_seed: int | None = None) -> dict:
    """Honest multi-seed status for the aggregate profile, derived from the
    committed seed-protocol artifact (never asserted independently of it).
    With a root_seed, also classifies THIS run's seed: fitting / validation
    / holdout / outside the protocol."""
    results = seed_protocol.load_results()
    out = {
        "label": seed_protocol.profile_label(results),
        "protocol_artifact": seed_protocol.RESULTS_RESOURCE if results else None,
        "holdout_accepted": bool(results and results.get(
            "acceptance", {}).get("accepted")),
    }
    if results:
        h = results.get("summaries", {}).get("holdout", {})
        out["holdout"] = {
            "n_seeds": h.get("n_seeds"),
            "pass_proportion": h.get("pass_proportion"),
            "median_implausibility": h.get("median_implausibility"),
            "p95": h.get("p95"),
            "max_implausibility": h.get("max_implausibility"),
            "pass_ci_wilson95": h.get("pass_ci_wilson95"),
            "dominant_failing_metrics":
                h.get("dominant_failing_metric_frequency", {}),
            "replay_all_ok": h.get("replay_all_ok"),
        }
    if root_seed is not None:
        seed = int(root_seed)
        group = ("fitting" if seed in seed_protocol.FITTING_SEEDS else
                 "validation" if seed in seed_protocol.VALIDATION_SEEDS else
                 "holdout" if seed in seed_protocol.HOLDOUT_SEEDS else
                 "outside_protocol")
        out["run_seed"] = seed
        out["run_seed_group"] = group
    return out
