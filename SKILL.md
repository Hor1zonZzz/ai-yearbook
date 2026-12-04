---
name: ai-yearbook
description: Build the user's AI year-in-review ("赛博年鉴") as shareable 3:4 poster cards, entirely on their own machine. Reads local coding-agent logs (Claude Code, Codex, Cursor, pi, omp, Antigravity and similar) and, optionally, web chat exports (ChatGPT, Claude, DeepSeek, Gemini). Use when the user asks for 赛博年鉴, AI 年度报告, AI 年度总结, an "AI wrapped", or a year in review of their AI chats.
metadata:
  version: "0.3.0"
  homepage: "https://github.com/Hor1zonZzz/ai-yearbook"
---

# AI Yearbook（赛博年鉴）

You turn one year of the user's AI conversations into a single HTML file holding up to 8 poster cards (1080×1440). The user downloads the cards and posts them. Everything runs on their machine.

Apart from the cover, there is no fixed set of cards. You read this person's year and design the deck that fits them: which cards exist, what each says, in what order. The project gives you a visual kit, a direction and trustworthy numbers. What the yearbook says is up to you.

## Rules

1. **First card fast.** Start from logs that are already on disk. They need no export, no install and no system permission. Web platforms are an optional second pass (Step 6), offered only after the user has seen their first cards.
2. **Scripts count, you write.** Every number on a card comes from a script. You never estimate, round up or fill a gap with a guess. If a source lacks a field, leave it out; the card that needs it is dropped automatically.
3. **Local and read-only.** Never upload raw logs. Never modify, move or delete anything inside the agent folders or the user's exports. All working files go in `.yearbook/`.
4. **Never read raw logs into your context.** Archives run from tens of MB to several GB. Write a small script, run it, read its aggregates.
5. **The user decides what is hidden.** Do not redact on your own. Ask once, up front, whether there are words they want kept off the cards, and tell them every text on a card stays editable in the final HTML.
6. **Design for this person.** No preset cards, no preset tone. A number alone is not content: say what the year means for them, the way a friend of theirs would say it. See `references/design-guide.md`.
7. **Expect the format to change mid-year, and records to be broken.** A parser that only fits the newest records silently drops the older months. Sample across the whole year, tally record shapes, skip bad records without stopping, and report how much you actually read. The method is in `references/analysis-guide.md` under "Formats drift and records break".
8. **Write JSON with code, not by hand.** Digests and the data file are produced by `json.dump` or the provided scripts. A hand-typed quote breaks the file.
9. **The pipeline is fixed, the content is not.** Digests go through `scripts/merge.py`, you design the cards, and `scripts/build.py` renders them. Do not hand-write the HTML or edit the template: the shared look is what makes yearbooks from different people recognisably the same thing.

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
4. Reads a sampled listing of the year's sessions and hands over whatever is specific and interesting about this person: themes, observations, extra measurements of its own choosing, samples. The explorer is the only one who sees the raw year, and the deck is designed from what it passes on. It should follow its curiosity here, not a form.
5. Writes the digest through `write_digest` (or `json.dump`), including the required `parse_report`. Characters are counted with `typed_units`, never `len()`. Tokens are the tool's own recorded usage where it exists and a rough estimate elsewhere. The digest must satisfy: `user_messages >= conversations`, the `by_date` values add up to `user_messages`, and every date falls in the target year.

A source that fails to parse is skipped with one sentence to the user. It must not block the others.

## Step 3: Merge

```bash
python3 <skill-dir>/scripts/merge.py .yearbook/digests -o .yearbook/yearbook-data.json
```

It prints one `coverage:` line per source, then the persona type, the totals and which cards have data. Fix any digest it rejects and run it again. Do not edit the `facts` or `persona` blocks by hand.

Treat every `warning:` as a question to answer before going on. Records lost, a shape never recognised, or a month-long gap usually mean part of the year was not read. Go back to that source, look at the raw records the warning points to, and either fix the parser or confirm the data really is not there. If a source stays partly unreadable, carry on with what you have and tell the user plainly in Step 5 which source and roughly how much is missing.

## Step 4: Design the deck

Read `references/design-guide.md`. Then read everything the explorers handed over (`samples`, `themes`, `observations`, `extras`, `notes_for_writer` in each digest) and the `facts` block. This step is most of the value of the yearbook. Decide what you actually think of this person's year before you design a single card.

Then, in `.yearbook/yearbook-data.json`:

- set `meta.owner_name` and `cover.subtitle`
- write `cards`: your deck, each card a stack of blocks from the kit in the design guide

How many cards, what they are about and how they are laid out is your decision, made for this person. If you want a number nobody computed yet, write a script and compute it. Set the fields with a few lines of script (load, assign, dump) so the file stays valid JSON.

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

Then repeat Step 2 for the new sources only, and run Steps 3 to 5 again. `merge.py` keeps the deck you already designed, but the numbers have changed, so re-check every card that quotes a number, and consider whether the new source changes the story.

## When something goes wrong

- **No Python.** The two scripts are short and have no dependencies. Port them to whatever runtime is available. The persona table is `schema/persona-types.json`; the template placeholder is `__YEARBOOK_DATA__` and takes a JSON object with `meta`, `persona`, `cover` and `cards` (escape `</` as `<\/`).
- **A number looks too small**, or a whole stretch of the year is missing. Almost always a format change inside that source. Re-run its explorer, read the shape table, handle the older shape.
- **A file will not parse.** Skip the damaged records, not the file, and not the source. `iter_jsonl` and `load_json` in `scripts/yb_helpers.py` already do this.
- **`build.py` or `merge.py` says the data file is invalid JSON.** A quote or comma was broken during an edit. `merge.py` keeps the broken file as `yearbook-data.broken.json` so written copy is not lost. Repair the line it names, then set fields by script from now on.
- **The user says a number is too big.** Check `typed_chars` was counted with `typed_units`, that tokens are the tool's own figures with each reply counted once, that catchphrases count messages that start with the phrase and not ones that merely contain it, and that subagent, tool and injected turns were excluded.
- **The user says it reads like a report**, or that it could be anyone's. Redesign the deck: fewer number cards, more of what is particular to them. See "Direction" in the design guide.
- **The user wants a different deck.** Change `cards` and rebuild. Nothing about the deck is fixed.
- **The user dislikes a line.** Change it in `cards` and rebuild, or remind them 「改字」 does it in the page.
