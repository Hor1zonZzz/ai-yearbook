---
name: ai-yearbook
description: Build the user's AI year-in-review ("赛博年鉴") as shareable 3:4 poster cards, entirely on their own machine. Reads local coding-agent logs (Claude Code, Codex, Cursor, pi, omp, Antigravity and similar) and, optionally, web chat exports (ChatGPT, Claude, DeepSeek, Gemini). Use when the user asks for 赛博年鉴, AI 年度报告, AI 年度总结, an "AI wrapped", or a year in review of their AI chats.
metadata:
  version: "0.2.0"
  homepage: "https://github.com/Hor1zonZzz/ai-yearbook"
---

# AI Yearbook（赛博年鉴）

You turn one year of the user's AI conversations into a single HTML file holding up to 8 poster cards (1080×1440). The user downloads the cards and posts them. Everything runs on their machine.

## Rules

1. **First card fast.** Start from logs that are already on disk. They need no export, no install and no system permission. Web platforms are an optional second pass (Step 6), offered only after the user has seen their first cards.
2. **Scripts count, you write.** Every number on a card comes from a script. You never estimate, round up or fill a gap with a guess. If a source lacks a field, leave it out; the card that needs it is dropped automatically.
3. **Local and read-only.** Never upload raw logs. Never modify, move or delete anything inside the agent folders or the user's exports. All working files go in `.yearbook/`.
4. **Never read raw logs into your context.** Archives run from tens of MB to several GB. Write a small script, run it, read its aggregates.
5. **The user decides what is hidden.** Do not redact on your own. Ask once, up front, whether there are words they want kept off the cards, and tell them every text on a card stays editable in the final HTML.
6. **Write in the user's voice.** There is no preset tone. Read how this person talks to their AIs and write the way they would recognise. See `references/writing-guide.md`.
7. **Expect the format to change mid-year, and records to be broken.** A parser that only fits the newest records silently drops the older months. Sample across the whole year, tally record shapes, skip bad records without stopping, and report how much you actually read. The method is in `references/analysis-guide.md` under "Formats drift and records break".
8. **Write JSON with code, not by hand.** Digests and the data file are produced by `json.dump` or the provided scripts. A hand-typed quote breaks the file.
9. **The last mile is fixed.** Digests go through `scripts/merge.py`, you fill in the `copy` block, and `scripts/build.py` renders the HTML. Do not hand-write the HTML or edit the template.

## Step 1: Find sources, ask once

Check which agent folders exist. This is an existence check only; paths are in `references/local-agents-guide.md`.

Then send **one** message and wait for the answer:

> 我在这台电脑上找到了：〈列出找到的来源〉。就用这些生成你的 〈年份〉 赛博年鉴，可以吗？
> 再告诉我两件事：封面上用什么昵称；有没有不想出现在卡片上的词（项目名、公司名、人名都行，没有就说没有）。

- Default year: the current year. In January, default to the previous year.
- If the user names words to keep off the cards, never let them reach `yearbook-data.json`: pick a different phrase or topic, or describe the thing neutrally.
- If no local source exists, say so and go to Step 6 first.

Create the workspace in the directory where the user wants the result:

```bash
mkdir -p .yearbook/digests .yearbook/scripts .yearbook/raw
```

## Step 2: Explore each source into a digest

One digest per source, written to `.yearbook/digests/<source_id>.json` and matching `schema/source-digest.schema.json`. The exact definition of every metric is in `references/analysis-guide.md`. Follow those definitions literally, because the persona type is computed from them and has to be comparable between users.

- **If you can spawn subagents**, run one explorer per source in parallel. Give each one the source path, the target year, the output path, and these three files: `schema/source-digest.schema.json`, `references/analysis-guide.md`, `references/local-agents-guide.md`. Ask each to reply with one line and nothing else: the digest path and the user-message count.
- **If you cannot**, go through the sources one at a time yourself.

Each explorer:
1. Looks at records from the **oldest, a middle and the newest** file of the year to learn the real structures. There is often more than one: tools change their log format between versions. The guide gives hints, not guarantees.
2. Writes a throwaway script to `.yearbook/scripts/parse_<source_id>.py` (or `.mjs`) that streams the files and prints only aggregates and a few short samples. `scripts/yb_helpers.py` provides tolerant reading, timestamp and content normalisation, and a `Report` that tallies record shapes and skipped records.
3. Prints the shape table and the per-month message counts, and reads them. Any large group of records it did not recognise, or any month with files but no messages, means a format it has not handled yet. It extends the parser and runs again.
4. Writes the digest through `write_digest` (or `json.dump`), including the required `parse_report`. The digest must satisfy: `user_messages >= conversations`, the `by_date` values add up to `user_messages`, and every date falls in the target year.

