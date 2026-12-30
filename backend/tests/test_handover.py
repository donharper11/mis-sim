"""Exercise the historical year across the actual course boundary."""

import asyncio

from test_operations_pilot import buy
from test_workforce_pilot import _section


def test_handover(tmp_path, monkeypatch):
    async def exercise():
        async with _section(tmp_path, monkeypatch, control=True, historical=True) as (
            client,
            svc,
            iid,
            headers,
            owner,
        ):
            a, b = headers
            url = f"/api/instances/{iid}/transformation"

            async def read(path="", **params):
                resp = await client.get(url + path, headers=headers[a], params=params)
                assert resp.status_code == 200, resp.text[:500]
                return resp.json()

            opening = await read("/company-history")
            assert opening["opening"] and opening["through_round"] == 0
            tables = {t["key"]: t["rows"] for t in opening["tables"]}
            assert len(tables["payroll"]) == 4 * 273
            assert len(tables["taxes"]) == 12
            assert len(tables["facilities"]) == 16
            assert all(
                x["employee_id"].startswith(f"E-{a}-") for x in tables["employees"]
            )
            assert tables["staffing"][0]["opening"] == 273
            assert tables["staffing"][0]["additions"] == 0
            before = (await read())["competition"]
            workspace = before["payables"]["workspace"]
            assert workspace["through_round"] == 0
            assert workspace["supplier_invoices"]["active"]["product"] == "erp"
            assert workspace["supplier_invoices"]["receipt_route"] == "file"
            assert before["baseline"]["start_revenue"] == before["baseline"]["revenue"]
            assert not before["history"] and not before.get("score_evidence")
            assert [p["period"] for p in before["payables"]["periods"]] == [
                -3,
                -2,
                -1,
                0,
            ]
            assert all(
                x["invoice_id"].startswith(f"INV_{a}_H") for x in tables["invoices"]
            )
            assert opening["controls"]["closing_cents"] > 0
            assert opening["controls"]["receivable_cents"] > 0
            assert [
                x["amount_cents"]
                for x in tables["income_statement"]
                if x["period"] == 0 and x["line"] == "Revenue"
            ] == [round(before["baseline"]["revenue"] * 100_000_000)]
            for t in range(1, 3):
                for team, auth in headers.items():
                    resp = await client.patch(
                        url,
                        headers=auth,
                        json=dict(
                            expected_revision=0,
                            commands=[buy("cloud")] if team == a and t == 1 else [],
                        ),
                    )
                    assert resp.status_code == 200, resp.text[:300]
                    svc.lock(iid, team, t, resp.json()["revision"])
                for team in headers:
                    svc.advance(iid, team, t, 1)
                dashboard = await read()
                view = dashboard["competition"]
                assert len(view["history"]) == t
                average = sum(r["firm_score"] for r in view["history"]) / t
                assert view["latest"]["cumulative_score"] == average
                company = next(c for c in dashboard["industry"]["companies"] if c["is_you"])
                assert company["cumulative_score"] == average
                assert company["rank"] == view["latest"]["rank"]
                grades = await client.get(f"/api/instructor/instances/{iid}/grades", headers=owner)
                assert grades.status_code == 200, grades.text[:200]
                grade = next(r for r in grades.json()["teams"] if r["team_id"] == a)
                assert grade["rank"] == company["rank"]
                assert grade["final_grade"] == round(average, 6)
                assert grade["final_realised_value"] == view["latest"]["firm_score"]
                assert view["payables"]["workspace"]["through_round"] == t
                assert not view["score_evidence"].get("unavailable")
                periods = view["payables"]["periods"]
                assert (
                    periods[4]["credit"]["opening"]
                    == opening["controls"]["closing_cents"]
                )
                assert (
                    periods[4]["sales"]["opening_cents"]
                    == opening["controls"]["receivable_cents"]
                )
                assert (
                    periods[4]["sales"]["opening_milli"]
                    == opening["controls"]["open_order_milli"]
                )
                assert periods[4]["controls"]["volume"] == len(periods[4]["rows"])
                assert await read("/company-history", through_round=0) == opening
                current = await read("/company-history")
                people = {x["key"]: x["rows"] for x in current["tables"]}
                assert (
                    people["staffing"][4]["opening"]
                    == tables["staffing"][-1]["closing"]
                )
                assert (
                    people["staffing"][4]["additions"]
                    == tables["staffing"][-1]["vacancies"]
                )
                assert people["payroll"][: 4 * 273] == tables["payroll"]
                assert (
                    current["through_round"] == t and len(current["evidence_ids"]) == t
                )

    asyncio.run(exercise())


def test_single_firm_restart_and_cutover():
    """Legacy obligations settle across a real parallel run and system switch."""
    import json

    from test_ap_migration import reload, step
    from test_operations_pilot import PACK

    from app.simulation.content import load_runtime_pack
    from app.transformation import company_history, competition, handover, operations

    content = operations.configure(
        load_runtime_pack(PACK).transformation, operations.CONTROL_PROFILE
    )
    specs = [dict(key="A", name="A", strategy="cost_leadership")]
    state, records = json.loads(json.dumps(handover.generate(content, specs)))
    assert [r["budget_left"] for r in records["A"]] == [0] * 4
    assert all(r["balance_sheet"]["balanced"] for r in records["A"])
    section = competition.section_from_state(
        dict(content["competition"], legacy_year=True), state, records
    )
    previous = records["A"][-1]
    first = step(section, [dict(buy="kingdee"), dict(ap_staff="support")])
    assert first["ops"]["forecast"] == previous["outlook"]["forecast_milli"] / 1000
    assert any("-H4-" in p["invoice"] for p in first["payables"]["credit"]["payments"])
    section = reload(section)
    step(section)
    step(section, [dict(ap_parallel="kingdee"), dict(ap_staff="support")])
    section = reload(section)
    fourth = step(section, [dict(ap_transfer="kingdee"), dict(ap_staff="support")])
    assert fourth["payables"]["credit"]["transfer"]["imported"] > 0
    tables = company_history.project(section.teams[0].records, "A")
    assert [row["round_no"] for row in tables["round_results"]] == list(range(-3, 5))
