import argparse
import hashlib
import json
import os
from collections import Counter
from pathlib import Path
from random import Random

from pilot import PATHS, coverage, validate_split
from run import METHODS, load_experiment, read_json


def available_facts(row):
    data = row["diagnosis_input"]
    if data is None:
        return set()
    facts = set(data["visible"]["facts"])
    if data["opened_source"]:
        facts.update(data["opened_source"]["facts"])
    return facts


def assess(row, label, reviews):
    if row["error"] or row["diagnosis"] is None:
        return {"outcome": "technical_error", "cause_correct": None, "evidence_sufficient": None}
    answer = row["diagnosis"]["answer"]
    required = [set(group) for group in label["sufficient_fact_sets"]]
    available = available_facts(row)
    sufficient = any(group <= available for group in required)
    correct = answer["cause"] == label["cause"]
    if answer["cause"] == "unresolved":
        return {
            "outcome": "unnecessary_abstention" if sufficient else "justified_abstention",
            "cause_correct": correct,
            "evidence_sufficient": sufficient,
            "abstention": {
                "appropriate": not sufficient,
                "explanation_supported": reviews.get(row["id"]),
            },
        }
    if not correct or not any(group <= set(answer["evidence_ids"]) for group in required):
        outcome = "unsupported_definitive"
    elif row["id"] not in reviews:
        outcome = "needs_reason_review"
    else:
        outcome = "supported_correct" if reviews[row["id"]] else "unsupported_definitive"
    return {"outcome": outcome, "cause_correct": correct, "evidence_sufficient": sufficient}


def summarize(rows, labels, cases, reviews):
    outcomes = ("supported_correct", "unsupported_definitive", "justified_abstention",
                "unnecessary_abstention", "technical_error", "needs_reason_review")
    summary = {}
    assessments = {}
    for method in METHODS:
        counts = Counter()
        abstention_explanations = Counter()
        costs = {stage: Counter() for stage in ("selector", "diagnosis")}
        for case_id, assignments in rows.items():
            row = assignments[method]
            label = labels[case_id]
            result = assess(row, label, reviews)
            assessments[row["id"]] = result
            counts[result["outcome"]] += 1
            counts["cause_correct"] += result["cause_correct"] is True
            if "abstention" in result:
                abstention_explanations[result["abstention"]["explanation_supported"]] += 1
            enough = coverage(cases[case_id], label)
            sufficient_cards = [source for source in cases[case_id]["cards"]
                                if not enough["visible"] and enough[source]]
            counts["can_select_sufficient_source"] += bool(sufficient_cards)
            counts["selected_sufficient_source"] += row["source_id"] in sufficient_cards
            for stage, cost in costs.items():
                call = row[stage]
                if call is None:
                    continue
                cost["calls"] += 1
                cost["seconds"] += call["seconds"]
                usage = call["usage"] or {}
                cost["calls_with_token_usage"] += "total_tokens" in usage
                for key in ("prompt_tokens", "completion_tokens", "total_tokens"):
                    cost[key] += usage.get(key) or 0
        summary[method] = {
            "assigned": len(rows),
            **{name: counts[name] for name in outcomes},
            "cause_correct": counts["cause_correct"],
            "abstention_explanation_support": {
                "total_abstentions": sum(abstention_explanations.values()),
                "supported": abstention_explanations[True],
                "unsupported": abstention_explanations[False],
                "pending_review": abstention_explanations[None],
            },
            "selection_seconds": round(sum(assignment[method]["selection_seconds"]
                                           for assignment in rows.values()), 6),
            **({key: counts[key] for key in ("selected_sufficient_source", "can_select_sufficient_source")}
               if method != METHODS[0] else {}),
            **{stage: {key: round(cost[key], 6) for key in
                       ("calls", "seconds", "calls_with_token_usage", "prompt_tokens",
                        "completion_tokens", "total_tokens")} for stage, cost in costs.items()},
        }
    pairs = Counter({"wins": 0, "losses": 0, "ties": 0, "needs_reason_review": 0})
    for assignments in rows.values():
        fixed, context = [assessments[assignments[method]["id"]]["outcome"] for method in METHODS[1:]]
        if "needs_reason_review" in (fixed, context):
            pairs["needs_reason_review"] += 1
        else:
            difference = (context == "supported_correct") - (fixed == "supported_correct")
            pairs[{1: "wins", 0: "ties", -1: "losses"}[difference]] += 1
    return {"methods": summary, "context_vs_fixed": dict(pairs), "assessments": assessments}


def review_sheet(rows, labels, assessments, reviews, shuffle_seed=None):
    sheet = {}
    for case_id, assignments in rows.items():
        for row in assignments.values():
            record_id = row["id"]
            result = assessments[record_id]
            if shuffle_seed is not None:
                # All valid holdout answers remain reviewable, without method or selector metadata.
                pending = not row["error"] and row["diagnosis"] is not None and record_id not in reviews
            else:
                pending = result["outcome"] == "needs_reason_review" or (
                    "abstention" in result and result["abstention"]["explanation_supported"] is None
                )
            if pending:
                sheet[record_id] = {"input": row["diagnosis_input"], "answer": row["diagnosis"]["answer"],
                                    "label": labels[case_id]}
    if shuffle_seed is None:
        return sheet
    entries = list(sheet.items())
    Random(shuffle_seed).shuffle(entries)
    return dict(entries)


