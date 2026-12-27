"""HTTP API (FastAPI routers). All endpoints are under /api."""
import json
import secrets
from datetime import datetime
from typing import Literal

import qrcode
import qrcode.image.svg
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, Field
from sqlalchemy import func, or_, select, text
from sqlalchemy.orm import Session

from . import core, security, services

api = APIRouter(prefix="/api")

ROLE_LABEL = {"pharmacist": "صيدلي", "warehouse": "مسؤول مخزن", "admin": "إدارة"}
STATUS_LABEL = {"open": "بانتظار الصرف", "partially_dispensed": "مصروفة جزئياً", "dispensed": "مصروفة",
                "cancelled": "ملغاة", "expired": "منتهية"}


# --------------------------------------------------------------------------- serialisers
def user_json(db: Session, user: core.User) -> dict:
    data = {"id": user.id, "username": user.username, "full_name": user.full_name, "role": user.role,
            "role_label": ROLE_LABEL.get(user.role, user.role)}
    if user.pharmacy_id:
        ph = db.get(core.Pharmacy, user.pharmacy_id)
        data.update({"pharmacy_id": ph.id, "pharmacy_name": ph.name_ar, "governorate": ph.governorate,
                     "city": ph.city, "lat": ph.lat, "lon": ph.lon})
    if user.warehouse_id:
        wh = db.get(core.Warehouse, user.warehouse_id)
        data.update({"warehouse_id": wh.id, "warehouse_name": wh.name_ar, "governorate": wh.governorate,
                     "city": wh.city})
    return data


def drug_json(drug: core.Drug) -> dict:
    return {"id": drug.id, "key": drug.key, "trade_ar": drug.trade_ar, "trade_en": drug.trade_en,
            "ingredient": drug.ingredient, "ingredient_label": drug.ingredient_label,
            "strength": drug.strength, "form_en": drug.form_en, "form_ar": drug.form_ar,
            "manufacturer": drug.manufacturer, "drug_class": drug.drug_class, "price_egp": drug.price_egp,
            "legal_class": drug.legal_class, "legal_label_ar": drug.legal_label_ar,
            "valid_days": drug.valid_days, "refills": drug.refills, "rxcui": drug.rxcui}


def patient_json(patient: core.Patient) -> dict:
    return {"id": patient.id, "code": patient.code, "full_name": patient.full_name, "gender": patient.gender,
            "birth_year": patient.birth_year, "phone": patient.phone,
            "allergies": services.jloads(patient.allergies),
            "chronic_meds": services.jloads(patient.chronic_meds),
            "conditions": services.jloads(patient.conditions), "notes": patient.notes}


def item_json(item: core.PrescriptionItem) -> dict:
    return {"id": item.id, "drug": drug_json(item.drug), "dose": item.dose, "frequency": item.frequency,
            "qty_prescribed": item.qty_prescribed, "qty_dispensed": item.qty_dispensed,
            "remaining": item.qty_prescribed - item.qty_dispensed}


