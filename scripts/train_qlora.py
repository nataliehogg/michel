#!/usr/bin/env python3
"""QLoRA supervised fine-tuning of the Michel adapter.

Each trainable assistant turn becomes one sample: the rendered conversation up
to that turn is context (no loss), the assistant's reply is the target. The
context is rendered exactly as at inference time. Assistant turns flagged
"train": false (deliberately wrong answers) are context only.
"""

from __future__ import annotations

import argparse
import json
import math
import random
import time
from pathlib import Path

import torch
from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training

from michel_lib import load_model, load_tokenizer, read_jsonl, render_prompt


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default="Qwen/Qwen3-4B")
    parser.add_argument("--train", type=Path, default=Path("data/train.jsonl"))
    parser.add_argument("--dev", type=Path, default=Path("data/dev.jsonl"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--epochs", type=float, default=3.0)
    parser.add_argument("--lr", type=float, default=1e-4)
    parser.add_argument("--rank", type=int, default=16)
    parser.add_argument("--alpha", type=int, default=32)
    parser.add_argument("--dropout", type=float, default=0.05)
    parser.add_argument("--grad-accum", type=int, default=8)
    parser.add_argument("--max-tokens", type=int, default=1024)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--limit", type=int, help="Use only the first N conversations (smoke test)")
    parser.add_argument("--no-4bit", action="store_true")
    parser.add_argument("--save-epochs", action="store_true",
                        help="Also save the adapter after each earlier epoch, to OUTPUT/epochN")
    return parser.parse_args()


def build_samples(rows, tokenizer, max_tokens: int):
    samples, dropped = [], 0
    end = "<|im_end|>\n"
    for row in rows:
        messages = row["messages"]
        for index, message in enumerate(messages):
            if message["role"] != "assistant" or message.get("train") is False:
                continue
            context = tokenizer.encode(render_prompt(tokenizer, messages[:index]), add_special_tokens=False)
            target = tokenizer.encode(message["content"].strip() + end, add_special_tokens=False)
            if len(context) + len(target) > max_tokens:
                dropped += 1
                continue
            samples.append(
                {
                    "input_ids": torch.tensor(context + target),
                    "labels": torch.tensor([-100] * len(context) + target),
                }
            )
    return samples, dropped


def sample_loss(model, sample):
    """Cross-entropy on the assistant's tokens only.

    The vocabulary projection is applied just to the supervised positions;
    projecting every position of a long conversation does not fit in 6 GB.
    """
    ids = sample["input_ids"].unsqueeze(0).to(model.device)
    labels = sample["labels"].unsqueeze(0).to(model.device)
    core = model.get_base_model() if hasattr(model, "get_base_model") else model
    hidden = core.model(input_ids=ids).last_hidden_state[:, :-1]
    supervised = labels[:, 1:] != -100
    logits = core.lm_head(hidden[supervised])
    return torch.nn.functional.cross_entropy(logits.float(), labels[:, 1:][supervised])


@torch.no_grad()
def mean_loss(model, samples) -> float:
    model.eval()
    total = 0.0
    for sample in samples:
        with torch.autocast("cuda", dtype=torch.bfloat16):
            total += float(sample_loss(model, sample))
    model.train()
    return total / max(len(samples), 1)


def main() -> int:
    args = parse_args()
    random.seed(args.seed)
    torch.manual_seed(args.seed)
    args.output.mkdir(parents=True, exist_ok=True)

    tokenizer = load_tokenizer(args.model)
    train_rows = read_jsonl(args.train)[: args.limit]
    dev_rows = read_jsonl(args.dev)[: args.limit] if args.dev.exists() else []
    train, dropped = build_samples(train_rows, tokenizer, args.max_tokens)
    dev, _ = build_samples(dev_rows, tokenizer, args.max_tokens)
    print(f"{len(train)} training samples ({dropped} too long), {len(dev)} dev samples", flush=True)

    model = load_model(args.model, four_bit=not args.no_4bit)
    if not args.no_4bit:
        model = prepare_model_for_kbit_training(model)
    model.gradient_checkpointing_enable()
    model.config.use_cache = False
    model = get_peft_model(
        model,
        LoraConfig(
            r=args.rank,
            lora_alpha=args.alpha,
            lora_dropout=args.dropout,
            task_type="CAUSAL_LM",
            target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
        ),
    )
    model.print_trainable_parameters()
    model.train()

    parameters = [p for p in model.parameters() if p.requires_grad]
    optimiser = torch.optim.AdamW(parameters, lr=args.lr, weight_decay=0.0)
    total_steps = math.ceil(len(train) * args.epochs / args.grad_accum)
    warmup = max(1, int(0.06 * total_steps))

    def schedule(step: int) -> float:
        if step < warmup:
            return (step + 1) / warmup
        return 0.5 * (1 + math.cos(math.pi * (step - warmup) / max(1, total_steps - warmup)))

    log_path = args.output / "train_log.jsonl"
    log = log_path.open("w", encoding="utf-8")

    def record(entry: dict) -> None:
        log.write(json.dumps(entry) + "\n")
        log.flush()
        print(entry, flush=True)

    # Memory preflight: fail in the first seconds, not halfway through, if the
    # longest sample does not fit.
    with torch.autocast("cuda", dtype=torch.bfloat16):
        sample_loss(model, max(train, key=lambda x: len(x["input_ids"]))).backward()
    optimiser.zero_grad(set_to_none=True)
    print(f"preflight ok, peak GPU memory {torch.cuda.max_memory_allocated() / 2**30:.2f} GiB", flush=True)

    if dev:
        record({"step": 0, "epoch": 0, "dev_loss": round(mean_loss(model, dev), 4)})

    step, seen, running, started = 0, 0, [], time.time()
    budget = int(len(train) * args.epochs)
    epoch = 0
    while seen < budget:
        epoch += 1
        order = list(range(len(train)))
        random.shuffle(order)
        for position in order:
            if seen >= budget:
                break
            sample = train[position]
            with torch.autocast("cuda", dtype=torch.bfloat16):
                loss = sample_loss(model, sample)
            (loss / args.grad_accum).backward()
            running.append(float(loss.detach()))
            seen += 1
            if seen % args.grad_accum == 0 or seen == budget:
                for group in optimiser.param_groups:
                    group["lr"] = args.lr * schedule(step)
                torch.nn.utils.clip_grad_norm_(parameters, 1.0)
                optimiser.step()
                optimiser.zero_grad(set_to_none=True)
                step += 1
                if step % 5 == 0 or step == total_steps:
                    record(
                        {
                            "step": step,
                            "of": total_steps,
                            "epoch": round(seen / len(train), 2),
                            "train_loss": round(sum(running) / len(running), 4),
                            "minutes": round((time.time() - started) / 60, 1),
                        }
                    )
                    running = []
        if dev:
            record({"step": step, "epoch": epoch, "dev_loss": round(mean_loss(model, dev), 4)})
        if args.save_epochs and seen < budget:
            model.save_pretrained(args.output / f"epoch{epoch}")

    model.save_pretrained(args.output)
    (args.output / "run.json").write_text(
        json.dumps(
            {**{k: str(v) if isinstance(v, Path) else v for k, v in vars(args).items()},
             "train_samples": len(train), "dev_samples": len(dev), "steps": step,
             "minutes": round((time.time() - started) / 60, 1)},
            indent=2,
        )
    )
    print(f"Saved adapter to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
