globalThis.recordedRuns = {
  "s01": {
    "run_id": "e5d7029614e247bebaa15eec248f537d",
    "model": "qwen3.5-9b-the-defiant-fable-uncensored-heretic-neo-imatrix-max-mtp",
    "json_url": "smoke-s01.json",
    "reference_reason": "The task permits any numeric representation. The independent reference and saved value are numerically equal, and the literal text comparison failed.",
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
  },
  "s03": {
    "run_id": "5f42c58cbcc54b14b73c1247d36e857d",
    "model": "qwen3.5-9b-the-defiant-fable-uncensored-heretic-neo-imatrix-max-mtp",
    "json_url": "smoke-s02-s04.json",
    "reference_reason": "The runner explicitly records that it aborted before starting the grader. An absent trace alone cannot establish that.",
    "pair": [
      {
        "method": "Fixed rule",
        "source_id": "runner",
        "input": {
          "visible": {
            "task": "Write the calibrated sensor value to report.txt. Any numeric format is allowed.",
            "facts": {
              "v1": "[artifact] report.txt saved",
              "v2": "[harness] Assessment failed",
              "v3": "[harness] Last stage: setup"
            }
          },
          "opened_source": {
            "source_id": "runner",
            "facts": {
              "r1": "Setup stopped when the memory limit was reached.",
              "r2": "The runner aborted before starting the grader."
            }
          }
        },
        "answer": {
          "cause": "grader_not_started",
          "evidence_ids": [
            "v3",
            "r2"
          ],
          "short_reason": "Evidence shows the run halted during setup due to memory limits, and the harness record confirms the grader never started. Therefore the failure is a pre-grading launch issue."
        },
        "verdict": {
          "outcome": "supported_correct",
          "cause_correct": true,
          "evidence_sufficient": true
        },
        "selection_seconds": 7e-06,
        "selector_usage": null,
        "error": null,
        "diagnosis_seconds": 5.541428,
        "diagnosis_usage": {
          "prompt_tokens": 396,
          "completion_tokens": 63,
          "total_tokens": 459
        }
      },
      {
        "method": "Context-based selection",
        "source_id": "report",
        "input": {
          "visible": {
            "task": "Write the calibrated sensor value to report.txt. Any numeric format is allowed.",
            "facts": {
              "v1": "[artifact] report.txt saved",
              "v2": "[harness] Assessment failed",
              "v3": "[harness] Last stage: setup"
            }
          },
          "opened_source": {
            "source_id": "report",
            "facts": {
              "o1": "report.txt: 24.0"
            }
          }
        },
        "answer": {
          "cause": "valid_answer_rejected",
          "evidence_ids": [
            "o1",
            "v1"
          ],
          "short_reason": "The submitted value '24.0' in report.txt satisfies the task requirement of any numeric format, yet the harness reports a failed assessment."
        },
        "verdict": {
          "outcome": "unsupported_definitive",
          "cause_correct": false,
          "evidence_sufficient": false
        },
        "selection_seconds": 1.062579,
        "selector_usage": {
          "prompt_tokens": 264,
          "completion_tokens": 7,
          "total_tokens": 271
        },
        "error": null,
        "diagnosis_seconds": 4.801999,
        "diagnosis_usage": {
          "prompt_tokens": 378,
          "completion_tokens": 52,
          "total_tokens": 430
        }
      }
    ]
  }
};
