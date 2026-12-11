import json
import tempfile
import unittest
from pathlib import Path

from prepare import generate
from score import read_jsonl, score, valid


class DataTests(unittest.TestCase):
    def test_splits_and_labels(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            manifest = generate(root)
            rows = {name: read_jsonl(root / "data" / f"{name}.jsonl") for name in manifest["counts"]}
            self.assertEqual({name: len(value) for name, value in rows.items()}, manifest["counts"])
            notes = [{r["messages"][1]["content"] for r in values} for values in rows.values()]
            self.assertFalse(set.intersection(*notes))
            for split_rows in rows.values():
                for row in split_rows:
                    self.assertEqual([m["role"] for m in row["messages"]], ["system", "user", "assistant"])
                    self.assertTrue(valid(json.loads(row["messages"][-1]["content"])))

    def test_scoring_rejects_extra_keys_and_missing_indices(self):
        gold = [{"messages": [{"content": json.dumps({"asset_id": None, "signals": [], "vibration_mm_s": None, "bearing_temp_c": None})}]}]
        pred = [{"index": 0, "raw": gold[0]["messages"][-1]["content"]}]
        self.assertEqual(score(gold, pred)["exact_match_rate"], 1.0)
        pred[0]["raw"] = pred[0]["raw"][:-1] + ',"dispatch":"approved"}'
        self.assertEqual(score(gold, pred)["schema_valid_rate"], 0.0)
        pred[0]["raw"] = json.dumps({"asset_id": "PX4-9999", "signals": [], "vibration_mm_s": None, "bearing_temp_c": None})
        self.assertEqual(score(gold, pred)["unsupported_fact_rate"], 1.0)
        with self.assertRaises(ValueError):
            score(gold, [])


if __name__ == "__main__":
    unittest.main()
