from copy import deepcopy

from app.transformation import operations as ops, workspace as ws
from scripts import audit_workspace
from test_ap_migration import content, reload, section, step


def test_catalogue():
    assert audit_workspace.render() == audit_workspace.OUTPUT.read_text()
    assert {key for key, role in ws.CORE.items() if role == ws.ERP} == set(ops.ERP)


def test_register_lifecycle(content):
    s = section(content, ops.CONTROL_PROFILE)

    def registers():
        firm = s.teams[0]
        original = deepcopy(firm.register)
        manifest = ws.manifest(firm)
        assert firm.register == original
        assert manifest["through_round"] == original["period"]
        return manifest["supplier_invoices"]

    step(s, [dict(buy="kingdee")])
    step(s)
    assert registers()["secondary"] is None
    assert registers()["active"]["product"] == "erp"
    step(s, [dict(ap_parallel="kingdee")])
    s = reload(s)
    r = registers()
    assert r["active"]["host"] == "server_room"
    assert r["secondary"]["phase"] == "parallel"
    for field, row in zip((r["active"], r["secondary"]), (
        s.teams[0].register["items"][0]["local"],
        ws.ap.trial(s.teams[0].register, "kingdee", True)["sample"][1],
    )):
        assert {x["field"] for x in field["fields"]} == row.keys()
    assert r["active"]["fields"][2]["format"] == "USD"
    assert r["secondary"]["fields"][2]["format"] == "cents"
    record = step(s, [dict(ap_transfer="kingdee")], kingdee=True)
    evidence = ws.manifest(s.teams[0], record)["supplier_invoices"]
    assert evidence["receipt_route"] == "file"
    assert evidence["last_complete"] is None
    s = reload(s)
    r = registers()
    assert r["active"]["product"] == "kingdee"
    assert r["secondary"]["phase"] == "standby"
    assert r["secondary"]["event_round"] == 4
    assert r["receipt_copies_pending"] > 0
    step(s, [dict(ap_lifecycle="rollback")])
    r = registers()
    assert r["active"]["product"] == "erp"
    assert r["secondary"]["product"] == "kingdee"
    assert r["secondary"]["phase"] == "standby"
    assert ws.manifest(s.teams[0], record)["supplier_invoices"]["receipt_route"] is None


def test_bound_host_and_retirement(content):
    s = section(content, ops.CONTROL_PROFILE)
    for option in ("onprem", "cloud", "custom_erp"):
        step(s, [dict(buy=option)])
    for _ in range(3):
        step(s)
    step(s, [dict(ap_parallel="custom_erp", host="onprem")])
    step(s, [dict(ap_transfer="custom_erp", host="onprem")])
    step(s)
    step(s, [dict(ap_lifecycle="retire")])
    r = ws.manifest(reload(s).teams[0])["supplier_invoices"]
    assert r["active"]["host"] == "onprem"
    assert r["secondary"] is None
    assert r["retired"] == ["erp"]


def test_connected_receipts_require_actual_delivery(content):
    s = section(content, ops.CONTROL_PROFILE)
    step(s, [dict(buy="kingdee")])
    step(s)
    step(s, [dict(ap_parallel="kingdee"), dict(buy="integration")])
    step(s, [dict(ap_transfer="kingdee")])
    step(s)
    record = step(s)
    r = ws.manifest(s.teams[0], record)["supplier_invoices"]
    assert r["receipt_route"] == "integration"
    assert r["last_feed"] == r["last_complete"] == 6
    record = step(s, kingdee=True)
    r = ws.manifest(s.teams[0], record)["supplier_invoices"]
    assert r["receipt_route"] == "integration"
    assert r["receipt_copies_pending"] > 0
    assert r["last_feed"] == 6
