#!/usr/bin/env python3
"""Evaluate frozen champion stress scenarios using training support and invented profiles."""
import argparse
from evs_assure.stress.analysis import run

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".")
    parser.add_argument("--inputs-root", help="Optional separate read-only source checkout.")
    args = parser.parse_args()
    run(args.root, args.inputs_root)
