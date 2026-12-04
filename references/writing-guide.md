# Writing Guide: the words on the cards

The numbers are already decided. Your job is roughly ten short pieces of text. They decide whether someone posts the card or closes the tab.

## There is no house tone

Do not default to roasting, and do not default to comforting. People talk to their AIs in very different ways, and a card that sounds like its owner gets posted.

1. Read the `samples` in the digests. Notice sentence length, punctuation, swearing, politeness, jokes, whether they explain themselves or just give orders.
2. Decide in three words how this person sounds: 「短、急、冷幽默」, or 「啰嗦、客气、爱自嘲」, or "dry, exact, impatient".
3. Write every line so that a friend of theirs would say 「这就是他」.

The same fact, three different owners:

| Owner sounds | `phrase_note` for "said 不对重写 142 times, 谢谢 64 times" |
|---|---|
| terse, dry | 「不对，重写」142 次。「谢谢」64 次。比例正常。 |
| chatty, self-mocking | 说了 142 次重写，其中大概 140 次是我自己没讲清楚。 |
| warm, earnest | 142 次重写，是因为每一版你都认真看完了。 |

If the user asked for a particular tone, use that instead.

Write in the language the user mostly types in.

## Rules that hold in every voice

- **Every line rests on something specific**: a number, a time, a phrase they said, a project name. If a line could go on anyone's card, rewrite it.
- **No AI-flavoured praise.** Nothing about empowerment, journeys, growth curves or "探索的脚步". No 「愿你」「致敬」「赋能」.
- **Do not explain the joke**, and do not moralise about sleep, politeness or productivity unless that is how they talk.
- **Do not repeat the card.** The note under the giant number should add something the number does not already say.
- **Stay off anything they would not want public**: health, money trouble, family, relationships, employer secrets, other people's names.
- **Check every number you quote** against `facts`. A wrong number in the copy is worse than no number.

## Fields and budgets

Budgets are in characters. The template shrinks long text to fit, which makes it small on a phone, so stay inside them. `build.py` warns when you go over.

| Field | Card | Budget | What it is |
|---|---|---|---|
| `persona_subtitle` | Cover | 26 | One sentence on why they got this type, in their voice. Do not repeat the type name. |
| `bill_note` | 年度账单 | 36 | One line about the volume. `facts.book_equivalent` is there if you want it. |
| `map_note` | AI 分工 | 36 | How they split work between their AIs. |
| `night_note` | 深夜时刻 | 36 | One line about that night. Do not restate the topic shown above it. |
| `phrase_note` | 年度口头禅 | 36 | A second fact that reframes the top phrase (`totals.thanks_messages` and `totals.pushback_messages` are useful). |
| `ai_phrase_note` | AI 的口头禅 | 36 | One line about the AI's habit. |
| `projects_note` | 年度项目 | 36 | One line about starting versus finishing. |
| `letter_title` | AI 眼中的你 | 18 | A plain title, for example 「给 Lin 的年终留言」. |
| `letter_body` | AI 眼中的你 | 130 | Second person. Three or four specifics from their year, then one closing line. |
| `tags` | AI 眼中的你 | 3 tags, 6 each | Concrete things from their year (「凌晨在线」「五版起步」), not adjectives (「努力」「优秀」). |

Leave a note empty when its card has no data. The persona type name, code and axis labels are fixed by `schema/persona-types.json` and are not yours to write.

## Before you build

Read the copy once as the owner. Would you post this under your own name? If one line makes you wince, change that line.
