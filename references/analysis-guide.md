# Analysis Guide: what to count, and exactly how

These definitions are fixed. The persona type on the cover is computed from four of these numbers, and it only means something if everyone's numbers are counted the same way. When a source cannot provide a field, omit the field. Do not approximate it.

## Ground rules

- **Never load raw files into your context.** Stream them in a script. The script prints aggregates and short samples only, about 20 KB at most.
- **Target year, local time.** Convert every timestamp to the machine's local timezone before bucketing by date or hour. Most logs store UTC; a 03:41 message read as UTC lands in the wrong day and the wrong hour. Keep only messages dated inside the target year.
- **Read-only.** Scripts read the source and write under `.yearbook/`. Nothing else.
- **Deduplicate.** Some tools store a session in more than one place (a history file plus per-project logs). Count each message once, by message or session id.

## Formats drift and records break

A year of logs is not one format. Tools ship updates, exports get restructured, and the records from January often look different from the records from November: a field renamed, content that was a string becoming a list of blocks, timestamps switching from epoch numbers to ISO strings, a new wrapper around every message. Files are also damaged in ordinary ways: a session that crashed mid-write leaves a truncated last line, a file may hold invalid UTF-8, an export may be several JSON documents glued together.

The dangerous failure is the quiet one. A parser written from three recent records runs without error on the old ones, extracts nothing from them, and reports a year that is really five months. Nothing crashes. The card is simply wrong. So:

1. **Sample across the year, not just the newest file.** Before writing the parser, look at records from the oldest file, one from the middle, and the newest. Sort by file date or name.
2. **Tally shapes before you trust anything.** Run every record through `Report.saw()` (below) and print `shapes_table()`. One line per distinct record shape, with its count and date range. More than one message-bearing shape means more than one format: handle each of them.
3. **One bad record never stops the run.** Parse record by record inside `try`. Count what you skip and why. Never wrap the whole file in a single `json.load` that dies on the first bad byte and takes the year with it.
4. **Read fields tolerantly.** Try the known alternatives for each field (`timestamp` / `created_at` / `ts` / `create_time`; `role` / `type` / `author.role` / `sender`). Accept content as a string, a list, or an object with `parts` or `text`. When none of the alternatives is present, count the record as unrecognised. Do not guess.
5. **Check coverage by month.** Print user messages per month. A month with files on disk and zero messages is a format you missed, not a quiet month.
6. **Write the digest with code.** Build a dict and serialise it (`write_digest` or `json.dump`). Never type a JSON file out by hand: one unescaped quote inside a catchphrase breaks it.

### Helpers

`scripts/yb_helpers.py` does the tedious parts. It knows nothing about any tool's format, so it does not go stale. Use it from Python, or copy its behaviour if you write the parser in another language.

```python
import sys; sys.path.insert(0, "<skill-dir>/scripts")
from yb_helpers import Report, iter_jsonl, load_json, parse_ts, pick, text_of, write_digest

rep = Report()
for path in files:                               # oldest to newest
    for rec in iter_jsonl(path, rep):            # bad lines are counted, not raised
        when = parse_ts(pick(rec, "timestamp", "created_at", "ts"))   # ISO or epoch s/ms/us -> local time
        role = pick(rec, "type", "role", "message.role")
        text = text_of(pick(rec, "message.content", "content", "text"))  # string, blocks or parts -> text
        known = when is not None and role is not None
        rep.saw(rec, when=when, known=known, hint=role)
        if not known:
            rep.unrecognized()
            continue
        ...                                      # your counting
print(rep.shapes_table())                        # read this before believing the totals
write_digest(".yearbook/digests/<source_id>.json", {..., "parse_report": rep.to_dict()})
```

`load_json` reads a single large JSON document and, if that fails, falls back to reading it as concatenated or line-delimited values. `write_digest` refuses to write a digest whose own arithmetic does not add up.

### `parse_report` (required in every digest)

`Report.to_dict()` produces it: files seen and parsed, records seen, skipped and unrecognised, the reasons, and the shape table. `merge.py` reads it and warns when more than 5% of records were lost, when a file could not be parsed, when a large group of records was never recognised, or when a source has a gap of a full month.

A warning is a question, not a verdict. Look at the shape it names, go back to the raw records of that shape, and either extend the parser or confirm that those records really hold no messages. If part of a source stays unreadable, say so in `provenance.notes` and tell the user. Do not paper over it.