def prescription_json(db: Session, presc: core.Prescription, pharmacy_id: int | None = None) -> dict:
    items = presc.items
    warnings = services.safety_check(db, presc)
    blocks = services.blockers(db, presc, pharmacy_id)
    stock = {}
    if pharmacy_id:
        rows = db.execute(select(core.Stock).where(core.Stock.owner_type == "pharmacy",
                                                    core.Stock.owner_id == pharmacy_id,
                                                    core.Stock.drug_id.in_([i.drug_id for i in items]))).scalars()
        stock = {r.drug_id: r.qty for r in rows}
    nearest = {}
    pharmacy = db.get(core.Pharmacy, pharmacy_id) if pharmacy_id else None
    lat = pharmacy.lat if pharmacy else None
    lon = pharmacy.lon if pharmacy else None
    for it in items:
        if pharmacy_id and stock.get(it.drug_id, 0) < (it.qty_prescribed - it.qty_dispensed):
            nearest[str(it.id)] = services.nearest_with_stock(db, it.drug_id, lat, lon, limit=3,
                                                             exclude_pharmacy=pharmacy_id)
    return {
        "id": presc.id, "code": presc.code, "status": presc.status,
        "status_label": STATUS_LABEL.get(presc.status, presc.status),
        "patient": patient_json(presc.patient), "doctor_name": presc.doctor_name,
        "doctor_license": presc.doctor_license, "signature_verified": presc.signature_verified,
        "issued_at": presc.issued_at.isoformat(timespec="seconds"), "notes": presc.notes,
        "age_days": services.age_days(presc), "valid_days": services.valid_days_for(items),
        "qr_payload": "RXEG|%s|%s" % (presc.qr_token, presc.code),
        "items": [{**item_json(i), "stock_qty": stock.get(i.drug_id)} for i in items],
        "warnings": warnings, "blockers": blocks, "nearest": nearest,
        "dispensings": [{"id": d.id, "created_at": d.created_at.isoformat(timespec="seconds"),
                         "pharmacy": d.pharmacy.name_ar, "total_egp": d.total_egp, "status": d.status,
                         "items": [{"trade_ar": di.drug.trade_ar, "qty": di.qty} for di in d.items]}
                        for d in services.dispensings_of(db, presc.id)],
    }


# --------------------------------------------------------------------------- auth
class LoginIn(BaseModel):
    username: str
    password: str


@api.post("/auth/login")
def login(payload: LoginIn, db: Session = Depends(core.get_db)):
    user = db.execute(select(core.User).where(core.User.username == payload.username)).scalar_one_or_none()
    if not user or not user.active or not security.verify_password(payload.password, user.password_hash):
        raise HTTPException(401, "اسم المستخدم أو كلمة المرور غير صحيحة")
    services.audit(db, user.id, user.pharmacy_id, "login", "user", str(user.id), "دخول للمنظومة")
    return {"access_token": security.create_token(user), "token_type": "bearer", "user": user_json(db, user)}


@api.get("/auth/me")
def me(user: core.User = Depends(security.current_user), db: Session = Depends(core.get_db)):
    return user_json(db, user)


@api.get("/health")
def health(db: Session = Depends(core.get_db)):
    postgis = db.execute(text("select postgis_version()")).scalar()
    return {"status": "ok", "postgres": db.execute(text("select version()")).scalar().split(",")[0],
            "postgis": postgis}


# --------------------------------------------------------------------------- prescriptions
@api.get("/prescriptions")
def list_prescriptions(q: str = "", status: str = "", user: core.User = Depends(security.current_user),
                       db: Session = Depends(core.get_db)):
    stmt = select(core.Prescription).order_by(core.Prescription.issued_at.desc()).limit(60)
    if q:
        stmt = stmt.join(core.Patient).where(or_(core.Prescription.code.ilike(f"%{q}%"),
                                                 core.Patient.code.ilike(f"%{q}%"),
                                                 core.Patient.full_name.ilike(f"%{q}%")))
    if status:
        stmt = stmt.where(core.Prescription.status == status)
    rows = db.execute(stmt).scalars().all()
    return [{"code": p.code, "status": p.status, "status_label": STATUS_LABEL.get(p.status, p.status),
             "patient": p.patient.full_name, "patient_code": p.patient.code, "doctor": p.doctor_name,
             "items": len(p.items), "issued_at": p.issued_at.isoformat(timespec="seconds")} for p in rows]


@api.get("/prescriptions/{code}")
def get_prescription(code: str, user: core.User = Depends(security.current_user),
                     db: Session = Depends(core.get_db)):
    presc = db.execute(select(core.Prescription).where(core.Prescription.code == code)).scalar_one_or_none()
    if not presc:
        raise HTTPException(404, "الروشتة غير موجودة")
    return prescription_json(db, presc, user.pharmacy_id)


class NewItem(BaseModel):
    drug_id: int
    dose: str = ""
    qty: int = Field(gt=0)


