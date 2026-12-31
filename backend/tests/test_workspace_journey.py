"""Opt-in browser test. WORKSPACE_DIST points to the built frontend."""

import asyncio
import csv
import json
from zipfile import ZipFile
import os
import re
from pathlib import Path
from urllib.parse import urlsplit

import pytest

from test_operations_pilot import buy
from test_workforce_pilot import _section


@pytest.mark.skipif(
    not os.getenv("WORKSPACE_DIST"), reason="requires Chromium and a built frontend"
)
def test_workspace_journey(tmp_path, monkeypatch):
    from playwright.async_api import async_playwright

    planning = os.getenv("WORKSPACE_PLANNING") == "1"
    shadow = os.getenv("WORKSPACE_SHADOW") == "1"
    commercial = os.getenv("WORKSPACE_COMMERCIAL") == "1"
    if planning:
        # Exercise the research version in this disposable database only.
        from app.transformation import handover, operations

        create = handover.create

        async def pilot(session, instance, *args):
            instance.settings = {
                **instance.settings,
                operations.SPECIALISTS: True,
                operations.COMMITMENTS: True,
                operations.CONTINUITY: True,
                operations.PLANNING: True,
                **({operations.SHADOW: True} if shadow else {}),
                **({operations.COMMERCIAL: True} if commercial else {}),
            }
            return await create(session, instance, *args)

        monkeypatch.setattr(handover, "create", pilot)

    async def exercise():
        dist = Path(os.environ["WORKSPACE_DIST"]).resolve()
        async with (
            _section(
                tmp_path, monkeypatch, control=True, historical=True, enterprise=True
            ) as (client, svc, iid, headers, instructor),
            async_playwright() as pw,
        ):
            from app.models.learning import LearningProgress

            LearningProgress.__table__.create(svc.engine, checkfirst=True)
            browser = await pw.chromium.launch()
            page = await browser.new_page(viewport={"width": 1280, "height": 850})
            team, peer = headers
            path = f"/api/instances/{iid}/transformation"
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.on(
                "console",
                lambda msg: errors.append(msg.text[:150])
                if msg.type == "error"
                else None,
            )
            page.set_default_timeout(10000)

            async def route(req):
                r = req.request
                url = urlsplit(r.url)
                if url.netloc != "journey.test":
                    return await req.abort()
                if url.path.startswith("/api/"):
                    res = await client.request(
                        r.method,
                        url.path + ("?" + url.query if url.query else ""),
                        content=r.post_data_buffer,
                        headers={
                            k: v
                            for k, v in r.headers.items()
                            if k.lower() in ("authorization", "content-type")
                        },
                    )
                    if res.status_code >= 400:
                        errors.append((r.method, url.path, res.status_code))
                    return await req.fulfill(
                        status=res.status_code,
                        body=res.content,
                        headers={
                            k: v
                            for k, v in res.headers.items()
                            if k in ("content-type", "content-disposition")
                        },
                    )
                asset = (
                    (dist / url.path.lstrip("/")).resolve()
                    if url.path.startswith("/assets/")
                    else dist / "index.html"
                )
                assert asset.is_relative_to(dist)
                return await req.fulfill(path=asset)

            await page.route("**/*", route)

            async def view(who):
                response = await client.get(path, headers=headers[who])
                assert response.status_code == 200
                return response.json()

            async def close(t):
                revisions = {}
                for who in headers:
                    v = await view(who)
                    revisions[who] = svc.lock(
                        iid, who, t, v["revision"]
                    ).locked_revision
                for who in headers:
                    svc.advance(iid, who, t, revisions[who])
                assert not errors, errors

            async def go(section):
                await page.goto("http://journey.test/" + section)

            def button(name):
                return page.get_by_role("button", name=name, exact=True).first

            async def submit(b):
                async with page.expect_response(
                    lambda r: r.request.method == "PATCH" and r.url.endswith(path)
                ) as wait:
                    await b.click()
                res = await wait.value
                assert res.status == 200, await res.text()
                assert not errors, errors

            try:
                opening = await client.get(
                    path + "/company-history", headers=headers[team]
                )
                assert opening.status_code == 200
                workload = next(
                    x for x in opening.json()["tables"] if x["key"] == "department_work"
                )
                assert workload["row_count"] == 24
                await go("login")
                await page.locator('input[autocomplete="username"]').fill("S1")
                await page.locator('input[type="password"]').fill("pw")
                await page.locator('button[type="submit"]').click()
                await button("Dismiss").click()
                if os.getenv("WORKSPACE_WEIGHTS"):
                    await page.get_by_role("link", name="Balanced scorecard", exact=True).first.click()
                    await page.locator("#bsc-financial").fill("41")
                    await page.locator("#bsc-customer").fill("9")
                    assert await button("Save weights").is_disabled()
                    await page.locator("#bsc-financial").fill("40")
                    await page.locator("#bsc-customer").fill("10")
                    assert await button("Save weights").is_enabled()
                    await page.locator("#bsc-financial").fill("35")
                    assert await button("Save weights").is_disabled()
                    await page.locator("#bsc-customer").fill("15")
                    await submit(button("Save weights"))
                    await page.get_by_text("Weights saved for this round").wait_for()
                await page.get_by_role(
                    "link", name="Workspace", exact=True
                ).first.click()
                await button("Registers").click()
                await page.get_by_text("Company registers", exact=True).wait_for()
                await page.locator('a[href="/"]').first.click()
                await page.get_by_role(
                    "link", name="Applications", exact=True
                ).first.click()
                await button(re.compile("Add a new application", re.I)).click()
                await (
                    page.locator(".app-product")
                    .filter(has_text="Salesforce")
                    .first.locator(".app-more")
                    .click()
                )
                await button("Select application").click()
                await button("Next: review").click()
                await submit(button("Save for this round"))
                assert any(
                    c.get("option") == "salesforce" or c.get("target") == "salesforce"
                    for c in (await view(team))["decisions"]
                )
                await close(1)
                await page.set_viewport_size({"width": 390, "height": 850})

                async def orders():
                    await go("operations")
                    await page.get_by_text(re.compile("Deploy inventory with orders")).wait_for()
                    book = (
                        page.locator(".im-book")
                        .filter(has_text="Customer orders")
                        .first
                    )
                    await book.locator("summary").click()
                    return book

                for t in (2, 3):
                    if os.getenv("WORKSPACE_WEIGHTS"):
                        await go("scorecard")
                        field = page.locator("#bsc-financial")
                        assert await field.input_value() == ("35" if t == 2 else "15")
                        assert await page.locator(".team-bsc").evaluate("el=>el.scrollWidth<=el.clientWidth+1")
                        if t == 2:
                            await field.fill("15")
                            await page.locator("#bsc-customer").fill("35")
                            await submit(button("Save weights"))
                        else:
                            assert await field.is_disabled()
                            response = await client.patch(
                                path, headers=headers[team],
                                json=dict(expected_revision=0, commands=[dict(
                                    op="model_bsc", key="scorecard_current",
                                    weights=dict(financial=35, customer=15, internal=25, learning=25),
                                )]),
                            )
                            assert response.status_code in (400, 409, 422) and "locked" in response.text.lower(), response.text[:300]
                    book = await orders()
                    if t == 3:
                        await book.get_by_text(
                            re.compile("Comparison failed")
                        ).wait_for()
                        assert not await book.get_by_role(
                            "button", name=re.compile("Deploy")
                        ).count()
                    for i, value in enumerate(
                        ["customer" if t == 2 else "order_id", "customer", "open_milli"]
                    ):
                        await (
                            book.locator(".im-field select").nth(i).select_option(value)
                        )
                    await submit(
                        book.get_by_role("button", name=re.compile("Run parallel test"))
                    )
                    await close(t)
                book = await orders()
                await book.get_by_text(re.compile("Reconciled")).wait_for()
                await submit(book.get_by_role("button", name=re.compile("Deploy")))
                assert (await view(team))["competition"]["payables"]["implementations"][
                    "books"
                ]["orders"]["owner"] == "legacy"
                await close(4)
                assert (await view(peer))["competition"]["payables"]["implementations"][
                    "books"
                ]["orders"]["owner"] == "legacy"
                await go("workspace")
                await button("Operating review").click()
                await page.get_by_role("heading", name="Customer retention").wait_for()
                await page.get_by_role("heading", name="Production scheduling").wait_for()
                await page.get_by_role("heading", name="Customer value").wait_for()
                await page.locator(".wd-customer-review summary").first.click()
                await page.locator(".wd-customer-review details[open]").first.wait_for()
                await page.locator(".wd-review section:not(.wd-customer-review) summary").first.click()
                await page.locator(".wd-case").first.wait_for()
                detail = page.locator(".wd-customer-review details[open]").first
                prior = (await detail.locator("p").first.inner_text()).split(" → ")[0]
                await detail.get_by_role("button", name="Account history").click()
                window = page.locator(".wd-window.active")
                await window.locator(".co-summary").get_by_text(
                    re.compile("net sales · all accounts")
                ).wait_for()
                await window.locator("tbody tr").last.get_by_role(
                    "button", name=prior, exact=True
                ).click()
                await window.get_by_role(
                    "region", name="Customer orders and shipments"
                ).get_by_text(prior, exact=True).first.wait_for()
                await window.locator("button[aria-label=Close]").click()
                await page.locator(".wd-window.active button[aria-label=Close]").click()
                await button("Registers").click()
                await button(re.compile("Standby · Excel")).click()
                await page.get_by_text(re.compile("Standby copy")).wait_for()
                await (
                    page.locator(".wd-window.active")
                    .get_by_role("button", name="Customer orders", exact=True)
                    .click()
                )
                await page.get_by_text(re.compile("Active register")).first.wait_for()
                async with page.expect_download() as exported:
                    await button("All tables (ZIP)").click()
                with ZipFile(await (await exported.value).path()) as z:
                    assert set(z.namelist()) == {"manifest.json", "local_orders.csv"}
                    manifest = json.loads(z.read("manifest.json"))
                    assert (
                        manifest["owner"] == "salesforce"
                        and manifest["through_round"] == 4
                    )
                    assert b"Order reference" in z.read("local_orders.csv")
                await page.set_viewport_size({"width": 1280, "height": 850})
                book = await orders()
                await submit(book.get_by_role("button", name=re.compile("Roll back")))
                await close(5)
                book = await orders()
                await submit(
                    book.get_by_role("button", name=re.compile("Retire standby"))
                )
                await close(6)
                book = (await view(team))["competition"]["payables"]["implementations"][
                    "books"
                ]["orders"]
                assert (
                    book["owner"] == "legacy"
                    and book["retired"] == ["salesforce"]
                    and not book["standby"]
                )
                for scope, period, code in [
                    ("archive:orders", 6, 403),
                    ("book:orders", 4, 200),
                    ("product:salesforce", 6, 403),
                ]:
                    response = await client.get(
                        path + "/company-history",
                        headers=headers[team],
                        params={"scope": scope, "through_round": period},
                    )
                    assert response.status_code == code
                    if code == 200:
                        assert response.json()["owner"] == "salesforce"
                for t, product in [(7, "cloud"), (8, "mysql")]:
                    response = await client.patch(
                        path, headers=headers[team],
                        json=dict(expected_revision=0, commands=[buy(product)]),
                    )
                    assert response.status_code == 200, response.text[:300]
                    await close(t)
                await go("workspace")
                await button("IT services").click()
                await page.get_by_text(re.compile("No deployed workload")).first.wait_for()
                await go("operations")
                await page.locator(".im-section summary").filter(has_text="Applications and IT services").click()
                service = page.locator(".im-service").filter(has_text="MySQL").first
                assert await service.get_by_label("Hosting platform").input_value() == "cloud"
                await submit(service.get_by_role("button", name=re.compile("Deploy")))
                await close(9)
                await go("workspace")
                await button("IT services").click()
                await page.locator(".wd-window.active section p").filter(has_text="MySQL").first.wait_for()
                await close(10)
                await go("operations")
                results = page.locator(".im-results")
                await results.locator("summary").click()
                await results.get_by_label("Compare with").select_option("4")
                await results.get_by_text(
                    "Cash before financing", exact=True
                ).wait_for()
                await results.get_by_label("Department workload").select_option(
                    label="Sales"
                )
                await results.get_by_text("Workload · Sales", exact=True).wait_for()
                await results.get_by_text(
                    "Prior service reliability", exact=True
                ).wait_for()
                await page.set_viewport_size({"width": 390, "height": 850})
                assert await results.evaluate("el=>el.scrollWidth<=el.clientWidth+1")
                await page.set_viewport_size({"width": 1280, "height": 850})
                await results.get_by_role("columnheader", name="R10").wait_for()
                await results.get_by_text("Trained use · scored", exact=True).wait_for()
                await results.get_by_text("Basic training reach", exact=True).wait_for()
                assert not errors, errors
                outcomes = (await view(team))["competition"]["payables"][
                    "implementations"
                ]["outcomes"]
                assert [r["round"] for r in outcomes] == list(range(1, 11))
                grades = f"/api/instructor/instances/{iid}/grades"
                report = (await client.get(grades, headers=instructor)).json()
                assert "module migration v4" in report["comparison_group"]
                assert "family priorities v1" in report["comparison_group"]
                assert "strategic alignment v1" in report["comparison_group"]
                assert "operating returns v1" in report["comparison_group"]
                assert "ERP sharing v1" in report["comparison_group"]
                assert "market evidence v1" in report["comparison_group"]
                assert "workload hosts v1" in report["comparison_group"]
                assert "trained use v1" in report["comparison_group"]

                def grade(report):
                    return next(x for x in report["teams"] if x["team_id"] == team)

                expected = sum(r["score"] for r in outcomes) / 10
                assert report["config"]["rounds_mode"] == "average"
                assert grade(report)["final_grade"] == round(expected, 6)
                assert outcomes[-1]["cumulative_score"] == expected
                if os.getenv("WORKSPACE_WEIGHTS"):
                    history = (await view(team))["competition"]["history"]
                    company = 0
                    for r in history:
                        p = r["perspectives"]
                        assert r["firm_score"] == pytest.approx(sum(p.values()) / 4)
                        f, c = (35, 15) if r["round"] == 1 else (15, 35)
                        company += (f*p["financial"] + c*p["customer"] + 25*p["internal"] + 25*p["learning"]) / 100
                        assert r["company_scorecard"]["cumulative"] == pytest.approx(company / r["round"])
                    assert company / 10 != pytest.approx(expected)
                    await go("scorecard")
                    comparison = page.get_by_label("Score comparison")
                    assert f"{company * 10:.2f} / 100" in await comparison.inner_text()
                    assert f"{expected * 100:.2f} / 100" in await comparison.inner_text()
                    assert await comparison.locator("details").count() == 10
                await go("")
                card = page.locator(".dash-gauge-card")
                await card.get_by_text("Cumulative performance index").wait_for()
                assert f"{expected * 100:.1f}%" in await card.inner_text()
                assert f"rank {grade(report)['rank']}" in await card.inner_text()
                assert f"Latest round {outcomes[-1]['score'] * 100:.1f}%" in await card.inner_text()
                board = page.locator(".dash-bar-row.is-you")
                assert f"{expected * 100:.1f}%" in await board.inner_text()
                assert int(await board.locator(".dash-bar-rank").inner_text()) == grade(report)["rank"]
                await button("View score evidence").click()
                pilot_panel = page.locator(".se-pilot")
                assert await pilot_panel.count() == int(shadow)
                if shadow:
                    await pilot_panel.locator("summary").click()
                    assert "Strategic outcomes this round" in await pilot_panel.inner_text()
                    assert "outcome scorecard pilot" in report["comparison_group"]
                    await page.set_viewport_size({"width": 390, "height": 850})
                    assert await pilot_panel.evaluate("el=>el.scrollWidth<=el.clientWidth+1")
                    await page.set_viewport_size({"width": 1280, "height": 850})
                    await pilot_panel.locator("summary").click()
                alignment = page.locator(".se-alignment")
                await alignment.locator("summary").click(timeout=5000)
                assert "Round 10" in await alignment.inner_text()
                assert ("Sales and production planning" in await alignment.inner_text()) == planning
                if planning:
                    assert ("Segment performance" in await alignment.inner_text()) == commercial
                    assert ("commercial execution v1" in report["comparison_group"]) == commercial
                    assert "joint planning v1" in report["comparison_group"]
                    assert "Next quarter forecast" not in await alignment.inner_text()
                    await page.set_viewport_size({"width": 390, "height": 850})
                    assert await alignment.evaluate("el=>el.scrollWidth<=el.clientWidth+1")
                    await page.set_viewport_size({"width": 1280, "height": 850})
                assert "Hosting · Shared · 1.00×" in await alignment.inner_text()
                assert "Data infrastructure · Shared · 1.00×" in await alignment.inner_text()
                await alignment.locator("summary").click()
                index = page.locator(".se-index:not(.se-alignment)")
                await index.locator("summary").click(timeout=5000)
                assert await index.locator("tbody tr:not(:first-child)").count() == 21
                assert await index.locator("tfoot td").nth(1).inner_text() == f"{expected * 100:.2f}"
                await page.set_viewport_size({"width": 390, "height": 850})
                assert await index.evaluate("el=>el.scrollWidth<=el.clientWidth+1")
                await page.set_viewport_size({"width": 1280, "height": 850})
                await index.locator("summary").click()
                market = page.locator(".se-market")
                await page.locator(".se-measure summary").filter(has_text=re.compile("Operating margin", re.I)).click()
                await market.get_by_text("Pricing and customer preference").wait_for()
                assert await market.locator("dl").last.locator("dt").count() == 4
                await page.set_viewport_size({"width": 390, "height": 850})
                assert await market.evaluate("el=>el.scrollWidth<=el.clientWidth+1")
                await page.set_viewport_size({"width": 1280, "height": 850})
                await button("Employee training").click()
                dialog = page.get_by_role("dialog")
                await dialog.locator("summary").filter(has_text="Trained use of deployed applications").wait_for()
                await dialog.get_by_text("Department adoption (%)", exact=True).first.wait_for()
                assert not errors, errors
                config = {
                    key: 0.25
                    for key in (
                        "weight_financial",
                        "weight_customer",
                        "weight_internal_process",
                        "weight_learning_growth",
                    )
                }
                config["rounds_mode"] = "average"
                assert (
                    await client.put(
                        grades + "/config", json=config, headers=instructor
                    )
                ).status_code == 200
                report = (await client.get(grades, headers=instructor)).json()
                expected = round(sum(r["score"] for r in outcomes) / 10, 6)
                assert grade(report)["final_grade"] == expected
                export = await client.get(grades + "/export", headers=instructor)
                row = next(
                    r
                    for r in csv.DictReader(export.text.splitlines())
                    if r["team_name"] == "Team A"
                )
                assert float(row["final_grade"]) == expected
                assert round(float(row["cumulative_index"]), 6) == expected
                assert int(row["overall_rank"]) == grade(report)["rank"]
                assert float(row["final_realised_value"]) == outcomes[-1]["score"]
                assert row["comparison_group"] == report["comparison_group"]
            except Exception:
                print(
                    page.url,
                    (await page.locator("body").inner_text())[-800:],
                    errors,
                    flush=True,
                )
                raise
            finally:
                await browser.close()

    asyncio.run(exercise())
