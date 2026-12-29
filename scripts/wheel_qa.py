"""Deep wheel-content validation (fails closed).

Checks that the packaged data parses, that the studio's server and page, every
photo its posts name, the scenario format and the licence are included, that
nothing deleted came along, and that the wheel stays small. Run after
`python -m build --wheel`.
"""

from __future__ import annotations

import glob
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

REQUIRED_DATA = (
    "data/evidence_registry.json",
    "data/scenario_assumptions.json",
    "data/benchmarks/sourced_aggregates_v1.json",
)
# The console (its server and its page) and the scenario file format.
REQUIRED_FILES = ("socio_sim/api/app.py", "socio_sim/scenario/definition.py",
                  *(f"socio_sim/web/static/app/{name}" for name in (
                      "index.html", "app.js", "style.css", "icon.svg", "licenses.txt",
                      "SchibstedGrotesk.woff2")))
#: Pictures belong in the user's folder or behind a button, not in the wheel.
MOST_MB = 15


def main() -> int:
    errors: list[str] = []
    wheels = sorted(glob.glob(str(ROOT / "dist" / "*.whl")))
    if not wheels:
        print("no wheel in dist/ -- run `python -m build --wheel` first")
        return 1
    wheel = wheels[-1]
    zf = zipfile.ZipFile(wheel)
    names = zf.namelist()

    errors += [f"missing packaged file: {f}" for f in REQUIRED_FILES if f not in names]
    words = json.loads((ROOT / "socio_sim/data/post_words.json").read_text(encoding="utf-8"))
    photos = [p["file"] for p in (*(p for t in words["topics"].values() for p in t["photos"]), *words["starters"])]
    errors += [f"missing photo: {p}" for p in photos if f"socio_sim/web/static/photos/{p}" not in names]
    if not any(n.endswith(".dist-info/licenses/LICENSE") for n in names):
        errors.append("missing packaged file: LICENSE")
    for suffix in REQUIRED_DATA:
        matches = [n for n in names if n.endswith(suffix)]
        if not matches:
            errors.append(f"missing packaged data: {suffix}")
        else:
            try:
                json.loads(zf.read(matches[0]))
            except Exception as exc:
                errors.append(f"{suffix}: not parseable JSON ({exc!r})")
    if sum(n.endswith(".yaml") for n in names) != 4:
        errors.append("expected exactly 4 packaged policy packs")
    if (size := Path(wheel).stat().st_size / 1e6) > MOST_MB:
        errors.append(f"the wheel has {size:.1f} MB, more than {MOST_MB}")

    # The packaged benchmark set must be EXACTLY the current one. A dirty
    # build/ directory silently re-packages deleted/renamed data files: the
    # retired, unverifiable target sets once shipped under their old
    # un-prefixed names (default_targets.json, twitter_like.json), where an
    # installed wheel would have offered them as ordinary benchmarks.
    packaged_bm = {Path(n).name for n in names if "/benchmarks/" in n
                   and n.endswith(".json")}
    expected_bm = {"sourced_aggregates_v1.json",
                   "legacy_unsupported_default.json",
                   "legacy_unsupported_twitter_like.json",
                   "legacy_unsupported_facebook_like.json"}
    if packaged_bm != expected_bm:
        errors.append(
            "packaged benchmark files do not match the source tree "
            f"(unexpected: {sorted(packaged_bm - expected_bm)}; "
            f"missing: {sorted(expected_bm - packaged_bm)}) -- "
            "delete build/ and rebuild")

    if errors:
        print("\n".join(errors))
        return 1
    print(f"wheel QA passed: {Path(wheel).name} ({size:.1f} MB, {len(photos)} photos)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
