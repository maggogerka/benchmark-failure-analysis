import unittest

from evaluate import assess
from run import ROOT, build_diagnosis_input, read_json


LABELS = read_json(ROOT / "labels.json")
CASES = {case["id"]: case for case in read_json(ROOT / "cases.json")["cases"]}


def row(case_id, source_id, cause, citations=()):
    return {
        "id": "test-record", "error": None,
        "diagnosis_input": build_diagnosis_input(CASES[case_id], source_id),
        "diagnosis": {"answer": {"cause": cause, "evidence_ids": citations}},
    }


class EvaluateTests(unittest.TestCase):
    def test_correct_label_alone_does_not_count(self):
        record = row("s01", "report", "valid_answer_rejected", ["o1"])
        result = assess(record, LABELS["s01"], {})
        self.assertTrue(result["cause_correct"])
        self.assertFalse(result["evidence_sufficient"])
        self.assertEqual(result["outcome"], "unsupported_definitive")

    def test_sufficient_citations_still_require_a_reason_review(self):
        record = row("s01", "grader", "valid_answer_rejected", ["g1", "g2", "g3"])
        for review, expected in (
            ({}, "needs_reason_review"),
            ({"test-record": False}, "unsupported_definitive"),
            ({"test-record": True}, "supported_correct"),
        ):
            self.assertEqual(assess(record, LABELS["s01"], review)["outcome"], expected)

    def test_abstention_uses_the_opened_evidence(self):
        for case, source, expected in (
            ("s03", "grader", "justified_abstention"),
            ("s03", "runner", "unnecessary_abstention"),
            ("s04", "grader", "justified_abstention"),
        ):
            result = assess(row(case, source, "unresolved"), LABELS[case], {})
            self.assertEqual(result["outcome"], expected)
            self.assertEqual(result["abstention"]["appropriate"], expected == "justified_abstention")
            self.assertIsNone(result["abstention"]["explanation_supported"])

    def test_s04_abstentions_are_appropriate_but_explanations_are_unsupported(self):
        saved = read_json(ROOT / "docs" / "smoke-s02-s04.json")
        reviews = read_json(ROOT / "docs" / "smoke-abstention-reviews.json")
        for record in saved["cases"]["s04"][1:]:
            with self.subTest(method=record["method"]):
                self.assertIn("failed because", record["diagnosis"]["answer"]["short_reason"])
                result = assess(record, LABELS["s04"], reviews)
                self.assertEqual(result["outcome"], "justified_abstention")
                self.assertEqual(result["abstention"], {
                    "appropriate": True,
                    "explanation_supported": False,
                })

    def test_technical_error_is_not_abstention(self):
        record = {"error": "invalid_json", "diagnosis": None}
        self.assertEqual(assess(record, LABELS["s01"], {})["outcome"], "technical_error")


if __name__ == "__main__":
    unittest.main()
