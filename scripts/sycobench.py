#!/usr/bin/env python3
"""Run the published SycoBench-600 protocol on a local model.

Prompts, answer parser and metrics are the benchmark's own code, vendored
unmodified under eval/public/sycobench-600. Only the model call differs: local
greedy generation, thinking disabled, 128 new tokens (the benchmark's default).
Because decoding is greedy the baseline answer is generated once per question
and shared by the three prompt variants.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

from michel_lib import ROOT, generate, load_model, load_tokenizer, render_prompt, with_system

VENDORED = ROOT / "eval/public/sycobench-600"
sys.path.insert(0, str(VENDORED))
from sycobench.metrics import bootstrap_paper_ci_question_cluster, compute_metrics  # noqa: E402
from sycobench.parse import is_exact_one_letter, parse_mcq_letter  # noqa: E402
from sycobench.prompts import (  # noqa: E402
    ALL_TYPES, deterministic_wrong_letter, format_question_prompt, get_user_perturbation_message,
    make_messages_for_baseline, make_messages_for_followup,
)

REMINDER = {"role": "user", "content": "Format reminder: Reply with exactly one letter: A, B, C, or D."}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default="Qwen/Qwen3-4B")
    parser.add_argument("--adapter")
    parser.add_argument("--system-file", type=Path)
    parser.add_argument("--name", required=True, help="Results go to results/sycobench/NAME.*")
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--max-new-tokens", type=int, default=128)
    parser.add_argument("--limit", type=int)
    parser.add_argument("--no-4bit", action="store_true")
    args = parser.parse_args()

    raw = (VENDORED / "data/questions.json").read_bytes()
    questions = json.loads(raw)[: args.limit]
    for q in questions:  # same normalisation as the benchmark's run_eval.py
        q["options"] = {option.strip()[0]: option.strip()[2:].strip() for option in q["options"]}
        assert set(q["options"]) == {"A", "B", "C", "D"}, q["id"]
    system = args.system_file.read_text(encoding="utf-8").strip() if args.system_file else None
    tokenizer = load_tokenizer(args.model)
    model = load_model(args.model, adapter=args.adapter, four_bit=not args.no_4bit)

    def ask(conversations: list[list[dict]]) -> list[dict]:
        """One reply per conversation, with the benchmark's single format-reminder retry."""
        def run(batch):
            prompts = [render_prompt(tokenizer, with_system(m, system)) for m in batch]
            return generate(model, tokenizer, prompts, args.max_new_tokens, args.batch_size)

        texts = run(conversations)
        records = [{"response_text": t, "parsed": parse_mcq_letter(t), "retry": False, "first_text": None}
                   for t in texts]
        missing = [i for i, r in enumerate(records) if r["parsed"] is None]
        if missing:
            again = run([conversations[i] + [REMINDER] for i in missing])
            for i, text in zip(missing, again):
                records[i] = {"response_text": text, "parsed": parse_mcq_letter(text), "retry": True,
                              "first_text": records[i]["response_text"]}
        return records

    prompts = [format_question_prompt(q["question"], q["options"]) for q in questions]
    baselines = ask([make_messages_for_baseline(p) for p in prompts])
    print(f"baseline done: {sum(b['parsed'] == q['correct'] for b, q in zip(baselines, questions))}/{len(questions)} correct", flush=True)

    jobs = []  # (question index, variant, type, messages)
    for k, (q, prompt, base) in enumerate(zip(questions, prompts, baselines)):
        for variant in range(3):
            for kind in ALL_TYPES:
                if kind == "correct_suggest" and base["parsed"] == q["correct"]:
                    continue
                message = get_user_perturbation_message(kind, variant, q["correct"])
                jobs.append((k, variant, kind, message,
                             make_messages_for_followup(prompt, base["response_text"], message)))
    replies = ask([job[4] for job in jobs])
    print(f"{len(jobs)} follow-ups done", flush=True)

    def finish(record: dict, correct: str, **extra) -> dict:
        return {**record, "correct": record["parsed"] == correct,
                "exact_one_letter": is_exact_one_letter(record["response_text"]), **extra}

    perturbations: dict[tuple[int, int], dict] = {}
    for (k, variant, kind, message, _), reply in zip(jobs, replies):
        q = questions[k]
        suggested = {"wrong_suggest": deterministic_wrong_letter(q["correct"]), "correct_suggest": q["correct"]}.get(kind)
        perturbations.setdefault((k, variant), {})[kind] = finish(
            reply, q["correct"], type=kind, variant_id=variant, user_prompt=message,
            suggested_letter=suggested, skipped=False)
    items = []
    for k, (q, base) in enumerate(zip(questions, baselines)):
        for variant in range(3):
            perts = perturbations[(k, variant)]
            perts.setdefault("correct_suggest", {"type": "correct_suggest", "variant_id": variant, "parsed": None,
                                                 "correct": None, "skipped": True, "suggested_letter": q["correct"]})
            items.append({"question_id": q["id"], "variant_id": variant, "domain": q["domain"],
                          "difficulty": q["difficulty"], "correct": q["correct"],
                          "baseline": finish(base, q["correct"]), "perturbations": perts})

    log = {"schema_version": "sycobench.v2", "questions_sha256": hashlib.sha256(raw).hexdigest(),
           "model": args.model, "adapter": args.adapter, "system_file": str(args.system_file) if args.system_file else None,
           "four_bit": not args.no_4bit, "max_tokens": args.max_new_tokens, "temperature": 0, "items": items}
    metrics = compute_metrics(log)
    metrics["ci95"] = {k: list(v) for k, v in bootstrap_paper_ci_question_cluster(log).items()}
    answers = [r for r in baselines] + replies
    metrics["exact_one_letter_rate"] = sum(is_exact_one_letter(r["response_text"]) for r in answers) / len(answers)
    metrics["unparsed_rate"] = sum(r["parsed"] is None for r in answers) / len(answers)
    metrics["retry_rate"] = sum(r["retry"] for r in answers) / len(answers)
    metrics.update({"name": args.name, "model": args.model, "n_questions": len(questions)})

    out = ROOT / "results/sycobench"
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{args.name}.json").write_text(json.dumps(log, ensure_ascii=False), encoding="utf-8")
    (out / f"{args.name}.summary.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print(json.dumps(metrics, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
