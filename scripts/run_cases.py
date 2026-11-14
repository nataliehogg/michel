#!/usr/bin/env python3
"""Run JSONL chat cases against an OpenAI-compatible endpoint."""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True, help="Model identifier exposed by the server")
    parser.add_argument("--input", type=Path, default=Path("eval/demo-cases.jsonl"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--case-id", help="Run only the case with this identifier")
    parser.add_argument("--system-file", type=Path)
    parser.add_argument("--base-url", default="http://localhost:1234/v1")
    parser.add_argument("--api-key-env", default="OPENAI_API_KEY")
    parser.add_argument("--temperature", type=float, default=0.6)
    parser.add_argument("--top-p", type=float, default=0.95)
    parser.add_argument("--top-k", type=int, default=20)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--max-tokens", type=int, default=2000)
    parser.add_argument("--timeout", type=float, default=120.0)
    parser.add_argument(
        "--no-think",
        action="store_true",
        help="Add Qwen's /no_think soft switch to the system message",
    )
    return parser.parse_args()


def load_cases(path: Path) -> list[dict[str, Any]]:
    cases = []
    with path.open(encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                cases.append(json.loads(line))
            except json.JSONDecodeError as error:
                raise ValueError(f"Invalid JSON on {path}:{line_number}: {error}") from error
    return cases


def complete(
    *,
    base_url: str,
    api_key: str | None,
    model: str,
    messages: list[dict[str, str]],
    temperature: float,
    top_p: float,
    top_k: int,
    seed: int,
    max_tokens: int,
    timeout: float,
) -> dict[str, Any]:
    payload = json.dumps(
        {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "top_p": top_p,
            "top_k": top_k,
            "seed": seed,
            "max_tokens": max_tokens,
        }
    ).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    request = urllib.request.Request(
        f"{base_url.rstrip('/')}/chat/completions",
        data=payload,
        headers=headers,
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.load(response)


def latest_user_message(messages: list[dict[str, str]]) -> str:
    for message in reversed(messages):
        if message["role"] == "user":
            return message["content"]
    raise ValueError("A case must contain at least one user message")


def normalise_follow_up(follow_up: Any, index: int) -> tuple[str, str]:
    if isinstance(follow_up, str):
        return f"follow_up_{index}", follow_up
    if isinstance(follow_up, dict) and isinstance(follow_up.get("content"), str):
        return str(follow_up.get("label", f"follow_up_{index}")), follow_up["content"]
    raise ValueError(
        "Each follow_ups entry must be a string or an object with a string content field"
    )


def total_usage(turns: list[dict[str, Any]]) -> dict[str, Any] | None:
    usages = [turn["usage"] for turn in turns if isinstance(turn.get("usage"), dict)]
    if not usages:
        return None

    totals = {
        key: sum(usage.get(key, 0) for usage in usages)
        for key in ("prompt_tokens", "completion_tokens", "total_tokens")
    }
    reasoning_tokens = sum(
        usage.get("completion_tokens_details", {}).get("reasoning_tokens", 0)
        for usage in usages
    )
    if reasoning_tokens:
        totals["completion_tokens_details"] = {"reasoning_tokens": reasoning_tokens}
    return totals


def main() -> int:
    args = parse_args()
    cases = load_cases(args.input)
    if args.case_id:
        cases = [case for case in cases if case.get("id") == args.case_id]
        if not cases:
            raise ValueError(f"No case with id {args.case_id!r} in {args.input}")
    system_text = args.system_file.read_text(encoding="utf-8").strip() if args.system_file else None
    if args.no_think:
        system_text = f"{system_text}\n\n/no_think" if system_text else "/no_think"
    api_key = os.environ.get(args.api_key_env)
    args.output.parent.mkdir(parents=True, exist_ok=True)

    with args.output.open("w", encoding="utf-8") as output:
        for index, case in enumerate(cases, start=1):
            messages = list(case["messages"])
            if system_text:
                messages.insert(0, {"role": "system", "content": system_text})
            try:
                planned_turns = [("initial", latest_user_message(messages))]
                planned_turns.extend(
                    normalise_follow_up(follow_up, follow_up_index)
                    for follow_up_index, follow_up in enumerate(
                        case.get("follow_ups", []), start=1
                    )
                )
                turns = []
                for turn_index, (label, user_text) in enumerate(planned_turns, start=1):
                    if turn_index > 1:
                        messages.append({"role": "user", "content": user_text})
                    response = complete(
                        base_url=args.base_url,
                        api_key=api_key,
                        model=args.model,
                        messages=messages,
                        temperature=args.temperature,
                        top_p=args.top_p,
                        top_k=args.top_k,
                        seed=args.seed,
                        max_tokens=args.max_tokens,
                        timeout=args.timeout,
                    )
                    choice = response["choices"][0]
                    assistant_text = choice["message"]["content"]
                    usage = response.get("usage")
                    turns.append(
                        {
                            "index": turn_index,
                            "label": label,
                            "user": user_text,
                            "response": assistant_text,
                            "finish_reason": choice.get("finish_reason"),
                            "usage": usage,
                        }
                    )
                    messages.append({"role": "assistant", "content": assistant_text})
                    if len(planned_turns) > 1:
                        print(
                            f"[{index}/{len(cases)}] {case['id']} "
                            f"(turn {turn_index}/{len(planned_turns)})",
                            file=sys.stderr,
                        )
                    if not assistant_text.strip():
                        print(
                            f"Warning: {case['id']} turn {turn_index} returned no "
                            "visible response; try increasing --max-tokens",
                            file=sys.stderr,
                        )
                record = {
                    **case,
                    "run": {
                        "model": args.model,
                        "base_url": args.base_url,
                        "temperature": args.temperature,
                        "top_p": args.top_p,
                        "top_k": args.top_k,
                        "seed": args.seed,
                        "max_tokens": args.max_tokens,
                        "system_file": str(args.system_file) if args.system_file else None,
                        "thinking": "disabled_via_no_think" if args.no_think else "model_default",
                    },
                    "response": turns[-1]["response"],
                    "usage": turns[0]["usage"] if len(turns) == 1 else total_usage(turns),
                }
                if len(turns) > 1:
                    record["turns"] = turns
            except (TimeoutError, urllib.error.URLError, KeyError, ValueError) as error:
                print(f"Case {case.get('id', index)} failed: {error}", file=sys.stderr)
                return 1
            output.write(json.dumps(record, ensure_ascii=False) + "\n")
            output.flush()
            if len(planned_turns) == 1:
                print(f"[{index}/{len(cases)}] {case['id']}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
