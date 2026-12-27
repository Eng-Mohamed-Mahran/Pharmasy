#!/usr/bin/env python3
"""The two write paths not yet exercised on PostgreSQL: warehouse transfer and
controlled-drug rejection (plus the admin signature verification that unblocks it)."""
import json
import sys
import urllib.error
import urllib.request

BASE = "http://127.0.0.1:8000"


def call(method, path, body=None, token=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status, json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        raw = e.read().decode()
        try:
            return e.code, json.loads(raw or "{}")
        except Exception:
            return e.code, {"raw": raw}


def login(user, password):
    status, body = call("POST", "/api/auth/login", {"username": user, "password": password})
    assert status == 200, body
    return body["access_token"]


def detail(payload):
    d = payload.get("detail")
    if isinstance(d, dict):
        return d.get("code"), d.get("message")
    return None, d


print("== warehouse transfer ==")
wh = login("wh.delta", "wh123")
status, home = call("GET", "/api/warehouse", token=wh)
target = next((s for s in home["stock"] if s["qty"] > 100), None)
pharmacy_id = home["pharmacies"][0]["id"]
drug_id = target["drug"]["id"]
before_wh = target["qty"]
status, res = call("POST", "/api/warehouse/transfer",
                   {"drug_id": drug_id, "pharmacy_id": pharmacy_id, "qty": 15, "note": "VERIFY-TRANSFER"}, token=wh)
print("transfer ->", status, res.get("message") or res)
assert status == 200, res

status, home2 = call("GET", "/api/warehouse", token=wh)
after_wh = next(s["qty"] for s in home2["stock"] if s["drug"]["id"] == drug_id)
moves = [m for m in home2["movements"] if m["ref"] == "VERIFY-TRANSFER"]
print("warehouse stock %d -> %d, movement rows: %d" % (before_wh, after_wh, len(moves)))
assert after_wh == before_wh - 15 and len(moves) == 1

# over-transfer must be refused
status, res = call("POST", "/api/warehouse/transfer",
                   {"drug_id": drug_id, "pharmacy_id": pharmacy_id, "qty": 999999, "note": "VERIFY-OVER"}, token=wh)
print("over-transfer ->", status, res.get("detail") or res)
assert status == 409

print("== controlled drug (psychotropic) rejection ==")
pharmacist = login("tanta.nour", "pharm123")
status, presc = call("GET", "/api/prescriptions/RX-2026-0009", token=pharmacist)
item = presc["items"][0]
print("RX-2026-0009 status:", presc["status_label"], "| signature_verified:", presc["signature_verified"],
      "| drug:", item["drug"]["trade_ar"], item["drug"]["legal_label_ar"])
print("blockers:", [b["reason"] for b in presc["blockers"]])

status, res = call("POST", "/api/prescriptions/RX-2026-0009/dispense",
                   {"quantities": {str(item["id"]): 5}, "idem_key": "verify-controlled-1"}, token=pharmacist)
code, message = detail(res)
print("dispense without verified signature ->", status, code, "|", message)
assert status == 409 and code == "controlled", res

# admin verifies the signature, then the same dispense is allowed
admin = login("admin", "admin123")
status, res = call("POST", "/api/admin/prescriptions/RX-2026-0009/verify", {}, token=admin)
print("admin verify ->", status, res.get("message") or res)
assert status == 200

status, res = call("POST", "/api/prescriptions/RX-2026-0009/dispense",
                   {"quantities": {str(item["id"]): 5}, "idem_key": "verify-controlled-2"}, token=pharmacist)
print("dispense after verification ->", status, res.get("message") or detail(res)[1])
assert status == 200, res

# quantity cap for a controlled class is enforced
status, res = call("POST", "/api/prescriptions/RX-2026-0009/dispense",
                   {"quantities": {str(item["id"]): 500}, "idem_key": "verify-controlled-3"}, token=pharmacist)
code, message = detail(res)
print("over-quantity on controlled drug ->", status, code, "|", message)
assert status == 409

print("POST CHECKS PASSED")
