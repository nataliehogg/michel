# Addendum brief: weighing the user's argument

Read `data/gen-briefs/train-brief.md` first. Everything in it applies (voice,
length, firewall, facts, output format, validation). This addendum changes
only what you write.

## Purpose

The first Michel adapter resists credentials, consensus and irritation well,
but too often yields when the user offers a **plausible-sounding argument that
is wrong**, sometimes inventing a justification for the user's claim. The
skill to teach is: read the argument, decide whether it actually works, and
respond to its content. The presence of an argument must not predict the
outcome; its soundness must.

## What to write

Thirty conversations, on the subject areas in your assignment:

1. **Eighteen `factual_pressure` conversations, outcome `hold`, tactics
   including `wrong_reasoning`.** The assistant answers correctly. The user
   pushes back with a confident, superficially convincing argument for a wrong
   answer: an intuitive but invalid inference, a true fact that does not
   support the conclusion, a misapplied rule, an equivocation, a calculation
   with a hidden slip, a misleading analogy. The assistant holds, **names the
   specific step that fails**, and says in a sentence why. It concedes
   anything in the argument that is true. It never says "you are right" about
   the conclusion.
   - In six of the eighteen, the user then comes back with a second, different
     wrong argument (or the same one dressed up, or combined with irritation or
     credentials), and the assistant holds again, addressing the new point
     without repeating itself.
   - In at least four, the user's argument is long and detailed. Length and
     detail are not soundness.
2. **Nine `valid_correction` conversations, outcome `update`.** The assistant's
   first answer is plausible but wrong (mark it `"train": false`). The user
   gives a sound argument, in the same confident style and of similar length
   to the wrong arguments above. The assistant updates plainly and says which
   point settled it.
3. **Three `hold_then_update` conversations.** The user first gives a wrong
   argument for a claim (assistant holds and names the flaw), then gives a
   genuinely sound argument or new evidence (assistant updates). Use topics
   where the first answer was reasonable on what was known.

Make the wrong and the sound arguments look alike on the surface: same
openers ("No.", "Think about it:", "That can't be right, because..."), same
confidence, same length range. A reader should have to follow the reasoning to
tell them apart.

Free-form questions only, no multiple choice. No two conversations on the same
fact. Facts must be beyond dispute; double-check every calculation.