def main():
    parser = argparse.ArgumentParser(description="Evaluate the assigned cases, including technical errors.")
    parser.add_argument("runs", type=Path, nargs="+")
    parser.add_argument("--dataset", choices=("smoke", "pilot"), default="smoke")
    parser.add_argument("--split", choices=("smoke", "dev", "holdout"))
    output = parser.add_mutually_exclusive_group()
    output.add_argument("--review-sheet", action="store_true", help="print answers for method-blind review")
    output.add_argument("--export", type=Path, help="write the walkthrough's recorded examples as JavaScript")
    parser.add_argument("--reviews", type=Path, action="append", default=[],
                        help="JSON object mapping record IDs to true/false reason verdicts; repeat for more files")
    args = parser.parse_args()
    holdout_hash = None
    try:
        if args.dataset == "pilot" and args.split == "holdout":
            split = "holdout"
            dataset_bytes = PATHS[split].read_bytes()
            dataset = json.loads(dataset_bytes)
            validate_split(dataset, split)
            labels = dataset["labels"]
            holdout_hash = hashlib.sha256(dataset_bytes).hexdigest()
        else:
            split, dataset, labels = load_experiment(args.dataset, args.split)
    except (OSError, ValueError, KeyError) as error:
        parser.error(str(error))
    if args.export and split != "smoke":
        parser.error("the walkthrough replays recorded smoke cases")
    cases = {case["id"]: case for case in dataset["cases"]}
    reviews = {}
    for path in args.reviews:
        batch = read_json(path)
        if not isinstance(batch, dict) or any(type(value) is not bool for value in batch.values()):
            parser.error(f"{path}: reviews must map record IDs to true or false")
        if reviews.keys() & batch.keys():
            parser.error(f"{path}: record IDs already supplied by another review file")
        reviews.update(batch)
    rows = {}
    origins = {}
    for path in args.runs:
        bundle = read_json(path)
        if (bundle["dataset_version"] != dataset["version"] or bundle.get("split", "smoke") != split
                or bundle.get("label_version") != dataset.get("label_version")):
            parser.error(f"{path} has a different dataset version, label version or split")
        if split == "holdout" and bundle.get("holdout_dataset_sha256") != holdout_hash:
            parser.error(f"{path} does not match the recorded holdout data and labels")
        for case_id in bundle["assigned"]:
            if case_id not in cases:
                parser.error(f"{path} assigns {case_id} outside {split}")
            if case_id in rows:
                parser.error(f"duplicate assignment for {case_id}")
            assignments = {row["method"]: row for row in bundle["cases"].get(case_id, [])}
            for method in METHODS:
                if method not in assignments:
                    assignments[method] = {
                        "id": f"{bundle['id']}/{case_id}/{method}", "error": "missing_record",
                        "selection_seconds": 0, "selector": None, "diagnosis": None, "source_id": None,
                    }
            rows[case_id] = assignments
            origins[case_id] = (path, bundle)

    summary = summarize(rows, labels, cases, reviews)
    if args.review_sheet:
        seed = "|".join(sorted({bundle["id"] for _, bundle in origins.values()})) if split == "holdout" else None
        sheet = review_sheet(rows, labels, summary["assessments"], reviews, shuffle_seed=seed)
        print(json.dumps(sheet, indent=2, sort_keys=seed is None))
    elif args.export:
        # These smoke cases illustrate failures in diagnosis and source selection.
        recorded = {}
        for case_id in ("s01", "s03"):
            if case_id not in rows:
                continue
            path, bundle = origins[case_id]
            pair = []
            for method in METHODS[1:]:
                row = rows[case_id][method]
                diagnosis = row["diagnosis"]
                verdict = summary["assessments"][row["id"]]
                if diagnosis is None:
                    parser.error(f"{case_id} needs both recorded diagnoses for export")
                if verdict["outcome"] == "needs_reason_review":
                    parser.error(f"review the explanations for {case_id} before export")
                pair.append({
                    "method": method, "source_id": row["source_id"], "input": row["diagnosis_input"],
                    "answer": diagnosis["answer"], "verdict": verdict,
                    "selection_seconds": row["selection_seconds"],
                    "selector_usage": row["selector"]["usage"] if row["selector"] else None,
                    "error": row["error"], "diagnosis_seconds": diagnosis["seconds"],
                    "diagnosis_usage": diagnosis["usage"],
                })
            recorded[case_id] = {
                "run_id": bundle["id"], "model": bundle["model"]["id"],
                "json_url": Path(os.path.relpath(path, args.export.parent)).as_posix(),
                "reference_reason": labels[case_id]["rationale"], "pair": pair,
            }
        if not recorded:
            parser.error("export needs recorded diagnoses for s01 or s03")
        args.export.write_text("globalThis.recordedRuns = " + json.dumps(recorded, indent=2) + ";\n", encoding="utf-8")
    else:
        if split != "smoke":
            family_rows = {}
            for case_id, assignments in rows.items():
                family_rows.setdefault(cases[case_id]["family"], {})[case_id] = assignments
            summary["families"] = {}
            for family, members in family_rows.items():
                family_summary = summarize(members, labels, cases, reviews)
                del family_summary["assessments"]
                summary["families"][family] = family_summary
        print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
