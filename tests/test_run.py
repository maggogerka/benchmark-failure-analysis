import json
import unittest
from unittest.mock import patch

from run import METHODS, ROOT, ask_model, diagnose, fixed_source, run_case


DATASET = json.loads((ROOT / "cases.json").read_text(encoding="utf-8"))
CASES = {case["id"]: case for case in DATASET["cases"]}


class RunTests(unittest.TestCase):
    def test_fixed_rule_order_and_visible_twins(self):
        first, second = CASES["s01"], CASES["s02"]
        self.assertEqual(first["visible"], second["visible"])
        self.assertNotEqual(first["cards"], second["cards"])
        self.assertEqual(fixed_source(first["visible"]), fixed_source(second["visible"]))
        self.assertEqual(fixed_source(CASES["s03"]["visible"]), "runner")
        self.assertEqual(fixed_source({"facts": {}}), "runner")
        self.assertEqual(fixed_source({"facts": {"a": "[harness] Last stage: value comparison",
                                                "b": "[harness] Last stage: setup"}}), "runner")

    def test_actual_request_inputs_respect_budget(self):
        requests = []

        def fake_model(prompt, data, fields):
            requests.append((prompt, data, fields))
            if "source_id" in fields:
                return {"answer": {"source_id": "report"}, "error": None}
            return {"answer": {"cause": "unresolved", "evidence_ids": [],
                               "short_reason": "Missing reference."}, "error": None}

        case = CASES["s01"]
        records = run_case(case, DATASET["sources"], fake_model)
        self.assertEqual([row["source_id"] for row in records], [None, "grader", "report"])
        self.assertEqual(len(requests), 4)
        self.assertEqual(requests[2][1], {"visible": case["visible"], "sources": DATASET["sources"]})
        diagnosis_calls = [requests[index] for index in (0, 1, 3)]
        self.assertEqual(len({prompt for prompt, _, _ in diagnosis_calls}), 1)
        for (_, data, _), source in zip(diagnosis_calls, (None, "grader", "report")):
            expected = None if source is None else {"source_id": source, "facts": case["cards"][source]}
            self.assertEqual(data, {"visible": case["visible"], "opened_source": expected})
            for method in METHODS:
                self.assertNotIn(method, json.dumps(data))

    def test_invalid_source_stops_diagnosis(self):
        def fake_model(prompt, data, fields):
            if "source_id" in fields:
                return {"answer": {"source_id": ["unknown"]}, "error": None}
            return {"answer": {"cause": "unresolved", "evidence_ids": [],
                               "short_reason": "Missing reference."}, "error": None}

        record = run_case(CASES["s01"], DATASET["sources"], fake_model)[2]
        self.assertEqual(record["error"], "invalid_source")
        self.assertIsNone(record["diagnosis"])

    def test_unresolved_and_invalid_citations_are_distinct(self):
        data = {"visible": CASES["s01"]["visible"], "opened_source": None}
        answer = {"cause": "unresolved", "evidence_ids": [], "short_reason": "No reference."}

        def fake_model(*args):
            return {"answer": answer, "error": None}

        self.assertIsNone(diagnose(data, fake_model)["error"])
        answer["evidence_ids"] = ["g1"]
        self.assertEqual(diagnose(data, fake_model)["error"], "invalid_diagnosis")

    @patch("run.local_json")
    def test_bad_json_survives_as_technical_error(self, local_json):
        local_json.return_value = {
            "model_instance_id": "fixture",
            "output": [{"type": "message", "content": "not JSON"}],
            "stats": {"input_tokens": 5, "total_output_tokens": 5},
        }
        call = ask_model(1234, "fixture", "prompt", {}, {})
        self.assertEqual(call["error"], "invalid_json")
        self.assertEqual(call["raw_response"], "not JSON")
        self.assertEqual(call["usage"]["total_tokens"], 10)


if __name__ == "__main__":
    unittest.main()
