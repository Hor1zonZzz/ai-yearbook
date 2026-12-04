#!/usr/bin/env python3
"""
Merge per-source digests into one yearbook data file.

    python3 scripts/merge.py .yearbook/digests -o .yearbook/yearbook-data.json

Every number in the final cards comes from here, so nothing is estimated by a
model. If the output file already exists, its cover, cards and owner name are
kept, so re-running after adding a source does not wipe the designed deck.
"""

import argparse
import json
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _persona  # noqa: E402

REQUIRED_COUNTS = ("conversations", "user_messages", "typed_chars")


def cn(n: int) -> str:
    """A number the way it reads on a card: 40,714 / 86.5 万 / 13.5 亿."""
    if n >= 100_000_000:
        return f"{n / 100_000_000:.1f}".rstrip("0").rstrip(".") + " 亿"
    if n >= 1_000_000:
        return f"{round(n / 10_000):,} 万"
    if n >= 10_000:
        return f"{n / 10_000:.1f}".rstrip("0").rstrip(".") + " 万"
    return f"{n:,}"


def fail(msg: str) -> None:
    print(f"error: {msg}", file=sys.stderr)
    raise SystemExit(1)


def load_digests(folder: Path) -> list:
    files = sorted(folder.glob("*.json"))
    if not files:
        fail(f"no digest files in {folder}")
    digests, problems = [], []
    for path in files:
        try:
            d = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            problems.append(f"{path.name}: invalid JSON ({exc})")
            continue
        counts = d.get("counts")
        if not d.get("display_name") or not isinstance(counts, dict):
            problems.append(f"{path.name}: needs display_name and counts")
            continue
        for key in REQUIRED_COUNTS:
            if not isinstance(counts.get(key), int):
                problems.append(f"{path.name}: counts.{key} must be an integer")
        if "typed_chars" not in counts and "user_chars" in counts:
            problems.append(f"{path.name}: uses the old character count (user_chars = len of text), which "
                            "overstates typing several times over. Recount as typed_chars with "
                            "yb_helpers.typed_units (see references/analysis-guide.md)")
        if not isinstance(d.get("by_date"), dict):
            problems.append(f"{path.name}: by_date must be an object of YYYY-MM-DD -> count")
        elif sum(int(v or 0) for v in d["by_date"].values()) != counts.get("user_messages"):
            warn(f"{path.name}: by_date does not add up to counts.user_messages")
        if isinstance(d.get("by_date"), dict):
            bad_keys = [k for k in d["by_date"] if not is_iso_date(k)]
            if bad_keys:
                problems.append(f"{path.name}: by_date has non-date keys, e.g. {bad_keys[0]!r}")
        if not isinstance(d.get("parse_report"), dict):
            problems.append(f"{path.name}: missing parse_report (see references/analysis-guide.md, "
                            "'Formats drift and records break')")
        digests.append(d)
    if problems:
        fail("digest problems:\n  - " + "\n  - ".join(problems))
    digests = [d for d in digests if d["counts"]["user_messages"] > 0]
    if not digests:
        fail("every digest has zero user messages for this year")
    return digests


def warn(msg: str) -> None:
    print(f"warning: {msg}", file=sys.stderr)


def is_iso_date(text) -> bool:
    try:
        date.fromisoformat(str(text))
        return True
    except ValueError:
        return False


def coverage_line(d: dict, year: int) -> str:
    """One line per source on how much of it was actually read, plus warnings
    for the two ways a year of logs goes wrong: damaged records and a format
    change that a parser silently misses."""
    name = d["display_name"]
    r = d["parse_report"]
    seen, parsed = int(r.get("files_seen") or 0), int(r.get("files_parsed") or 0)
    records = int(r.get("records_seen") or 0)
    lost = int(r.get("records_skipped") or 0) + int(r.get("records_unrecognized") or 0)
    rate = 100.0 * lost / records if records else 0.0
    if seen and parsed < seen:
        warn(f"{name}: {seen - parsed} of {seen} files could not be parsed")
    if rate > 5:
        warn(f"{name}: {lost:,} of {records:,} records ({rate:.1f}%) were skipped or not understood. "
             "Look at parse_report.errors and parse_report.shapes: an older or newer format is probably not handled")
    unknown = [s for s in r.get("shapes") or [] if not s.get("known") and (s.get("count") or 0) >= 50]
    for s in unknown:
        span = f"{s.get('first') or '?'}..{s.get('last') or '?'}"
        warn(f"{name}: {s['count']:,} records of one shape were never recognised (dates {span}): "
             f"{str(s.get('shape'))[:90]}. If they hold messages, this is a format the parser does not handle")
    months = sorted({k[:7] for k, v in d["by_date"].items() if v and k[:4] == str(year)})
    gaps = []
    for a, b in zip(months, months[1:]):
        ya, ma, yb, mb = int(a[:4]), int(a[5:]), int(b[:4]), int(b[5:])
        missing = (yb - ya) * 12 + (mb - ma) - 1
        if missing >= 1:
            gaps.append(f"{a} -> {b}")
    if gaps:
        warn(f"{name}: no user messages for at least a full month ({'; '.join(gaps)}). "
             "If log files exist for that period, the format changed there and the parser missed it")
    return (f"coverage: {name}: files {parsed}/{seen}, records {records:,}, "
            f"skipped or not understood {lost:,} ({rate:.1f}%), "
            f"record shapes {len(r.get('shapes') or [])} ({len(unknown)} large and unrecognised)")


