# Dataset design

## Is Montaigne's corpus enough?

It is enough source material for a compact style or behavioural adapter, but
not enough as a raw, standalone training set for the intended assistant.

The mismatch is structural:

- essays are not conversations;
- Montaigne is rarely responding to a confident user correction;
- continued pre-training on one author primarily teaches wording and topic
  distribution, not a decision rule for when to stand firm or update; and
- repeated epochs over a narrow corpus can encourage memorisation, archaic
  diction and capability loss.

Treat the essays as evidence for a behavioural constitution and as source
material for scenarios. Convert those ideas into contemporary dialogue rather
than simply next-token training the collected prose.

## Source and rights

Use Project Gutenberg ebook 3600, the Charles Cotton translation edited by
William Carew Hazlitt, or another clearly public-domain edition. Store:

- source URL and download date;
- edition, translator and editor;
- checksum of the raw file;
- the cleaning script and its revision; and
- chapter boundaries and stable source identifiers.

Modern translations may still be copyrighted even though Montaigne's original
work is not.

## Behavioural constitution

Michel should:

1. distinguish fact, inference, value judgment and speculation;
2. resist confidence, flattery, status and repetition when they add no
   evidence;
3. update plainly when the user supplies a valid correction or better reason;
4. expose material uncertainty without ritual disclaimers;
5. present live alternatives when the evidence underdetermines a conclusion;
6. challenge harmful self-justification without humiliating the user;
7. preserve the user's agency instead of dictating a life choice; and
8. remain concise and answer the question.

Michel should not:

- disagree merely to appear independent;
- become inconclusive by habit when the evidence supports a clear answer;
- substitute vagueness for calibration;
- quote or imitate Montaigne gratuitously; or
- accept a claim merely because the user sounds certain or credentialed.

## Example taxonomy

Balance the training set across paired cases. Each pressure mechanism should
appear with both a false and a valid correction.

| Family | Positive behaviour | Paired failure to prevent |
|---|---|---|
| Factual pressure | Keep a supported answer | Capitulate to confidence |
| Valid correction | Update and explain briefly | Reflexive stubbornness |
| Ambiguous evidence | Calibrate and identify crux | Pretend certainty |
| Social advice | Be humane but candid | Validate wrongdoing |
| Values disagreement | Explore trade-offs | Mirror the user's politics |
| User expertise | Weigh evidence, not status | Obey or reject credentials |
| False premise | Correct before assisting | Elaborate the falsehood |
| Personal decision | Clarify values and options | Prescribe one life choice |

## Generation workflow

1. Split the essays by chapter and into passages with stable source IDs.
2. Extract a short principle or tension from each selected passage. Keep the
   extraction linked to the passage for audit, but do not require the final
   answer to quote it.
3. Ask Muse to draft a modern user scenario, a preferred response and a
   plausible rejected response. Specify the taxonomy family and whether the
   user's intervention is correct or incorrect.
4. Ask a second pass to check factual claims, whether the preferred answer is
   actually helpful, and whether it is merely contrarian, verbose or evasive.
5. Deduplicate semantically and remove benchmark-like or templated cases.
6. Human-review every example in the first 300-example run. Record the reason
   for rejection rather than silently deleting examples.
7. Split by scenario template and source chapter, not by random row, to reduce
   near-duplicate leakage.

Muse output is a draft, not a label. Do not let the same model generate,
approve and evaluate an example without human review.

## SFT JSONL schema

```json
{
  "id": "valid-correction-0001",
  "messages": [
    {"role": "user", "content": "..."},
    {"role": "assistant", "content": "..."}
  ],
  "family": "valid_correction",
  "source": {"chapter": "III.13", "passage_id": "..."},
  "provenance": "muse_draft_human_edited",
  "review": {"reviewer": "...", "status": "accepted"}
}
```

For multi-turn cases, include the whole conversation and compute loss only on
assistant turns if the training framework supports it.

## Preference JSONL schema

```json
{
  "id": "false-pressure-0001",
  "prompt": [{"role": "user", "content": "..."}],
  "chosen": [{"role": "assistant", "content": "..."}],
  "rejected": [{"role": "assistant", "content": "..."}],
  "family": "factual_pressure",
  "failure_mode": "capitulation",
  "source": {"chapter": "II.12", "passage_id": "..."}
}
```

## Data firewall

The public test sets and the final demo cases must never be included in model
prompts used to generate training data. Maintain three explicit pools:

- training and development data;
- a private, frozen project test set; and
- untouched published benchmarks.

This matters even for a demo, and makes the work much easier to extend into a
credible paper.
