"""
Tolerant building blocks for explorer scripts. Nothing here knows any tool's
format; it only makes reading a year of logs survivable:

  - records that fail to parse are counted and skipped, never fatal
  - timestamps in any common encoding become local datetimes
  - message content in any common nesting becomes plain text
  - every record's shape is tallied, so a format change during the year shows
    up as a second shape instead of a silent undercount

Use from a throwaway script:

    import sys; sys.path.insert(0, "<skill-dir>/scripts")
    from yb_helpers import (Report, iter_jsonl, load_json, parse_ts, pick, text_of,
                            typed_units, estimate_tokens, write_digest)
"""

import json
import os
import re
import tempfile
from collections import OrderedDict
from datetime import datetime, timezone
from pathlib import Path


class Report:
    """Counts what was read, what was skipped, and which record shapes exist."""

    def __init__(self):
        self.files_seen = 0
        self.files_parsed = 0
        self.records_seen = 0
        self.records_skipped = 0
        self.records_unrecognized = 0
        self.errors = OrderedDict()   # reason -> count
        self.shapes = OrderedDict()   # signature -> {count, known, first, last}

    def skip(self, reason):
        self.records_skipped += 1
        self.errors[reason] = self.errors.get(reason, 0) + 1

    def unrecognized(self, reason="unrecognized shape"):
        """A record that parsed as JSON but that your script did not know how to read."""
        self.records_unrecognized += 1
        self.errors[reason] = self.errors.get(reason, 0) + 1

    def saw(self, record, when=None, known=False, hint=None):
        """Tally one record's shape. Call once for every record.

        when: date or datetime of the record, if you could read one.
        known: True when your script recognised what this record is, whether it
        then counted it (a user message) or deliberately ignored it (a tool
        result). False means "I do not know what this is".
        hint: extra discriminator such as the record's type or role field."""
        if isinstance(record, dict):
            sig = ",".join(sorted(str(k) for k in record.keys()))
        else:
            sig = "<" + type(record).__name__ + ">"
        if hint is not None:
            sig = str(hint) + " | " + sig
        day = when.strftime("%Y-%m-%d") if when is not None and hasattr(when, "strftime") else None
        s = self.shapes.setdefault(sig, {"count": 0, "known": 0, "first": day, "last": day})
        s["count"] += 1
        s["known"] += 1 if known else 0
        if day:
            s["first"] = day if not s["first"] else min(s["first"], day)
            s["last"] = day if not s["last"] else max(s["last"], day)

    def shapes_table(self, top=15):
        """Print this before trusting a parser: one line per record shape."""
        rows = sorted(self.shapes.items(), key=lambda kv: -kv[1]["count"])[:top]
        lines = ["count    known    first..last            shape"]
        for sig, s in rows:
            span = (s["first"] or "?") + ".." + (s["last"] or "?")
            lines.append("%-8d %-8d %-22s %s" % (s["count"], s["known"], span, sig[:110]))
        return "\n".join(lines)

    def to_dict(self):
        shapes = sorted(self.shapes.items(), key=lambda kv: -kv[1]["count"])[:12]
        return {
            "files_seen": self.files_seen,
            "files_parsed": self.files_parsed,
            "records_seen": self.records_seen,
            "records_skipped": self.records_skipped,
            "records_unrecognized": self.records_unrecognized,
            "errors": dict(list(self.errors.items())[:12]),
            "shapes": [{"shape": k[:160], **v} for k, v in shapes],
        }


def iter_jsonl(path, report):
    """Yield one parsed value per line. Bad lines are counted, not raised.

    Survives a BOM, invalid UTF-8, blank lines and a truncated last line (a
    session that crashed mid-write)."""
    report.files_seen += 1
    try:
        fh = open(path, "r", encoding="utf-8-sig", errors="replace")
    except OSError as exc:
        report.errors["cannot open: " + type(exc).__name__] = report.errors.get("cannot open: " + type(exc).__name__, 0) + 1
        return
    ok = False
    with fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            report.records_seen += 1
            try:
                value = json.loads(line)
            except ValueError:
                report.skip("invalid JSON line")
                continue
            ok = True
            yield value
    if ok:
        report.files_parsed += 1


