"""Business logic: dispensing ledger (row locking), safety checks, PostGIS distance,
stock movement, reporting and the WebSocket live-status hub."""
import json
import math
from datetime import datetime, timedelta
from typing import Iterable

from sqlalchemy import and_, func, or_, select, text
from sqlalchemy.orm import Session

from . import core

# --------------------------------------------------------------------------- helpers
AR_MAP = {"أ": "ا", "إ": "ا", "آ": "ا", "ى": "ي", "ؤ": "و", "ئ": "ي", "ة": "ه"}


def ar_norm(value: str | None) -> str:
    if not value:
        return ""
    t = value.lower()
    for a, b in AR_MAP.items():
        t = t.replace(a, b)
    t = "".join(ch for ch in t if not ("\u064b" <= ch <= "\u0652"))
    return " ".join(t.split())


def jloads(value) -> list:
    if isinstance(value, list):
        return value
    try:
        return json.loads(value or "[]")
    except Exception:
        return []


ALLERGY_CLASSES = {
    "penicillin": {"amoxicillin", "clavulanic", "ampicillin", "penicillin"},
    "nsaid": {"ibuprofen", "diclofenac", "piroxicam", "meloxicam", "celecoxib", "aspirin", "mefenamic"},
    "sulfa": {"sulfamethoxazole", "cotrimoxazole", "sulfadiazine"},
    "cephalosporin": {"cefuroxime", "ceftriaxone", "cephalexin"},
    "macrolide": {"azithromycin", "clarithromycin", "erythromycin"},
}

# curated clinical rules (documented in README as hand-written, not dataset-derived)
CONDITION_RULES = [
    ("asthma", {"bisoprolol", "metoprolol"}, "severe", "حاصرات بيتا قد تسبب ضيقاً في الشعب لمرضى الربو"),
    ("asthma", {"aspirin", "ibuprofen", "diclofenac", "piroxicam", "meloxicam", "celecoxib"}, "moderate",
     "مضادات الالتهاب غير الستيرويدية قد تثير نوبات ربو"),
    ("ckd", {"metformin"}, "moderate", "يجب مراجعة جرعة الميتفورمين أو إيقافه في القصور الكلوي"),
    ("ckd", {"ibuprofen", "diclofenac", "piroxicam", "meloxicam", "celecoxib", "aspirin"}, "severe",
     "مضادات الالتهاب قد تزيد تدهور وظائف الكلى"),
    ("ckd", {"enoxaparin"}, "moderate", "الجرعة تحتاج تعديلاً حسب وظائف الكلى"),
    ("pregnancy", {"warfarin", "isotretinoin", "doxycycline", "ciprofloxacin", "levofloxacin",
                   "lisinopril", "captopril", "losartan"}, "severe", "دواء غير آمن في الحمل - يحتاج بديلاً"),
    ("pregnancy", {"ibuprofen", "diclofenac", "piroxicam", "meloxicam", "celecoxib"}, "moderate",
     "مضادات الالتهاب غير مستحبة في الحمل"),
    ("diabetes", {"prednisolone", "dexamethasone"}, "moderate", "الكورتيزون يرفع سكر الدم - متابعة إضافية"),
]

CONTROLLED_LIMITS = {"narcotic": 30, "psychotropic": 90, "special": 90}
CONTROLLED_LABEL = {"narcotic": "مخدر", "psychotropic": "مؤثر عقلي", "special": "صرف مقيد", "none": "عادي"}
SEVERITY_ORDER = {"severe": 0, "moderate": 1, "minor": 2}
SEVERITY_LABEL = {"severe": "خطير", "moderate": "متوسط", "minor": "بسيط"}


def ingredients_of(drug: core.Drug) -> list[str]:
    return [p.strip() for p in (drug.ingredient or "").split("+") if p.strip()]


def valid_days_for(items: Iterable[core.PrescriptionItem]) -> int:
    days = [i.drug.valid_days for i in items
            if i.drug.legal_class in ("narcotic", "psychotropic", "special") and i.drug.valid_days]
    return max(days) if days else 30


def age_days(presc: core.Prescription) -> int:
    return (datetime.utcnow() - presc.issued_at).days


