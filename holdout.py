import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
CODE_FILES = ("run.py", "pilot.py", "evaluate.py", "holdout.py")
LOCK_FIELDS = ("format", "dataset_version", "label_version", "dataset_sha256",
               "code_version", "configuration_sha256")


def json_sha256(value):
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def file_sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def code_version():
    return {
        name: hashlib.sha256((ROOT / name).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
        for name in CODE_FILES
    }


def draft_manifest(dataset_bytes, configuration):
    dataset = json.loads(dataset_bytes)
    lock = {
        "format": "holdout-lock-v1",
        "dataset_version": dataset["version"],
        "label_version": dataset["label_version"],
        "dataset_sha256": hashlib.sha256(dataset_bytes).hexdigest(),
        "code_version": code_version(),
        "configuration_sha256": json_sha256(configuration),
    }
    return {
        "status": "pending_label_review",
        **lock,
        "configuration": configuration,
        "lock_sha256": json_sha256(lock),
        "approval": None,
    }


def require_approval(manifest):
    approval = manifest.get("approval")
    reviewer = approval.get("reviewer") if isinstance(approval, dict) else None
    if manifest.get("status") != "approved" or not isinstance(reviewer, str) or not reviewer.strip():
        raise ValueError("holdout requires an approved manifest after label review")
    locked = {field: manifest[field] for field in LOCK_FIELDS}
    if (locked["format"] != "holdout-lock-v1" or approval.get("lock_sha256") != manifest["lock_sha256"]
            or json_sha256(locked) != manifest["lock_sha256"]):
        raise ValueError("manifest approval does not match the reviewed lock")


def validate_lock(manifest, dataset_bytes, configuration):
    current = draft_manifest(dataset_bytes, configuration)
    if any(manifest[field] != current[field] for field in ("dataset_version", "label_version", "dataset_sha256")):
        raise ValueError("holdout data or labels do not match the approved hash")
    if manifest["code_version"] != current["code_version"]:
        raise ValueError("runner code does not match the approved version")
    if (json_sha256(manifest["configuration"]) != manifest["configuration_sha256"]
            or current["configuration_sha256"] != manifest["configuration_sha256"]):
        raise ValueError("holdout configuration does not match the approved hash")
