import unittest
from copy import deepcopy
from unittest.mock import patch

from evaluate import summarize
from pilot import coverage, fixed_pilot_source, load_pilot, validate_split, validate_split_pair
from run import METHODS, PILOT_DIAGNOSIS_PROMPT, SELECT_PROMPT, main, run_case


DEV = load_pilot("dev")
CASES = {case["id"]: case for case in DEV["cases"]}


class PilotTests(unittest.TestCase):
    def test_bad_fact_id_and_colliding_card_id_are_rejected(self):
        broken = deepcopy(DEV)
        broken["labels"]["d04"]["sufficient_fact_sets"][0][0] = "unknown"
        with self.assertRaisesRegex(ValueError, "unknown fact IDs"):
            validate_split(broken, "dev")
        broken = deepcopy(DEV)
        broken["cases"][0]["cards"]["report"]["v1"] = "Conflicting fact"
        with self.assertRaisesRegex(ValueError, "colliding fact IDs"):
            validate_split(broken, "dev")

    def test_family_overlap_rejected_and_two_card_cases_check_budget(self):
        shared_family = {"version": DEV["version"], "label_version": DEV["label_version"],
                         "cases": [{"id": "test", "family": CASES["d01"]["family"]}]}
        with self.assertRaisesRegex(ValueError, "share a case family"):
            validate_split_pair(DEV, shared_family)
        for case_id in ("d04", "d11"):
            label = DEV["labels"][case_id]
            self.assertEqual(label["minimum_cards"], 2)
            self.assertFalse(any(coverage(CASES[case_id], label).values()))
        broken = deepcopy(DEV)
        broken["labels"]["d04"]["minimum_cards"] = 1
        with self.assertRaisesRegex(ValueError, "card budget differs"):
            validate_split(broken, "dev")

    def test_pilot_fixed_rule_priorities_and_default(self):
        for case_id, expected in (("d01", "grader"), ("d03", "report"), ("d09", "runner")):
            data = {"visible": CASES[case_id]["visible"], "sources": DEV["sources"]}
            self.assertEqual(fixed_pilot_source(data), expected)
        data = {"visible": {"facts": {"a": "[harness] Last stage: value comparison",
                                      "b": "[harness] Last stage: schema validation",
                                      "c": "[harness] Last stage: dispatch"}}, "sources": DEV["sources"]}
        self.assertEqual(fixed_pilot_source(data), "runner")
        del data["visible"]["facts"]["c"]
        self.assertEqual(fixed_pilot_source(data), "grader")

    def test_visible_only_is_neither_a_card_selection_win_nor_an_opportunity(self):
        rows = {}
        for case_id, source in (("d05", "grader"), ("d04", "report"), ("d07", "runner")):
            rows[case_id] = {}
            for method in METHODS:
                # Selection is measurable even when the subsequent diagnosis call fails.
                rows[case_id][method] = {
                    "id": f"{case_id}/{method}", "source_id": None if method == METHODS[0] else source,
                    "diagnosis": None, "selector": None, "error": "transport_error", "selection_seconds": 0,
                }
        method = summarize(rows, DEV["labels"], CASES, {})["methods"]["Fixed rule"]
        self.assertEqual(method["can_select_sufficient_source"], 1)
        self.assertEqual(method["selected_sufficient_source"], 1)
        self.assertEqual(method["technical_error"], 3)

    def test_pilot_uses_one_diagnosis_prompt_and_hides_gold_from_the_selector(self):
        requests = []

        def fake_model(prompt, data, fields):
            requests.append((prompt, data))
            if prompt == SELECT_PROMPT:
                return {"answer": {"source_id": "report"}, "error": None}
            return {"answer": {"cause": "unresolved", "evidence_ids": [],
                               "short_reason": "Missing reference."}, "error": None}

        case = CASES["d03"]
        rows = run_case(case, DEV["sources"], fake_model, pilot=True,
                        diagnosis_prompt=PILOT_DIAGNOSIS_PROMPT)
        self.assertEqual([row["source_id"] for row in rows], [None, "report", "report"])
        self.assertEqual(requests[2], (SELECT_PROMPT, {"visible": case["visible"], "sources": DEV["sources"]}))
        self.assertTrue(all(requests[i][0] == PILOT_DIAGNOSIS_PROMPT for i in (0, 1, 3)))

    @patch("run.local_json")
    @patch("sys.argv", ["run.py", "--dataset", "pilot", "--split", "holdout",
                        "--model", "unused", "--runtime-version", "unused"])
    def test_holdout_gate_precedes_model_access(self, local_json):
        with self.assertRaises(SystemExit) as result:
            main()
        self.assertEqual(result.exception.code, 2)
        local_json.assert_not_called()


if __name__ == "__main__":
    unittest.main()
