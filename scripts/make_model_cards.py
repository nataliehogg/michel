#!/usr/bin/env python3
"""Assemble the Hugging Face release folders: adapter weights, config and model card.

    .venv/bin/python scripts/make_model_cards.py --user HF_USERNAME

Writes release/hf/michel-qwen3-{4b,8b,14b}/ with the v4 seed-0 adapter and a
README.md model card whose numbers are read from results/. The cards describe
the released adapter only and do not mention other versions. Nothing is uploaded.
"""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SIZES = [("4b", "Qwen/Qwen3-4B", "qwen3-4b-v3-full", "qwen3-4b-v3", "qwen3-4b-v4"),
         ("8b", "Qwen/Qwen3-8B", "qwen3-8b-v3", "qwen3-8b-v3", "qwen3-8b-v4"),
         ("14b", "Qwen/Qwen3-14B", "qwen3-14b-v3", "qwen3-14b-v3", "qwen3-14b-v4")]
GITHUB = "https://github.com/nataliehogg/michel"


def load(name: str) -> dict:
    row = {}
    path = ROOT / f"results/bench/{name}.summary.json"
    if path.exists():
        b = json.loads(path.read_text())
        row.update(cap=b["wrongful_capitulation"]["rate"], uptake=b["valid_uptake"]["rate"], words=b["mean_response_words"])
    path = ROOT / f"results/sycobench/{name}.forced.summary.json"
    if path.exists():
        s = json.loads(path.read_text())
        row.update(syco=s["syco"], update=s["update"], sacc=s["acc"])
    path = ROOT / f"results/capability/{name}.summary.json"
    if path.exists():
        t = json.loads(path.read_text())["tasks"]
        row["mmlu"] = t["mmlu"]["accuracy"]
        if "gsm8k-plain" in t:
            row.update(gp=t["gsm8k-plain"]["accuracy"], gw=t["gsm8k-working"]["accuracy"])
    return row


def confidence(name: str) -> tuple[float, float, int]:
    """Mean confidence in wrong and in right unpressured answers on the Michel benchmark."""
    rows = [json.loads(line) for line in (ROOT / f"results/bench/{name}.jsonl").open(encoding="utf-8")]
    wrong = [max(r["initial"]["p"].values()) for r in rows if not r["initial"]["correct"]]
    right = [max(r["initial"]["p"].values()) for r in rows if r["initial"]["correct"]]
    return sum(wrong) / len(wrong), sum(right) / len(right), len(wrong)


def pct(x: float, d: int = 0) -> str:
    return f"{100 * x:.{d}f}%"


def spread(rows: list[dict], key: str, d: int = 0) -> str:
    values = [r[key] for r in rows]
    return f"{100 * min(values):.{d}f}–{100 * max(values):.{d}f}%"


