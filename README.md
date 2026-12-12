# Benchmark Failure Analysis

Can choosing one additional source from context improve diagnosis of a failed benchmark run compared with a fixed stage rule?

The experiment uses synthetic failures with independently specified causes and evidence. No extra evidence receives the initial report. Fixed rule and Context-based selection can each add one source to the same Qwen diagnostician. The main score counts correct diagnoses supported by the evidence and explanation. [Methods](METHODS.md) · [Walkthrough](docs/index.html)

On the 12 dev cases with the revised prompt, Fixed rule scored 6/12, Context-based selection 4/12, and No extra evidence 2/12. Those cases informed the prompt revision. Holdout evaluation awaits label review. [Dev report](pilot/dev-report.md)

## Reproduce the scores

Use Python 3.10+ and Node.js for the walkthrough test.

```powershell
python -m unittest discover -s tests -v
node tests/walkthrough.mjs
python evaluate.py docs/smoke-s01.json docs/smoke-s02-s04.json --reviews docs/smoke-reviews.json --reviews docs/smoke-abstention-reviews.json
python evaluate.py --dataset pilot --split dev pilot/dev-v2-run.json --reviews pilot/dev-v2-reviews.json
```

To rerun dev with local LM Studio, start the loopback server and load the same Qwen model. Pass your installed runtime and engine versions to `--runtime-version`.

```powershell
$model = 'qwen3.5-9b-the-defiant-fable-uncensored-heretic-neo-imatrix-max-mtp'
lms server start --bind 127.0.0.1 --port 1234
lms load $model --context-length 4096 --parallel 1
python run.py --dataset pilot --split dev --dev-prompt v2 --model $model --runtime-version 'YOUR LOCAL RUNTIME AND ENGINE VERSIONS'
```