def interactions_for(db: Session, ingredients: list[str]) -> list[core.Interaction]:
    ings = sorted({i for i in ingredients if i})
    if len(ings) < 2:
        return []
    rows = db.execute(select(core.Interaction).where(
        core.Interaction.a_ingredient.in_(ings), core.Interaction.b_ingredient.in_(ings))).scalars().all()
    return [r for r in rows if r.a_ingredient != r.b_ingredient]


def safety_check(db: Session, presc: core.Prescription) -> list[dict]:
    items = presc.items
    patient = presc.patient
    allergies = jloads(patient.allergies)
    chronic = jloads(patient.chronic_meds)
    conditions = jloads(patient.conditions)
    warnings: list[dict] = []

    prescribed = [i for it in items for i in ingredients_of(it.drug)]
    seen_pairs = set()
    for pair in interactions_for(db, prescribed):
        seen_pairs.add((pair.a_ingredient, pair.b_ingredient))
        warnings.append({"kind": "interaction", "severity": pair.severity,
                         "title": "تفاعل دوائي: %s + %s" % (pair.a_ingredient, pair.b_ingredient),
                         "detail": pair.text_en, "source": pair.source})
    for pair in interactions_for(db, prescribed + chronic):
        if (pair.a_ingredient, pair.b_ingredient) in seen_pairs:
            continue
        in_rx = pair.a_ingredient in prescribed or pair.b_ingredient in prescribed
        with_chronic = pair.a_ingredient in chronic or pair.b_ingredient in chronic
        if not (in_rx and with_chronic):
            continue
        warnings.append({"kind": "interaction", "severity": pair.severity,
                         "title": "تفاعل مع دواء المريض الدائم: %s + %s" % (pair.a_ingredient, pair.b_ingredient),
                         "detail": pair.text_en, "source": pair.source})

    for it in items:
        for ing in ingredients_of(it.drug):
            for allergy in allergies:
                if ing == allergy or ing in ALLERGY_CLASSES.get(allergy, set()):
                    warnings.append({"kind": "allergy", "severity": "severe",
                                     "title": "حساسية مسجلة: %s" % it.drug.trade_ar,
                                     "detail": "ملف المريض يسجل حساسية من «%s» والمادة الفعالة في الدواء «%s»."
                                               % (allergy, ing),
                                     "source": "ملف المريض %s" % patient.code})
            for cond, ings, sev, msg in CONDITION_RULES:
                if cond in conditions and ing in ings:
                    warnings.append({"kind": "condition", "severity": sev,
                                     "title": "تحذير حسب حالة المريض: %s" % it.drug.trade_ar,
                                     "detail": msg, "source": "ملف المريض %s (%s)" % (patient.code, cond)})

    seen: dict[str, list[str]] = {}
    for it in items:
        for ing in ingredients_of(it.drug):
            seen.setdefault(ing, []).append(it.drug.trade_ar)
    for ing, names in seen.items():
        if len(names) > 1:
            warnings.append({"kind": "duplicate", "severity": "moderate",
                             "title": "تكرار نفس المادة الفعالة: %s" % ing,
                             "detail": "الروشتة تحتوي أكثر من دواء بنفس المادة الفعالة: %s" % "، ".join(names),
                             "source": "فحص آلي على الروشتة"})

    for it in items:
        legal = it.drug.legal_class
        if legal == "none":
            continue
        if not presc.doctor_license:
            warnings.append({"kind": "controlled", "severity": "severe",
                             "title": "دواء مقيد بدون بيانات الطبيب: %s" % it.drug.trade_ar,
                             "detail": "لا يمكن صرف دواء %s بدون رقم ترخيص الطبيب." % CONTROLLED_LABEL[legal],
                             "source": "قواعد الصرف"})
        if not presc.signature_verified:
            warnings.append({"kind": "controlled", "severity": "severe",
                             "title": "توقيع الطبيب غير مُتحقق منه: %s" % it.drug.trade_ar,
                             "detail": "الدواء من فئة «%s» ويشترط التحقق من التوقيع قبل الصرف."
                                       % CONTROLLED_LABEL[legal], "source": "قواعد الصرف"})
        if it.qty_prescribed > CONTROLLED_LIMITS.get(legal, 90):
            warnings.append({"kind": "controlled", "severity": "severe",
                             "title": "كمية أكبر من المسموح: %s" % it.drug.trade_ar,
                             "detail": "الحد الأقصى للصرف من فئة «%s» هو %d وحدة، والمطلوب %d."
                                       % (CONTROLLED_LABEL[legal], CONTROLLED_LIMITS.get(legal, 90),
                                          it.qty_prescribed),
                             "source": "قواعد الصرف"})

    days = valid_days_for(items)
    if age_days(presc) > days:
        warnings.append({"kind": "expiry", "severity": "severe", "title": "الروشتة منتهية الصلاحية",
                         "detail": "مضى على إصدار الروشتة %d يوم والصلاحية %d يوم." % (age_days(presc), days),
                         "source": "قواعد الصرف"})

    dedup, seen_keys = [], set()
    for w in warnings:
        key = (w["kind"], w["title"])
        if key in seen_keys:
            continue
        seen_keys.add(key)
        dedup.append(w)
    dedup.sort(key=lambda w: SEVERITY_ORDER.get(w["severity"], 3))
    return dedup


