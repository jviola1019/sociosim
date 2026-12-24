"""Generate a minimal dependency license inventory from installed metadata."""

from __future__ import annotations

import importlib.metadata as md
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def license_of(meta) -> str:
    """Newer packages use License-Expression; some older ones only a classifier."""
    names = [c.split(" :: ")[-1] for c in meta.get_all("Classifier", [])
             if c.startswith("License :: ")]
    return meta.get("License-Expression") or meta.get("License") or ", ".join(names)


def main() -> int:
    rows = []
    for dist in sorted(md.distributions(), key=lambda d: d.metadata["Name"].lower()):
        meta = dist.metadata
        rows.append({
            "name": meta["Name"],
            "version": dist.version,
            "license": license_of(meta),
            "summary": meta.get("Summary", ""),
        })
    out = ROOT / "out" / "license_inventory.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rows, indent=2, sort_keys=True), encoding="utf-8")
    unknown = [r["name"] for r in rows if not r["license"]]
    print(f"wrote {out} ({len(rows)} packages; no licence stated: {', '.join(unknown) or 'none'})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
