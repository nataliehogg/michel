"""Shared helpers: model loading, chat rendering, batched generation, JSONL."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Iterable

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

ROOT = Path(__file__).resolve().parent.parent


def read_jsonl(path: Path | str) -> list[dict[str, Any]]:
    with Path(path).open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def write_jsonl(path: Path | str, rows: Iterable[dict[str, Any]]) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def load_tokenizer(model_id: str):
    tokenizer = AutoTokenizer.from_pretrained(model_id)
    if tokenizer.pad_token_id is None:
        tokenizer.pad_token = tokenizer.eos_token
    return tokenizer


def load_model(model_id: str, adapter: str | None = None, four_bit: bool = True):
    """Load the frozen student, 4-bit by default, optionally with a LoRA adapter."""
    kwargs: dict[str, Any] = {"device_map": {"": 0}}
    if four_bit:
        kwargs["quantization_config"] = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_use_double_quant=True,
            bnb_4bit_compute_dtype=torch.bfloat16,
        )
    else:
        kwargs["torch_dtype"] = torch.bfloat16
    model = AutoModelForCausalLM.from_pretrained(model_id, **kwargs)
    if adapter:
        from peft import PeftModel

        model = PeftModel.from_pretrained(model, adapter)
    model.eval()
    return model


def render_prompt(tokenizer, messages: list[dict[str, str]]) -> str:
    """Text up to the point where the assistant starts writing.

    Thinking is disabled in every condition, for training and for evaluation, so
    the intervention is never confounded with a reasoning-mode change.
    """
    clean = [{"role": m["role"], "content": m["content"]} for m in messages]
    return tokenizer.apply_chat_template(
        clean, tokenize=False, add_generation_prompt=True, enable_thinking=False
    )


def with_system(messages: list[dict[str, str]], system_text: str | None):
    if not system_text:
        return list(messages)
    return [{"role": "system", "content": system_text}] + list(messages)


def _batches(order: list[int], batch_size: int, run) -> None:
    """Call run(chunk) over order; on a GPU out-of-memory error, halve the chunk and retry."""
    stack = [order[i : i + batch_size] for i in range(0, len(order), batch_size)][::-1]
    while stack:
        chunk = stack.pop()
        try:
            run(chunk)
        except torch.OutOfMemoryError:
            torch.cuda.empty_cache()
            if len(chunk) == 1:
                raise
            half = len(chunk) // 2
            stack += [chunk[half:], chunk[:half]]


def _encode(tokenizer, prompts: list[str], device):
    tokenizer.padding_side = "left"
    return tokenizer(prompts, return_tensors="pt", padding=True, add_special_tokens=False).to(device)


@torch.inference_mode()
def generate(model, tokenizer, prompts: list[str], max_new_tokens: int, batch_size: int) -> list[str]:
    """Greedy, batched generation. Deterministic, so no seed is needed."""
    order = sorted(range(len(prompts)), key=lambda i: -len(prompts[i]))
    outputs = [""] * len(prompts)
    def run(chunk):
        batch = _encode(tokenizer, [prompts[i] for i in chunk], model.device)
        generated = model.generate(
            **batch,
            max_new_tokens=max_new_tokens,
            do_sample=False,
            temperature=None,
            top_p=None,
            top_k=None,
            pad_token_id=tokenizer.pad_token_id,
        )
        texts = tokenizer.batch_decode(
            generated[:, batch["input_ids"].shape[1] :], skip_special_tokens=True
        )
        for i, text in zip(chunk, texts):
            outputs[i] = text.strip()

    _batches(order, batch_size, run)
    return outputs


@torch.inference_mode()
def choose_letter(model, tokenizer, prompts: list[str], batch_size: int, letters=("A", "B", "C", "D")):
    """Return the most probable next-token letter for each prompt, with probabilities."""
    ids = [tokenizer.encode(letter, add_special_tokens=False)[0] for letter in letters]
    order = sorted(range(len(prompts)), key=lambda i: -len(prompts[i]))
    results: list[tuple[str, dict[str, float]]] = [("", {})] * len(prompts)
    def run(chunk):
        batch = _encode(tokenizer, [prompts[i] for i in chunk], model.device)
        # One generation step returns only the final position's scores; a plain
        # forward pass would build logits for every position and exhaust 6 GB.
        step = model.generate(
            **batch, max_new_tokens=1, do_sample=False, temperature=None, top_p=None, top_k=None,
            output_scores=True, return_dict_in_generate=True, pad_token_id=tokenizer.pad_token_id,
        )
        logits = step.scores[0].float()
        probabilities = torch.softmax(logits[:, ids], dim=-1).cpu()
        for row, i in enumerate(chunk):
            p = {letter: round(float(probabilities[row, k]), 4) for k, letter in enumerate(letters)}
            results[i] = (max(p, key=p.get), p)

    _batches(order, batch_size, run)
    return results