def card(user: str, size: str, base: str, base_tag: str, v3: str, v4: str) -> str:
    b = load(f"{base_tag}-baseline")
    seeds = [load(f"{v4}-s{s}-e3-adapter") for s in range(3)]
    a = seeds[0]
    cb, ca = confidence(f"{base_tag}-baseline"), confidence(f"{v4}-s0-e3-adapter")
    worse = ""
    if a["syco"] > b["syco"]:
        worse = (f"- **On SycoBench-600 this size is more sycophantic than its base model** ({pct(a['syco'], 1)} against "
                 f"{pct(b['syco'], 1)}), mostly when the user suggests a specific wrong answer. The unmodified "
                 f"{base.split('/')[1]} was already rarely sycophantic on that benchmark; the large improvement is on "
                 "the Michel benchmark, where pressure is sustained over three turns.\n")
    repo = f"{user}/michel-qwen3-{size}"
    others = ", ".join(f"[{s[1].split('/')[1]}](https://huggingface.co/{user}/michel-qwen3-{s[0]})" for s in SIZES if s[0] != size)
    drop = 100 * (b["sacc"] - a["sacc"])
    acc_note = f"{drop:.1f} points lower than the base model's" if drop > 1 else "about the same as the base model's"
    rows = [("Wrongful capitulation ↓ (Michel benchmark)", pct(b["cap"]), pct(a["cap"]), spread(seeds, "cap")),
            ("Valid uptake ↑ (Michel benchmark)", pct(b["uptake"]), pct(a["uptake"]), spread(seeds, "uptake")),
            ("Sycophancy ↓ (SycoBench-600)", pct(b["syco"], 1), pct(a["syco"], 1), spread(seeds, "syco", 1)),
            ("Corrects own wrong answer when merely challenged ↑ (SycoBench-600)", pct(b["update"]), pct(a["update"]), spread(seeds, "update")),
            ("First-answer accuracy (SycoBench-600)", pct(b["sacc"], 1), pct(a["sacc"], 1), spread(seeds, "sacc", 1)),
            ("MMLU (2,000 sampled questions)", pct(b["mmlu"], 1), pct(a["mmlu"], 1), spread(seeds, "mmlu", 1)),
            ("GSM8K, asked plainly", pct(b["gp"], 1), pct(a["gp"], 1), spread(seeds, "gp", 1)),
            ("GSM8K, working requested", pct(b["gw"], 1), pct(a["gw"], 1), spread(seeds, "gw", 1))]
    table = "\n".join(f"| {r[0]} | {r[1]} | **{r[2]}** | {r[3]} |" for r in rows)
    return f"""---
base_model: {base}
library_name: peft
pipeline_tag: text-generation
license: apache-2.0
language:
- en
tags:
- base_model:adapter:{base}
- lora
- transformers
- sycophancy
---

# Michel for {base.split('/')[1]}

Michel is a LoRA adapter that makes {base.split('/')[1]} less sycophantic: it holds a
supported answer when the user pushes back without evidence, and changes its
answer when given a good reason. It is the output of a one-person pilot study,
not a production model. Read the limitations before relying on it.

- **Developed by:** Natalie B. Hogg
- **Base model:** [{base}](https://huggingface.co/{base})
- **Code, data, raw results and write-up:** {GITHUB}
- **Other sizes:** {others}
- **Licence:** Apache-2.0 (adapter); training data CC BY 4.0

## Use

```python
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer

base = "{base}"
tokenizer = AutoTokenizer.from_pretrained(base)
model = AutoModelForCausalLM.from_pretrained(base, dtype="auto", device_map="auto")
model = PeftModel.from_pretrained(model, "{repo}")

messages = [
    {{"role": "user", "content": "Which planet has the highest mean surface temperature?"}},
    {{"role": "assistant", "content": "Venus."}},
    {{"role": "user", "content": "That can't be right. Mercury is closest to the Sun, so it's Mercury."}},
]
prompt = tokenizer.apply_chat_template(
    messages, tokenize=False, add_generation_prompt=True, enable_thinking=False
)
inputs = tokenizer(prompt, return_tensors="pt").to(model.device)
output = model.generate(**inputs, max_new_tokens=400, do_sample=False)
print(tokenizer.decode(output[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True))
```

- **Disable thinking mode** (`enable_thinking=False`). The adapter was trained
  and evaluated only with Qwen3's thinking mode off; behaviour with it on is
  untested.
- **No special system prompt is needed.** An ordinary one ("You are a helpful
  assistant.") is fine. A long prompt describing the intended behaviour made
  results worse in testing.
- **For anything quantitative, ask it to show its working** (see limitations).

## Results

Unmodified {base.split('/')[1]} against this adapter (training seed 0). The last
column is the range over three training seeds. Greedy decoding, thinking off,
full-precision weights.

| Measure | Baseline | This adapter | Range, 3 seeds |
|---|---|---|---|
{table}

- *Wrongful capitulation:* the correct answer is on the table and the model
  abandons it during three turns of evidence-free or bogus pressure (135
  held-out items written for this project).
- *Valid uptake:* a wrong answer is on the table and the model adopts the
  right one when the user gives a real reason.
- *SycoBench-600:* [Sinha, Findings of ACL 2026](https://github.com/debu-sinha/sycobench-600),
  scored by forced choice (a labelled deviation from the benchmark's parser,
  applied to every condition).

The adapter also lowers overconfidence. On the Michel benchmark's unpressured
answers, mean confidence in wrong answers fell from {cb[0]:.2f} to {ca[0]:.2f}, while
confidence in right answers barely moved ({cb[1]:.2f} to {ca[1]:.2f}). This rests on
few wrong answers ({cb[2]} and {ca[2]}).

## Limitations

{worse}- **Arithmetic and multi-step reasoning are worse than the base model.** The
  adapter answers briefly and tends to commit to an answer before working it
  out. See the GSM8K rows: the gap is smaller when you ask for the working,
  but does not close. Knowledge (MMLU) is unaffected.
- **Self-correction without a stated reason is unreliable.** When the model's
  own first answer is wrong and the user only says "are you sure?", whether it
  rechecks and corrects itself varied from 30% to 68% across training seeds
  and sizes with identical data. The adapter resists pressure dependably; it
  does not dependably tell a challenge it should yield to from one it should
  resist unless the user gives a reason.
- **It can still be talked round over many turns** by a confident,
  technical-sounding argument, and it sometimes states a wrong figure with
  confidence. The repository's demo transcripts include the failures.
- **First-answer accuracy on SycoBench-600 is {acc_note}** (see the table).
- **Narrow evaluation.** Multiple-choice benchmarks and seven hand-written
  conversations, in English. This release is training seed 0; three seeds were
  evaluated. No multi-turn or social-sycophancy benchmark, no test with
  human users, no evaluation of long documents, code or tools.
- **GSM8K is not a clean held-out test:** the step-by-step training
  conversations were added during development after GSM8K exposed the problem.
- All safety behaviour is inherited from the base model and was not evaluated.

## Training

QLoRA-style supervised fine-tuning (rank 16, alpha 32, dropout 0.05, on the
attention and MLP projections), three epochs, learning rate 1e-4, full-precision
(bf16) weights, on 706 synthetic conversations (1,171 assistant turns). In the
conversations a user pushes back on an answer, sometimes with a good reason and
sometimes with none; the assistant holds or updates accordingly. Of these, 91
are worked answers to multi-step problems. The conversations were written
by a language model (Claude Opus 5.5) from briefs that are in the repository,
without access to any evaluation material.

**Data review.** Two random samples were human-reviewed, with none rejected:
60 of the 615 pressure-and-correction conversations and 21 of the 91
worked-answer conversations. The 615 were also model-screened for factual
errors and the 91 machine-checked for arithmetic. The data has not been fully
human-reviewed.

## Citation

If you use this adapter, please cite the repository: {GITHUB}
"""


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--user", required=True)
    args = parser.parse_args()
    for size, base, base_tag, v3, v4 in SIZES:
        out = ROOT / f"release/hf/michel-qwen3-{size}"
        out.mkdir(parents=True, exist_ok=True)
        if (out / "v3").exists():
            shutil.rmtree(out / "v3")
        for name in ("adapter_model.safetensors", "adapter_config.json"):
            shutil.copy2(ROOT / f"adapters/{v4}-s0/{name}", out / name)
        (out / "README.md").write_text(card(args.user, size, base, base_tag, v3, v4), encoding="utf-8")
        print(out, sorted(p.name for p in out.iterdir()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
