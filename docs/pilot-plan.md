# Pilot dataset plan

This plan is a draft for review. The examples below illustrate the annotation format and are outside the pilot. The four recorded smoke cases remain a separate check of the pipeline.

## Families and split

Start with six synthetic cases per family, for 12 dev cases and 24 holdout cases. A family shares a failure mechanism and fixture template. Keep all variants, including cases with identical visible inputs, in the same split. The holdout should include at least two cases with no sufficient single card and examples where each of the three sources is sufficient. Include at least one visible-only control.

| Split | Family | Visible clues | Where sufficient evidence can appear | Ground truth |
| --- | --- | --- | --- | --- |
| Dev | Numeric calibration | Artifact saved and value-comparison stage reported | Grader trace can tie the comparison to an independent calibration record. Removing that record can leave every card insufficient. | The fixture's calibration value and a check of the instrumented grader against the task's numeric-format rule. |
| Dev | Worker preparation | Setup-stage status and artifact existence | Runner log can record an abort before the grader starts. | The controlled setup stop and an independent launch event captured by the fixture. |
| Holdout | Manifest schema | Validation stage and required manifest keys in the task | The output file can establish which required keys the submission omitted. | The original artifact checked against the task's schema by an independent validator. |
| Holdout | Unordered collection checks | A collection comparison ran. The task specifies set equality. | Grader trace can expose the order-sensitive assertion, the submitted sequence, and the independent reference set. | A set-equality oracle and the fixture's recorded comparator result. |
| Holdout | Dispatch to an evaluator | Dispatch-stage marker or generic failure banner | Runner log can show that the scheduler skipped invocation. In a visible-only variant, an explicit launch marker in the initial report can suffice. | The dispatch ledger and an independent invocation probe. |
| Holdout | Input revision binding | The task depends on an input revision. The initial report withholds the selected revision. | A runner binding record and an independent per-revision reference quoted in the grader trace can jointly establish the cause. Either card alone can be insufficient. | The recorded revision assignment and the oracle for that revision, stored outside the model input. |

Use the dev families to check the annotation rubric and fixture construction. Holdout fixtures should use distinct templates and fresh artifact contents. Give the selector only initial facts and neutral source descriptions. Keep labels, hidden oracle records, and fixture seeds outside model prompts. Reserve the actual holdout fixtures for evaluation.

## Example annotations

Each label records the true cause and the minimal sufficient sets of fact IDs. Judge sufficiency using the initial facts plus the selected card. A set spanning two cards can support a reference diagnosis in review while remaining inaccessible within the one-card budget.

| Draft example | Visible input | Card facts | Cause and sufficient fact sets |
| --- | --- | --- | --- |
| Manifest missing a required key | `v1` requires `name` and `version`. `v2` says the saved manifest reached schema validation and was rejected. | Output `o1` contains only `{"name":"demo"}`. Runner records a generic nonzero exit. Grader records schema rejection without the payload. | `incorrect_answer`, `[["v1","v2","o1"]]`. An independent schema validator confirms the missing key. |
| Valid set rejected by sequence equality | `v1` says the expected result is a set and order is immaterial. `v2` reports a collection comparison failure. | Grader `g1` quotes the independently computed set `{red, blue}`. `g2` records submitted sequence `[blue, red]`. `g3` records sequence equality against `[red, blue]` as the failed assertion. The output file contains only the submitted sequence. | `valid_answer_rejected`, `[["v1","g1","g2","g3"]]`. The independent set oracle accepts the submission. |
| Evaluator invocation skipped | The latest visible event is a dispatch attempt. | Runner `r1` says dispatch found no matching executor and never invoked the grader. The other cards contain a saved artifact and an empty trace. | `grader_not_started`, `[["r1"]]`. The invocation probe and dispatch ledger confirm the skipped call. For a visible-only variant, move the authoritative invocation status into `v3` and annotate `[["v3"]]`. |
| Selected revision has a different expected route | The task requires the route ID for the selected input revision. The initial report gives no revision ID. | Runner `r1` records revision `B`. Output `o1` says `east`. Grader `g1` quotes the independent mapping `A → east, B → west`, and `g2` records the compared submission `east`. The trace omits the revision. | `incorrect_answer`, `[["r1","g1","g2"],["r1","g1","o1"]]`. The fixture assigned revision B and the oracle returns `west`. Every single-card input warrants abstention. |

Also draft a missing-reference variant in which the independent mapping appears in none of the cards. Retain the oracle in the ground-truth record and use an empty sufficient-set list. For explanations, the omitted mapping supports uncertainty about the diagnosis. A claim that the omission itself caused the grader to fail requires separate evidence.

## Before running holdout

1. Confirm the families and case counts. For each fixture, record its visible facts, all card facts, reference cause, independent oracle evidence, and minimal sufficient fact sets. Check each label against the visible-only input and each of the three one-card inputs before recording any model response.
2. Freeze the fixture split, labels, prompts, model and settings, metric definitions, and the fixed rule in a versioned manifest before opening holdout results. Keep the current fixed rule from `c5295ce`. It chooses Runner log for the explicit setup marker, Grader trace for the explicit value-comparison marker, and Runner log otherwise. Run dev checks first. Resolve review disagreements before freezing holdout labels.
3. Keep the one-card budget for both selectors and the same diagnostician and settings for all three methods. Report supported correct diagnoses over all assigned cases, including technical errors in the denominator. Report source sufficiency, both abstention measures, technical errors, and time and tokens separately. Show paired results by family and overall. Use method-blind explanation review.

Review decisions still open are the scenario and split definitions, the proposed counts, the sufficient fact sets, and who will verify the holdout labels. Record these decisions before running the pilot.
