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
| `typed_chars` | How much the person actually wrote, in 字: the sum of `typed_units(text)` over user messages. See below. |
| `night_messages` | User messages whose local hour is 23, 0, 1, 2, 3 or 4. |
| `short_messages` | User messages shorter than 30 characters after trimming. |
| `pushback_messages` | User messages matching the pushback list below. Each message counts once. |
| `tokens`, `tokens_basis` | Token usage and where it came from. See below. |
| `thanks_messages` | User messages matching `谢谢`, `感谢`, `辛苦了`, `thanks`, `thank you`, `thx` (case-insensitive). |

### `typed_chars`: count what was typed, not what was sent

`len(text)` is the wrong measure, and badly so. It counts every letter, space and symbol, so one English word costs five or six "characters", and a single pasted stack trace or article outweighs a week of real typing. On a real year of logs it overstated the person's typing about threefold.

Use `typed_units` from `scripts/yb_helpers.py` and nothing else, so every source and every user is counted alike:

- one per CJK character, one per Latin word
- fenced and inline code, URLs and file paths are dropped
- lines that are mostly symbols and digits (code, logs, tables) are dropped
- a message over 1,500 raw characters is treated as a paste with a short instruction attached and counts for at most 150
- any single message counts for at most 400

If you write the parser in another language, port that function exactly.

### `tokens`: use the tool's own numbers

Coding agents already record token usage. Use what they record. Do not define your own accounting.

- **Tools that record usage** (most local agents): add up the usage the tool logged, as the tool counts it: input, output, and cache reads and writes if it reports them. That is the figure the tool's own usage screen would show. Set `tokens_basis` to `"reported"`. If the tool keeps a ready-made total (a stats or usage file, a usage command), prefer that over adding up transcripts, since old transcripts may have been deleted.
- **Watch for double counting**: some logs repeat the same usage on several records of one reply, and some report a running total next to a per-turn figure. Count each reply once, and use per-turn figures, not running totals.
- **Sources with no usage data** (web chat exports): a rough estimate is enough. Run `estimate_tokens` from `scripts/yb_helpers.py` over the user and assistant text and set `tokens_basis` to `"estimated"`.
- Say in `provenance.notes` what the figure covers (which token kinds, which months).

`merge.py` keeps reported and estimated apart and marks any total that includes an estimate as 「约」.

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

The short things this person actually says again and again. Up to 10, each with `count` = the number of user messages that **are** the phrase or **start with** it.

Do not count messages that merely contain the phrase somewhere. 「可以」 appears inside thousands of ordinary sentences; that makes it a common word, not a catchphrase, and the count on the card would be a lie.

A workable method: tally whole messages of 12 characters or fewer, plus the opening 2 to 8 characters of longer ones, and keep the frequent ones. Drop slash commands, file paths and single characters. Merge near-duplicates (「不对」 and 「不对，」). Plain filler like 「继续」 or "ok" is allowed if it really is how they open most often. That is often the funniest answer.

## `ai_catchphrases`

What the assistants said to this person most. Up to 5, with `count` = the number of assistant replies that **start with** the phrase. Count these candidates, and add any other opening line that turns out to be frequent:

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

## Material for the deck

The counts above feed the totals and the cover. They are a small part of the yearbook. Most of it is a reading of this person, designed freely by whoever writes the cards, and that writer cannot open the raw logs. You can. So beyond the counts, your job is to hand over what you found: **anything about this person that is specific, true and interesting.**

To see the year without loading it: have the script print one line per session (date, project name if any, and the title or the first 80 characters of the first user message), sampled evenly to about 40 lines a month. Read that listing. Follow up on whatever catches your eye with another small script.

The fields below are suggestions for how to pass it on. Fill what you have, skip what you do not, and add anything else you think the writer should know.

- `themes`: what they were actually working on or thinking about, and when. Concrete (「支付网关重构」「准备面试」), not categories (「编程」「日常问答」).
- `observations`: how they work with an AI. Habits, contradictions, things they are unusually good at, things they keep doing the hard way. Each with the evidence behind it. Skip what would fit every user.
- `extras`: any other number worth having, measured by your script. This is where a source's own character shows: most-run command, longest single session, how often they interrupt a reply, how many times they asked the same question, share of messages that are one word. Each entry is `{label, value, how}`, where `how` says in a few words how it was counted. Only measured values go here.
- `samples`: twenty to thirty short user messages (120 characters at most), spread across the year, so the writer can hear how this person talks.
- `notes_for_writer`: free text. Whatever does not fit above.

All of it stays in the digest. Leave out anything matching the user's keep-off words, and stay off health, money, family, relationships and employer secrets. Paraphrase rather than quote at length.

## Before you finish

- `user_messages >= conversations`
- `sum(by_date.values()) == user_messages`
- every `by_date` key is inside the target year
- `night_messages`, `short_messages`, `pushback_messages` are each `<= user_messages`
- `shapes_table()` shows no large shape left unrecognised, and the months with files on disk all have messages
- `parse_report` is in the digest
- the digest carries real material for the writer (themes, observations, extras, samples), specific to this person
- note anything unusual (missing timestamps, a gap of months, a format you only partly understood) in `provenance.notes`
