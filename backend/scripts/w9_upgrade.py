"""Replay a disposable V9 checkpoint with the released and candidate engines.
Run from backend with python3 scripts/w9_upgrade.py 5fa3935.
"""

import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


def check(work, before):
    from app.simulation.content import load_runtime_pack
    from app.transformation import handover, operations, score_evidence
    from app.transformation.competition import (
        section_from_state,
        run_round,
        section_to_state,
    )

    raw = load_runtime_pack(Path("packs/quellis_transformation_090")).transformation
    for limited in (False, True):
        c = operations.configure(raw, operations.CONTROL_PROFILE, limited=limited)
        specs = [
            dict(
                key=str(i + 1),
                name=f"Firm {i+1}",
                strategy="cost_leadership",
                objectives=[],
            )
            for i in range(2)
        ]
        checkpoint = work / f"round5-{limited}.json"
        if before:
            state, h = handover.generate(c, specs)
            section = section_from_state(
                dict(c["competition"], legacy_year=True), state, h
            )
            for decisions in [
                [dict(buy="kingdee")],
                [],
                [dict(ap_parallel="kingdee"), dict(buy="integration")],
                [dict(ap_transfer="kingdee")],
                [],
            ]:
                run_round(section, {"1": decisions})
            checkpoint.write_text(
                json.dumps(
                    [
                        section_to_state(section),
                        {f.key: f.records for f in section.teams},
                    ]
                )
            )
        state, h = json.loads(checkpoint.read_text())
        section = section_from_state(dict(c["competition"], legacy_year=True), state, h)
        out = []
        for _ in range(6, 11):
            out.append(run_round(section, {}))
            for firm in section.teams:
                score_evidence.audit(
                    section, firm, [(x["round"], x) for x in firm.records]
                )
        expected = checkpoint.with_suffix(".baseline")
        if before:
            expected.write_text(json.dumps(out))
        elif json.loads(expected.read_text()) != json.loads(json.dumps(out)):
            raise ValueError(f"Legacy checkpoint drift with limited support {limited}")
        else:
            print(f"Identical V9 closes 6–10 with limited support {limited}")


def compare(ref):
    backend = Path(__file__).resolve().parents[1]
    with TemporaryDirectory() as temp:
        work = Path(temp)
        subprocess.run(
            [
                "git",
                "archive",
                "--format=tar",
                "--output",
                str(work / "old.tar"),
                ref,
                "backend",
            ],
            cwd=backend.parent,
            check=True,
        )
        subprocess.run(["tar", "-xf", "old.tar"], cwd=work, check=True)
        for cwd, mode in [(work / "backend", "before"), (backend, "after")]:
            subprocess.run(
                [sys.executable, str(Path(__file__).resolve()), mode, str(work)],
                cwd=cwd,
                check=True,
                env=dict(
                    os.environ,
                    PYTHONPATH=".",
                    PYTHONHASHSEED="0",
                    SECRET_KEY="disposable-upgrade-test",
                ),
            )


if __name__ == "__main__":
    if len(sys.argv) == 2:
        compare(sys.argv[1])
    else:
        check(Path(sys.argv[2]), sys.argv[1] == "before")