A source that fails to parse is skipped with one sentence to the user. It must not block the others.

## Step 3: Merge

```bash
python3 <skill-dir>/scripts/merge.py .yearbook/digests -o .yearbook/yearbook-data.json
```

It prints one `coverage:` line per source, then the persona type, the totals and which cards have data. Fix any digest it rejects and run it again. Do not edit the `facts` or `persona` blocks by hand.

Treat every `warning:` as a question to answer before going on. Records lost, a shape never recognised, or a month-long gap usually mean part of the year was not read. Go back to that source, look at the raw records the warning points to, and either fix the parser or confirm the data really is not there. If a source stays partly unreadable, carry on with what you have and tell the user plainly in Step 5 which source and roughly how much is missing.

## Step 4: Write the copy

Read `references/writing-guide.md`. Read the `samples` arrays in the digests to hear how the user talks; samples stay in the digests and never go into `yearbook-data.json`.

Then, in `.yearbook/yearbook-data.json`, set `meta.owner_name` and fill the `copy` block. Leave a note empty if its card has no data. Set the fields with a few lines of script (load, assign, dump) and keep the file valid JSON; text that contains quotes is where hand edits break.

## Step 5: Build and hand over

```bash
python3 <skill-dir>/scripts/build.py .yearbook/yearbook-data.json -o ai-yearbook-<year>.html
```

Resolve every error. Shorten any text the build warns about. Then open the file (`open` on macOS, `xdg-open` on Linux, `start` on Windows) and tell the user, briefly:

1. Which sources went in, and their persona type. If any source was only partly read, say which and roughly how much.
2. In the page: 「下载全部图片」 gives one zip of PNGs; each card has its own 「下载」; 「改字」 edits or removes any text on that card; the 「显示角标」 switch hides the small credit line.
3. One offer: 「想把 ChatGPT / Claude / DeepSeek 网页端的聊天也算进来吗？」 If yes, continue to Step 6.

## Step 6 (optional): Add web platforms

Take the easiest route that works, in this order:

1. **The user already has an export file.** Put it in `.yearbook/raw/<source_id>/` and unpack it there.
2. **The user exports it themselves.** Tell them where the button is (`references/cua-export-playbooks.md` lists the path for each platform) and wait for the file.
3. **You drive the browser for them with Cua Driver.** Only if the user wants this. It requires an install and two macOS permissions: read `references/cua-setup.md`, then `references/cua-export-playbooks.md`. Always hand control back to the user for logins, 2FA, CAPTCHAs, browser permission dialogs and emailed download links.

ChatGPT, Claude, DeepSeek and Gemini have official exports. 豆包, Kimi, 千问 and 元宝 have no verified export path: include them only if the user supplies a file, and never scrape.

Then repeat Step 2 for the new sources only, and run Steps 3 to 5 again. `merge.py` keeps the copy you already wrote, but the numbers have changed, so re-read every line of copy that quotes a number.

## When something goes wrong

- **No Python.** The two scripts are short and have no dependencies. Port them to whatever runtime is available. The persona table is `schema/persona-types.json`; the template placeholder is `__YEARBOOK_DATA__` and takes a JSON object with `meta`, `facts`, `persona` and `copy` (escape `</` as `<\/`).
- **A number looks too small**, or a whole stretch of the year is missing. Almost always a format change inside that source. Re-run its explorer, read the shape table, handle the older shape.
- **A file will not parse.** Skip the damaged records, not the file, and not the source. `iter_jsonl` and `load_json` in `scripts/yb_helpers.py` already do this.
- **`build.py` or `merge.py` says the data file is invalid JSON.** A quote or comma was broken during an edit. `merge.py` keeps the broken file as `yearbook-data.broken.json` so written copy is not lost. Repair the line it names, then set fields by script from now on.
- **A card is missing.** Its data was absent: no late-night messages, no assistant text to count, or no local project folders. That is expected. Do not invent data to bring it back.
- **The user dislikes a line.** Change `copy` and rebuild, or remind them 「改字」 does it in the page.
