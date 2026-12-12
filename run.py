import argparse
import json
from datetime import datetime, timezone
from http.client import HTTPConnection, HTTPException
from pathlib import Path
from tempfile import NamedTemporaryFile
from time import perf_counter
from uuid import uuid4

from holdout import file_sha256, require_approval, validate_lock
from pilot import FALLBACK, PATHS, RULE_VERSION, STAGES, fixed_pilot_source, load_pilot, validate_split_pair


ROOT = Path(__file__).resolve().parent
METHODS = ("No extra evidence", "Fixed rule", "Context-based selection")
CAUSES = ("valid_answer_rejected", "incorrect_answer", "grader_not_started", "unresolved")
SETTINGS = {"temperature": 0, "max_output_tokens": 384, "reasoning": "off",
            "stream": False, "store": False}
SELECT_PROMPT = """Choose one source to open to diagnose why this benchmark run failed.
Use only the visible report and the descriptions of the available sources.
Return a JSON object with one field, source_id, containing one listed source ID."""
DIAGNOSIS_PROMPT = """Diagnose this individual failed benchmark run using only the supplied evidence.
Return JSON with cause, evidence_ids, and short_reason (one or two sentences).
Use valid_answer_rejected only when the submission satisfies the task and the grader rejected it.
Use incorrect_answer when the submitted value violates the task.
Use grader_not_started only when evidence shows the run stopped before the grader started.
Use unresolved when the evidence cannot establish a cause, and say what is missing.
A grader's expected value is not independent reference evidence. An absent trace does not prove a launch failure.
Cite the exact fact IDs that support your explanation. Use an empty list if no fact is relevant."""
PILOT_DIAGNOSIS_PROMPT = DIAGNOSIS_PROMPT + """
Treat an explicit lifecycle flag for the failed attempt as direct evidence about whether grading started.
A missing trace or omitted operand is a limit on observation. State what is unknown and avoid attributing
the failure to a missing log field. Check claims about artifact existence against the initial report."""


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def load_experiment(dataset, split):
    if dataset == "smoke" and split in (None, "smoke"):
        return "smoke", read_json(ROOT / "cases.json"), read_json(ROOT / "labels.json")
    if dataset == "pilot" and split in ("dev", "holdout"):
        data = load_pilot(split)
        return split, data, data["labels"]
    raise ValueError("use --dataset smoke with --split smoke, or --dataset pilot with --split dev or holdout")


def holdout_configuration(model, runtime):
    return {
        "fixed_rule": {
            "version": RULE_VERSION,
            "priority": [{"last_stage": list(stages), "source_id": source} for stages, source in STAGES],
            "fallback": FALLBACK,
        },
        "prompts": {"selector": SELECT_PROMPT, "diagnosis_version": "v2", "diagnosis": PILOT_DIAGNOSIS_PROMPT},
        "request_settings": SETTINGS,
        "model": model,
        "runtime": runtime,
        "metrics": read_json(ROOT / "pilot" / "manifest-draft.json")["metrics"],
        "case_count": 24,
        "methods": list(METHODS),
        "max_opened_cards": 1,
        "run_order": [
            "Process every case in dataset order and every method in the listed order.",
            "Log the visible inputs, response or error, and per-call costs before proceeding to the next case.",
        ],
        "review_order": [
            "Record manual approval of the local manifest after reviewing the labels, before inference.",
            "After inference, review the shuffled sheet with method names hidden.",
            "Compare each explanation to its supplied facts and reference; save verdicts keyed by opaque response ID.",
            "Score with the recorded method assignments after review; retain the initial run and document any correction separately.",
        ],
    }


def save_run(path, record):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as file:
        temporary = Path(file.name)
    try:
        temporary.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def fixed_source(visible):
    lines = visible["facts"].values()
    if "[harness] Last stage: setup" in lines:
        return "runner"
    if "[harness] Last stage: value comparison" in lines:
        return "grader"
    return "runner"


def pick_source(case, sources, method, ask, pilot=False):
    if method == METHODS[0]:
        return None, None

    # Both selectors start with the visible report and the same neutral descriptions.
    selector_input = {"visible": case["visible"], "sources": sources}
    if method == METHODS[1]:
        chosen = fixed_pilot_source(selector_input) if pilot else fixed_source(selector_input["visible"])
        return chosen, None
    fields = {"source_id": {"type": "string", "enum": list(sources)}}
    call = ask(SELECT_PROMPT, selector_input, fields)
    answer = call["answer"]
    if call["error"]:
        return None, call
    if (set(answer) != {"source_id"} or not isinstance(answer["source_id"], str)
            or answer["source_id"] not in sources):
        call["error"] = "invalid_source"
        return None, call
    return answer["source_id"], call


def build_diagnosis_input(case, source_id):
    return {
        "visible": case["visible"],
        "opened_source": None if source_id is None else {
            "source_id": source_id,
            "facts": case["cards"][source_id],
        },
    }


