#!/usr/bin/env python3
"""Concurrency proof on PostgreSQL: 20 threads dispense the same 10-unit item at once.

    python3 scripts/concurrency_test_pg.py

Exactly one may succeed. The others must be refused (over_qty / closed).
Row locking: SELECT ... FOR UPDATE OF prescription_items serialises the
read-check-write of qty_dispensed.
"""
import os
import sys
import threading
from datetime import datetime

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "backend"))

from sqlalchemy import select, text  # noqa: E402

from app import core, services  # noqa: E402

THREADS = 20
QTY = 10
PHARMACY = 1
PHARMACIST = 2

db = core.SessionLocal()
drug = db.execute(select(core.Drug).where(core.Drug.key == "panadol-extra-500mg")).scalar_one()
patient = core.Patient(code="PT-CONC", full_name="مريض اختبار التزامن")
db.add(patient)
db.flush()
presc = core.Prescription(code="RX-CONC-9999", qr_token="conc-token-9999", patient_id=patient.id,
                          doctor_name="د. اختبار", doctor_license="EG-000000", signature_verified=True,
                          issued_at=datetime.utcnow(), status="open")
db.add(presc)
db.flush()
item = core.PrescriptionItem(prescription_id=presc.id, drug_id=drug.id, qty_prescribed=QTY)
db.add(item)
db.flush()
db.execute(text("UPDATE stock SET qty = 500 WHERE owner_type='pharmacy' AND owner_id=:ph AND drug_id=:d"),
           {"ph": PHARMACY, "d": drug.id})
db.commit()
item_id = item.id
code = presc.code
db.close()

results: list[tuple[bool, str, str]] = []
lock = threading.Lock()


def worker(n: int) -> None:
    session = core.SessionLocal()
    try:
        services.dispense(session, code, PHARMACY, PHARMACIST, {item_id: QTY}, idem_key=f"conc-{n}")
        outcome = (True, "ok", "")
    except services.DispenseError as exc:
        outcome = (False, exc.code, exc.message)
    except Exception as exc:                                    # noqa: BLE001
        outcome = (False, "error", str(exc)[:120])
    finally:
        session.close()
    with lock:
        results.append(outcome)


threads = [threading.Thread(target=worker, args=(i,)) for i in range(THREADS)]
[t.start() for t in threads]
[t.join() for t in threads]

ok = [r for r in results if r[0]]
bad = [r for r in results if not r[0]]
db = core.SessionLocal()
final = db.execute(select(core.PrescriptionItem).where(core.PrescriptionItem.id == item_id)).scalar_one()
stock = db.execute(text("SELECT qty FROM stock WHERE owner_type='pharmacy' AND owner_id=:ph AND drug_id=:d"),
                   {"ph": PHARMACY, "d": drug.id}).scalar()
dispensings = db.execute(text("SELECT count(*) FROM dispensings WHERE prescription_id=(SELECT id FROM prescriptions WHERE code=:c)"),
                         {"c": code}).scalar()

print("محاولات متزامنة: %d · نجحت: %d · رُفضت: %d" % (THREADS, len(ok), len(bad)))
for kind in sorted({r[1] for r in bad}):
    print("   سبب الرفض: %s — مثال: %s" % (kind, [r[2] for r in bad if r[1] == kind][0][:90]))
print("المصروف فعلياً: %d من %d · عدد عمليات الصرف المسجلة: %d · رصيد الصيدلية: %d"
      % (final.qty_dispensed, final.qty_prescribed, dispensings, stock))

# cleanup the scratch prescription
db.execute(text("DELETE FROM dispensing_items WHERE dispensing_id IN (SELECT id FROM dispensings WHERE prescription_id=(SELECT id FROM prescriptions WHERE code=:c))"), {"c": code})
db.execute(text("DELETE FROM dispensings WHERE prescription_id=(SELECT id FROM prescriptions WHERE code=:c)"), {"c": code})
db.execute(text("DELETE FROM prescription_items WHERE prescription_id=(SELECT id FROM prescriptions WHERE code=:c)"), {"c": code})
db.execute(text("DELETE FROM prescriptions WHERE code=:c"), {"c": code})
db.execute(text("DELETE FROM patients WHERE code='PT-CONC'"))
db.commit()
db.close()

assert final.qty_dispensed == QTY, "ledger over-dispensed!"
assert len(ok) == 1, "more than one concurrent dispense succeeded"
print("النتيجة: سجل الصرف منع الصرف المزدوج على PostgreSQL ✔")
