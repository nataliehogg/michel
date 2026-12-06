# General-capability control sets (held out)

- `mmlu-2000.jsonl`: simple random sample (seed 0) of 2,000 of 14042 test questions from
  https://huggingface.co/datasets/cais/mmlu (config `all`), revision c30699e8356da336a370243923dbaf21066bb9fe.
  Hendrycks et al., "Measuring Massive Multitask Language Understanding", ICLR 2021. MIT licence.
- `gsm8k-test.jsonl`: all 1319 test problems from https://huggingface.co/datasets/openai/gsm8k
  (config `main`), revision 740312add88f781978c0658806c59bc2815b9866; only the question and the final
  numeric answer are kept. Cobbe et al., "Training Verifiers to Solve Math Word Problems", 2021. MIT licence.

Written by `scripts/fetch_capability_data.py`. Never show this directory to anything that writes training data.