def pct(part: int, whole: int) -> float:
    return round(100.0 * part / whole, 1) if whole else 0.0


def longest_streak(days: list) -> int:
    best = run = 0
    prev = None
    for day in sorted(days):
        run = run + 1 if prev and day - prev == timedelta(days=1) else 1
        best = max(best, run)
        prev = day
    return best


def night_rank(hhmm: str) -> int:
    """Later in the night ranks higher: 23:10 < 00:30 < 04:50."""
    hour, minute = (int(x) for x in hhmm.split(":")[:2])
    return (hour + 24 if hour < 5 else hour) * 60 + minute


def merge_phrases(digests: list, key: str) -> list:
    totals = {}
    for d in digests:
        for item in d.get(key) or []:
            phrase = str(item.get("phrase", "")).strip()
            if phrase and isinstance(item.get("count"), int):
                totals[phrase] = totals.get(phrase, 0) + item["count"]
    ranked = sorted(totals.items(), key=lambda kv: (-kv[1], kv[0]))
    return [{"phrase": p, "count": c} for p, c in ranked]


def book_equivalent(chars: int) -> str:
    if chars >= 440_000:
        return f"相当于 {chars / 880_000:.1f} 套《三体》"
    if chars >= 150_000:
        return f"相当于 {chars / 200_000:.1f} 本《三体》第一部"
    if chars >= 15_000:
        return f"相当于 {chars / 30_000:.1f} 本《小王子》"
    return ""