## What counts as a user message

Only text a human typed. Exclude:

- tool results, tool calls and file contents attached by the tool
- injected context: system reminders, environment or instruction blocks, memory files
- slash-command expansions and local command output
- subagent or sidechain turns (prompts written by an agent, not the person)
- compaction summaries and "continue from where you left off" boilerplate
- empty messages

Strip wrapper tags before measuring or matching text.

## `counts`

| Field | Definition |
|---|---|
| `conversations` | Sessions or threads with at least one user message in the target year. |
| `user_messages` | User messages in the target year. |
| `user_chars` | Characters of user text, **capped at 2,000 per message** so a pasted log does not count as typing. |
| `night_messages` | User messages whose local hour is 23, 0, 1, 2, 3 or 4. |
| `short_messages` | User messages shorter than 30 characters after trimming. |
| `pushback_messages` | User messages matching the pushback list below. Each message counts once. |
| `thanks_messages` | User messages matching `谢谢`, `感谢`, `辛苦了`, `thanks`, `thank you`, `thx` (case-insensitive). |
| `tokens` | Optional. Input plus output tokens when the log records usage per reply. Exclude cache reads. Omit if unsure. |

**Pushback list** (case-insensitive substring or regex match):

```text
不对  不是这样  不是这个  错了  重写  重来  重新来  重做  再想想  再仔细想想
还是不行  还是报错  还是不对  没用  别废话
wrong  incorrect  not what i  that's not  redo  try again  start over
still broken  still failing  still not working  doesn't work  revert
```

## `by_date`

A map of `YYYY-MM-DD` to the number of user messages that day (local time). The values must add up to `user_messages`. Active days and the longest streak are computed from it.

## `latest_night`

Among the night messages (hours 23, 0 to 4), the one latest in the night: 04:50 is later than 01:10, which is later than 23:30.

- `time`: `HH:MM` local.
- `date`: the calendar date of that message.
- `topic`: your own description, 30 characters at most, of what that session was about. Read a few messages around it. Describe, do not quote. If the subject is health, money trouble, a relationship or anything the user would not want on a poster, pick the next-latest night message instead.

Omit the field when there are no night messages.

## `catchphrases`

The short things this person actually types again and again. Up to 10, each with `count` = the number of user messages containing it.

A workable method: tally whole messages of 12 characters or fewer, plus the first 2 to 8 characters of longer ones, then keep the frequent ones and count each across all user messages. Drop slash commands, file paths and single characters. Merge near-duplicates (「不对」 and 「不对，」). Plain filler like 「继续」 or "ok" is allowed if it really is what they say most. That is often the funniest answer.

## `ai_catchphrases`

What the assistants said to this person most. Up to 5, with `count` = the number of assistant messages containing the phrase. Count these candidates, and add any other opening line that turns out to be frequent:

```text
你说得对  You're absolutely right  好问题  Great question  抱歉  I apologize
让我重新检查  Let me  Perfect  我来帮你
```

Omit when the source has no assistant text.

## `projects` (local coding agents only)

A project is the working directory a session ran in.

- `name`: the last path segment only. Never the full path, which leaks the username and folder layout.
- `first_date`, `last_date`: first and last day with a user message, any year.
- `active_days`: distinct days with a user message.

Skip the home directory itself and temporary directories. Omit the field for web chat sources.

## `role_tag`

Twelve characters at most: what this source was mostly used for, judged from session titles or first messages. Plain and specific: 「主力写码」「查资料」「改文案」「半夜闲聊」.

## `samples`

Twenty to thirty user messages, 120 characters each at most, spread across the months, including a few night ones and a few pushback ones. They exist so that whoever writes the copy can hear how this person talks. They stay in the digest. They never go into `yearbook-data.json` and never onto a card. Leave out anything matching the user's keep-off words.

## Before you finish

- `user_messages >= conversations`
- `sum(by_date.values()) == user_messages`
- every `by_date` key is inside the target year
- `night_messages`, `short_messages`, `pushback_messages` are each `<= user_messages`
- `shapes_table()` shows no large shape left unrecognised, and the months with files on disk all have messages
- `parse_report` is in the digest
- note anything unusual (missing timestamps, a gap of months, a format you only partly understood) in `provenance.notes`