class NewPrescription(BaseModel):
    patient_code: str
    doctor_id: int | None = None
    signature_verified: bool = True
    notes: str = ""
    items: list[NewItem]


@api.post("/prescriptions")
def create_prescription(payload: NewPrescription, user: core.User = Depends(security.require("pharmacist")),
                        db: Session = Depends(core.get_db)):
    patient = db.execute(select(core.Patient).where(core.Patient.code == payload.patient_code)).scalar_one_or_none()
    if not patient:
        raise HTTPException(400, "المريض غير موجود")
    if not payload.items:
        raise HTTPException(400, "أضف صنفاً واحداً على الأقل")
    doctor = db.get(core.Doctor, payload.doctor_id) if payload.doctor_id else None
    count = db.execute(select(func.count()).select_from(core.Prescription)).scalar() or 0
    code = "RX-%d-%04d" % (datetime.utcnow().year, count + 1)
    while db.execute(select(core.Prescription).where(core.Prescription.code == code)).scalar_one_or_none():
        count += 1
        code = "RX-%d-%04d" % (datetime.utcnow().year, count + 1)
    presc = core.Prescription(code=code, qr_token=secrets.token_hex(8), patient_id=patient.id,
                              doctor_id=doctor.id if doctor else None,
                              doctor_name=doctor.full_name if doctor else None,
                              doctor_license=doctor.license_no if doctor else None,
                              signature_verified=payload.signature_verified, notes=payload.notes,
                              created_by=user.id)
    db.add(presc)
    db.flush()
    for it in payload.items:
        if not db.get(core.Drug, it.drug_id):
            raise HTTPException(400, "دواء غير موجود: %s" % it.drug_id)
        db.add(core.PrescriptionItem(prescription_id=presc.id, drug_id=it.drug_id, dose=it.dose,
                                     qty_prescribed=it.qty))
    services.audit(db, user.id, user.pharmacy_id, "create_prescription", "prescription", code,
                   "إصدار روشتة إلكترونية بـ %d صنف" % len(payload.items))
    return {"code": code, "qr_payload": "RXEG|%s|%s" % (presc.qr_token, code)}


class DispenseIn(BaseModel):
    quantities: dict[str, int]
    note: str = ""
    idem_key: str | None = None


@api.post("/prescriptions/{code}/dispense")
async def dispense(code: str, payload: DispenseIn, user: core.User = Depends(security.require("pharmacist")),
                   db: Session = Depends(core.get_db)):
    if not user.pharmacy_id:
        raise HTTPException(400, "هذا الحساب غير مرتبط بصيدلية")
    try:
        dispensing = services.dispense(db, code, user.pharmacy_id, user.id,
                                       {int(k): v for k, v in payload.quantities.items()},
                                       payload.idem_key, payload.note)
    except services.DispenseError as exc:
        raise HTTPException(409, {"code": exc.code, "message": exc.message})
    presc = db.execute(select(core.Prescription).where(core.Prescription.code == code)).scalar_one()
    await services.hub.broadcast(code, {"type": "prescription_status",
                                        **services.prescription_status_payload(presc)})
    return {"ok": True, "dispensing_id": dispensing.id, "total_egp": dispensing.total_egp,
            "status": presc.status, "message": "تم الصرف وتسجيله في السجل."}


@api.get("/prescriptions/{code}/status")
def prescription_status(code: str, db: Session = Depends(core.get_db)):
    presc = db.execute(select(core.Prescription).where(core.Prescription.code == code)).scalar_one_or_none()
    if not presc:
        raise HTTPException(404, "الروشتة غير موجودة")
    return services.prescription_status_payload(presc)


@api.get("/prescriptions/{code}/qr.svg")
def qr_svg(code: str, db: Session = Depends(core.get_db)):
    presc = db.execute(select(core.Prescription).where(core.Prescription.code == code)).scalar_one_or_none()
    if not presc:
        raise HTTPException(404, "الروشتة غير موجودة")
    img = qrcode.make("RXEG|%s|%s" % (presc.qr_token, presc.code),
                      image_factory=qrcode.image.svg.SvgPathImage, box_size=10, border=2)
    import io
    buf = io.BytesIO()
    img.save(buf)
    return Response(buf.getvalue(), media_type="image/svg+xml")