def project_stats(digests: list, year: int, ref: date):
    merged = {}
    for d in digests:
        for p in d.get("projects") or []:
            name = str(p.get("name", "")).strip()
            if not name or not p.get("first_date") or not p.get("last_date"):
                continue
            cur = merged.setdefault(name, {"first": p["first_date"], "last": p["last_date"], "days": 0})
            cur["first"] = min(cur["first"], p["first_date"])
            cur["last"] = max(cur["last"], p["last_date"])
            cur["days"] = max(cur["days"], int(p.get("active_days") or 0))
    started = {n: p for n, p in merged.items() if p["first"][:4] == str(year)}
    if not started:
        return None
    cutoff = (ref - timedelta(days=30)).isoformat()
    name, top = max(started.items(), key=lambda kv: kv[1]["days"])
    return {
        "started": len(started),
        "alive": sum(1 for p in started.values() if p["last"] >= cutoff),
        "one_day": sum(1 for p in started.values() if p["days"] <= 1),
        "longest": {"name": name, "days": top["days"]},
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Merge source digests into yearbook-data.json")
    ap.add_argument("digest_dir", type=Path)
    ap.add_argument("-o", "--output", type=Path, required=True)
    ap.add_argument("--year", type=int, help="defaults to the year in the digests")
    ap.add_argument("--today", help="YYYY-MM-DD, defaults to today (used for 'still alive' projects)")
    args = ap.parse_args()

    digests = load_digests(args.digest_dir)
    year = args.year or int(digests[0].get("year") or date.today().year)
    today = date.fromisoformat(args.today) if args.today else date.today()
    ref = min(today, date(year, 12, 31))

    def total(key: str) -> int:
        return sum(int(d["counts"].get(key) or 0) for d in digests)

    messages = total("user_messages")
    by_date = {}
    for d in digests:
        for day, n in d["by_date"].items():
            if day[:4] == str(year) and n:
                by_date[day] = by_date.get(day, 0) + int(n)
    days = [date.fromisoformat(k) for k in by_date]

    ordered = sorted(digests, key=lambda d: -d["counts"]["user_messages"])
    sources = [{
        "name": d["display_name"],
        "share_pct": pct(d["counts"]["user_messages"], messages),
        "conversations": d["counts"]["conversations"],
        "role_tag": str(d.get("role_tag") or ""),
    } for d in ordered]

    reported = sum(int(d["counts"].get("tokens") or 0) for d in digests
                   if d["counts"].get("tokens_basis") == "reported")
    estimated = sum(int(d["counts"].get("tokens") or 0) for d in digests
                    if d["counts"].get("tokens_basis") == "estimated")
    totals = {
        "conversations": total("conversations"),
        "user_messages": messages,
        "typed_chars": total("typed_chars"),
        "active_days": len(days),
        "longest_streak_days": longest_streak(days),
        "thanks_messages": total("thanks_messages"),
        "pushback_messages": total("pushback_messages"),
    }
    if reported or estimated:
        # Reported = the tools' own usage numbers, taken as they are. Estimated =
        # a rough count from text for sources that record none. Never mix them
        # up on a card: a total that includes any estimate is "约".
        totals["tokens"] = reported + estimated
        totals["tokens_reported"] = reported
        totals["tokens_estimated"] = estimated
    facts = {
        "totals": totals,
        "book_equivalent": book_equivalent(totals["typed_chars"]),
        "axes": {
            "night_pct": pct(total("night_messages"), messages),
            "short_msg_pct": pct(total("short_messages"), messages),
            "top_source_share": sources[0]["share_pct"],
            "pushback_rate": pct(total("pushback_messages"), messages),
        },
        "sources": sources,
        "catchphrases": merge_phrases(digests, "catchphrases")[:6],
    }

    nights = [d["latest_night"] for d in digests if (d.get("latest_night") or {}).get("time")]
    if nights:
        latest = max(nights, key=lambda n: (night_rank(n["time"]), n.get("date", "")))
        facts["late_night"] = {
            "latest_time": latest["time"][:5],
            "latest_date": latest.get("date", ""),
            "night_pct": facts["axes"]["night_pct"],
            "topic": str(latest.get("topic") or ""),
        }

    ai_phrases = merge_phrases(digests, "ai_catchphrases")
    if ai_phrases:
        facts["ai_catchphrase"] = {**ai_phrases[0], "runners": ai_phrases[1:4]}

    projects = project_stats(digests, year, ref)
    if projects:
        facts["projects"] = projects

    # Anything else an explorer measured for this person. Free-form, but every
    # entry came out of a script, so a card may quote it.
    extras = []
    for d in ordered:
        for item in d.get("extras") or []:
            if isinstance(item, dict) and item.get("label") and item.get("value") not in (None, ""):
                extras.append({"source": d["display_name"], **item})
    if extras:
        facts["extras"] = extras

    # The same numbers, already formatted, so nobody retypes digits onto a card.
    facts["display"] = {
        "user_messages": cn(messages),
        "conversations": cn(totals["conversations"]),
        "typed_chars": cn(totals["typed_chars"]),
        "active_days": str(totals["active_days"]),
        "longest_streak_days": str(totals["longest_streak_days"]),
        "sources": str(len(sources)),
    }
    if "tokens" in totals:
        facts["display"]["tokens"] = ("约 " if estimated else "") + cn(totals["tokens"])

    old = {}
    if args.output.is_file():
        try:
            old = json.loads(args.output.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            backup = args.output.with_suffix(".broken.json")
            backup.write_bytes(args.output.read_bytes())
            warn(f"existing {args.output.name} is not valid JSON ({exc}); kept a copy at {backup.name}. "
                 "The cards written in it were NOT carried over: recover them from that file")
    persona = _persona.compute(facts["axes"])
    data = {
        "meta": {
            "year": year,
            "owner_name": (old.get("meta") or {}).get("owner_name", ""),
            "generated_at": today.isoformat(),
            "sources_used": [s["name"] for s in sources],
        },
        "facts": facts,
        "persona": persona,
        # Written by the agent: the cover line and the deck. Kept across re-merges.
        "cover": old.get("cover") if isinstance(old.get("cover"), dict) else {"subtitle": ""},
        "cards": old.get("cards") if isinstance(old.get("cards"), list) else [],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    for d in ordered:
        print(coverage_line(d, year))
    print(f"ok: wrote {args.output}")
    print(f"persona: {persona['code']} {persona['name']} ({' / '.join(persona['labels'])})")
    print(f"totals: {totals['conversations']:,} conversations, {messages:,} user messages, "
          f"{totals['active_days']} active days, {len(sources)} sources")
    if "tokens" in totals:
        print(f"tokens: {facts['display']['tokens']} (reported by tools {cn(reported)}, estimated {cn(estimated)})")
    print(f"extras from explorers: {len(extras)}")
    print("next: set meta.owner_name, write cover.subtitle and design the cards "
          "(references/design-guide.md), then run scripts/build.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
