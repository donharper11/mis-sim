"""Print the 0.9.0 competitive model calibration report.

Usage (from backend/): PYTHONPATH=. python3 scripts/calibrate_transformation_090.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from app.simulation.content import load_runtime_pack  # noqa: E402
from app.transformation.competition_calibrate import check_competition_calibration  # noqa: E402


def main() -> None:
    pack = load_runtime_pack(BACKEND / "packs" / "quellis_transformation_090")
    report = check_competition_calibration(pack.transformation)
    print(f"calibration passed: {report['passed']} ({len(report['checks'])} checks)")
    for check in report["checks"]:
        print(f"  [{'PASS' if check['passed'] else 'FAIL'}] {check['label']} — {check['detail']}")
    print("winners:", json.dumps(report["winners"], sort_keys=True))
    print("focus:", json.dumps(report.get("focus", {}), sort_keys=True))
    mixed = [row for row in report.get("viability", []) if row.get("scenario") == "mixed_6"]
    for row in mixed:
        print(
            f"mixed_6 competent {row['key']} ({row['script']}): score={report['scores']['mixed_6'][row['key']]:.4f} "
            f"last4_op_margin={row['last4_op_margin']:.1%} emergency_debt_max={row['emergency_debt_max']:.4f} "
            f"survival_rounds={row['survival_rounds']}"
        )
    print("scores:", json.dumps(report["scores"], sort_keys=True, indent=1))
    if not report["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