@api.get("/prescriptions/{code}/qr.png")
def qr_png(code: str, db: Session = Depends(core.get_db)):
    presc = db.execute(select(core.Prescription).where(core.Prescription.code == code)).scalar_one_or_none()
    if not presc:
        raise HTTPException(404, "الروشتة غير موجودة")
    img = qrcode.make("RXEG|%s|%s" % (presc.qr_token, presc.code), box_size=10, border=2)
    import io
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return Response(buf.getvalue(), media_type="image/png",
                    headers={"Content-Disposition": 'inline; filename="%s.png"' % code})


@api.get("/scan")
def scan(payload: str = Query(...)):
    code = payload.split("|")[2] if payload.startswith("RXEG|") and len(payload.split("|")) >= 3 else payload
    return {"code": code}


@api.get("/doctors")
def list_doctors(db: Session = Depends(core.get_db)):
    rows = db.execute(select(core.Doctor).order_by(core.Doctor.full_name)).scalars().all()
    return [{"id": d.id, "full_name": d.full_name, "license_no": d.license_no,
             "specialty": d.specialty, "clinic": d.clinic} for d in rows]


# --------------------------------------------------------------------------- patients
@api.get("/patients")
def list_patients(q: str = "", user: core.User = Depends(security.current_user),
                  db: Session = Depends(core.get_db)):
    stmt = select(core.Patient).order_by(core.Patient.id).limit(60)
    if q:
        stmt = stmt.where(or_(core.Patient.full_name.ilike(f"%{q}%"), core.Patient.code.ilike(f"%{q}%"),
                              core.Patient.phone.ilike(f"%{q}%")))
    return [patient_json(p) for p in db.execute(stmt).scalars().all()]


class NewPatient(BaseModel):
    full_name: str
    gender: Literal["male", "female"] = "male"
    birth_year: int | None = None
    phone: str = ""
    allergies: list[str] = []
    chronic_meds: list[str] = []
    conditions: list[str] = []
    notes: str = ""


@api.post("/patients")
def create_patient(payload: NewPatient, user: core.User = Depends(security.require("pharmacist")),
                   db: Session = Depends(core.get_db)):
    count = db.execute(select(func.count()).select_from(core.Patient)).scalar() or 0
    code = "PT-%d" % (100000 + count + 1)
    while db.execute(select(core.Patient).where(core.Patient.code == code)).scalar_one_or_none():
        count += 1
        code = "PT-%d" % (100000 + count + 1)
    patient = core.Patient(code=code, full_name=payload.full_name, gender=payload.gender,
                           birth_year=payload.birth_year, phone=payload.phone,
                           allergies=json.dumps(payload.allergies), chronic_meds=json.dumps(payload.chronic_meds),
                           conditions=json.dumps(payload.conditions), notes=payload.notes)
    db.add(patient)
    services.audit(db, user.id, user.pharmacy_id, "create_patient", "patient", code, payload.full_name)
    return {"code": code, "message": "تم إصدار كود المريض: " + code}


@api.get("/patients/{code}")
def get_patient(code: str, user: core.User = Depends(security.current_user),
                db: Session = Depends(core.get_db)):
    patient = db.execute(select(core.Patient).where(core.Patient.code == code)).scalar_one_or_none()
    if not patient:
        raise HTTPException(404, "المريض غير موجود")
    prescs = db.execute(select(core.Prescription).where(core.Prescription.patient_id == patient.id)
                        .order_by(core.Prescription.issued_at.desc())).scalars().all()
    return {**patient_json(patient),
            "prescriptions": [{"code": p.code, "status": p.status,
                               "status_label": STATUS_LABEL.get(p.status, p.status),
                               "issued_at": p.issued_at.isoformat(timespec="seconds"),
                               "doctor": p.doctor_name, "items": len(p.items)} for p in prescs]}


