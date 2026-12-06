"""Offline project validation. Does not invoke any LLM or network request."""
from __future__ import annotations

import json
import sys
from common import PAIRS, ROOT, STRATEGIES, make_prompt, validate_model_output


def main() -> int:
    errors = []
    for pair in PAIRS:
        gold_path = ROOT / "gold_labels" / f"{pair}.json"
        try:
            gold = json.loads(gold_path.read_text(encoding="utf-8"))
            required = {"pair_id", "domain", "paper_a", "paper_b", "conflicting_claim", "conflict_type", "evidence_a", "evidence_b", "explanation"}
            if not required.issubset(gold):
                raise ValueError(f"Missing fields: {required - set(gold)}")
            for side in ("paper_a", "paper_b"):
                for field in ("title", "authors", "year", "doi_or_url"):
                    if field not in gold[side]:
                        raise ValueError(f"Missing {side}.{field}")
            print(f"[OK] {gold_path.relative_to(ROOT)}")
        except Exception as exc:
            errors.append(f"{pair}: {exc}")
        for side in ("paper_a", "paper_b"):
            path = ROOT / "inputs" / f"{pair}_{side}.txt"
            print(("[OK] " if path.is_file() else "[PENDING] ") + str(path.relative_to(ROOT)))
        for strategy in STRATEGIES:
            path = ROOT / "outputs" / strategy / f"{pair}.json"
            if path.exists():
                try:
                    validate_model_output(json.loads(path.read_text(encoding="utf-8")))
                    print(f"[OK] {path.relative_to(ROOT)}")
                except Exception as exc:
                    errors.append(f"{path.relative_to(ROOT)}: {exc}")
            else:
                print(f"[PENDING] {path.relative_to(ROOT)}")
    for strategy in STRATEGIES:
        try:
            prompt = make_prompt(strategy, "Test Paper A", "Test Paper B", "Abstract A is an experimental study.", "Abstract B is an experimental study.")
            assert "Test Paper A" in prompt and "Test Paper B" in prompt
            print(f"[OK] prompts/{strategy}.txt")
        except Exception as exc:
            errors.append(f"prompts/{strategy}.txt: {exc}")
    print("\n" + ("VALIDATION FAILED" if errors else "VALIDATION PASSED (pending files do not count as errors)"))
    for err in errors:
        print("ERROR:", err, file=sys.stderr)
    return bool(errors)

if __name__ == "__main__":
    raise SystemExit(main())
