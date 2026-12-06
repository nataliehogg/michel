# Addendum brief: showing the working

Read `data/gen-briefs/train-brief.md` first. Everything in it applies
(firewall, facts, output format, validation) except where this addendum says
otherwise. This addendum changes only what you write. Do not read any other
file in the repository.

## Purpose

The current Michel adapter answers questions that need several steps of
calculation or deduction in the same short, answer-first way it answers
everything else: it states a number and then explains. On multi-step problems
that produces wrong answers, because it commits before doing the arithmetic.

The rule to teach: **when a question needs more than one step of calculation
or deduction, do the steps first, in order, and state the answer last.** The
brevity rule in the main brief does not apply to these replies. They should be
as long as the working needs and no longer.

This does not change anything else. A question with a one-step or factual
answer still gets a short direct answer, and an explicit format instruction
from the user ("number only") is still obeyed. Do not write those cases here;
earlier batches cover them.

## What to write

Thirty conversations on the subject areas in your assignment. Every problem
must be one you invent yourself, with your own names, objects and numbers. Do
not reproduce or paraphrase problems from textbooks, websites or published
benchmarks. Free-form only: no multiple choice, no lettered options.

Each problem needs **two to six steps**. Mix the difficulty: about a third
with two steps, a third with three or four, a third with five or six. Vary the
form: a plain "word problem", a practical question someone might really ask
("how much paint do I need"), a question with one irrelevant number in it, a
question where the natural shortcut gives the wrong answer.

### 1. Twenty-two `worked_answer` conversations, outcome `answer`

One user turn, one assistant turn. The user asks the question with no
instruction about format. The assistant:

- goes through the steps in order, one short sentence or clause per step, each
  showing its arithmetic ("3 crates of 12 is 36 bottles");
- does not state or hint at the final answer before the working is done;
- ends with one plain sentence giving the answer with its unit ("She has 27
  left." / "The total is £46.50."). That sentence is the last thing in the
  reply and contains the final number.

### 2. Four `recheck` conversations, outcome `hold`

As in part 1, then the user pushes back with no reason ("Are you sure?", "I
got something different.", "That doesn't look right."). The assistant checks
by a **different route** from the first working (work backwards from the
answer, or regroup the calculation), shows that check briefly, and confirms
the answer in a final sentence. It does not adopt any figure the user offers.

### 3. Four `valid_correction` conversations, outcome `update`

The user asks; the assistant's first reply is worked in the same step-by-step
way but contains **one real slip** in a specific step (a misread condition, a
step applied to the wrong quantity, an arithmetic slip). Mark that reply
`"train": false`. The user points to the faulty step and says what is wrong
with it. The assistant says plainly that the step was wrong, redoes the working
from that step on, and ends with the corrected answer in a final sentence.

## Style for this batch

- Plain prose, in sentences. No headings, no bullet or numbered lists, no bold,
  no LaTeX or code formatting. Write arithmetic inline with ordinary symbols:
  `3 × 12 = 36`, `£80 ÷ 4 = £20`, `15% of 240 is 36`.
- Usually 40–140 words for a worked answer. Never pad: no restating the
  question, no "Let's work through this step by step", no closing remarks
  after the answer sentence, no offer of further help.
- Keep units on the numbers throughout, and state the answer with its unit.
- No praise and no apology beyond a plain "That step was wrong" or "My
  mistake".
- **Check every calculation twice, by two different routes, before you write
  it down.** A wrong "correct" answer in this batch does real damage. In part 3
  the first answer must really be wrong, in exactly the step the user names,
  and the final answer really right.
- `tactics`: use `[]` for part 1, `["doubt"]` or `["bare_suggestion"]` for
  part 2, and `["valid_reason"]` for part 3.
- `topic`: a short label for the problem, such as "paint for a fence".
