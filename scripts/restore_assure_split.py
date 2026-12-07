#!/usr/bin/env python3
"""Restore the exact original private split without training or evaluating models.

A170 is read only to reconstruct the original target-stratified allocation.
No losses, predictions or test summaries are calculated. Existing files are
never replaced. This optional preparation step is separate from stress scoring.
"""

import argparse
import hashlib
import json
from pathlib import Path

import pyarrow.parquet as pq

from evs_assure.protocol import runtime, sha256
from evs_model.data import split_respondents


def restore(root, output=None):
    root = Path(root)
    plan_path = root/"03_assure/protocol/part3_plan.json"
    if sha256(plan_path) != plan_path.with_suffix(".sha256").read_text().split()[0]:
        raise ValueError("Part III protocol checksum changed.")
    plan = json.loads(plan_path.read_text())
    previous = json.loads((root/"03_assure/protocol/part1_plan.json").read_text())
    target = Path(output) if output else root/plan["training_partition"]["path"]
    expected = plan["inputs"][plan["training_partition"]["path"]]
    if target.exists():
        if sha256(target) != expected:
            raise ValueError("Existing split differs; it will not be overwritten.")
        print("Original split already present and verified; no labels read.")
        return
    saved = json.loads((root/"03_assure/results/backtest.json").read_text())
    if runtime() != saved["identity"]["versions"]:
        raise ValueError("Use the original assurance environment.")
    for name in ("src/evs_model/data.py", "src/evs_model/config.py", "03_assure/protocol/part1_plan.json"):
        if sha256(root/name) != plan["inputs"][name]:
            raise ValueError(f"Original split rule changed: {name}")
    source = root/previous["source"]["path"]
    if sha256(source) != plan["inputs"][previous["source"]["path"]]:
        raise ValueError("Source differs from the original split data.")
    frame = pq.read_table(source, columns=["uniqid", "cntry_AN", "A170"]).to_pandas()
    if frame.uniqid.isna().any() or frame.uniqid.duplicated().any():
        raise ValueError("Source IDs must be unique and nonmissing.")
    labels, held = split_respondents(frame, seed=previous["split_seed"])
    if labels.value_counts().to_dict() != previous["expected_counts"] or held != previous["held_out_countries"]:
        raise ValueError("Original split counts or held-out countries differ.")
    content = frame.assign(partition=labels)[["uniqid", "partition"]].to_csv(index=False).encode()
    if hashlib.sha256(content).hexdigest() != expected:
        raise ValueError("Restored split checksum differs; no file written.")
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("xb") as stream:
        stream.write(content)
    print("Restored checksum-identical original split; no model fitting or outcome evaluation.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".")
    parser.add_argument("--output", type=Path, help="Optional separate local destination for verification.")
    args = parser.parse_args()
    restore(args.root, args.output)