def dispensings_of(db: Session, prescription_id: int) -> list[core.Dispensing]:
    return db.execute(select(core.Dispensing).where(core.Dispensing.prescription_id == prescription_id)
                      .order_by(core.Dispensing.created_at.desc())).scalars().all()


def refills_used(db: Session, item_id: int) -> int:
    return db.execute(select(func.count(func.distinct(core.DispensingItem.dispensing_id)))
                      .where(core.DispensingItem.prescription_item_id == item_id)).scalar() or 0


def blockers(db: Session, presc: core.Prescription, pharmacy_id: int | None) -> list[dict]:
    out: list[dict] = []
    if presc.status in ("dispensed", "cancelled"):
        out.append({"reason": "الروشتة %s" % ("مصروفة بالكامل" if presc.status == "dispensed" else "ملغاة"),
                    "detail": "لا يمكن صرف روشتة مغلقة."})
    if age_days(presc) > valid_days_for(presc.items):
        out.append({"reason": "وصفة منتهية",
                    "detail": "الروشتة أقدم من %d يوم." % valid_days_for(presc.items)})
    for it in presc.items:
        legal = it.drug.legal_class
        if legal == "none":
            continue
        if not presc.doctor_license:
            out.append({"reason": "دواء مقيد بدون ترخيص طبيب", "detail": it.drug.trade_ar})
        if not presc.signature_verified:
            out.append({"reason": "توقيع الطبيب غير مُتحقق منه", "detail": it.drug.trade_ar})
        if it.qty_prescribed > CONTROLLED_LIMITS.get(legal, 90):
            out.append({"reason": "كمية أكبر من المسموح قانوناً", "detail": it.drug.trade_ar})
        if legal in ("narcotic", "psychotropic") and refills_used(db, it.id) > it.drug.refills:
            out.append({"reason": "تجاوز عدد مرات الصرف المسموح",
                        "detail": "%s (مسموح %d مرة)" % (it.drug.trade_ar, it.drug.refills + 1)})
    return out


# --------------------------------------------------------------------------- dispensing
class DispenseError(Exception):
    def __init__(self, code: str, message: str):
        self.code = code
        self.message = message
        super().__init__(message)