@api.get("/patients/{code}/qr.png")
def patient_qr(code: str, db: Session = Depends(core.get_db)):
    """The patient's own code as a scannable QR (shown at the counter)."""
    patient = db.execute(select(core.Patient).where(core.Patient.code == code)).scalar_one_or_none()
    if not patient:
        raise HTTPException(404, "المريض غير موجود")
    img = qrcode.make("PTEG|%s" % patient.code, box_size=10, border=2)
    import io
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return Response(buf.getvalue(), media_type="image/png")


# --------------------------------------------------------------------------- drugs
@api.get("/drugs")
def list_drugs(q: str = "", page: int = 1, per: int = 20, user: core.User = Depends(security.current_user),
               db: Session = Depends(core.get_db)):
    page = max(1, page)
    stmt = select(core.DrugCatalog)
    if q:
        norm = services.ar_norm(q)
        like = f"%{norm}%"
        stmt = stmt.where(or_(core.DrugCatalog.name_en_norm.like(like), core.DrugCatalog.name_ar_norm.like(like),
                              func.lower(core.DrugCatalog.ingredient).like(f"%{q.lower()}%")))
    total = db.execute(select(func.count()).select_from(stmt.subquery())).scalar() or 0
    rows = db.execute(stmt.order_by(core.DrugCatalog.name_en).limit(per).offset((page - 1) * per)).scalars().all()
    return {"total": total, "page": page, "per": per, "results": [
        {"id": r.id, "name_en": r.name_en, "name_ar": r.name_ar, "ingredient": r.ingredient,
         "manufacturer": r.manufacturer, "drug_class": r.drug_class, "price_egp": r.price_egp} for r in rows]}


@api.get("/drugs/network")
def network_drugs(q: str = "", user: core.User = Depends(security.current_user),
                  db: Session = Depends(core.get_db)):
    stmt = select(core.Drug).order_by(core.Drug.trade_ar)
    if q:
        like = f"%{q}%"
        stmt = stmt.where(or_(core.Drug.trade_ar.ilike(like), core.Drug.trade_en.ilike(like),
                              core.Drug.ingredient.ilike(like)))
    return [drug_json(d) for d in db.execute(stmt.limit(120)).scalars().all()]


@api.get("/drugs/{drug_id}")
def get_drug(drug_id: int, lat: float | None = None, lon: float | None = None,
             user: core.User = Depends(security.current_user), db: Session = Depends(core.get_db)):
    drug = db.get(core.Drug, drug_id)
    if not drug:
        raise HTTPException(404, "الدواء غير موجود")
    ings = services.ingredients_of(drug)
    interactions = db.execute(select(core.Interaction).where(
        or_(core.Interaction.a_ingredient.in_(ings), core.Interaction.b_ingredient.in_(ings)))).scalars().all()
    return {**drug_json(drug),
            "interactions": [{"a": i.a_ingredient, "b": i.b_ingredient, "severity": i.severity,
                              "text_en": i.text_en, "source": i.source} for i in interactions],
            "availability": services.nearest_with_stock(db, drug_id, lat, lon, limit=12)}


@api.get("/drugs/{drug_id}/availability")
def availability(drug_id: int, lat: float | None = None, lon: float | None = None,
                 user: core.User = Depends(security.current_user), db: Session = Depends(core.get_db)):
    drug = db.get(core.Drug, drug_id)
    if not drug:
        raise HTTPException(404, "الدواء غير موجود")
    return {"drug": drug_json(drug),
            "results": services.nearest_with_stock(db, drug_id, lat, lon, limit=20,
                                                   exclude_pharmacy=user.pharmacy_id)}


