import argparse
import json
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parent
PATHS = {"dev": ROOT / "pilot" / "dev.json", "holdout": ROOT / "private" / "pilot-holdout.json"}
FAMILY_COUNT = {"dev": 2, "holdout": 4}
SOURCES = ("runner", "report", "grader")
RULE_VERSION = "pilot-stage-v1"
STAGES = (
    (("setup", "dispatch"), "runner"),
    (("value comparison", "collection comparison"), "grader"),
    (("artifact validation", "schema validation"), "report"),
)
FALLBACK = "runner"


def fixed_pilot_source(selector_input):
    facts = selector_input["visible"]["facts"].values()
    available = selector_input["sources"]
    for stages, source in STAGES:
        if source in available and any(f"[harness] Last stage: {stage}" in facts for stage in stages):
            return source
    return FALLBACK


def coverage(case, label):
    visible = set(case["visible"]["facts"])
    sufficient_sets = [set(group) for group in label["sufficient_fact_sets"]]
    return {
        "visible": any(group <= visible for group in sufficient_sets),
        **{source: any(group <= visible | set(card) for group in sufficient_sets)
           for source, card in case["cards"].items()},
    }


def validate_split(dataset, split):
    cases, labels = dataset["cases"], dataset["labels"]
    ids = {case["id"] for case in cases}
    families = Counter(case["family"] for case in cases)
    if (dataset["split"] != split or len(families) != FAMILY_COUNT[split]
            or any(count != 6 for count in families.values())
            or len(ids) != len(cases) or ids != labels.keys()):
        raise ValueError(f"{split}: expected six cases per family and exactly one label per case")
    if set(dataset["sources"]) != set(SOURCES):
        raise ValueError(f"{split}: expected the three evidence sources")

    for case in cases:
        case_id = case["id"]
        label = labels[case_id]
        if set(case["cards"]) != set(SOURCES):
            raise ValueError(f"{case_id}: missing or unexpected source")
        if (label["cause"] not in {"valid_answer_rejected", "incorrect_answer", "grader_not_started"}
                or not label["oracle"]["reference"].strip() or not label["oracle"]["basis"].strip()):
            raise ValueError(f"{case_id}: missing cause or independent oracle")

        owners = {}
        for owner, facts in (("visible", case["visible"]["facts"]), *case["cards"].items()):
            if not facts or any(not fact.strip() for fact in facts) or owners.keys() & facts.keys():
                raise ValueError(f"{case_id}: empty source or colliding fact IDs")
            owners.update(dict.fromkeys(facts, owner))
        groups = [set(group) for group in label["sufficient_fact_sets"]]
        for raw, group in zip(label["sufficient_fact_sets"], groups):
            if not group or len(raw) != len(group) or group - owners.keys():
                raise ValueError(f"{case_id}: empty, duplicate or unknown fact IDs in a sufficient set")
            if groups.count(group) != 1 or any(other < group for other in groups):
                raise ValueError(f"{case_id}: duplicate or redundant sufficient set")
        minimum = min((len({owners[fact] for fact in group} - {"visible"}) for group in groups), default=None)
        if minimum != label["minimum_cards"]:
            raise ValueError(f"{case_id}: annotated card budget differs from the fact sets")


def validate_split_pair(dev, holdout):
    if any(dev[key] != holdout[key] for key in ("version", "label_version")):
        raise ValueError("dev and holdout must use the same dataset and label versions")
    for key in ("id", "family"):
        if {case[key] for case in dev["cases"]} & {case[key] for case in holdout["cases"]}:
            raise ValueError(f"dev and holdout share a case {key}")
    dev_visible = {json.dumps(case["visible"], sort_keys=True) for case in dev["cases"]}
    if any(json.dumps(case["visible"], sort_keys=True) in dev_visible for case in holdout["cases"]):
        raise ValueError("identical visible inputs must stay in the same split")
    if dev["sources"] != holdout["sources"]:
        raise ValueError("dev and holdout must share neutral source descriptions")
    for split, dataset in (("dev", dev), ("holdout", holdout)):
        validate_split(dataset, split)
        counts = Counter(label["minimum_cards"] for label in dataset["labels"].values())
        if not counts[0] or counts[2] < 2:
            raise ValueError(f"{split}: expected a visible-only control and at least two two-card cases")
    holdout_coverage = [coverage(case, holdout["labels"][case["id"]]) for case in holdout["cases"]]
    for source in SOURCES:
        if not any(row[source] and not row["visible"] for row in holdout_coverage):
            raise ValueError("holdout must test cases where each source is informative")


def load_pilot(split):
    data = json.loads(PATHS[split].read_text(encoding="utf-8"))
    validate_split(data, split)
    return data


def review_table(dataset):
    rows = [
        "| Case | Family | Cause | Independent reference | Sufficient fact sets | Visible | Runner log | Output file | Grader trace | Minimum cards |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for case in dataset["cases"]:
        label = dataset["labels"][case["id"]]
        enough = coverage(case, label)
        oracle = label["oracle"]
        facts = "; ".join(", ".join(group) for group in label["sufficient_fact_sets"]) or "None listed"
        checks = ["Yes" if enough[source] else "No" for source in ("visible", *SOURCES)]
        minimum = label["minimum_cards"]
        cells = [case["id"], case["family"], label["cause"], f'{oracle["reference"]} ({oracle["basis"]})',
                 facts, *checks, "Unavailable" if minimum is None else str(minimum)]
        rows.append("| " + " | ".join(cell.replace("|", r"\|") for cell in cells) + " |")
    return "\n".join(rows)


def main():
    parser = argparse.ArgumentParser(description="Validate pilot annotations or print a model-free review table.")
    parser.add_argument("--split", choices=("dev", "holdout", "all"), default="dev")
    parser.add_argument("--table", action="store_true")
    args = parser.parse_args()
    splits = PATHS if args.split == "all" else (args.split,)
    try:
        datasets = {split: load_pilot(split) for split in splits}
        if args.split == "all":
            validate_split_pair(datasets["dev"], datasets["holdout"])
            smoke = json.loads((ROOT / "cases.json").read_text(encoding="utf-8"))
            smoke_ids = {case["id"] for case in smoke["cases"]}
            if any(case["id"] in smoke_ids for dataset in datasets.values() for case in dataset["cases"]):
                raise ValueError("pilot cases must exclude the smoke cases")
    except (OSError, ValueError, KeyError) as error:
        parser.error(str(error))
    for split, data in datasets.items():
        print(f"## {split} ({len(data['cases'])} cases)")
        if args.table:
            print(review_table(data))


if __name__ == "__main__":
    main()