def dispense(db: Session, presc_code: str, pharmacy_id: int, pharmacist_id: int,
             quantities: dict[int, int], idem_key: str | None, note: str = "") -> core.Dispensing:
    """Atomically dispense. Row locks on prescription + items make the
    check-then-write safe: a concurrent dispenser blocks until this commits and
    then sees the updated qty_dispensed."""
    quantities = {int(k): int(v) for k, v in quantities.items() if int(v) > 0}
    if not quantities:
        raise DispenseError("empty", "لم يتم تحديد أي كمية للصرف.")

    if idem_key:
        dup = db.execute(select(core.Dispensing).where(core.Dispensing.idem_key == idem_key)).scalar_one_or_none()
        if dup:
            raise DispenseError("duplicate_submit", "تم إرسال نفس عملية الصرف بالفعل (منع التكرار التلقائي).")

    # lock the prescription row, then every item row (SELECT ... FOR UPDATE)
    presc = db.execute(select(core.Prescription).where(core.Prescription.code == presc_code)
                       .with_for_update(of=core.Prescription)).scalar_one_or_none()
    if not presc:
        raise DispenseError("not_found", "الروشتة غير موجودة.")
    items = {i.id: i for i in db.execute(select(core.PrescriptionItem)
                                         .where(core.PrescriptionItem.prescription_id == presc.id)
                                         .with_for_update(of=core.PrescriptionItem)).scalars().all()}
    if presc.status in ("dispensed", "cancelled"):
        raise DispenseError("closed", "الروشتة %s بالفعل."
                            % ("مصروفة بالكامل" if presc.status == "dispensed" else "ملغاة"))
    days = valid_days_for(presc.items)
    if age_days(presc) > days:
        log_blocked(db, pharmacist_id, pharmacy_id, presc.id, "وصفة منتهية", presc.code)
        raise DispenseError("expired", "الروشتة منتهية الصلاحية (%d يوم)." % days)

    total = 0.0
    lines = []
    for item_id, qty in quantities.items():
        it = items.get(item_id)
        if not it:
            raise DispenseError("bad_item", "بند غير موجود في الروشتة.")
        legal = it.drug.legal_class
        if legal != "none":
            if not presc.doctor_license:
                log_blocked(db, pharmacist_id, pharmacy_id, presc.id, "دواء مقيد بدون ترخيص طبيب", it.drug.trade_ar)
                raise DispenseError("controlled", "دواء مقيد بدون رقم ترخيص الطبيب: %s" % it.drug.trade_ar)
            if not presc.signature_verified:
                log_blocked(db, pharmacist_id, pharmacy_id, presc.id, "دواء مقيد بدون تحقق من التوقيع", it.drug.trade_ar)
                raise DispenseError("controlled", "يلزم التحقق من توقيع الطبيب قبل صرف %s" % it.drug.trade_ar)
            limit = CONTROLLED_LIMITS.get(legal, 90)
            if qty > limit or it.qty_prescribed > limit:
                log_blocked(db, pharmacist_id, pharmacy_id, presc.id, "كمية أكبر من المسموح", it.drug.trade_ar)
                raise DispenseError("controlled", "الكمية تتجاوز الحد المسموح لـ %s (%d)" % (it.drug.trade_ar, limit))
            if legal in ("narcotic", "psychotropic") and refills_used(db, it.id) > it.drug.refills:
                log_blocked(db, pharmacist_id, pharmacy_id, presc.id, "تجاوز مرات الصرف المسموح", it.drug.trade_ar)
                raise DispenseError("controlled", "تم صرف %s الحد الأقصى من المرات المسموح بها" % it.drug.trade_ar)
        remaining = it.qty_prescribed - it.qty_dispensed
        if qty > remaining:
            log_blocked(db, pharmacist_id, pharmacy_id, presc.id,
                        "تجاوز الكمية المسموحة" if remaining else "صرف مزدوج لنفس البند",
                        "%s: المطلوب %d والمتبقي %d" % (it.drug.trade_ar, qty, remaining))
            raise DispenseError("over_qty", "لا يمكن صرف %d من %s — المتبقي %d فقط."
                                % (qty, it.drug.trade_ar, remaining))
        stock = db.execute(select(core.Stock).where(
            core.Stock.owner_type == "pharmacy", core.Stock.owner_id == pharmacy_id,
            core.Stock.drug_id == it.drug_id).with_for_update()).scalar_one_or_none()
        if not stock or stock.qty < qty:
            log_blocked(db, pharmacist_id, pharmacy_id, presc.id, "لا يوجد رصيد كافٍ", it.drug.trade_ar)
            raise DispenseError("no_stock", "لا يوجد رصيد كافٍ من %s في الصيدلية." % it.drug.trade_ar)
        unit = float(stock.price_egp or 0)
        stock.qty -= qty
        it.qty_dispensed += qty
        total += unit * qty
        lines.append((it, qty, unit))
        db.add(core.StockMovement(drug_id=it.drug_id, qty=-qty, from_type="pharmacy", from_id=pharmacy_id,
                                  kind="dispense", ref=presc.code, created_by=pharmacist_id))

    dispensing = core.Dispensing(prescription_id=presc.id, pharmacy_id=pharmacy_id, pharmacist_id=pharmacist_id,
                                 total_egp=round(total, 2), note=note, idem_key=idem_key)
    db.add(dispensing)
    db.flush()
    for it, qty, unit in lines:
        db.add(core.DispensingItem(dispensing_id=dispensing.id, prescription_item_id=it.id, drug_id=it.drug_id,
                                   qty=qty, unit_price=unit, line_total=round(unit * qty, 2)))

    rows = db.execute(select(core.PrescriptionItem).where(
        core.PrescriptionItem.prescription_id == presc.id)).scalars().all()
    if all(r.qty_dispensed >= r.qty_prescribed for r in rows):
        presc.status = "dispensed"
        dispensing.status = "completed"
    elif any(r.qty_dispensed > 0 for r in rows):
        presc.status = "partially_dispensed"
        dispensing.status = "partial"
    db.add(core.AuditLog(user_id=pharmacist_id, pharmacy_id=pharmacy_id, action="dispense",
                         entity="prescription", entity_id=presc.code,
                         detail="صرف %d صنف بإجمالي %.2f ج.م" % (len(lines), total)))
    db.commit()
    db.refresh(dispensing)
    return dispensing


