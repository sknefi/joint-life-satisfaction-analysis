#!/usr/bin/env python3
"""Check frozen probability uncertainty from saved Part I predictions."""

import argparse
from evs_assure.uncertainty.analysis import run

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".")
    parser.add_argument("--inputs-root", help="Optional separate read-only source checkout.")
    args = parser.parse_args()
    run(args.root, args.inputs_root)
