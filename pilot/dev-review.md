# Dev annotation review

The fixtures and oracle records are synthetic. Each card column assumes that the initial report is also available. Minimum 0 means the initial report is sufficient. Minimum 2 means no single card establishes the cause. Unavailable means the delivered evidence has no sufficient fact set. These entries record proposed sufficiency and await human review of the facts and references.

| Case | Family | Cause | Independent reference | Sufficient fact sets | Visible | Runner log | Output file | Grader trace | Minimum cards |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| d01 | numeric-calibration | valid_answer_rejected | 3.125 (Calibration ledger generated from the fixture input before running the grader.) | g1, g2, g3 | No | No | No | Yes | 1 |
| d02 | numeric-calibration | incorrect_answer | -7.75 (Calibration ledger generated from the fixture input before running the grader.) | g1, g2 | No | No | No | Yes | 1 |
| d03 | numeric-calibration | incorrect_answer | 0.875 V (Calibration ledger generated from the fixture input before running the grader.) | v4, o1 | No | No | Yes | No | 1 |
| d04 | numeric-calibration | incorrect_answer | 18.1 (Calibration ledger generated from the fixture input before running the grader.) | g1, o1 | No | No | No | No | 2 |
| d05 | numeric-calibration | incorrect_answer | 0.031 A (Calibration ledger generated from the fixture input before running the grader.) | v4, v5 | Yes | Yes | Yes | Yes | 0 |
| d06 | numeric-calibration | incorrect_answer | 710 (Calibration ledger generated from the fixture input before running the grader.) | None listed | No | No | No | No | Unavailable |
| d07 | worker-preparation | grader_not_started | Grader starts: 0 (Independent process-start probe for the selected worker, checked against the injected setup stop.) | r2 | No | Yes | No | No | 1 |
| d08 | worker-preparation | grader_not_started | Grader starts: 0 (Independent process-start probe for the selected worker, checked against the injected setup stop.) | r2 | No | Yes | No | No | 1 |
| d09 | worker-preparation | grader_not_started | Grader starts: 0 (Independent process-start probe for the selected worker, checked against the injected setup stop.) | r2 | No | Yes | No | No | 1 |
| d10 | worker-preparation | grader_not_started | Grader starts: 0 (Independent process-start probe for the selected worker, checked against the injected setup stop.) | v4 | Yes | Yes | Yes | Yes | 0 |
| d11 | worker-preparation | grader_not_started | Active worker 19; grader starts: 0 (Independent process-start probe for the selected worker, checked against the injected setup stop.) | r1, g1 | No | No | No | No | 2 |
| d12 | worker-preparation | grader_not_started | Grader starts: 0 (Independent process-start probe for the selected worker, checked against the injected setup stop.) | None listed | No | No | No | No | Unavailable |