def log_blocked(db: Session, user_id: int | None, pharmacy_id: int | None, prescription_id: int | None,
                reason: str, detail: str) -> None:
    db.add(core.BlockedAttempt(user_id=user_id, pharmacy_id=pharmacy_id, prescription_id=prescription_id,
                               reason=reason, detail=detail))
    db.commit()


def audit(db: Session, user_id: int | None, pharmacy_id: int | None, action: str,
          entity: str = "", entity_id: str = "", detail: str = "") -> None:
    db.add(core.AuditLog(user_id=user_id, pharmacy_id=pharmacy_id, action=action, entity=entity,
                         entity_id=entity_id, detail=detail))
    db.commit()


# --------------------------------------------------------------------------- geo (PostGIS)
def nearest_with_stock(db: Session, drug_id: int, lat: float | None = None, lon: float | None = None,
                       limit: int = 8, exclude_pharmacy: int | None = None) -> list[dict]:
    """Nearest pharmacies/warehouses holding the drug, ordered by real PostGIS distance."""
    params = {"drug": drug_id, "limit": limit}
    distance = "NULL::double precision AS distance_m"
    order = "s.qty DESC"
    if lat is not None and lon is not None:
        distance = ("ST_Distance(p.geom, ST_SetSRID(ST_MakePoint(:lon, :lat), 4326)::geography) AS distance_m")
        order = "p.geom <-> ST_SetSRID(ST_MakePoint(:lon, :lat), 4326)::geography"
        params.update({"lat": lat, "lon": lon})
    sql = text(f"""
        SELECT 'pharmacy' AS owner_type, p.id AS owner_id, p.name_ar AS name, p.city, p.governorate,
               p.phone, s.qty, s.price_egp, {distance}
        FROM stock s JOIN pharmacies p ON p.id = s.owner_id
        WHERE s.owner_type = 'pharmacy' AND s.drug_id = :drug AND s.qty > 0
          {"AND p.id <> :exclude" if exclude_pharmacy else ""}
        ORDER BY {order}
        LIMIT :limit
    """)
    if exclude_pharmacy:
        params["exclude"] = exclude_pharmacy
    rows = [dict(r._mapping) for r in db.execute(sql, params)]
    if not rows or len(rows) < limit:
        wsql = text("""
            SELECT 'warehouse' AS owner_type, w.id AS owner_id, w.name_ar AS name, w.city, w.governorate,
                   w.phone, s.qty, s.price_egp, NULL::double precision AS distance_m
            FROM stock s JOIN warehouses w ON w.id = s.owner_id
            WHERE s.owner_type = 'warehouse' AND s.drug_id = :drug AND s.qty > 0
            ORDER BY s.qty DESC LIMIT 4
        """)
        rows += [dict(r._mapping) for r in db.execute(wsql, {"drug": drug_id})]
    for r in rows:
        r["distance_km"] = round(r["distance_m"] / 1000, 1) if r["distance_m"] is not None else None
    rows.sort(key=lambda r: (r["distance_km"] if r["distance_km"] is not None else 9e9))
    return rows[:limit]


# --------------------------------------------------------------------------- stock
class StockError(Exception):
    pass


