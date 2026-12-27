#!/usr/bin/env python3
"""End-to-end API check for the FastAPI backend (run with the server up on :8000)."""
import asyncio
import json
import sys
import urllib.error
import urllib.request

BASE = "http://127.0.0.1:8000"


def call(method, path, body=None, token=None, expect=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            payload = json.loads(r.read().decode() or "{}")
            status = r.status
    except urllib.error.HTTPError as e:
        payload = json.loads(e.read().decode() or "{}")
        status = e.code
    if expect and status != expect:
        print("FAIL %s %s -> %s %s" % (method, path, status, str(payload)[:200]))
        sys.exit(1)
    return status, payload


print("health:", call("GET", "/api/health")[1])
st, login = call("POST", "/api/auth/login", {"username": "cairo.misr", "password": "pharm123"}, expect=200)
tok = login["access_token"]
print("login ok:", login["user"]["full_name"], "| pharmacy:", login["user"]["pharmacy_name"])

st, presc = call("GET", "/api/prescriptions/RX-2026-0007", token=tok, expect=200)
print("prescription:", presc["code"], presc["status_label"], "| items:", len(presc["items"]),
      "| warnings:", len(presc["warnings"]), "| nearest lookups:", list(presc["nearest"].keys()))
zith = [i for i in presc["items"] if i["drug"]["trade_ar"] == "زيثروماكس"][0]
print("missing drug nearest:", [(n["name"], n["distance_km"], n["qty"]) for n in presc["nearest"][str(zith["id"])]])

st, avail = call("GET", "/api/drugs/%d/availability?lat=30.0511&lon=31.3656" % zith["drug"]["id"], token=tok, expect=200)
print("postgis availability rows:", len(avail["results"]), "first:", avail["results"][0]["name"],
      avail["results"][0]["distance_km"], "km")

# over-quantity must be refused
first = presc["items"][0]
st, err = call("POST", "/api/prescriptions/RX-2026-0007/dispense",
               {"quantities": {str(first["id"]): first["remaining"] + 5}, "idem_key": "t-over"}, token=tok)
print("over-quantity ->", st, err.get("detail", {}).get("code") if isinstance(err.get("detail"), dict) else err)
assert st == 409, "over-quantity was not blocked"

# valid partial dispense
st, ok = call("POST", "/api/prescriptions/RX-2026-0007/dispense",
              {"quantities": {str(first["id"]): 4}, "idem_key": "t-ok-1", "note": "اختبار"}, token=tok, expect=200)
print("dispense ->", ok)

# replay same idempotency key must be refused
st, dup = call("POST", "/api/prescriptions/RX-2026-0007/dispense",
               {"quantities": {str(first["id"]): 4}, "idem_key": "t-ok-1"}, token=tok)
print("replay ->", st, dup.get("detail", {}).get("code") if isinstance(dup.get("detail"), dict) else dup)
assert st == 409


async def ws_check():
    import websockets
    async with websockets.connect("ws://127.0.0.1:8000/ws/prescriptions/RX-2026-0007?token=" + tok) as ws:
        hello = json.loads(await asyncio.wait_for(ws.recv(), timeout=10))
        print("ws hello:", hello["type"], hello["status"])
        # trigger a dispense from the "other pharmacist" and expect a push
        call("POST", "/api/prescriptions/RX-2026-0007/dispense",
             {"quantities": {str(presc["items"][1]["id"]): 2}, "idem_key": "t-ws-1"}, token=tok)
        push = json.loads(await asyncio.wait_for(ws.recv(), timeout=10))
        print("ws push:", push["type"], push["status"], list(push["items"].items())[:2])


asyncio.run(ws_check())
print("ALL API CHECKS PASSED")
