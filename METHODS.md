# Methods

## Cases and evidence

The four smoke cases check the pipeline and supply the recorded comparisons in the walkthrough. The synthetic pilot has 12 dev cases across numeric calibration and worker preparation. Holdout has 24 cases across manifest schema, unordered collections, evaluator dispatch, and input revision binding. Each family belongs to one split. Pilot cases exclude the smoke cases and the illustrative drafts.

Each case has an initial report, a Runner log, an Output file, and a Grader trace. An independent reference establishes the true cause, and the annotation lists minimal sufficient sets of facts. The audit paper's verifier already looks for missing evidence. This pilot compares ways to choose a single source for the diagnosis of one failed run. [Benchmarks as Software, §4](https://arxiv.org/html/2611.08417v1#S4) · [Appendix A.1](https://arxiv.org/html/2611.08417v1#A1.SS1) · [Dev data](pilot/dev.json) · [Dev annotations](pilot/dev-review.md)

## Conditions

- **No extra evidence** receives the initial report.
- **Fixed rule** sees the report and source descriptions. The pilot checks setup or dispatch first and selects Runner log. Value or collection comparison selects Grader trace. Artifact or schema validation selects Output file. The fallback is Runner log. The smoke rule retains its original setup and value-comparison mapping.
- **Context-based selection** asks Qwen to choose one source from the same report and descriptions. Both selectors have a budget of one card. All three conditions use the same diagnosis prompt within a run.

The selector sees the report and source descriptions. The diagnostician receives the report and any opened card with its fact IDs. The v2 prompt used for holdout emphasizes direct evidence about whether grading started and treats missing trace fields as gaps in observation. [Runner and prompts](run.py) · [Dev configuration](pilot/manifest-draft.json)

The holdout used the local model `qwen3.5-9b-the-defiant-fable-uncensored-heretic-neo-imatrix-max-mtp` in Q4_K_S GGUF quantization. It ran in LM Studio llmster 0.0.25+1 with llama.cpp-win-x86_64-nvidia-cuda-avx2 2.83.0. Both stages used temperature 0, reasoning off, and a 384-token output cap.

## Scoring and review

The primary score is supported correct diagnoses over assigned cases, including technical errors in the denominator. A correct diagnosis needs a sufficient cited fact set and a supported explanation. Card selection is scored only when the initial report is insufficient and at least one card completes a sufficient set. For `unresolved`, the decision to abstain and support for its explanation are scored separately. The evaluator reports technical errors, per-family and paired results, and selector and diagnosis costs.

The holdout manifest locked the dataset, code, rule, prompts, and model settings before inference. The explanation review used the diagnosis input, answer, and reference in shuffled order. Method names were hidden, and AI assisted the review. The holdout report uses the saved verdicts.

## Limits

The fixed rule and prompt were refined on the dev cases. The holdout consisted of 24 synthetic cases evaluated in one pass with one local Qwen 3.5 9B model. Some cases could only be resolved by combining cards. Smoke and dev records provide public examples of the inputs, responses, and costs. [Smoke s01](docs/smoke-s01.json) · [Smoke s02–s04](docs/smoke-s02-s04.json) · [Dev report](pilot/dev-report.md)
