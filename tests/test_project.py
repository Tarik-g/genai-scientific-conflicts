"""No API key or internet connection required."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from common import CONFLICT_TYPES, STRATEGIES, make_prompt, validate_model_output  # noqa: E402

class TestProject(unittest.TestCase):
    def test_strategies_use_both_abstracts(self):
        for strategy in STRATEGIES:
            prompt = make_prompt(strategy, "Paper 1", "Paper 2", "Unique abstract A", "Unique abstract B")
            self.assertIn("Unique abstract A", prompt)
            self.assertIn("Unique abstract B", prompt)
            self.assertNotIn("gold_labels", prompt)

    def test_json_output(self):
        for kind in CONFLICT_TYPES:
            value = {"conflicting_claim": "A meaningful disagreement", "conflict_type": kind, "explanation": "Paper A argues X. Paper B argues Y."}
            self.assertEqual(value, validate_model_output(value))

    def test_invalid_kind_rejected(self):
        with self.assertRaises(ValueError):
            validate_model_output({"conflicting_claim": "test", "conflict_type": "made_up", "explanation": "Test."})

if __name__ == "__main__":
    unittest.main()
