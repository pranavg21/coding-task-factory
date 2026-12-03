"""Convert proven factory task packages into Harbor v0.25 tasks.

    python scripts/export_harbor.py samples/gold/* --out harbor_tasks
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from factory.adapters.harbor_packager import export_package  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("packages", nargs="+", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    for package in args.packages:
        print(export_package(package, args.out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
