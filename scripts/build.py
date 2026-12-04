#!/usr/bin/env python3
"""
Validate yearbook-data.json and inject it into the single-file HTML template.

    python3 scripts/build.py .yearbook/yearbook-data.json -o ai-yearbook-2026.html

Only meta / facts / persona / copy are written into the HTML, so raw samples or
anything else left in the data file never ends up in a shareable file.
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _persona  # noqa: E402

PLACEHOLDER = "__YEARBOOK_DATA__"
ROOT = Path(__file__).resolve().parent.parent
# Soft length budgets (characters). The template shrinks text to fit, but copy
# this long gets small on a phone screen, so the build warns.
BUDGETS = {
    "persona_subtitle": 26, "bill_note": 36, "map_note": 36, "night_note": 36, "phrase_note": 36,
    "ai_phrase_note": 36, "projects_note": 36, "letter_title": 18, "letter_body": 130,
}


def check(data: dict):
    errors, warnings = [], []
    for key in ("meta", "facts", "copy"):
        if not isinstance(data.get(key), dict):
            errors.append(f"missing object: {key}")
    if errors:
        return errors, warnings
    meta, facts, copy = data["meta"], data["facts"], data["copy"]

    if not isinstance(meta.get("year"), int):
        errors.append("meta.year must be an integer")
    if not str(meta.get("owner_name") or "").strip():
        errors.append("meta.owner_name is empty (the nickname shown on the cover)")

    totals = facts.get("totals")
    if not isinstance(totals, dict):
        errors.append("missing facts.totals")
    else:
        for key in ("conversations", "user_messages", "active_days"):
            if not isinstance(totals.get(key), int):
                errors.append(f"facts.totals.{key} must be an integer")
    if not isinstance(facts.get("axes"), dict):
        errors.append("missing facts.axes")
    sources = facts.get("sources")
    if not isinstance(sources, list) or not sources:
        errors.append("facts.sources must list at least one source")
    else:
        for i, s in enumerate(sources):
            if not s.get("name") or not isinstance(s.get("share_pct"), (int, float)):
                errors.append(f"facts.sources[{i}] needs name and share_pct")
            elif not s.get("role_tag"):
                warnings.append(f"facts.sources[{i}].role_tag is empty ({s['name']})")
    phrases = facts.get("catchphrases")
    if not isinstance(phrases, list) or not phrases:
        errors.append("facts.catchphrases must have at least one entry")

    for key in ("persona_subtitle", "letter_title", "letter_body"):
        if not str(copy.get(key) or "").strip():
            errors.append(f"copy.{key} is empty")
    tags = copy.get("tags")
    if not isinstance(tags, list) or len([t for t in tags if str(t).strip()]) < 3:
        errors.append("copy.tags needs 3 short tags")
    notes = {"bill_note": True, "map_note": True, "phrase_note": True,
             "night_note": "late_night" in facts, "ai_phrase_note": "ai_catchphrase" in facts,
             "projects_note": "projects" in facts}
    for key, needed in notes.items():
        if needed and not str(copy.get(key) or "").strip():
            warnings.append(f"copy.{key} is empty; that card's bottom strip will be blank")
    for key, limit in BUDGETS.items():
        text = str(copy.get(key) or "")
        if len(text) > limit:
            warnings.append(f"copy.{key} is {len(text)} chars (budget {limit}); it will render small")
    return errors, warnings


def inline_json(payload: dict) -> str:
    raw = json.dumps(payload, ensure_ascii=False)
    return raw.replace("</", "<\\/").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")


def main() -> int:
    ap = argparse.ArgumentParser(description="Build the single-file yearbook HTML")
    ap.add_argument("data_json", type=Path)
    ap.add_argument("-o", "--output", type=Path, required=True)
    ap.add_argument("--name", help="nickname for the cover; overrides meta.owner_name")
    ap.add_argument("--template", type=Path, default=ROOT / "templates" / "yearbook.html")
    args = ap.parse_args()

    for path in (args.data_json, args.template):
        if not path.is_file():
            print(f"error: file not found: {path}", file=sys.stderr)
            return 1
    try:
        data = json.loads(args.data_json.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        print(f"error: invalid JSON in {args.data_json}: {exc}", file=sys.stderr)
        print("  This usually means a quote or comma was broken while editing the copy block.\n"
              "  Fix that line, or set the fields with a script (json.load -> assign -> json.dump) "
              "instead of editing text.", file=sys.stderr)
        return 1
    if args.name and isinstance(data.get("meta"), dict):
        data["meta"]["owner_name"] = args.name

    errors, warnings = check(data)
    if not errors:
        try:
            data["persona"] = _persona.compute(data["facts"]["axes"])
        except ValueError as exc:
            errors.append(str(exc))
    for w in warnings:
        print(f"warning: {w}", file=sys.stderr)
    if errors:
        print("error: cannot build:", file=sys.stderr)
        for e in errors:
            print(f"  - {e}", file=sys.stderr)
        return 1

    template = args.template.read_text(encoding="utf-8")
    if PLACEHOLDER not in template:
        print(f"error: placeholder {PLACEHOLDER} not found in {args.template}", file=sys.stderr)
        return 1
    payload = {key: data[key] for key in ("meta", "facts", "persona", "copy")}
    html = template.replace(PLACEHOLDER, inline_json(payload), 1)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(html, encoding="utf-8")
    p = data["persona"]
    print(f"ok: wrote {args.output} ({len(html):,} bytes) · persona {p['code']} {p['name']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
