"""Write the page's TypeScript types from the server's models.

    python scripts/build_types.py           writes frontend/src/api.gen.ts
    python scripts/build_types.py --check   fails if that file is out of date
"""

from __future__ import annotations

import inspect
import json
import sys
from pathlib import Path

from pydantic import BaseModel
from pydantic.json_schema import GenerateJsonSchema, models_json_schema

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from socio_sim.api import models  # noqa: E402
from socio_sim.scenario.definition import Scenario  # noqa: E402
from socio_sim.scenario.money import CURRENCIES  # noqa: E402

OUT = ROOT / "frontend" / "src" / "api.gen.ts"
#: A report writes its scenario itself, so pydantic only knows that it is an object.
KNOWN = {("Report", "scenario"): "Scenario"}
PLAIN = {"string": "string", "number": "number", "integer": "number", "boolean": "boolean", "null": "null"}


class _Sent(GenerateJsonSchema):
    """The server fills in every default, and the page sends whole objects."""

    def field_is_required(self, field, total) -> bool:
        return True


def _type(schema: dict) -> str:
    if "$ref" in schema:
        return schema["$ref"].rsplit("/", 1)[1]
    if "const" in schema:
        return json.dumps(schema["const"])
    if "enum" in schema:
        return " | ".join(map(json.dumps, schema["enum"]))
    if "anyOf" in schema:
        return " | ".join(dict.fromkeys(map(_type, schema["anyOf"])))
    kind = schema.get("type")
    if kind in PLAIN:
        return PLAIN[kind]
    if kind == "array" and "items" in schema:
        item = _type(schema["items"])
        return f"({item})[]" if " | " in item else f"{item}[]"
    if kind == "object" and "properties" not in schema:
        more = schema.get("additionalProperties")
        if more is None and "patternProperties" in schema:
            [more] = schema["patternProperties"].values()
        return f"Record<string, {_type(more) if isinstance(more, dict) else 'unknown'}>"
    raise ValueError(f"build_types.py cannot write this yet: {schema}")


def typescript() -> str:
    sent = [m for m in vars(models).values() if inspect.isclass(m) and issubclass(m, BaseModel) and m is not BaseModel]
    _, answer = models_json_schema([(m, "serialization") for m in sent], schema_generator=_Sent)
    _, entered = models_json_schema([(Scenario, "validation")])
    lines = ["// Written by scripts/build_types.py from the server's models. Do not edit."]
    for name, model in sorted({**answer["$defs"], **entered["$defs"]}.items()):
        if "properties" not in model:
            lines += ["", f"export type {name} = {_type(model)};"]
            continue
        lines += ["", f"export interface {name} {{"]
        for field, schema in model["properties"].items():
            mark = "" if field in model.get("required", ()) else "?"
            lines.append(f"  {field}{mark}: {KNOWN.get((name, field)) or _type(schema)};")
        lines.append("}")
    decimals = ", ".join(f"{code}: {n}" for code, n in CURRENCIES.items())
    lines += ["", f"export const DECIMALS: Record<string, number> = {{ {decimals} }};"]
    return "\n".join(lines) + "\n"


def main(argv: list[str], out: Path = OUT) -> int:
    new = typescript()
    if "--check" in argv:
        if out.exists() and out.read_text(encoding="utf-8") == new:
            return 0
        print(f"{out.name} does not match the models. Run: python scripts/build_types.py")
        return 1
    out.write_text(new, encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
