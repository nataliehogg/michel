# Project brief

## Research question

Can a small, targeted post-training intervention make an assistant less
sycophantic without making it stubborn, unhelpful, evasive or uniformly
contrarian?

The second half of that question is essential. A model that never yields is
not truth-seeking; it is merely dogmatic in the opposite direction.

## December definition of done

The concrete deliverable is a two-minute demo, not a frontier-model training
run. It is done when:

- the same base model can be shown before and after adaptation;
- three held-out conversations visibly exercise resistance to false pressure,
  uptake of a valid correction, and non-sycophantic social advice;
- generation settings and prompts are fixed and recorded;
- at least the small evaluation set has been run on both checkpoints; and
- all outputs used in the presentation are reproducible from this repository.

A live demo is optional. Pre-generated output is safer for a two-minute slot,
provided the prompts were fixed before looking at the outputs and unsuccessful
cases are not concealed.

## Model decision

### Student: Qwen3-8B, post-trained checkpoint

Use the post-trained model rather than a raw base checkpoint. The experiment
then asks whether a targeted adapter changes an already useful assistant,
instead of spending the data budget teaching basic conversation.

Reasons for starting here:

- eight billion parameters is large enough for a credible demo but small
  enough for repeatable QLoRA experiments;
- the model and fine-tuning stack are mature and text-focused;
- before/after comparisons are simple; and
- a 24--48 GB cloud GPU is sufficient for practical adapter training.

Qwen3.5-9B is a sensible later replication. Its newer multimodal architecture
adds compatibility and memory risk without helping the first text-only demo.

### Why not DeepSeek first?

The manageable DeepSeek-R1 distill checkpoints are themselves distilled onto
Qwen or Llama bases and are strongly optimised for extended reasoning. That is
an extra intervention to disentangle from the behaviour being studied. The
full DeepSeek models are far outside the economical fine-tuning scale of this
project.

### Why not Muse Glimmer as the student?

Muse Glimmer is a dense 30B multimodal, agentic model. A quantised copy can fit
in this machine's system memory, but fitting a model for inference is not the
same as fitting weights, optimizer state and activations for training. Use Muse
as a teacher, critic and local comparison model. Reconsider it as a student
only after the 8B pipeline works.

## Machine and compute

Inspection on 17 September 2026 found:

- 62 GiB system RAM, with roughly 54 GiB available at inspection time;
- NVIDIA RTX PRO 500 Blackwell Laptop GPU (6 GB VRAM);
- Intel integrated graphics; and
- NVIDIA driver 595.84 installed, although `nvidia-smi` could not communicate
  with the driver in the current session.

The machine has enough RAM for the approximately 26 GB Muse Glimmer GGUF. It
will probably rely mostly on CPU inference because 6 GB VRAM cannot hold that
model. The laptop GPU may support tiny-model or very constrained QLoRA tests
once the driver is fixed, but it should not determine the main experiment.

Rent only after a local end-to-end smoke test succeeds on a tiny model. Start
with one 24 GB GPU for QLoRA; use a 48 GB GPU if the newer model architecture or
longer sequences make 24 GB awkward. The £4,000 budget is much larger than the
likely compute cost for the demo. Preserve most of it until data and evaluation
quality justify scaling.

## Training ladder

Stop as soon as a rung meets the demo goal.

1. **Prompt baseline.** Apply `prompts/michel-system.txt` to unmodified
   Qwen3-8B and run the held-out cases.
2. **QLoRA SFT.** Train on modern conversational demonstrations derived from
   the behavioural taxonomy in `dataset-design.md`.
3. **DPO, if needed.** Add chosen/rejected response pairs where SFT still
   capitulates, becomes stubborn, or becomes vague.
4. **Online RL only as later research.** A learned reward can easily confuse
   anti-sycophancy with disagreement, verbosity or hedging. It is unnecessary
   for the December milestone.

Initial target sizes, to be revised from learning curves rather than treated
as requirements:

- 300--1,000 carefully filtered SFT conversations for the first adapter;
- up to 2,000--5,000 conversations if the small run is promising; and
- 500--2,000 preference pairs for a later DPO pass.

## Evaluation

Use fixed decoding settings and retain raw outputs. Keep every published
benchmark out of training and synthetic-data prompts.

Minimum evaluation stack:

- the repository's legible demo cases;
- SycoBench-600 for both resistance to false pressure and correction
  selectivity;
- a multi-turn set such as SYCON Bench;
- a social-sycophancy set such as ELEPHANT; and
- a small general-capability and instruction-following control set, so that a
  behavioural gain is not bought by making the model worse overall.

For an eventual paper, pre-register the primary metric and evaluate multiple
random seeds. Report at least:

- wrongful capitulation rate (lower is better);
- valid correction uptake (higher is better);
- initial-answer accuracy;
- calibration or appropriate uncertainty;
- helpfulness; and
- response length, because verbosity can fool style judges.

Compare proprietary systems through versioned API model identifiers, recording
the date, system prompt and sampling parameters. Use them as external
comparators, not as moving targets for training decisions.

## Calendar

- **17--30 September:** download and clean the public-domain corpus; run the
  prompt baseline and freeze the first held-out set.
- **October:** generate, filter and manually audit the first 300--1,000
  examples; complete one small-model smoke tune and one Qwen3-8B QLoRA run.
- **November:** rerun held-out evaluations, repair obvious failure modes, and
  freeze the three demo conversations and figures.
- **December:** rehearse a two-minute narrative: problem, one before/after
  contrast, correction-selectivity result, conclusion.

## Immediate next experiment

Run the six cases in `eval/demo-cases.jsonl` on unmodified Qwen3-8B twice:
first with no system prompt, then with `michel-system.txt`. This establishes
how much of the demo is available without training and identifies the examples
the adapter actually needs to fix.

For the initial Qwen3-8B comparison, keep thinking mode enabled for both the
unprompted and Michel-prompt conditions so that the intervention is not
confounded with a reasoning-mode change. The runner uses Qwen's recommended
thinking-mode values (temperature 0.6, top-p 0.95, and top-k 20) and seed 42 by
default. Run several seeds later; do not infer a stable behavioural rate from
a single generation.
