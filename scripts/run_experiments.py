"""Compare zero-shot and structured prompting on the SAME six paper abstracts.

Requires OPENAI_API_KEY (or an OpenAI-compatible provider via --base-url).
No actual model responses are created in --dry-run mode.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone

from common import (
    PAIRS, ROOT, STRATEGIES, SYSTEM_PROMPT, load_input,
    make_prompt, read_json, sha256_text, validate_model_output,
)


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Assignment 1 prompting experiment")
    parser.add_argument("--model", default=os.environ.get("OPENAI_MODEL", "gpt-4o-mini"), help="OpenAI or compatible chat model")
    parser.add_argument("--base-url", default=os.environ.get("OPENAI_BASE_URL"), help="Optional compatible API endpoint")
    parser.add_argument("--pair", choices=PAIRS, help="Run only one pair (for debugging)")
    parser.add_argument("--strategy", choices=STRATEGIES, help="Run only one prompt strategy")
    parser.add_argument("--force", action="store_true", help="Overwrite previously saved outputs")
    parser.add_argument("--dry-run", action="store_true", help="Check inputs and previews; do NOT call an LLM")
    args = parser.parse_args()

    if not args.dry_run and not os.getenv("OPENAI_API_KEY"):
        parser.error("Set OPENAI_API_KEY in your terminal, or use --dry-run first. Never commit your API key.")

    client = None
    if not args.dry_run:
        from openai import OpenAI
        client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"), base_url=args.base_url)
    sources = read_json(ROOT / "papers" / "sources.json")
    pairs = (args.pair,) if args.pair else PAIRS
    strategies = (args.strategy,) if args.strategy else STRATEGIES
    new_manifest = []
    for pair in pairs:
        # Read both abstracts ONCE and reuse the exact same strings for both strategies.
        text_a = load_input(pair, "paper_a")
        text_b = load_input(pair, "paper_b")
        title_a = sources[pair]["paper_a"]["title"]
        title_b = sources[pair]["paper_b"]["title"]
        for strategy in strategies:
            prompt = make_prompt(strategy, title_a, title_b, text_a, text_b)
            dest = ROOT / "outputs" / strategy / f"{pair}.json"
            if dest.exists() and not args.force:
                print(f"[SKIP] {dest.relative_to(ROOT)} exists (use --force to rerun)")
                continue
            if args.dry_run:
                print(f"[DRY RUN] {pair} / {strategy}, {len(prompt.split())} prompt words, "
                      f"A={len(text_a.split())} words, B={len(text_b.split())} words")
                continue
            try:
                result = client.chat.completions.create(
                    model=args.model,
                    messages=[
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": prompt},
                    ],
                    response_format={
                        "type": "json_schema",
                        "json_schema": {
                            "name": "scientific_conflict",
                            "strict": True,
                            "schema": {
                                "type": "object",
                                "properties": {
                                    "conflicting_claim": {"type": "string"},
                                    "conflict_type": {
                                        "type": "string",
                                        "enum": [
                                            "contradictory_results",
                                            "methodological_disagreement",
                                            "replication_failure",
                                            "definition_scope_mismatch",
                                            "effect_size_disagreement",
                                            "outdated_information",
                                        ],
                                    },
                                    "explanation": {"type": "string"},
                                },
                                "required": [
                                    "conflicting_claim",
                                    "conflict_type",
                                    "explanation",
                                ],
                                "additionalProperties": False,
                            },
                        },
                    },
                    temperature=0,
                )
                message = result.choices[0].message.content
                if message is None:
                    raise RuntimeError("Model returned no text")
                payload = validate_model_output(json.loads(message))
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
                item = {
                    "pair_id": pair,
                    "strategy": strategy,
                    "model": args.model,
                    "time_utc": datetime.now(timezone.utc).isoformat(),
                    "source_a": sources[pair]["paper_a"]["abstract_url"],
                    "source_b": sources[pair]["paper_b"]["abstract_url"],
                    "sha256_input_a": sha256_text(text_a),
                    "sha256_input_b": sha256_text(text_b),
                    "sha256_prompt": sha256_text(prompt),
                    "output_path": str(dest.relative_to(ROOT)),
                }
                new_manifest.append(item)
                print(f"[OK] {pair} / {strategy} -> {dest.relative_to(ROOT)}")
            except Exception as exc:
                print(f"[FAILED] {pair} / {strategy}: {exc}", file=sys.stderr)
                print("No output was fabricated. Verify your provider, model, quota and response format.", file=sys.stderr)
                return 1
    if new_manifest:
        manifest_path = ROOT / "outputs" / "run_manifest.json"
        existing = read_json(manifest_path) if manifest_path.exists() else []
        # Replace prior entries for these combinations to reflect latest saved outputs.
        updated = {(x["pair_id"], x["strategy"]): x for x in existing}
        updated.update({(x["pair_id"], x["strategy"]): x for x in new_manifest})
        manifest_path.write_text(json.dumps(list(updated.values()), indent=2) + "\n", encoding="utf-8")
        print(f"Saved {len(new_manifest)} actual model outputs. Review outputs/ for errors.")
    elif args.dry_run:
        print("\nDry run complete. No API calls were made; no outputs were invented.")
    else:
        print("No new outputs (all existed). Use --force to run again.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
