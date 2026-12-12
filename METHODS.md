# Methods

## Cases and evidence

The four smoke cases check the pipeline and supply the recorded comparisons in the walkthrough. The synthetic pilot has 12 dev cases across numeric calibration and worker preparation. Holdout has 24 cases across manifest schema, unordered collections, evaluator dispatch, and input revision binding. Each family belongs to one split. Pilot cases exclude the smoke cases and the illustrative drafts.

Each case has an initial report, a Runner log, an Output file, and a Grader trace. An independent reference establishes the true cause, and the annotation lists minimal sufficient sets of facts. Some cases are resolvable from the report alone. Others require two cards or remain unresolved even with all cards. The open dev data and annotation table show the format. [Dev data](pilot/dev.json) · [Dev annotations](pilot/dev-review.md)

## Conditions

- **No extra evidence** receives the initial report.
- **Fixed rule** sees the report and source descriptions. The pilot checks setup or dispatch first and selects Runner log. Value or collection comparison selects Grader trace. Artifact or schema validation selects Output file. The fallback is Runner log. The smoke rule retains its original setup and value-comparison mapping.
- **Context-based selection** asks Qwen to choose one source from the same report and descriptions. Both selectors have a budget of one card. All three conditions use the same diagnosis prompt within a run.

The selector receives descriptions without card contents. The diagnostician receives the initial report and any opened card with its fact IDs. The prompts and request settings are public. The dev v2 prompt emphasizes explicit lifecycle evidence and distinguishes missing trace fields from runtime failure causes. [Runner and prompts](run.py) · [Public dev configuration](pilot/manifest-draft.json)

## Scoring and review

The primary score is supported correct diagnoses over assigned cases, including technical errors in the denominator. A correct diagnosis needs a sufficient cited fact set and a supported explanation. Card selection is scored only when the initial report is insufficient and at least one card completes a sufficient set. For `unresolved`, the decision to abstain and support for its explanation are scored separately. The evaluator reports technical errors, per-family and paired results, and selector and diagnosis costs.

Holdout review covers the case annotations before inference and the model explanations after inference. The explanation sheet shows the actual diagnosis input, answer, and reference in a shuffled order with opaque response IDs. Method labels are restored only during scoring. The private manifest locks the dataset bytes, code, rule, prompts, and model settings before inference.

## Limits

Dev cases informed the pilot rule and diagnosis prompt revision, so the scores are development results. The synthetic families cover only the included failure mechanisms. The one-card budget deliberately leaves some failures unresolved. Smoke and dev records give the observed inputs, responses, costs, and prior scores. [Smoke s01](docs/smoke-s01.json) · [Smoke s02–s04](docs/smoke-s02-s04.json) · [Dev report](pilot/dev-report.md)