# --------------------------------------------------------------------------- pharmacy / warehouse
@api.get("/pharmacy/dashboard")
def pharmacy_dashboard(user: core.User = Depends(security.require("pharmacist")),
                       db: Session = Depends(core.get_db)):
    return {"pharmacy": user_json(db, user), "stats": services.pharmacy_stats(db, user.pharmacy_id)}


@api.get("/pharmacy/inventory")
def inventory(user: core.User = Depends(security.require("pharmacist")), db: Session = Depends(core.get_db)):
    rows = db.execute(select(core.Stock, core.Drug).join(core.Drug, core.Drug.id == core.Stock.drug_id)
                      .where(core.Stock.owner_type == "pharmacy", core.Stock.owner_id == user.pharmacy_id)
                      .order_by(core.Stock.qty.asc())).all()
    return [{"drug": drug_json(d), "qty": s.qty, "price_egp": s.price_egp} for s, d in rows]


@api.get("/warehouse")
def warehouse_home(user: core.User = Depends(security.require("warehouse", "admin")),
                   db: Session = Depends(core.get_db)):
    wh_id = user.warehouse_id or 1
    wh = db.get(core.Warehouse, wh_id)
    rows = db.execute(select(core.Stock, core.Drug).join(core.Drug, core.Drug.id == core.Stock.drug_id)
                      .where(core.Stock.owner_type == "warehouse", core.Stock.owner_id == wh_id)
                      .order_by(core.Stock.qty.asc())).all()
    moves = db.execute(select(core.StockMovement).where(
        or_(core.StockMovement.from_type == "warehouse", core.StockMovement.to_type == "warehouse")
    ).order_by(core.StockMovement.created_at.desc()).limit(20)).scalars().all()
    pharmacies = db.execute(select(core.Pharmacy).order_by(core.Pharmacy.name_ar)).scalars().all()
    return {"warehouse": {"id": wh.id, "name_ar": wh.name_ar, "governorate": wh.governorate, "city": wh.city},
            "stock": [{"drug": drug_json(d), "qty": s.qty} for s, d in rows],
            "movements": [{"created_at": m.created_at.isoformat(timespec="seconds"), "trade_ar": m.drug.trade_ar,
                           "qty": m.qty, "kind": m.kind, "ref": m.ref} for m in moves],
            "pharmacies": [{"id": p.id, "name_ar": p.name_ar, "city": p.city} for p in pharmacies]}


class TransferIn(BaseModel):
    drug_id: int
    pharmacy_id: int
    qty: int = Field(gt=0)
    note: str = ""


@api.post("/warehouse/transfer")
def warehouse_transfer(payload: TransferIn, user: core.User = Depends(security.require("warehouse", "admin")),
                       db: Session = Depends(core.get_db)):
    try:
        services.transfer_stock(db, payload.drug_id, user.warehouse_id or 1, payload.pharmacy_id, payload.qty,
                                user.id, payload.note)
    except services.StockError as exc:
        raise HTTPException(409, str(exc))
    return {"ok": True, "message": "تم نقل الرصيد."}


class ReceiveIn(BaseModel):
    drug_id: int
    qty: int = Field(gt=0)
    note: str = ""


@api.post("/warehouse/receive")
def warehouse_receive(payload: ReceiveIn, user: core.User = Depends(security.require("warehouse", "admin")),
                      db: Session = Depends(core.get_db)):
    services.receive_stock(db, payload.drug_id, user.warehouse_id or 1, payload.qty, user.id, payload.note)
    return {"ok": True, "message": "تم تسجيل التوريد."}


# --------------------------------------------------------------------------- admin
@api.get("/admin/dashboard")
def admin_dashboard(user: core.User = Depends(security.require("admin")), db: Session = Depends(core.get_db)):
    return services.admin_stats(db)


