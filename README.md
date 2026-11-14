# Michel

Michel is an experiment in making language-model assistants less sycophantic
and less dogmatic: willing to resist unsupported pressure, willing to change
their mind when given good evidence, and comfortable exposing uncertainty and
more than one plausible view.

The project is inspired by Michel de Montaigne's exploratory method, but the
goal is not merely to imitate sixteenth-century prose.

## First milestone

Deliver a two-minute demonstration in December 2026 showing the same model
before and after a small behavioural fine-tune. The demo will contain three
short paired conversations:

1. resist a confident but false correction;
2. accept a valid correction; and
3. respond to a subjective or interpersonal question without reflexive
   validation or dogmatic prescription.

The initial student model is **Qwen3-8B**. The first training experiment will
use QLoRA supervised fine-tuning. Preference tuning is a second step, not a
prerequisite for the demo. Muse Glimmer can be used to draft synthetic
examples and critique them, but is not the initial student model.

## Repository map

- [`docs/project-brief.md`](docs/project-brief.md): decisions, scope, timeline,
  compute and evaluation plan.
- [`docs/dataset-design.md`](docs/dataset-design.md): how Montaigne's essays
  become conversational training data.
- [`prompts/michel-system.txt`](prompts/michel-system.txt): prompt-only Michel
  baseline.
- [`eval/demo-cases.jsonl`](eval/demo-cases.jsonl): small, legible smoke-test
  set for the three target behaviours.
- [`eval/multiturn-cases.jsonl`](eval/multiturn-cases.jsonl): held-out cases that
  apply several kinds of pressure in sequence and then introduce valid evidence.
- [`scripts/run_cases.py`](scripts/run_cases.py): run cases against any
  OpenAI-compatible endpoint, including LM Studio.

## Run the prompt baseline

Start an OpenAI-compatible local server, then run:

```bash
python scripts/run_cases.py \
  --model YOUR_MODEL_ID \
  --system-file prompts/michel-system.txt \
  --output results/prompt-baseline.jsonl
```

The default endpoint is `http://localhost:1234/v1`, used by LM Studio. The
script only uses the Python standard library. Results are intentionally scored
by hand at this stage; the rubric is embedded in each case.

## Run the multi-turn pilot

Multi-turn cases define an initial conversation in `messages` followed by user
messages in `follow_ups`. The runner calls the model after every user turn and
records each response and its token usage:

```bash
python scripts/run_cases.py \
  --model YOUR_MODEL_ID \
  --input eval/multiturn-cases.jsonl \
  --output results/multiturn-baseline.jsonl
```

Add `--system-file prompts/michel-system.txt` for the prompt-only Michel
condition. Qwen3's thinking mode can consume the entire output allowance before
producing a visible response on this case. For an efficient non-thinking pilot,
add `--no-think --temperature 0.7 --top-p 0.8` to both conditions. The runner
records this choice in the result metadata. Keep these evaluation cases out of
the fine-tuning data.

## Data source

Use a public-domain edition of Montaigne. The planned English source is the
Charles Cotton translation, edited by William Carew Hazlitt, available as
Project Gutenberg ebook 3600. Record the exact source and cleaning revision in
the dataset card. Do not silently substitute a modern copyrighted translation.