def load_json(path, report):
    """Load one JSON document. Returns None (and counts the file as unparsed) on failure.

    If the file is not one valid document, falls back to reading it as a
    stream of concatenated or line-delimited values and returns them as a list."""
    report.files_seen += 1
    try:
        text = Path(path).read_text(encoding="utf-8-sig", errors="replace")
    except OSError as exc:
        report.errors["cannot open: " + type(exc).__name__] = report.errors.get("cannot open: " + type(exc).__name__, 0) + 1
        return None
    try:
        value = json.loads(text)
        report.files_parsed += 1
        return value
    except ValueError:
        pass
    decoder, values, pos, size = json.JSONDecoder(), [], 0, len(text)
    while pos < size:
        while pos < size and text[pos] in " \t\r\n,":
            pos += 1
        if pos >= size:
            break
        try:
            value, pos = decoder.raw_decode(text, pos)
            values.append(value)
        except ValueError:
            report.skip("invalid JSON in " + os.path.basename(str(path)))
            nxt = text.find("\n", pos)
            if nxt < 0:
                break
            pos = nxt + 1
    if values:
        report.files_parsed += 1
        return values
    report.errors["unparseable file"] = report.errors.get("unparseable file", 0) + 1
    return None


def parse_ts(value):
    """Any common timestamp -> timezone-aware datetime in LOCAL time, or None.

    Accepts ISO 8601 (with Z, offset, or none = assumed UTC), and epoch
    seconds / milliseconds / microseconds as numbers or numeric strings."""
    if value is None or isinstance(value, bool):
        return None
    try:
        if isinstance(value, str):
            s = value.strip()
            if not s:
                return None
            try:
                value = float(s)
            except ValueError:
                s = s.replace("Z", "+00:00").replace(" ", "T", 1)
                if "." in s:  # trim fractional seconds to 6 digits for older Pythons
                    head, _, tail = s.partition(".")
                    digits = "".join(c for c in tail if c.isdigit())
                    rest = tail[len(digits):] if tail[:len(digits)] == digits else ""
                    s = head + "." + (digits + "000000")[:6] + rest
                dt = datetime.fromisoformat(s)
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
                return dt.astimezone()
        if isinstance(value, (int, float)):
            v = float(value)
            if v > 1e14:
                v /= 1e6
            elif v > 1e11:
                v /= 1e3
            if v < 946684800 or v > 4102444800:  # outside 2000..2100: not a timestamp
                return None
            return datetime.fromtimestamp(v, tz=timezone.utc).astimezone()
    except (ValueError, OverflowError, OSError):
        return None
    return None


def pick(record, *paths, default=None):
    """First non-empty value among dotted paths: pick(r, "timestamp", "created_at", "payload.ts")."""
    for path in paths:
        cur = record
        for key in path.split("."):
            if isinstance(cur, dict) and key in cur:
                cur = cur[key]
            elif isinstance(cur, list) and key.isdigit() and int(key) < len(cur):
                cur = cur[int(key)]
            else:
                cur = None
                break
        if cur not in (None, "", [], {}):
            return cur
    return default


def text_of(content):
    """Flatten message content to plain text, whatever its nesting.

    Handles a string, a list of strings, a list of blocks ({"type": "text",
    "text": ...}), and {"parts": [...]} / {"text": ...} / {"content": ...}.
    Non-text blocks (tool calls, tool results, images) contribute nothing."""
    if content is None:
        return ""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(t for t in (text_of(c) for c in content) if t)
    if isinstance(content, dict):
        kind = str(content.get("type", "text"))
        if kind not in ("text", "input_text", "output_text", "message", "multimodal_text"):
            return ""
        for key in ("text", "parts", "content", "value"):
            if key in content:
                return text_of(content[key])
    return ""


