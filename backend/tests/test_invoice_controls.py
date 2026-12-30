"""Grade controls separately from the share of invoices passing on first review."""

from copy import deepcopy
import pytest

from app.transformation import company_history, operations, score_evidence
from app.transformation.competition import (
    new_section,
    run_round,
    section_to_state,
    section_from_state,
    DecisionError,
)
from app.transformation.invoice_controls import measure
from app.simulation.content import load_runtime_pack
from test_operations_pilot import PACK


CLEAN = dict(
    actor="ERP",
    verified=True,
    received=1000,
    billed=1000,
    accepted=100,
    observed=100,
    amount=100,
    online=True,
    reason="Documents agree",
    cleared=True,
    manual=15,
    minutes=1,
)
HELD = dict(
    CLEAN,
    actor="AI",
    amount=105,
    reason="Below threshold",
    cleared=False,
    manual=47,
    minutes=33,
)
WRONG = dict(HELD, cleared=True, reason="Within policy", minutes=46)


def result(rows, retries=0):
    correct = sum(
        r["cleared"] and r["accepted"] == r["amount"] and r["billed"] == r["received"]
        for r in rows
    )
    return measure(
        dict(
            rows=rows,
            rate=correct / len(rows) if rows else None,
            delivery=dict(retry_minutes=retries),
        ),
        0.38,
    )


def test_controls_and_first_pass_answer_different_questions():
    best, earned, weight = result([CLEAN] * 80 + [HELD] * 20)
    assert best["first_pass"] == 0.8
    assert best["score"] == 1 and earned == weight == 100
    failed, _, _ = result([CLEAN] * 80 + [HELD] * 19 + [WRONG])
    assert failed["first_pass"] == best["first_pass"]
    assert failed["error_rate"] == 1 / 81
    assert failed["detection_rate"] == 0.95
    assert failed["score"] == pytest.approx(0.8 * 0.99 + 0.2 * (1 - 13 / 1400))
    assert result([CLEAN] * 80 + [HELD] * 20, 1400)[0]["efficiency"] == 0


def test_missing_evidence_is_not_a_detection():
    rows = [
        dict(HELD, observed=105, verified=False),
        dict(HELD, online=False, verified=False),
        dict(HELD, reason="Receipt unavailable", verified=False),
        dict(HELD, actor="Finance", minutes=47),
    ]
    stats, _, weight = result(rows)
    assert weight == 100 and stats["detected"] == 1
    assert stats["straight_rate"] is None and stats["error_rate"] is None
    assert result([CLEAN, HELD])[2] == 100
    assert result([CLEAN])[2] == 100
    carry, n, d = result([])
    assert (carry["score"], carry["first_pass"], n, d) == (0.38, None, 0, 0)
    assert result([dict(CLEAN, actor="Finance", minutes=15)])[0]["score"] == 0.4


def test_closed_control_history_is_bound_to_profile_and_documents():
    content = load_runtime_pack(PACK).transformation
    pack = operations.configure(content, operations.CONTROL_PROFILE)["competition"]
    prior = operations.configure(content, operations.MEASURED_PROFILE)["competition"]
    section = new_section(
        pack,
        [dict(key=str(i), name=str(i), strategy="cost_leadership") for i in (1, 2)],
    )
    record = run_round(section, {})["1"]
    with pytest.raises(DecisionError):
        section_from_state(prior, section_to_state(section))
    for field in ("detected", "incorrect", "required_minutes", "score"):
        bad = deepcopy(record)
        bad["payables"]["controls"][field] += 1
        with pytest.raises(ValueError, match="invoice controls"):
            score_evidence.audit(section, section.teams[0], [(1, bad)])
        with pytest.raises(ValueError, match="invoice controls"):
            company_history.project([bad], "1", control=True)
    with pytest.raises(ValueError, match="Mixed"):
        company_history.project([record], "1", control=False)


def test_carried_manual_detection_and_reversal_have_distinct_dates():
    queued = [
        dict(HELD, actor="Finance", minutes=47, verified=False, ref="M"),
        dict(WRONG, verified=False, ref="W"),
        dict(HELD, verified=False, ref="A"),
    ]
    refs = [x["ref"] for x in queued]

    def close(rows, completed, remaining, history):
        p = dict(
            rows=rows,
            rate=0 if rows else None,
            delivery=dict(retry_minutes=0),
            workforce=dict(
                completed=completed, remaining=[dict(ref=x) for x in remaining]
            ),
            credit=dict(recognized_refs=completed),
        )
        p["controls"] = measure(p, 0.5, history)[0]
        history.append(dict(payables=p))
        return p["controls"]

    history = []
    first = close(queued, [], refs, history)
    assert (
        first["safe"],
        first["detected"],
        first["pending_incorrect"],
        first["reversed"],
    ) == (1, 1, 1, 0)
    second = close([], refs, [], history)
    assert (second["safe"], second["late_detected"], second["reversed"]) == (2, 1, 1)
    assert second["score"] > first["score"]
    third = close([], [], [], history)
    assert (third["safe"], third["late_detected"], third["reversed"]) == (2, 0, 0)
    with pytest.raises(ValueError, match="opening task"):
        close([], refs, [], history)


def test_preventing_an_exception_cannot_reduce_manual_credit():
    good = dict(CLEAN, actor="Finance", minutes=15)
    bad = dict(HELD, actor="Finance", minutes=47)
    assert (
        result([good] * 15 + [bad] * 3)[0]["score"]
        == result([good] * 14 + [bad] * 4)[0]["score"]
    )
