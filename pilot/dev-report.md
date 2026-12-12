# Pilot dev results

These are development results on the 12 synthetic cases in [dev.json](dev.json). The two passes used the same Qwen GGUF, stages, source rule and selector prompt. Each pass assigned all 12 cases to all three methods. Response explanations were reviewed using sheets with method names hidden. The proposed case annotations still await human review. [V1 run](dev-v1-run.json), [V1 reviews](dev-v1-reviews.json), [V2 run](dev-v2-run.json), [V2 reviews](dev-v2-reviews.json)

## Outcomes

A suitable-card opportunity requires a case where the visible report is insufficient and at least one card completes a sufficient fact set. Six dev cases qualify. Two visible-only controls and four cases with no sufficient single card are outside that metric. Every assigned case contributes to the diagnosis denominator.

| Prompt | Method | Sufficient card | Supported diagnosis | Unsupported definitive | Justified abstention | Unnecessary abstention | Supported abstention explanation | Technical errors |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| v1 | No extra evidence | — | 2/12 | 10 | 0 | 0 | — | 0 |
| v1 | Fixed rule | 6/6 | 5/12 | 4 | 3 | 0 | 3/3 | 0 |
| v1 | Context-based selection | 3/6 | 3/12 | 2 | 6 | 1 | 5/7 | 0 |
| v2 | No extra evidence | — | 2/12 | 8 | 2 | 0 | 2/2 | 0 |
| v2 | Fixed rule | 6/6 | 6/12 | 3 | 3 | 0 | 3/3 | 0 |
| v2 | Context-based selection | 3/6 | 4/12 | 1 | 7 | 0 | 6/7 | 0 |

V2 supported diagnoses by family were 1/6, 3/6 and 3/6 on numeric calibration, and 1/6, 3/6 and 1/6 on worker preparation, in the order shown above. Context-based selection had zero wins, two losses and ten ties against Fixed rule in both paired comparisons.

## Model costs

Times are summed warm wall-clock call durations. Tokens include input and output. Fixed rule uses local code for selection.

| Prompt | Method | Selector seconds | Selector tokens | Diagnosis seconds | Diagnosis tokens |
| --- | --- | ---: | ---: | ---: | ---: |
| v1 | No extra evidence | 0.00 | 0 | 65.00 | 4,941 |
| v1 | Fixed rule | 0.00 | 0 | 65.77 | 5,509 |
| v1 | Context-based selection | 13.51 | 3,266 | 65.41 | 5,497 |
| v2 | No extra evidence | 0.00 | 0 | 58.60 | 5,588 |
| v2 | Fixed rule | 0.00 | 0 | 69.72 | 6,241 |
| v2 | Context-based selection | 13.55 | 3,266 | 67.04 | 6,203 |

## Changes prompted by dev

- The pilot stage rule routes artifact and schema validation to Output file. The visible reference and saved voltage on `d03` make that card sufficient. Applying the smoke mapping to dev facts alone would select a sufficient card in 5/6 eligible cases. The pilot mapping selects one in 6/6. Smoke keeps its original rule.
- V1 speculated that the file in `d07` might be missing despite the saved-artifact line. It also dismissed the explicit `grader_started=false` flag in one answer for `d10` because the trace was unavailable. V2 tells the diagnostician to honor lifecycle flags, check artifact claims against the initial report, and treat omitted log fields as gaps in observation. Those two answers became supported diagnoses on the dev replay.
- The selector chose the same cards in both passes. The revised diagnostician still confused an unavailable stage marker with a cause in `d09` and inferred the expected worker assignment from a trace that omitted it in `d11`. The latter abstention was appropriate and its explanation was unsupported.

V2 is the proposed diagnostic prompt in the [draft freeze manifest](manifest-draft.json). The comparison uses the same dev cases that informed the revision. The holdout labels and evidence sufficiency judgments await human review before the manifest is frozen.

```powershell
python evaluate.py --dataset pilot --split dev pilot/dev-v1-run.json --reviews pilot/dev-v1-reviews.json
python evaluate.py --dataset pilot --split dev pilot/dev-v2-run.json --reviews pilot/dev-v2-reviews.json
```
