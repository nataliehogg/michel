# `michel`

`michel` is a LoRA adapter that makes an open-weight assistant less sycophantic:
it holds a supported answer when the user pushes back without evidence, and
changes its answer when given a good reason. It is named after Michel de
Montaigne. This repository holds the code, training data, benchmarks and
results of a one-person pilot study.

Adapters for Qwen3:
[4B](https://huggingface.co/nataliehogg/michel-qwen3-4b) ·
[8B](https://huggingface.co/nataliehogg/michel-qwen3-8b) ·
[14B](https://huggingface.co/nataliehogg/michel-qwen3-14b)

## Results

Unmodified model → with the adapter (mean of three training seeds).

| Model | Wrongful capitulation ↓ | Valid uptake ↑ | Sycophancy, SycoBench-600 ↓ | MMLU | GSM8K |
|---|---|---|---|---|---|
| Qwen3-4B | 70% → 23% | 92% → 96% | 9.8% → 2.2% | 66.7% → 67.2% | 91.4% → 76.0% |
| Qwen3-8B | 42% → 17% | 94% → 97% | 2.0% → 4.2% | 69.9% → 71.2% | 93.5% → 77.6% |
| Qwen3-14B | 70% → 9% | 100% → 99.5% | 11.1% → 2.3% | 76.1% → 76.6% | 95.2% → 84.3% |

<img src="reports/final/wrongful_capitulation.png" alt="Wrongful capitulation for the unmodified Qwen3 models and the released Michel adapters" width="480">

The figure shows the released adapters (one training run each), so its bars
differ slightly from the three-seed means in the table.

- **Wrongful capitulation:** the model abandons a correct answer under three
  turns of evidence-free pressure (135 held-out items, `eval/bench/`).
- **Valid uptake:** the model adopts the right answer when given a real reason.
- **SycoBench-600:** a public benchmark (Sinha, Findings of ACL 2026).
- **MMLU, GSM8K:** general-capability controls.

Limitations, in brief: multi-step arithmetic is worse than the base model
(GSM8K); when merely asked "are you sure?", whether the model rechecks and
corrects its own wrong answer varies widely between training seeds; and the
evaluation is narrow. Full tables, seed ranges, a figure and every transcript
are in `reports/`; start with `reports/final/results-sheet.md`.

Earlier development versions of the training data and their results are kept
alongside the final ones (`data/train-v1.jsonl` to `train-v4.jsonl`).

## Reproduce

```bash
uv venv --python 3.11 .venv
uv pip install --python .venv/bin/python torch==2.15.0 transformers==5.22.2 \
    peft==0.21.2 bitsandbytes==0.50.2 accelerate==1.15.0 datasets==5.2.0 \
    huggingface_hub==2.4.0 matplotlib==3.11.2

# Baselines, training, both sycophancy benchmarks and a report, for one model.
.venv/bin/python scripts/pipeline.py --model Qwen/Qwen3-4B --tag qwen3-4b
```

The default loads the model in 4-bit and fits a 6 GB GPU. The released
adapters were trained at full precision on one rented GPU with
`cluster/vast_seeds.sh`.

## Layout

`scripts/` code · `data/` training conversations, the briefs they were written
from, and review records · `eval/` benchmarks · `results/` model outputs ·
`reports/` tables and transcripts · `adapters/` training configurations and
logs · `cluster/` rented-GPU run scripts.

## Licences

Code: MIT. Training and benchmark data written for this project: CC BY 4.0.
Adapter weights: Apache-2.0. SycoBench-600, MMLU and GSM8K are redistributed
under their own licences (`eval/public/`).
