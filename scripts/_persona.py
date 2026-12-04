"""Shared persona-type lookup for merge.py and build.py."""

import json
from pathlib import Path

TYPES_PATH = Path(__file__).resolve().parent.parent / "schema" / "persona-types.json"


def load_types() -> dict:
    return json.loads(TYPES_PATH.read_text(encoding="utf-8"))


def compute(axes: dict) -> dict:
    """Map the four axis metrics to one of the 16 fixed types."""
    spec = load_types()
    code, labels = "", []
    for axis in spec["axes"]:
        value = axes.get(axis["key"])
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"facts.axes.{axis['key']} must be a number, got {value!r}")
        side = axis["high"] if value >= axis["threshold"] else axis["low"]
        code += side["letter"]
        labels.append(side["label"])
    kind = spec["types"][code]
    return {"code": code, "name": kind["name"], "blurb": kind["blurb"], "labels": labels}
