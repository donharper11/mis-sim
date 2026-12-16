"""Run the pack-level calibration checks for the 10-round transformation model.

Usage:
    python3 scripts/calibrate_transformation.py
    python3 scripts/calibrate_transformation.py --json
    python3 scripts/calibrate_transformation.py --pack packs/quellis_transformation

This reads ``transformation.yaml``; it never writes to the pack. Tune the reference model
(design/10-battery-case/market_model.py) or its derived content and regenerate with
``python3 scripts/build_transformation_content.py``, then run this check again.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from app.transformation.calibrate import check_calibration, format_report  # noqa: E402
from app.transformation.model import load_content  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pack", default=str(BACKEND / "packs" / "quellis_transformation"),
                        help="path to a pack directory carrying transformation.yaml")
    parser.add_argument("--json", action="store_true", help="print the structured report as JSON")
    args = parser.parse_args()
    content = load_content(args.pack)
    if content is None:
        raise SystemExit(f"REFUSED: {args.pack} has no transformation.yaml")
    report = check_calibration(content)
    print(json.dumps(report, indent=2) if args.json else format_report(report))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
