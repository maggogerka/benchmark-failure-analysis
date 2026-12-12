# Benchmark Failure Analysis

Can choosing one additional source from context improve diagnosis of a failed benchmark run compared with a fixed stage rule?

This pilot follows up on Buchanan et al.'s [*Benchmarks as Software: Terminal-Bench and the Case for Continuous Benchmarks*](https://arxiv.org/abs/2611.08417v1). Their verifier looks for missing evidence when auditing a benchmark task. Here I test a narrower question on synthetic cases: which single source should we open to explain one failed run? This is not a replication of Terminal-Bench.

The experiment uses synthetic failures with independently specified causes and evidence. No extra evidence receives the initial report. Fixed rule and Context-based selection can each add one source to the same Qwen diagnostician. The main score counts correct diagnoses supported by the evidence and explanation. [Methods](METHODS.md) · [Interactive walkthrough](https://maggogerka.github.io/benchmark-failure-analysis/)

## Holdout results

| Method | Supported diagnoses | Sufficient sources | Technical errors |
| --- | ---: | ---: | ---: |
| No extra evidence | 1/24 | — | 0 |
| Fixed rule | 13/24 | 16/16 | 1 |
| Context-based selection | 7/24 | 8/16 | 1 |

In the case-by-case comparison of supported diagnoses against context-based selection, the fixed rule won 6 cases, lost 0, and tied 18. All six wins came from two of the four synthetic holdout families.

Source coverage uses the 16 cases that needed and could use one card. Technical errors remain in the diagnosis denominator. Context-based selection spent 28.58 s and 6,456 tokens on choosing sources across the 24 cases.

The pilot used 24 synthetic holdout cases, one local Qwen model, and one pass. The 12 dev cases informed the prompt revision. Method names were hidden during explanation review, and AI assisted the review. [Dev report](pilot/dev-report.md)

## Reproduce the public smoke and dev scores

The public files support rescoring smoke and dev only. The repository publishes aggregate holdout scores. Holdout cases, run records, and verdicts are kept outside the public repository.

Use Python 3.10+ and Node.js for the walkthrough test.

```powershell
python -m unittest discover -s tests -v
node tests/walkthrough.mjs
python evaluate.py docs/smoke-s01.json docs/smoke-s02-s04.json --reviews docs/smoke-reviews.json --reviews docs/smoke-abstention-reviews.json
python evaluate.py --dataset pilot --split dev pilot/dev-v2-run.json --reviews pilot/dev-v2-reviews.json
```

To rerun dev, start the local LM Studio server and load the Qwen model. These commands show the configuration used in the pilot.

```powershell
$model = 'qwen3.5-9b-the-defiant-fable-uncensored-heretic-neo-imatrix-max-mtp'
lms server start --bind 127.0.0.1 --port 1234
lms load $model --context-length 4096 --parallel 1
python run.py --dataset pilot --split dev --dev-prompt v2 --model $model --runtime-version 'LM Studio llmster 0.0.25+1, lms 1017bcb, llama.cpp-win-x86_64-nvidia-cuda-avx2 2.83.0'
```
