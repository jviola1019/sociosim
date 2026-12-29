"""Fail closed when evidence metadata or stale generated reports are missing."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from socio_sim.evidence import validate_registry

ROOT = Path(__file__).resolve().parents[1]

# C-03: generated reports are scanned with the SAME risky-term vocabulary +
# hedge/negation logic as the repo-wide claim scanner, not a private
# two-phrase list a regenerated report could trivially sidestep.
sys.path.insert(0, str(Path(__file__).resolve().parent))
import claim_scan  # noqa: E402


#: verification_status values that CLAIM the value was read out of (or
#: derived from) a primary source. Such a claim without a reproducible
#: statistic location -- and, for derived values, an explicit derivation --
#: is unauditable and must fail the gate.
_SOURCE_VERIFIED_STATUSES = {
    "value_verified_against_source",
    "value_derived_from_verified_source",
}


def sourced_target_errors() -> list:
    """Reject source-verified claims that another auditor could not reproduce:
    every such target needs a quoted statistic_location, a stated
    transformation, and a hashed source artifact with retrieval instructions."""
    errors = []
    path = ROOT / "socio_sim" / "data" / "benchmarks" / "sourced_aggregates_v1.json"
    if not path.is_file():
        # Fail CLOSED: without the default target set the sourced-claim
        # checks cannot run, which is itself a gate failure, not a skip.
        return [f"sourced targets file missing: {path} "
                "(source-verified claims cannot be checked; gate fails closed)"]
    targets = json.loads(path.read_text(encoding="utf-8"))["targets"]
    for name, spec in targets.items():
        status = spec.get("verification_status", "")
        if status not in _SOURCE_VERIFIED_STATUSES:
            continue
        where = f"sourced_aggregates_v1:{name}"
        if not str(spec.get("statistic_location", "")).strip():
            errors.append(f"{where}: claims {status} but has no "
                          "statistic_location (not reproducible)")
        if not str(spec.get("transformation", "")).strip():
            errors.append(f"{where}: claims {status} but has no "
                          "transformation statement")
        if (status == "value_derived_from_verified_source"
                and str(spec.get("transformation", "")).strip().lower()
                .startswith("none")):
            errors.append(f"{where}: derived value must state its "
                          "derivation, not 'none'")
        art = spec.get("source_artifact") or {}
        if not (art.get("sha256") and art.get("artifact_url")
                and art.get("retrieval_instructions")):
            errors.append(f"{where}: claims {status} but source_artifact is "
                          "missing sha256/artifact_url/retrieval_instructions")
        elif spec.get("source_hash") != art.get("sha256"):
            errors.append(f"{where}: source_hash does not match "
                          "source_artifact.sha256")
    return errors


def main() -> int:
    errors = validate_registry()
    errors.extend(sourced_target_errors())
    # AGGREGATE_FIT_NOTE.md is the renamed CALIBRATION_REPORT.md; the old
    # name stays in the tuple as a guard against the file being recreated.
    for report in ("BENCHMARK_REPORT.md", "BACKTEST_REPORT.md",
                   "VALIDATION_REPORT.md", "AGGREGATE_FIT_NOTE.md",
                   "CALIBRATION_REPORT.md"):
        p = ROOT / report
        if p.exists():
            text = p.read_text(encoding="utf-8", errors="replace")
            if ("highest rung" in text.lower()
                    or "validates aggregate" in text.lower()):
                errors.append(f"{report}: stale positive claim remains")
            errors.extend(claim_scan._stale_phrase_errors(report, text))
            errors.extend(claim_scan._context_aware_errors(report, text))
    if errors:
        print("\n".join(errors))
        return 1
    print("evidence gate passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
