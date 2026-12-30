"""Characterize the v7 grading discrepancy for comparison with a future profile.

The current engine gives firm-wide credit despite a technology-only audience.
A corrected profile should return 16/273 on the second close for the trained firm.
"""

import asyncio
from test_workforce_pilot import _section
from test_operations_pilot import buy


def test_frozen_v7_owned_host_training_scope(tmp_path, monkeypatch):
    async def start():
        async with _section(tmp_path, monkeypatch, people=True) as (
            client,
            svc,
            iid,
            headers,
        ):
            a, b = headers
            url = f"/api/instances/{iid}/transformation"
            for t in (1, 2):
                for team, auth in headers.items():
                    commands = (
                        [dict(buy("cloud"), train=0.2)]
                        if t == 1
                        else (
                            [
                                dict(
                                    key="training_cloud",
                                    op="model_training",
                                    target="cloud",
                                    train=1.0,
                                )
                            ]
                            if team == a
                            else []
                        )
                    )
                    x = await client.patch(
                        url,
                        headers=auth,
                        json=dict(expected_revision=0, commands=commands),
                    )
                    assert x.status_code == 200, x.text[:500]
                    svc.lock(iid, team, t, x.json()["revision"])
                for team in headers:
                    r = svc.advance(iid, team, t, 1)["transformation"]["record"]
                    if t == 2 and team == a:
                        assert r["traces"]["training_existing_cost"] == 0.0032
                        assert r["traces"]["training_targets"][0]["units"] == [
                            "technology"
                        ]
                        assert r["units"]["technology"]["users"] == 16
                        assert sum(u["users"] for u in r["units"].values()) == 273
                    assert (
                        abs(
                            r["kpis"]["trained"]
                            - (1.0 if t == 2 and team == a else 3.2 / 273)
                        )
                        < 1e-9
                    )

    asyncio.run(start())