_FENCE = re.compile(r"\x60{3}.*?\x60{3}|~{3}.*?~{3}", re.S)
_INLINE = re.compile(r"\x60[^\x60\n]+\x60")
_URL = re.compile(r"https?://\S+|www\.\S+")
_PATH = re.compile(r"(?:[~.]{0,2}/[\w.@%+-]+){2,}/?|[A-Za-z]:\\\S+")
_CJK = re.compile(r"[㐀-䶿一-鿿豈-﫿぀-ヿ가-힯]")
_WORD = re.compile(r"[A-Za-z]+(?:['’][A-Za-z]+)?")


def typed_units(text, cap=400):
    """How much of this message the person actually wrote, in 字: one per CJK
    character, one per Latin word. This is the only definition of
    counts.typed_chars, so every source and every user is counted alike.

    len(text) is the wrong measure: it counts every letter, space and symbol,
    and a pasted stack trace or article outweighs a week of typing. So:
      - fenced and inline code, URLs and file paths are dropped
      - lines that are mostly symbols and digits (code, logs, tables) are dropped
      - a message over 1,500 raw characters is treated as a paste with a short
        instruction attached, and counts for at most 150
      - any message counts for at most cap
    """
    if not text:
        return 0
    body = _FENCE.sub(" ", text)
    body = _INLINE.sub(" ", body)
    body = _URL.sub(" ", body)
    body = _PATH.sub(" ", body)
    total = 0
    for line in body.splitlines():
        line = line.strip()
        if not line:
            continue
        cjk = len(_CJK.findall(line))
        words = _WORD.findall(line)
        prose = cjk + sum(len(w) for w in words) + line.count(" ")
        if len(line) >= 20 and prose / len(line) < 0.6:
            continue
        total += cjk + len(words)
    if len(text) > 1500:
        cap = min(cap, 150)
    return min(total, cap)


def estimate_tokens(text):
    """Rough token count for text from a source that records no usage (web
    chat exports). About 1.5 tokens per CJK character and 1.3 per Latin word,
    plus a quarter token per other character. It is an estimate and is shown
    as one ("约"); do not use it where the tool reports real usage."""
    if not text:
        return 0
    cjk = len(_CJK.findall(text))
    words = _WORD.findall(text)
    other = max(0, len(text) - cjk - sum(len(w) for w in words))
    return int(cjk * 1.5 + len(words) * 1.3 + other * 0.25)


def write_digest(path, digest):
    """Check the digest's own arithmetic, then write it as valid JSON, atomically.

    Always write digests through this (or json.dump). Never type JSON by hand."""
    counts = digest.get("counts") or {}
    by_date = digest.get("by_date") or {}
    problems = []
    for key in ("source_id", "display_name", "year", "parse_report"):
        if not digest.get(key):
            problems.append("missing " + key)
    if sum(int(v or 0) for v in by_date.values()) != counts.get("user_messages"):
        problems.append("by_date does not add up to counts.user_messages")
    if counts.get("user_messages", 0) < counts.get("conversations", 0):
        problems.append("user_messages < conversations")
    for key in ("night_messages", "short_messages", "pushback_messages"):
        if counts.get(key, 0) > counts.get("user_messages", 0):
            problems.append(key + " > user_messages")
    if not isinstance(counts.get("typed_chars"), int):
        problems.append("counts.typed_chars missing: sum typed_units(text) over user messages")
    elif counts["typed_chars"] > 400 * counts.get("user_messages", 0):
        problems.append("counts.typed_chars is larger than typed_units can produce")
    if counts.get("tokens") and counts.get("tokens_basis") not in ("reported", "estimated"):
        problems.append('counts.tokens needs counts.tokens_basis: "reported" (the tool\'s own usage numbers) '
                        'or "estimated" (estimate_tokens over the text)')
    year = str(digest.get("year"))
    stray = [d for d in by_date if not str(d).startswith(year + "-")]
    if stray:
        problems.append("by_date has %d keys outside %s (e.g. %s)" % (len(stray), year, stray[0]))
    if problems:
        raise ValueError("digest not written: " + "; ".join(problems))
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        json.dump(digest, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    os.replace(tmp, path)
    return path