def diagnose(diagnosis_input, ask, prompt=DIAGNOSIS_PROMPT):
    fact_ids = set(diagnosis_input["visible"]["facts"])
    if diagnosis_input["opened_source"]:
        fact_ids.update(diagnosis_input["opened_source"]["facts"])
    fields = {
        "cause": {"type": "string", "enum": list(CAUSES)},
        "evidence_ids": {"type": "array", "items": {"type": "string", "enum": sorted(fact_ids)}},
        "short_reason": {"type": "string"},
    }
    call = ask(prompt, diagnosis_input, fields)
    if call["error"]:
        return call
    answer = call["answer"]
    citations = answer.get("evidence_ids")
    reason = answer.get("short_reason")
    if (
        set(answer) != set(fields)
        or answer.get("cause") not in CAUSES
        or not isinstance(citations, list)
        or any(not isinstance(item, str) or item not in fact_ids for item in citations)
        or not isinstance(reason, str)
        or not reason.strip()
    ):
        call["error"] = "invalid_diagnosis"
    return call


def local_json(port, path, body=None):
    connection = HTTPConnection("127.0.0.1", port, timeout=180)
    try:
        if body is None:
            connection.request("GET", path)
        else:
            connection.request("POST", path, json.dumps(body).encode("utf-8"),
                               {"Content-Type": "application/json"})
        response = connection.getresponse()
        if response.status != 200:
            raise HTTPException(f"HTTP {response.status}")
        return json.load(response)
    finally:
        connection.close()


def ask_model(port, model, prompt, data, fields):
    schema = {"type": "object", "properties": fields,
              "required": list(fields), "additionalProperties": False}
    request = {
        **SETTINGS,
        "model": model,
        "system_prompt": prompt + "\nReturn only a JSON object without code fences. Schema: "
        + json.dumps(schema),
        "input": json.dumps(data, ensure_ascii=False),
    }
    result = {"request": request, "raw_response": None, "answer": None, "usage": None, "error": None}
    start = perf_counter()
    try:
        try:
            response = local_json(port, "/api/v1/chat", request)
        except HTTPException as error:
            result["error"] = "api_error"
            result["detail"] = str(error)
            return result
        except OSError:
            result["error"] = "transport_error"
            return result
        try:
            stats = response["stats"]
            result["stats"] = stats
            result["usage"] = {"prompt_tokens": stats["input_tokens"],
                               "completion_tokens": stats["total_output_tokens"],
                               "total_tokens": stats["input_tokens"] + stats["total_output_tokens"]}
            result["raw_response"] = "".join(item["content"] for item in response["output"]
                                             if item["type"] == "message")
            result["response_model"] = response["model_instance_id"]
        except (AttributeError, IndexError, KeyError, TypeError):
            result["error"] = "invalid_api_response"
            return result
        if not result["raw_response"] or stats["total_output_tokens"] >= SETTINGS["max_output_tokens"]:
            result["error"] = "incomplete_response"
            return result
        answer = json.loads(result["raw_response"])
        if not isinstance(answer, dict):
            result["error"] = "invalid_json_object"
        else:
            result["answer"] = answer
    except (ValueError, TypeError):
        result["error"] = "invalid_json"
    finally:
        result["seconds"] = round(perf_counter() - start, 6)
    return result


def run_case(case, sources, ask, pilot=False, diagnosis_prompt=DIAGNOSIS_PROMPT):
    records = []
    for method in METHODS:
        start = perf_counter()
        source_id, selector = pick_source(case, sources, method, ask, pilot=pilot)
        selection_seconds = round(perf_counter() - start, 6)
        diagnosis_input = None
        diagnosis = None
        error = selector["error"] if selector else None
        if not error:
            if source_id is not None and source_id not in case["cards"]:
                error = "missing_source"
            else:
                diagnosis_input = build_diagnosis_input(case, source_id)
                diagnosis = diagnose(diagnosis_input, ask, diagnosis_prompt)
                error = diagnosis["error"]
        records.append({
            "id": uuid4().hex,
            "method": method,
            "source_id": source_id,
            "selection_seconds": selection_seconds,
            "selector": selector,
            "diagnosis_input": diagnosis_input,
            "diagnosis": diagnosis,
            "error": error,
        })
    return records