@api.get("/admin/network")
def admin_network(user: core.User = Depends(security.require("admin")), db: Session = Depends(core.get_db)):
    pharmacies = db.execute(select(core.Pharmacy).order_by(core.Pharmacy.governorate)).scalars().all()
    warehouses = db.execute(select(core.Warehouse)).scalars().all()
    out = []
    for p in pharmacies:
        skus = db.execute(select(func.count()).select_from(core.Stock).where(
            core.Stock.owner_type == "pharmacy", core.Stock.owner_id == p.id, core.Stock.qty > 0)).scalar()
        disp = db.execute(select(func.count()).select_from(core.Dispensing).where(
            core.Dispensing.pharmacy_id == p.id)).scalar()
        out.append({"id": p.id, "name_ar": p.name_ar, "license_no": p.license_no, "city": p.city,
                    "governorate": p.governorate, "phone": p.phone, "skus": skus, "dispensings": disp})
    return {"pharmacies": out,
            "warehouses": [{"id": w.id, "name_ar": w.name_ar, "license_no": w.license_no, "city": w.city,
                            "governorate": w.governorate} for w in warehouses]}


@api.get("/admin/users")
def admin_users(user: core.User = Depends(security.require("admin")), db: Session = Depends(core.get_db)):
    rows = db.execute(select(core.User).order_by(core.User.role, core.User.id)).scalars().all()
    out = []
    for u in rows:
        place = ""
        if u.pharmacy_id and db.get(core.Pharmacy, u.pharmacy_id):
            place = db.get(core.Pharmacy, u.pharmacy_id).name_ar
        elif u.warehouse_id and db.get(core.Warehouse, u.warehouse_id):
            place = db.get(core.Warehouse, u.warehouse_id).name_ar
        out.append({"id": u.id, "full_name": u.full_name, "username": u.username,
                    "role": u.role, "role_label": ROLE_LABEL.get(u.role, u.role), "place": place,
                    "active": u.active})
    return out


@api.get("/admin/audit")
def admin_audit(user: core.User = Depends(security.require("admin")), db: Session = Depends(core.get_db)):
    rows = db.execute(select(core.AuditLog).order_by(core.AuditLog.ts.desc()).limit(200)).scalars().all()
    return [{"ts": a.ts.isoformat(timespec="seconds"), "action": a.action, "entity": a.entity,
             "entity_id": a.entity_id, "detail": a.detail,
             "user": (db.get(core.User, a.user_id).full_name if a.user_id else ""),
             "pharmacy": (db.get(core.Pharmacy, a.pharmacy_id).name_ar if a.pharmacy_id else "")} for a in rows]


@api.get("/admin/blocked")
def admin_blocked(user: core.User = Depends(security.require("admin")), db: Session = Depends(core.get_db)):
    rows = db.execute(select(core.BlockedAttempt).order_by(core.BlockedAttempt.ts.desc()).limit(200)).scalars().all()
    return [{"ts": b.ts.isoformat(timespec="seconds"), "reason": b.reason, "detail": b.detail,
             "code": (db.get(core.Prescription, b.prescription_id).code if b.prescription_id else ""),
             "pharmacy": (db.get(core.Pharmacy, b.pharmacy_id).name_ar if b.pharmacy_id else "")} for b in rows]


@api.post("/admin/prescriptions/{code}/verify")
def admin_verify(code: str, user: core.User = Depends(security.require("admin")), db: Session = Depends(core.get_db)):
    presc = db.execute(select(core.Prescription).where(core.Prescription.code == code)).scalar_one_or_none()
    if not presc:
        raise HTTPException(404, "الروشتة غير موجودة")
    presc.signature_verified = True
    services.audit(db, user.id, None, "verify_signature", "prescription", code,
                   "تم التحقق من توقيع الطبيب بواسطة الإدارة")
    return {"ok": True, "message": "تم توثيق توقيع الطبيب"}


@api.get("/meta")
def meta(db: Session = Depends(core.get_db)):
    """Public reference data the login screen and forms need."""
    return {"pharmacies": db.execute(select(func.count()).select_from(core.Pharmacy)).scalar(),
            "drugs": db.execute(select(func.count()).select_from(core.Drug)).scalar(),
            "catalog": db.execute(select(func.count()).select_from(core.DrugCatalog)).scalar()}