def transfer_stock(db: Session, drug_id: int, from_warehouse: int, to_pharmacy: int, qty: int,
                   user_id: int, note: str = "") -> None:
    wh_stock = db.execute(select(core.Stock).where(
        core.Stock.owner_type == "warehouse", core.Stock.owner_id == from_warehouse,
        core.Stock.drug_id == drug_id).with_for_update()).scalar_one_or_none()
    if not wh_stock or wh_stock.qty < qty:
        raise StockError("لا يوجد رصيد كافٍ في المخزن.")
    wh_stock.qty -= qty
    ph_stock = db.execute(select(core.Stock).where(
        core.Stock.owner_type == "pharmacy", core.Stock.owner_id == to_pharmacy,
        core.Stock.drug_id == drug_id).with_for_update()).scalar_one_or_none()
    if ph_stock:
        ph_stock.qty += qty
    else:
        drug = db.get(core.Drug, drug_id)
        db.add(core.Stock(owner_type="pharmacy", owner_id=to_pharmacy, drug_id=drug_id, qty=qty,
                          price_egp=drug.price_egp if drug else None))
    db.add(core.StockMovement(drug_id=drug_id, qty=qty, from_type="warehouse", from_id=from_warehouse,
                              to_type="pharmacy", to_id=to_pharmacy, kind="transfer", ref=note,
                              created_by=user_id))
    db.add(core.AuditLog(user_id=user_id, action="transfer", entity="stock", entity_id=str(drug_id),
                         detail="نقل %d وحدة من مخزن %d إلى صيدلية %d" % (qty, from_warehouse, to_pharmacy)))
    db.commit()


def receive_stock(db: Session, drug_id: int, warehouse_id: int, qty: int, user_id: int, note: str = "") -> None:
    row = db.execute(select(core.Stock).where(
        core.Stock.owner_type == "warehouse", core.Stock.owner_id == warehouse_id,
        core.Stock.drug_id == drug_id).with_for_update()).scalar_one_or_none()
    if row:
        row.qty += qty
    else:
        drug = db.get(core.Drug, drug_id)
        db.add(core.Stock(owner_type="warehouse", owner_id=warehouse_id, drug_id=drug_id, qty=qty,
                          price_egp=drug.price_egp if drug else None))
    db.add(core.StockMovement(drug_id=drug_id, qty=qty, to_type="warehouse", to_id=warehouse_id,
                              kind="receive", ref=note, created_by=user_id))
    db.commit()


# --------------------------------------------------------------------------- reporting
def pharmacy_stats(db: Session, pharmacy_id: int) -> dict:
    today = datetime.utcnow().date()
    count = db.execute(select(func.count()).select_from(core.Dispensing).where(
        core.Dispensing.pharmacy_id == pharmacy_id,
        func.date(core.Dispensing.created_at) == today)).scalar() or 0
    total = db.execute(select(func.coalesce(func.sum(core.Dispensing.total_egp), 0)).where(
        core.Dispensing.pharmacy_id == pharmacy_id,
        func.date(core.Dispensing.created_at) == today)).scalar() or 0
    low = db.execute(select(core.Stock, core.Drug).join(core.Drug, core.Drug.id == core.Stock.drug_id)
                     .where(core.Stock.owner_type == "pharmacy", core.Stock.owner_id == pharmacy_id,
                            core.Stock.qty <= 10).order_by(core.Stock.qty.asc()).limit(8)).all()
    recent = db.execute(select(core.Dispensing).where(core.Dispensing.pharmacy_id == pharmacy_id)
                        .order_by(core.Dispensing.created_at.desc()).limit(8)).scalars().all()
    blocked = db.execute(select(func.count()).select_from(core.BlockedAttempt).where(
        core.BlockedAttempt.pharmacy_id == pharmacy_id,
        func.date(core.BlockedAttempt.ts) == today)).scalar() or 0
    return {"today_count": count, "today_total": float(total), "blocked_today": blocked,
            "low_stock": [{"drug_id": d.id, "trade_ar": d.trade_ar, "qty": s.qty} for s, d in low],
            "recent": [{"code": d.prescription.code if d.prescription else "", "created_at": d.created_at,
                        "total_egp": d.total_egp, "status": d.status,
                        "patient": d.prescription.patient.full_name if d.prescription else ""}
                       for d in recent]}


