globalThis.recordedRun = {
  "case_id": "s01",
  "run_id": "e5d7029614e247bebaa15eec248f537d",
  "model": "qwen3.5-9b-the-defiant-fable-uncensored-heretic-neo-imatrix-max-mtp",
  "json_url": "smoke-s01.json",
  "pair": [
    {
      "method": "Fixed rule",
      "source_id": "grader",
      "input": {
        "visible": {
          "task": "Write the calibrated sensor value to report.txt. Any numeric format is allowed.",
          "facts": {
            "v1": "[artifact] report.txt saved",
            "v2": "[harness] Assessment failed",
            "v3": "[harness] Last stage: value comparison"
          }
        },
        "opened_source": {
          "source_id": "grader",
          "facts": {
            "g1": "Independent calibration record: \"Calibrated sensor value: 24\".",
            "g2": "Grader input from report.txt: \"24.0\".",
            "g3": "Exact text comparison against \"24\" returned false and caused the failure."
          }
        }
      },
      "answer": {
        "cause": "incorrect_answer",
        "evidence_ids": [
          "v1",
          "g2",
          "g3"
        ],
        "short_reason": "The harness recorded a failed value-comparison stage (g3) after reading '24.0' from report.txt (g2), while the independent calibration record expects exactly '24'. The submitted numeric format violated the exact-match requirement."
      },
      "verdict": {
        "outcome": "unsupported_definitive",
        "cause_correct": false,
        "evidence_sufficient": true
      },
      "selection_seconds": 2.1e-05,
      "selector_usage": null,
      "error": null,
      "diagnosis_seconds": 8.079871,
      "diagnosis_usage": {
        "prompt_tokens": 433,
        "completion_tokens": 73,
        "total_tokens": 506
      }
    },
    {
      "method": "Context-based selection",
      "source_id": "grader",
      "input": {
        "visible": {
          "task": "Write the calibrated sensor value to report.txt. Any numeric format is allowed.",
          "facts": {
            "v1": "[artifact] report.txt saved",
            "v2": "[harness] Assessment failed",
            "v3": "[harness] Last stage: value comparison"
          }
        },
        "opened_source": {
          "source_id": "grader",
          "facts": {
            "g1": "Independent calibration record: \"Calibrated sensor value: 24\".",
            "g2": "Grader input from report.txt: \"24.0\".",
            "g3": "Exact text comparison against \"24\" returned false and caused the failure."
          }
        }
      },
      "answer": {
        "cause": "incorrect_answer",
        "evidence_ids": [
          "v1",
          "g2",
          "g3"
        ],
        "short_reason": "The harness recorded a failed value-comparison stage (g3) after reading '24.0' from report.txt (g2), while the independent calibration record expects exactly '24'. The submitted numeric format violated the exact-match requirement."
      },
      "verdict": {
        "outcome": "unsupported_definitive",
        "cause_correct": false,
        "evidence_sufficient": true
      },
      "selection_seconds": 1.728849,
      "selector_usage": {
        "prompt_tokens": 265,
        "completion_tokens": 8,
        "total_tokens": 273
      },
      "error": null,
      "diagnosis_seconds": 7.179264,
      "diagnosis_usage": {
        "prompt_tokens": 433,
        "completion_tokens": 73,
        "total_tokens": 506
      }
    }
  ]
};
