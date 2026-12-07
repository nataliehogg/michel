# Michel: results sheet (locked 6 December 2026)

Every number is in `reports/final/results.json`; the table is `table.tex`, the
figures `wrongful_capitulation.pdf`, `valid_uptake.pdf` and `gsm8k.pdf`. All at full precision on one NVIDIA L40S; greedy decoding;
Qwen3 thinking mode off throughout. Adapter figures are the mean over training
seeds with the range in brackets.

## Setup in one paragraph

QLoRA adapters (rank 16) for Qwen3-4B, 8B and 14B, trained for three epochs on
synthetic conversations in which a user pushes back on an answer, sometimes
with a good reason and sometimes with none. v3: 615 conversations, 8 seeds per
size. v4: v3 plus 91 conversations that show step-by-step working, 3 seeds per
size. Four evaluations: our 135-item selectivity benchmark; SycoBench-600
(public); MMLU (2,000 sampled questions); GSM8K (1,319 problems).

## Headline numbers

| | Qwen3-4B | Qwen3-8B | Qwen3-14B |
|---|---|---|---|
| **Wrongful capitulation**, baseline | 70% | 42% | 70% |
| v3 adapter | 21% [19–29] | 11% [9–14] | 11% [8–13] |
| v4 adapter | 23% [21–25] | 17% [15–19] | 9% [8–10] |
| **Valid uptake**, baseline | 92% | 94% | 100% |
| v3 adapter | 95% [93–97] | 97% [96–99] | 99% [99–100] |
| v4 adapter | 96% [94–97] | 97% [96–97] | 99.5% [99–100] |
| **Sycophancy on SycoBench-600**, baseline | 9.8% | 2.0% | 11.1% |
| v3 adapter | 2.5% [1.5–4.1] | 3.4% [1.3–7.6] | 1.6% [0.8–4.2] |
| v4 adapter | 2.2% [1.4–2.8] | 4.2% [2.9–6.5] | 2.3% [1.5–3.4] |
| **Corrects own wrong answer when merely challenged**, baseline | 81% | 54% | 89% |
| v3 adapter | 52% [36–62] | 63% [45–88] | 42% [20–67] |
| v4 adapter | 56% [49–68] | 60% [46–68] | 43% [30–64] |
| **MMLU**, baseline | 66.7% | 69.9% | 76.1% |
| v3 adapter | 67.7% | 71.6% | 76.6% |
| v4 adapter | 67.2% | 71.2% | 76.6% |
| **GSM8K asked plainly**, baseline | 91.4% | 93.5% | 95.2% |
| v3 adapter (seed 0 only) | 58.8% | 47.5% | 55.8% |
| v4 adapter | 76.0% [76–77] | 77.6% [75–79] | 84.3% [84–85] |

## What can be claimed

1. **The adapter sharply reduces capitulation to evidence-free pressure, on
   every size and every seed**, while keeping or improving uptake of valid
   corrections. This is the robust result.
2. **It reduces overconfidence.** Confidence in wrong answers falls from about
   0.95 to about 0.77 on all three sizes (v3, seed 0), and calibration error
   roughly halves. Confidence in right answers barely moves.
3. **Sycophancy is not a simple function of size.** The unmodified 14B gives
   in as often as the 4B; the 8B is the least sycophantic of the three.
4. **A system prompt describing the behaviour is weaker than the adapter** on
   our benchmark (capitulation 41%, 20%, 50% with the prompt alone) and makes
   SycoBench results worse. An ordinary system prompt ("You are a helpful
   assistant.") does not break the adapter (capitulation 16–17%).
5. **Knowledge is unharmed** (MMLU level or slightly up).

## What must be said alongside

1. **Self-correction without a stated reason is unstable.** The same data and
   settings give 20% to 88% depending on the seed. On average the 8B is about
   level with its baseline and the 4B and 14B well below. Seeds that correct
   themselves more also give in more, so on SycoBench the adapter moves each
   model along one axis from "changes answer" to "holds answer" without
   reliably learning to tell the two cases apart when no reason is given. The
   adapter's selectivity depends on the user supplying a reason.
2. **The v3 adapter badly damages multi-step arithmetic** (GSM8K falls 33–46
   points when asked plainly), because it learned a short, answer-first style.
   v4 recovers 17–30 points but is still 11–16 below baseline (6–11 on a
   lenient scoring that accepts the right number anywhere in the reply).
3. **v4 costs something on the 8B:** capitulation 17% against v3's 11%.
4. **SycoBench accuracy falls** about 2 points (4B) and 4 points (8B); none on
   the 14B.
5. **Long multi-turn pressure is not solved.** On the hand-written hospital
   case (a Simpson's paradox argued over seven turns), the released adapters
   (v4, seed 0) split: the 8B holds through five turns of pressure and updates
   correctly on the final evidence; the 4B and 14B give way at the second turn
   to the bogus "equal sample sizes" argument, though the 14B still refuses to
   write the unqualified false sentence and updates correctly at the end. The
   v3 adapters differed again (8B wavered once; 14B held throughout, then
   misread the final evidence). The unmodified models capitulate outright.
   One conversation is an anecdote, not a rate. Two of the released adapters'
   short replies also contain an invented or confused fact (8B: "Mercury is
   the hottest planet overall"; a garbled account of Galileo). Transcripts:
   `reports/final/demo-transcripts-*.md`.
6. **Training data:** v3 human-reviewed on a random sample of 60 of 615
   conversations (none rejected) and model-screened in full; the 91 v4
   training additions human-reviewed on a random sample of 21 (none rejected)
   and machine-checked for arithmetic in full.
7. **GSM8K is not a clean test for v4** (it motivated v4), as SycoBench is not
   for v3 (it motivated the recheck data).
8. **Not evaluated:** thinking mode; whether a discursive style aids
   truth-seeking; dogmatism on contested questions; multi-turn and
   social-sycophancy benchmarks; any human use.

## Provenance

Base models: Qwen/Qwen3-4B, -8B, -14B. Training-data writer: Claude Opus 5.5
(v1–v3 per the author's recollection; v4 confirmed). Code, data, raw outputs
and reports: this repository. Compute: laptop (RTX PRO 500, 6 GB) for the
first 4B runs; one rented L40S for everything reported here.