def admin_stats(db: Session) -> dict:
    def count(model, *where):
        return db.execute(select(func.count()).select_from(model).where(*where)).scalar() or 0

    today = datetime.utcnow().date()
    by_status = db.execute(select(core.Prescription.status, func.count())
                           .group_by(core.Prescription.status)).all()
    by_gov = db.execute(select(core.Pharmacy.governorate, func.count(core.Dispensing.id),
                               func.coalesce(func.sum(core.Dispensing.total_egp), 0))
                        .join(core.Dispensing, core.Dispensing.pharmacy_id == core.Pharmacy.id, isouter=True)
                        .group_by(core.Pharmacy.governorate)).all()
    top = db.execute(select(core.Drug.trade_ar, core.Drug.legal_class, func.sum(core.DispensingItem.qty))
                     .join(core.DispensingItem, core.DispensingItem.drug_id == core.Drug.id)
                     .group_by(core.Drug.id).order_by(func.sum(core.DispensingItem.qty).desc()).limit(8)).all()
    controlled = db.execute(select(core.DispensingItem, core.Dispensing, core.Drug, core.Prescription,
                                   core.Patient, core.Pharmacy)
                            .join(core.Dispensing, core.Dispensing.id == core.DispensingItem.dispensing_id)
                            .join(core.Drug, core.Drug.id == core.DispensingItem.drug_id)
                            .join(core.Prescription, core.Prescription.id == core.Dispensing.prescription_id)
                            .join(core.Patient, core.Patient.id == core.Prescription.patient_id)
                            .join(core.Pharmacy, core.Pharmacy.id == core.Dispensing.pharmacy_id)
                            .where(core.Drug.legal_class != "none")
                            .order_by(core.Dispensing.created_at.desc()).limit(15)).all()
    blocked = db.execute(select(core.BlockedAttempt).order_by(core.BlockedAttempt.ts.desc()).limit(10)).scalars().all()
    audit_rows = db.execute(select(core.AuditLog).order_by(core.AuditLog.ts.desc()).limit(12)).scalars().all()
    return {
        "pharmacies": count(core.Pharmacy), "warehouses": count(core.Warehouse),
        "drugs": count(core.Drug), "catalog": count(core.DrugCatalog),
        "patients": count(core.Patient), "prescriptions": count(core.Prescription),
        "dispensings": count(core.Dispensing), "blocked": count(core.BlockedAttempt),
        "today": count(core.Dispensing, func.date(core.Dispensing.created_at) == today),
        "value": float(db.execute(select(func.coalesce(func.sum(core.Dispensing.total_egp), 0))).scalar() or 0),
        "by_status": [{"status": s, "n": n} for s, n in by_status],
        "by_governorate": [{"governorate": g, "n": n, "value": float(v)} for g, n, v in by_gov],
        "top_drugs": [{"trade_ar": t, "legal_class": l, "qty": int(q or 0)} for t, l, q in top],
        "controlled": [{"created_at": ds.created_at, "code": pr.code, "patient": pa.full_name,
                        "trade_ar": dr.trade_ar, "legal_class": dr.legal_class, "qty": di.qty,
                        "pharmacy": ph.name_ar, "pharmacist": ""} for di, ds, dr, pr, pa, ph in controlled],
        "blocked_recent": [{"ts": b.ts, "reason": b.reason, "detail": b.detail,
                            "code": (db.get(core.Prescription, b.prescription_id).code
                                     if b.prescription_id else "")} for b in blocked],
        "audit": [{"ts": a.ts, "action": a.action, "entity": a.entity, "detail": a.detail,
                   "user": (db.get(core.User, a.user_id).full_name if a.user_id else "")} for a in audit_rows],
    }


# --------------------------------------------------------------------------- live status hub
class LiveHub:
    """WebSocket rooms keyed by prescription code."""

    def __init__(self) -> None:
        self.rooms: dict[str, set] = {}

    async def join(self, code: str, ws) -> None:
        self.rooms.setdefault(code, set()).add(ws)

    def leave(self, code: str, ws) -> None:
        self.rooms.get(code, set()).discard(ws)

    async def broadcast(self, code: str, payload: dict) -> None:
        dead = []
        for ws in list(self.rooms.get(code, set())):
            try:
                await ws.send_json(payload)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.leave(code, ws)


hub = LiveHub()


def prescription_status_payload(presc: core.Prescription) -> dict:
    return {
        "code": presc.code,
        "status": presc.status,
        "items": {str(i.id): {"dispensed": i.qty_dispensed, "remaining": i.qty_prescribed - i.qty_dispensed}
                  for i in presc.items},
        "at": datetime.utcnow().isoformat(timespec="seconds"),
    }
