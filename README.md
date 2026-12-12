# Benchmark Failure Analysis

A report was saved, but the run was marked as failed. Which log would you open next?

The verifier in *Benchmarks as Software* already looks for missing evidence and can run the reference solution. This project asks whether choosing one additional source from visible context yields more supported diagnoses of individual failed runs than a fixed triage rule. [Paper, §4 and Appendix A.1](https://arxiv.org/html/2611.08417v1#S4)

## Walkthrough

Open [docs/index.html](docs/index.html) in a browser. Choose **Grader trace** in Case 1 to see why the correct value `24.0` failed a text comparison. Then choose the same source in Case 3. Reset the attempt to try **Runner log**, or open **Postmortem** to see all three sources.

The walkthrough uses three hand-written synthetic cases. The one-source budget lets us compare what each source can establish about a single run.

## Run one smoke case on Windows

Use Python 3.10+ and LM Studio. The commands below use the exact Qwen identifier from `lms ls`. Confirm that `lms ps` shows it loaded with context 4096 and parallelism 1.

```powershell
lms ls
$model = 'qwen3.5-9b-the-defiant-fable-uncensored-heretic-neo-imatrix-max-mtp'
lms server start --bind 127.0.0.1 --port 1234
lms load $model --context-length 4096 --parallel 1
lms ps
python run.py --model $model --runtime-version 'YOUR LM STUDIO AND ENGINE VERSIONS' --case s01 --output runs/s01.json
python evaluate.py runs/s01.json --review-sheet
```

Replace the version text with the installed runtime and engine versions from LM Studio or `lms runtime ls`. Pass `--model-digest` with the GGUF's SHA-256 if available. The runner uses the loopback server with temperature 0, reasoning off, and a 384-token output cap. It records the model, load settings, requests, final response text, and per-call costs. Without `--case`, it runs all four smoke cases. A different `--output` path preserves previous records. [LM Studio native Chat API](https://lmstudio.ai/docs/developer/rest/chat)

**No extra evidence** supplies the initial report. **Fixed rule** looks for a setup-stage marker first and opens Runner log. A comparison-stage marker selects Grader trace. The fallback is Runner log. **Context-based selection** asks Qwen to pick one source from the same initial report and neutral descriptions. All three use the same diagnosis prompt and configuration.

## Check one case

1. In [cases.json](cases.json), find `s01`. The initial report says the assessment reached comparison. The Grader trace quotes the independent reference of `24`, the submitted `24.0`, and the result of the exact-text comparison.
2. Read `pick_source` and `build_diagnosis_input` in [run.py](run.py). The case ID stays outside both prompts. The selector receives descriptions, and the diagnostician receives the initial report and at most one card.
3. Check `diagnosis.request`, `diagnosis.raw_response`, and `diagnosis.usage` in the output JSON. In [labels.json](labels.json), the three grader facts are sufficient for `s01`.
4. In [evaluate.py](evaluate.py), `assess` checks the cause, citations, and explanation review. Use the review sheet before looking at method names. For a definitive answer, record `true` when the cited facts establish the stated cause and the supplied input supports the explanation's details. For `unresolved`, record `true` when the available evidence supports every factual or causal claim in the explanation, including what information is missing. Otherwise record `false`. Save the booleans in a JSON object keyed by record ID and pass the file with `--reviews`.

The denominator includes every assigned case. A correct label can lack support. The summary records justified and unnecessary abstentions, technical errors, and selector and diagnosis costs. A missing semantic review remains pending. These four synthetic cases check the protocol and its implementation. The held-out pilot requires a family-level split and a review of the labeling and fixed rule.

```powershell
python -m unittest discover -s tests -v
node tests/walkthrough.mjs
```

## Recorded smoke runs

| Method | Supported correct | Unsupported diagnosis | Justified abstention | Unnecessary abstention | Technical error | Selection model time / tokens | Diagnosis time / tokens |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| No extra evidence | 0/4 | 3 | 1 | 0 | 0 | 0 s / 0 | 23.18 s / 1,640 |
| Fixed rule | 2/4 | 1 | 1 | 0 | 0 | 0 s / 0 | 25.97 s / 1,926 |
| Context-based selection | 1/4 | 2 | 1 | 0 | 0 | 4.80 s / 1,090 | 24.11 s / 1,897 |

Fixed rule produced one more supported diagnosis across these four cases and used less total model time. On `s03`, it opened Runner log and found the line saying the grader did not start. Context-based selection opened Output file and missed that line. On `s01`, both methods opened the sufficient Grader trace. Qwen treated the grader's exact-text check as a task requirement, though the task allowed any numeric format. Switch between `s01` and `s03` in Recorded runs to see the diagnosis and source-selection errors.

The measurements start with Qwen already loaded and sum wall-clock request times and reported input and output tokens. The first setup attempt hit the output cap in all three diagnosis calls. A second setup attempt returned API errors before generation. Those attempts used different settings and are recorded separately. [Completed case s01](docs/smoke-s01.json), [completed cases s02–s04](docs/smoke-s02-s04.json), [setup token limit](docs/setup-s01-token-limit.json), [setup API errors](docs/setup-s01-api-errors.json)

**Additional metric: abstention explanation support.** The denominator is all `unresolved` responses for each method, including explanations pending review. The original abstention counts use evidence sufficiency to judge the decision. For `s04`, both one-source conditions produced justified abstentions. Their explanations attributed the failure to missing items in the trace, which only shows that those items were omitted from the record. The explanation is supported for No extra evidence (1/1) and unsupported for both Fixed rule and Context-based selection (0/1 each). [Abstention reviews](docs/smoke-abstention-reviews.json)

```powershell
python evaluate.py docs/smoke-s01.json docs/smoke-s02-s04.json --reviews docs/smoke-reviews.json --reviews docs/smoke-abstention-reviews.json
python evaluate.py docs/smoke-s01.json docs/smoke-s02-s04.json --reviews docs/smoke-reviews.json --reviews docs/smoke-abstention-reviews.json --export docs/recorded-run.js
```

## Pilot plan

The [pilot plan](docs/pilot-plan.md) describes the family split and review procedure. The [12 dev cases](pilot/dev.json) and their [annotation table](pilot/dev-review.md) are public. The 24 holdout cases and annotations are in the local, ignored `private/` directory.

```powershell
python pilot.py --split dev --table
python pilot.py --split all
python run.py --dataset pilot --split dev --model $model --runtime-version 'YOUR LM STUDIO AND ENGINE VERSIONS'
```

The pilot rule checks setup or dispatch first and opens Runner log. Value or collection comparison selects Grader trace. Artifact or schema validation selects Output file. The fallback is Runner log. The selector receives the same initial facts and source descriptions. All three methods use one diagnostician prompt per run. Use `--dev-prompt v1` for the first dev prompt instead of the default `v2`. Smoke commands retain their existing defaults and rule. Holdout inference awaits manifest and label review.

The [dev report](pilot/dev-report.md) compares the two prompt versions and links to the recorded requests, responses, and explanation reviews. The [draft freeze manifest](pilot/manifest-draft.json) records the proposed configuration for review.
