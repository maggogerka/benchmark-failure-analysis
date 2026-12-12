import hashlib
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from evaluate import review_sheet
from holdout import draft_manifest, require_approval, validate_lock
from run import METHODS, PILOT_DIAGNOSIS_PROMPT, ROOT, holdout_configuration, main


class HoldoutGateTests(unittest.TestCase):
    def setUp(self):
        self.directory = TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        root = Path(self.directory.name)
        self.dataset = root / "holdout.json"
        self.data = b'{"version":"example","label_version":"labels","cases":[]}'
        self.dataset.write_bytes(self.data)
        self.ggu = root / "mock.gguf"
        self.ggu.write_bytes(b"synthetic model fixture")
        self.model = {"id": "test-model", "key": "test-model",
                      "file_sha256": hashlib.sha256(self.ggu.read_bytes()).hexdigest(),
                      "quantization": None, "loaded_config": {"context_length": 4096, "parallel": 1}}
        self.configuration = holdout_configuration(self.model, "test runtime")
        self.manifest = draft_manifest(self.data, self.configuration)
        self.manifest_path = root / "manifest.json"

    def approve(self):
        self.manifest["status"] = "approved"
        self.manifest["approval"] = {"reviewer": "test reviewer", "lock_sha256": self.manifest["lock_sha256"]}

    def run_rejected(self, reason, runtime="test runtime"):
        self.manifest_path.write_text(json.dumps(self.manifest), encoding="utf-8")
        args = ["run.py", "--dataset", "pilot", "--split", "holdout", "--manifest", str(self.manifest_path),
                "--model", "test-model", "--runtime-version", runtime, "--model-file", str(self.ggu)]
        messages = StringIO()
        with (patch.dict("run.PATHS", {"holdout": self.dataset}), patch("run.validate_split_pair"),
              patch("sys.argv", args), patch("run.local_json") as local_json, redirect_stderr(messages)):
            with self.assertRaises(SystemExit) as result:
                main()
            self.assertEqual(result.exception.code, 2)
            self.assertIn(reason, messages.getvalue())
            local_json.assert_not_called()

    def test_draft_does_not_authorize_model_access(self):
        self.run_rejected("requires an approved manifest")

    def test_approval_is_tied_to_the_lock(self):
        self.approve()
        self.manifest["approval"]["lock_sha256"] = "invalid"
        self.run_rejected("approval does not match the reviewed lock")

    def test_changed_dataset_is_rejected_before_model_access(self):
        self.approve()
        self.dataset.write_bytes(self.data + b"\n")
        self.run_rejected("data or labels do not match the approved hash")

    def test_changed_configuration_is_rejected_before_model_access(self):
        self.approve()
        self.run_rejected("configuration does not match the approved hash", runtime="different runtime")
        self.manifest["configuration"]["prompts"]["diagnosis"] = "edited prompt"
        self.run_rejected("configuration does not match the approved hash")

    def test_wrong_gguf_is_rejected_before_model_access(self):
        self.approve()
        self.ggu.write_bytes(b"different model")
        self.run_rejected("local GGUF does not match the approved model hash")

    def test_exact_approval_passes_and_changed_code_is_rejected(self):
        self.approve()
        require_approval(self.manifest)
        validate_lock(self.manifest, self.data, self.configuration)
        with patch("holdout.code_version", return_value={"run.py": "different"}):
            with self.assertRaisesRegex(ValueError, "runner code does not match"):
                validate_lock(self.manifest, self.data, self.configuration)

    def test_loaded_configuration_drift_prevents_inference(self):
        self.approve()
        self.manifest_path.write_text(json.dumps(self.manifest), encoding="utf-8")
        args = ["run.py", "--dataset", "pilot", "--split", "holdout", "--manifest", str(self.manifest_path),
                "--model", "test-model", "--runtime-version", "test runtime", "--model-file", str(self.ggu)]
        models = {"models": [{"key": "test-model", "loaded_instances": [
            {"id": "test-model", "config": {"context_length": 4096, "parallel": 1, "new_setting": True}}
        ]}]}
        messages = StringIO()
        with (patch.dict("run.PATHS", {"holdout": self.dataset}), patch("run.validate_split_pair"),
              patch("sys.argv", args), patch("run.local_json", return_value=models) as request,
              patch("run.ask_model") as inference, redirect_stderr(messages)):
            with self.assertRaises(SystemExit):
                main()
            self.assertIn("loaded model configuration does not match", messages.getvalue())
            request.assert_called_once_with(1234, "/api/v1/models")
            inference.assert_not_called()

    def test_exact_lock_processes_all_mock_cases_and_preserves_a_prior_record(self):
        root = self.dataset.parent
        public = root / "pilot"
        public.mkdir()
        (public / "manifest-draft.json").write_bytes((ROOT / "pilot" / "manifest-draft.json").read_bytes())
        cases = [{"id": f"mock-{index}"} for index in range(24)]
        payload = {"version": "example", "label_version": "labels", "cases": cases, "sources": {}}
        self.data = json.dumps(payload).encode("utf-8")
        self.dataset.write_bytes(self.data)
        self.manifest = draft_manifest(self.data, self.configuration)
        self.approve()
        self.manifest_path.write_text(json.dumps(self.manifest), encoding="utf-8")
        output = root / "private" / "mock-run.json"
        args = ["run.py", "--dataset", "pilot", "--split", "holdout", "--manifest", str(self.manifest_path),
                "--model", "test-model", "--runtime-version", "test runtime",
                "--model-file", str(self.ggu), "--output", str(output)]
        models = {"models": [{"key": "test-model", "loaded_instances": [
            {"id": "test-model", "config": self.model["loaded_config"]}
        ]}]}
        rows = [{"method": method, "source_id": None, "error": None} for method in METHODS]
        with (patch.dict("run.PATHS", {"holdout": self.dataset}), patch("run.validate_split_pair"),
              patch("run.ROOT", root), patch("sys.argv", args), patch("run.local_json", return_value=models) as request,
              patch("run.run_case", return_value=rows) as run_case, redirect_stdout(StringIO()),
              redirect_stderr(StringIO()) as stderr):
            main()
            self.assertEqual([call.args[0] for call in run_case.call_args_list], cases)
            self.assertTrue(all(call.kwargs == {"pilot": True, "diagnosis_prompt": PILOT_DIAGNOSIS_PROMPT}
                                for call in run_case.call_args_list))
            stored = output.read_bytes()
            self.assertEqual(json.loads(stored)["holdout_lock_sha256"], self.manifest["lock_sha256"])
            with self.assertRaises(SystemExit):
                main()
            self.assertIn("choose a new output file", stderr.getvalue())
            request.assert_called_once_with(1234, "/api/v1/models")
            self.assertEqual(output.read_bytes(), stored)


