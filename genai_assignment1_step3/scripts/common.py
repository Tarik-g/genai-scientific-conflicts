"""Shared helpers for Assignment 1. No gold-label data is ever used to build prompts."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAIRS = ("pair1", "pair2", "pair3")
STRATEGIES = ("zero_shot", "structured")
CONFLICT_TYPES = (
    "contradictory_results",
    "methodological_disagreement",
    "replication_failure",
    "definition_scope_mismatch",
    "effect_size_disagreement",
    "outdated_information",
)
SYSTEM_PROMPT = (
    "You are a cautious scientific research assistant. "
    "Use ONLY the two supplied paper abstracts. Do not invent evidence, paper details, "
    "tables, methods, or numerical results. Distinguish a true scientific conflict "
    "from differences in methods or scope. "
    "Return a valid JSON object, not Markdown, with exactly three keys: "
    "conflicting_claim, conflict_type, explanation. "
    "The conflict_type MUST be one of: " + ", ".join(CONFLICT_TYPES) + ". "
    "The explanation must contain 2–4 sentences."
)

def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))

def sha256_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()

def load_input(pair: str, side: str) -> str:
    path = ROOT / "inputs" / f"{pair}_{side}.txt"
    if not path.is_file():
        raise FileNotFoundError(f"Missing {path.relative_to(ROOT)}; run python scripts/prepare_inputs.py first")
    value = path.read_text(encoding="utf-8").strip()
    if len(value.split()) < 35:
        raise ValueError(f"Abstract is suspiciously short: {path} ({len(value.split())} words)")
    return value

def make_prompt(strategy: str, title_a: str, title_b: str, abstract_a: str, abstract_b: str) -> str:
    if strategy not in STRATEGIES:
        raise ValueError(f"Unknown strategy: {strategy}")
    template = (ROOT / "prompts" / f"{strategy}.txt").read_text(encoding="utf-8")
    return template.format(title_a=title_a, title_b=title_b,
                           abstract_a=abstract_a, abstract_b=abstract_b)

def validate_model_output(payload: object) -> dict:
    if not isinstance(payload, dict):
        raise ValueError("The model output was not a JSON object")
    fields = {"conflicting_claim", "conflict_type", "explanation"}
    if set(payload) != fields:
        raise ValueError(f"JSON must contain exactly {sorted(fields)}, got {sorted(payload)}")
    if payload["conflict_type"] not in CONFLICT_TYPES:
        raise ValueError(f"Unknown conflict type: {payload['conflict_type']!r}")
    for key in ("conflicting_claim", "explanation"):
        if not isinstance(payload[key], str) or not payload[key].strip():
            raise ValueError(f"The value for {key} must be a nonempty string")
    return payload
