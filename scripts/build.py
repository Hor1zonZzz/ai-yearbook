#!/usr/bin/env python3
"""
Validate yearbook-data.json and inject it into the single-file HTML template.

    python3 scripts/build.py .yearbook/yearbook-data.json -o ai-yearbook-2026.html

The deck is free-form: which cards exist and what they say is the agent's call.
This script only checks that the structure can be rendered. Only meta, persona,
cover and cards are written into the HTML, so facts, samples and anything else
left in the data file never end up in a shareable file.
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _persona  # noqa: E402

PLACEHOLDER = "__YEARBOOK_DATA__"
ROOT = Path(__file__).resolve().parent.parent

# block type -> the property that must be present
BLOCKS = {
    "lead": "text", "small": "text", "big": "text", "heading": "text", "text": "text", "label": "text",
    "number": "value", "rows": "items", "list": "items", "bars": "items", "tags": "items",
    "rule": None, "quotemark": None, "spacer": None,
}
COLORS = ("blue", "yellow", "tomato")


def text(value) -> str:
    return str(value or "").strip()


def check_cards(cards, errors, warnings):
    if not isinstance(cards, list) or not cards:
        errors.append("cards is empty: design the deck first (references/design-guide.md)")
        return
    for i, card in enumerate(cards):
        where = f"cards[{i}]" + (f" ({card.get('name')})" if isinstance(card, dict) and card.get("name") else "")
        if not isinstance(card, dict) or not isinstance(card.get("blocks"), list) or not card["blocks"]:
            errors.append(f"{where}: needs a non-empty blocks list")
            continue
        if card.get("color") not in (None, *COLORS):
            errors.append(f"{where}: color must be one of {', '.join(COLORS)}")
        if len(text(card.get("name"))) > 10:
            warnings.append(f"{where}: name is long for the header; keep it under 10 characters")
        if len(text(card.get("note"))) > 40:
            warnings.append(f"{where}: note is {len(text(card.get('note')))} chars; over 40 renders small")
        for j, block in enumerate(card["blocks"]):
            kind = block.get("type") if isinstance(block, dict) else None
            if kind not in BLOCKS:
                errors.append(f"{where}.blocks[{j}]: unknown block type {kind!r}; "
                              f"available: {', '.join(BLOCKS)}")
                continue
            need = BLOCKS[kind]
            if need == "items":
                items = block.get("items")
                if not isinstance(items, list) or not items:
                    errors.append(f"{where}.blocks[{j}] ({kind}): needs a non-empty items list")
                elif kind == "rows" and not all(isinstance(r, list) and len(r) == 2 for r in items):
                    errors.append(f"{where}.blocks[{j}] (rows): each item is [label, value]")
                elif kind == "bars" and not all(isinstance(r, dict) and "label" in r and
                                                isinstance(r.get("value"), (int, float)) for r in items):
                    errors.append(f"{where}.blocks[{j}] (bars): each item is {{label, value (number), text?, note?}}")
                elif kind in ("list", "tags") and not all(isinstance(r, str) for r in items):
                    errors.append(f"{where}.blocks[{j}] ({kind}): each item is a string")
            elif need and not text(block.get(need)):
                errors.append(f"{where}.blocks[{j}] ({kind}): {need} is empty")
    if len(cards) > 9:
        warnings.append(f"{len(cards)} cards plus the cover: a Xiaohongshu post shows 9 comfortably; consider cutting")
    if len(cards) < 3:
        warnings.append("fewer than 3 cards besides the cover: is there really nothing more to say about this year?")


def check(data: dict):
    errors, warnings = [], []
    meta = data.get("meta")
    if not isinstance(meta, dict):
        return ["missing object: meta"], warnings
    if not isinstance(meta.get("year"), int):
        errors.append("meta.year must be an integer")
    if not text(meta.get("owner_name")):
        errors.append("meta.owner_name is empty (the nickname shown on the cover)")
    cover = data.get("cover")
    if not isinstance(cover, dict) or not text(cover.get("subtitle")):
        errors.append("cover.subtitle is empty: one line, in this person's voice, on why they got this type")
    elif len(text(cover["subtitle"])) > 28:
        warnings.append(f"cover.subtitle is {len(text(cover['subtitle']))} chars; over 28 renders small")
    check_cards(data.get("cards"), errors, warnings)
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
        print("  This usually means a quote or comma was broken while editing the cards.\n"
              "  Fix that line, or set the fields with a script (json.load -> assign -> json.dump) "
              "instead of editing text.", file=sys.stderr)
        return 1
    if args.name and isinstance(data.get("meta"), dict):
        data["meta"]["owner_name"] = args.name

    errors, warnings = check(data)
    facts = data.get("facts") if isinstance(data.get("facts"), dict) else {}
    if not errors:
        try:
            if isinstance(facts.get("axes"), dict):
                data["persona"] = _persona.compute(facts["axes"])
            elif not isinstance(data.get("persona"), dict):
                errors.append("missing facts.axes: run scripts/merge.py first")
        except ValueError as exc:
            errors.append(str(exc))
    for w in warnings:
        print(f"warning: {w}", file=sys.stderr)
    if errors:
        print("error: cannot build:", file=sys.stderr)
        for e in errors:
            print(f"  - {e}", file=sys.stderr)
        return 1

    cover = dict(data["cover"])
    if not [s for s in cover.get("stats") or [] if text(s)]:
        totals, shown = facts.get("totals") or {}, facts.get("display") or {}
        cover["stats"] = [s for s in (
            f"{shown.get('conversations') or totals.get('conversations', '')} 次对话" if totals.get("conversations") else "",
            f"{len(facts.get('sources') or [])} 个 AI" if facts.get("sources") else "",
            f"{totals.get('active_days')} 天" if totals.get("active_days") else "",
        ) if s]

    template = args.template.read_text(encoding="utf-8")
    if PLACEHOLDER not in template:
        print(f"error: placeholder {PLACEHOLDER} not found in {args.template}", file=sys.stderr)
        return 1
    meta = {k: data["meta"][k] for k in ("year", "owner_name", "palette", "mark_text") if k in data["meta"]}
    payload = {"meta": meta, "persona": data["persona"], "cover": cover, "cards": data["cards"]}
    html = template.replace(PLACEHOLDER, inline_json(payload), 1)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(html, encoding="utf-8")
    p = data["persona"]
    print(f"ok: wrote {args.output} ({len(html):,} bytes) · {len(data['cards'])} cards + cover · "
          f"persona {p['code']} {p['name']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