def main():
    parser = argparse.ArgumentParser(description="Run smoke or pilot cases with local LM Studio.")
    parser.add_argument("--dataset", choices=("smoke", "pilot"), default="smoke")
    parser.add_argument("--split", choices=("smoke", "dev", "holdout"))
    parser.add_argument("--model", required=True, help="exact identifier shown by lms ps")
    parser.add_argument("--port", type=int, default=1234)
    parser.add_argument("--runtime-version", required=True, help="LM Studio or llmster and engine versions")
    parser.add_argument("--model-digest", help="SHA-256 of the GGUF, if available")
    parser.add_argument("--case", action="append", help="case ID in the selected split; repeat to select multiple")
    parser.add_argument("--dev-prompt", choices=("v1", "v2"),
                        help="dev diagnosis prompt version; defaults to v2 for --split dev")
    parser.add_argument("--manifest", type=Path, help="approved local freeze manifest for holdout")
    parser.add_argument("--model-file", type=Path, help="local GGUF file checked against the holdout manifest")
    parser.add_argument("--output", type=Path, help="output JSON path, defaults to a new file under runs/")
    args = parser.parse_args()
    manifest = None
    model_digest = args.model_digest
    try:
        if args.split == "holdout":
            if args.dataset != "pilot" or args.manifest is None:
                raise ValueError("holdout requires --dataset pilot and an approved --manifest")
            manifest = read_json(args.manifest)
            require_approval(manifest)
            if args.case or args.dev_prompt:
                raise ValueError("the holdout lock requires all cases and diagnosis prompt v2")
            dataset_bytes = PATHS["holdout"].read_bytes()
            dataset = json.loads(dataset_bytes)
            split = "holdout"
            validate_split_pair(load_pilot("dev"), dataset)
            approved_model = manifest["configuration"]["model"]
            configuration = holdout_configuration({**approved_model, "id": args.model}, args.runtime_version)
            validate_lock(manifest, dataset_bytes, configuration)
            if args.model_file is None:
                raise ValueError("holdout requires --model-file to verify the local GGUF")
            model_digest = file_sha256(args.model_file)
            if model_digest != approved_model["file_sha256"] or args.model_digest not in (None, model_digest):
                raise ValueError("local GGUF does not match the approved model hash")
        else:
            if args.manifest or args.model_file:
                raise ValueError("--manifest and --model-file apply only to holdout")
            split, dataset, _ = load_experiment(args.dataset, args.split)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        parser.error(str(error))
    unknown = set(args.case or ()) - {case["id"] for case in dataset["cases"]}
    if unknown:
        parser.error(f"unknown case IDs for {split}: {', '.join(sorted(unknown))}")
    if args.dev_prompt and split != "dev":
        parser.error("--dev-prompt is only available for the pilot dev split")
    prompt_version = (args.dev_prompt or "v2") if split != "smoke" else None
    diagnosis_prompt = PILOT_DIAGNOSIS_PROMPT if prompt_version == "v2" else DIAGNOSIS_PROMPT
    run_id = uuid4().hex
    path = args.output or ROOT / ("private" if manifest else "runs") / f"{run_id}.json"
    if manifest and not path.resolve().is_relative_to((ROOT / "private").resolve()):
        parser.error("holdout run records belong under private/")
    if path.exists():
        parser.error("choose a new output file")
    try:
        models = local_json(args.port, "/api/v1/models")["models"]
    except (HTTPException, OSError, ValueError, KeyError):
        parser.error("could not read the local LM Studio model list")
    loaded = [(model, instance) for model in models for instance in model.get("loaded_instances", [])
              if instance["id"] == args.model]
    if len(loaded) != 1:
        parser.error("load the exact model identifier from lms ps first")
    model_info, instance = loaded[0]
    config = instance["config"]
    if config["context_length"] != 4096 or config["parallel"] != 1:
        parser.error("load the model with --context-length 4096 --parallel 1")
    model = {"id": args.model, "key": model_info["key"], "file_sha256": model_digest,
             "quantization": model_info.get("quantization"), "loaded_config": config}
    if manifest and model != approved_model:
        parser.error("loaded model configuration does not match the approved hash")
    assigned = [case for case in dataset["cases"] if not args.case or case["id"] in args.case]
    record = {
        "id": run_id,
        "started_utc": datetime.now(timezone.utc).isoformat(),
        "dataset_version": dataset["version"],
        "split": split,
        "model": model,
        "runtime": args.runtime_version,
        "model_already_loaded": True,
        "assigned": [case["id"] for case in assigned],
        "cases": {},
    }
    if split != "smoke":
        record.update(label_version=dataset["label_version"], fixed_rule_version=RULE_VERSION,
                      diagnosis_prompt_version=prompt_version)
    if manifest:
        record.update(holdout_dataset_sha256=manifest["dataset_sha256"], holdout_lock_sha256=manifest["lock_sha256"])
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("x", encoding="utf-8") as file:
                json.dump(record, file, indent=2)
        except OSError as error:
            parser.error(str(error))

    def ask(prompt, data, fields):
        return ask_model(args.port, args.model, prompt, data, fields)

    for case in assigned:
        record["cases"][case["id"]] = run_case(case, dataset["sources"], ask, pilot=split != "smoke",
                                               diagnosis_prompt=diagnosis_prompt)
        save_run(path, record)
        print(case["id"], [(row["method"], row["source_id"], row["error"])
                           for row in record["cases"][case["id"]]], flush=True)
    print(path)


if __name__ == "__main__":
    main()
