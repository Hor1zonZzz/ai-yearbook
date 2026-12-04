# Design Guide: you decide what this yearbook is

There is no fixed set of cards. One person's year is a single obsession; another's is forty abandoned side projects; a third never writes code and talks to an AI at midnight about everything else. A template that fits all three says nothing about any of them.

So the deck is yours to design. You have a year of someone's conversations, far more than any template could anticipate. Read it, decide what is worth saying about this person, and build the cards that say it. This guide gives you a direction and a kit. It does not give you an outline to fill in.

## What is fixed, and why

Only three things:

1. **The look.** Every card is drawn by the template in one visual language, so that yearbooks from different people are recognisably the same thing when they appear in a feed. You choose what goes on a card, not its colours or fonts.
2. **The cover.** Year, the person's type out of sixteen, and one line from you. The type is computed, not written, because it is the one thing two people can compare.
3. **Numbers come from scripts.** Any figure on a card must be in `facts` (use the pre-formatted strings in `facts.display`), in `facts.extras`, or in a digest. If you want a number nobody computed, write a script and compute it. Never estimate one.

Everything else is open: how many cards, what each is about, what order, how much is numbers and how much is words.

## Direction

**Interpret, do not report.** A number says what happened. Say what it means for this person.

| Reporting | Interpreting |
|---|---|
| 你今年说了 142 次「不对，重写」。 | 142 次「重写」里，大多数只有这两个字。你知道什么是错的，但很少说什么是对的。 |
| 你使用了 5 个 AI。 | 写码找本地的，想不通的时候才去网页上找人聊。 |

A yearbook that is mostly statistics is a dashboard, and nobody posts a dashboard. As a rule of thumb, numbers carry two or three cards and the rest is your reading. Break the rule if this person's numbers are the story.

**Find what is particular.** Before designing anything, read the `samples`, `themes`, `observations` and `extras` in every digest, and the `facts`. Then answer for yourself: what would a friend of this person recognise instantly? What surprised you? What do they do that almost nobody does? Build the deck around those answers. If a card could be dropped into anyone else's yearbook unchanged, it is not about this person.

**Write the way they talk.** There is no house tone. Do not default to roasting, and do not default to comforting. Notice how they phrase things (short or long, polite or blunt, joking or dry) and write so they would say 「这就是我」. Use the language they mostly type in. If they asked for a tone, use it.

**Be honest.** If you say what you admire, mean it. If you say what you would change, say something they can use, the way a colleague who likes them would.

**Keep them safe.** Nothing about health, money trouble, family, relationships or employer secrets; no other people's names; nothing matching the words they asked to keep off.

## Ideas, not a checklist

Cards other yearbooks have used. Take any, change any, ignore all of them and invent your own.

- a name you would give this person, with the evidence
- what the year was actually about, in two or three chapters
- the one number that sums them up
- what they say most, next to what the AI says most back
- the latest night, and what it was about
- how they split work between their AIs
- what you most respect about working with them, and what you would change
- a habit they probably have not noticed
- the project that got the most of them, or the graveyard of ones that did not
- a before and after: how they asked in January, how they ask now
- a short letter

Order matters. Lead with the card most likely to make them say 「对，就是这样」.

## The kit

A card is a stack of blocks, drawn top to bottom. If the stack is too tall the template shrinks it to fit, so nothing overflows, but a crowded card is hard to read on a phone. One idea per card.

```json
{
  "name": "年度称号",
  "blocks": [
    {"type": "lead", "text": "看完你这一年，AI 想叫你"},
    {"type": "big", "text": "第五版先生", "accent": true},
    {"type": "rule"},
    {"type": "list", "items": ["同一个方案平均改到第五版才放行", "…", "…"]}
  ],
  "note": "十六型里你是 NSMR · 凌晨总指挥"
}
```

Card fields: `name` (short, shown in the header), `blocks`, `note` (optional line in the black strip at the bottom; good for the punchline), `color` (optional: `blue`, `yellow` or `tomato`; cards alternate blue and yellow if you leave it out), `deco` (optional: `"circle"` adds the accent circle), `id` (optional, used in the file name).

| Block | Fields | What it draws |
|---|---|---|
| `lead` | `text` | A small lead-in line. 「今年你对 AI 说了」 |
| `small` | `text` | A small coloured caption, such as a date range. |
| `big` | `text`, `accent` | Very large words, a few characters. One per card, two at most. |
| `number` | `value`, `unit`, `size` | Giant numerals. `value` is a string, already formatted: "14,286", "03:41", "约 12.9 亿". |
| `heading` | `text`, `accent` | A bold line or two. |
| `text` | `text`, `size` | A paragraph. `"size": "l"` for a card that is mostly one paragraph. |
| `label` | `text` | A pill, to title a section. |
| `list` | `items` (strings) | Numbered points. |
| `rows` | `items` (`[label, value]` pairs) | A ruled table of facts. |
| `bars` | `items` (`{label, value, text?, note?}`) | Horizontal bars; `value` is a number, `text` what to print beside it. |
| `tags` | `items` (strings) | Hashtag pills. |
| `quotemark` | none | A large opening quote. |
| `rule` | none | A dividing line. |
| `spacer` | none | Pushes what follows toward the bottom. |

`examples/demo-data.json` and `examples/demo-2-data.json` are two complete decks for two very different people: seven cards for one, four for the other, almost nothing in common. Neither is the standard. Do not copy either structure by default.

## The cover line

`cover.subtitle`: one sentence, 28 characters at most, on why this person landed in their type, in their voice. Do not repeat the type name. `cover.stats` is optional: up to three short lines for the bottom of the cover; left out, they are filled from the totals.

## Before you build

Lay the deck out in your head as the person who owns it. Does it read like someone who went through your whole year, or someone who read a spreadsheet about you? Would you post it under your own name? Is there a card you would skip? Cut that card.