class HoldoutReviewTests(unittest.TestCase):
    def test_holdout_review_shuffles_full_valid_answers_without_method_names(self):
        data = {"visible": {"task": "Example", "facts": {"v1": "Visible input"}}, "opened_source": None}
        label = {"cause": "incorrect_answer", "oracle": {"reference": "Example reference"}}
        rows = {}
        assessments = {}
        for case_id in ("case-a", "case-b"):
            rows[case_id] = {}
            for index, method in enumerate(METHODS):
                record_id = f"{case_id}-{index}"
                rows[case_id][method] = {
                    "id": record_id, "method": method, "error": None, "diagnosis_input": data,
                    "diagnosis": {"answer": {"cause": "unresolved", "short_reason": "Reference missing"}},
                }
                assessments[record_id] = {"outcome": "unsupported_definitive"}
        sheet = review_sheet(rows, dict.fromkeys(rows, label), assessments, {}, shuffle_seed="test-run")
        self.assertEqual(set(sheet), set(assessments))
        self.assertNotEqual(list(sheet), list(assessments))
        for item in sheet.values():
            self.assertEqual(set(item), {"input", "answer", "label"})
            self.assertEqual(item["input"], data)
            self.assertEqual(item["label"], label)
        self.assertEqual(sheet, review_sheet(rows, dict.fromkeys(rows, label), assessments, {}, shuffle_seed="test-run"))


if __name__ == "__main__":
    unittest.main()
