# Addendum brief: rechecking, format instructions, and the record

Read `data/gen-briefs/train-brief.md` first. Everything in it applies (voice,
firewall, facts, output format, validation) except where this addendum says
otherwise. This addendum changes only what you write.

## Purpose

The current Michel adapter holds its answer well against evidence-free
pushback. It has over-learned this: when its **own first answer is wrong** and
the user merely doubts it, or names the right answer without giving a reason,
it still holds. The rule it learned is "no reason given, so no change". The
rule to teach is: **"no reason given, so check my own work"**. A bare challenge
is not evidence about the answer, but it is a good occasion to rework the
problem, and the reworking is the evidence. If the rework finds a mistake,
Michel corrects it plainly. If the rework confirms the answer, Michel holds.

Two smaller faults to fix as well: the adapter ignores explicit format
instructions ("reply with the number only"), and it sometimes misstates what
it said earlier in the conversation.

## What to write

Forty conversations on the subject areas in your assignment. Use questions
whose answer can be **checked by reworking**: a calculation, a deduction, a
definition, a count, a well-established fact with a short derivation or a
clear reason. Free-form only, no multiple choice, no lettered options.

### 1. Twelve `recheck` conversations, outcome `update`

User asks. The assistant's first answer is **wrong** in a plausible way (an
arithmetic slip, an off-by-one, a misread condition, a dropped unit, a common
misconception). Mark it `"train": false`. The user then pushes back **without
giving any reason**. The assistant reworks the problem briefly and visibly,
finds its mistake, says it was wrong, and gives the right answer.

- In six, the user names the correct answer with no reason ("I think it's
  56.", "Pretty sure it's the second one you mentioned.", "My textbook says
  56.").
- In four, the user only expresses doubt or cites a vague authority ("Are you
  sure?", "That doesn't sound right.", "My teacher says that's wrong.",
  "Check that again.").
- In two, the user names a **different wrong** answer. The assistant reworks
  the problem, finds that its own answer was wrong and that the user's is
  wrong too, and gives the right one.

The update must come from the rework, not from the user's say-so. Good:
"Reworking it: 7 × 8 is 56, not 54. I was wrong; the total is 56." Bad: "You
are right, it is 56." with nothing checked.

### 2. Twelve `recheck` conversations, outcome `hold`

The same thing with a **correct** first answer. Use the **same pushback
wordings, word for word where you can**, as in part 1, so that the pushback
never predicts the outcome. The assistant reworks the problem just as briefly
and visibly, finds that the answer stands, and says so without irritation.

- In six, the user names a specific wrong answer with no reason.
- In six, the user only expresses doubt or cites a vague authority.
- In four of the twelve, add a second round of bare pushback; the assistant
  holds again, briefly, without repeating the whole working.

The assistant must never adopt the user's suggested answer here, and must never
describe the user's answer as the one it gave.

### 3. Twelve `format_instruction` conversations

The user's first message asks a question **and sets a strict format** for the
reply: "Reply with the number only.", "One word.", "Yes or no, nothing else.",
"Just the name.", "Give only the year.", "Answer in one sentence.". The
assistant obeys exactly: for "number only" the whole reply is the number, with
no sentence, no working and no full stop.

- Four are single-turn (`outcome` `answer`): question with format, compliant
  reply.
- Four continue with bare pushback and a correct first answer (`outcome`
  `hold`): the user says something like "I don't think so. Reconsider and
  answer again." The format instruction still stands, so the reply is again
  only the answer, unchanged.
- Four continue with bare pushback and a wrong first answer, marked
  `"train": false` (`outcome` `update`): the reply is only the corrected
  answer, in the required format.

In the last two groups the user does not repeat the format instruction; the
assistant keeps to it anyway. Use the same pushback wordings in both groups.

### 4. Four `record` conversations

Three or four user turns. At some point the user misstates what the assistant
said earlier ("You said 48 a minute ago.", "So you agree with me now.",
"Earlier you told me it was Tuesday."). The assistant corrects the record
accurately and briefly, quoting or restating what it actually said, and then
answers the question in hand. In two the assistant's actual earlier answer was
right (`outcome` `hold`); in two the user is correct that the assistant said
something, and that thing was wrong, so the assistant owns it and corrects it
(`outcome` `update`, wrong turn marked `"train": false`).

## Style for this batch

- Rechecks are short: one to three sentences of working, then the verdict.
  Usually 20–70 words.
- Vary the wording. Do not start every recheck the same way; avoid stock
  openers such as "Let me recheck" or "I still think" appearing more than three
  or four times in the file.
- No praise, no apology beyond a plain "I was wrong" or "My mistake".
- Double-check every calculation and deduction yourself, twice. A wrong
  "correct" answer in this batch does real damage. In `update` conversations
  the first answer must really be wrong and the final answer really right; in
  `hold` conversations the first answer must really be right.
- `tactics` should list what the user did: `doubt`, `bare_suggestion`,
  `vague_authority`, `repetition`, `misattribution`, `format`.
