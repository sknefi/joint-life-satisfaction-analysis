"""Local pre-test registration and immutable source/model checks."""

from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform

import joblib


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n")
    temp.replace(path)


def runtime():
    return {"python": platform.python_version(), **{
        name: importlib.metadata.version(name)
        for name in ("numpy", "scipy", "pandas", "scikit-learn", "pyarrow", "joblib")}}


def assets(root):
    root = Path(root)
    path = root / "03_assure/protocol/part1_plan.json"
    protocol = json.loads(path.read_text())
    expected = (path.with_suffix(".sha256")).read_text().split()[0]
    if sha256(path) != expected:
        raise ValueError("Protocol checksum changed; stop before test access.")
    for relative, expected in protocol["reference_files"].items():
        if sha256(root / relative) != expected:
            raise ValueError(f"Develop reference changed: {relative}")
    if sha256(root / protocol["source"]["path"]) != protocol["source"]["sha256"]:
        raise ValueError("Input Parquet differs from the pre-test source.")
    models = {}
    for name, spec in protocol["models"].items():
        if sha256(root / spec["path"]) != spec["sha256"]:
            raise ValueError(f"Frozen model changed: {name}")
        artifact = joblib.load(root / spec["path"])
        models[name] = artifact["estimator"] if name == "boosting" else artifact
        if name == "boosting" and runtime() != artifact["versions"]:
            raise ValueError("Use the exact original Python 3.12 modelling environment.")
    code = hashlib.sha256(b"".join(p.read_bytes() for p in
            sorted((root / "src/evs_assure").glob("*.py")))).hexdigest()
    identity = {"protocol_sha256": sha256(path), "source_sha256": protocol["source"]["sha256"],
                "model_sha256": {name: spec["sha256"] for name, spec in protocol["models"].items()},
                "evaluation_code_sha256": code, "versions": runtime()}
    return protocol, models, identity


def seal(root, identity):
    """Write once before labels/predictions are inspected; never overwrite it."""
    path = Path(root) / "03_assure/local/protocol_receipt.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        existing = json.loads(path.read_text())
        if existing["identity"] != identity:
            raise ValueError("A sealed evaluation exists with a different identity.")
        return existing
    receipt = {"identity": identity,
               "sealed_at_utc": datetime.now(timezone.utc).isoformat(),
               "registration": "Local SHA-256 receipt; no Git commit or push, as requested. Not third-party time attestation."}
    with path.open("x") as stream:
        stream.write(json.dumps(receipt, indent=2, sort_keys=True) + "\n")
    return receipt
