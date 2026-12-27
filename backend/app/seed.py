"""Create the schema (including the PostGIS geography column + trigger) and seed demo data.

    python3 -m app.seed            # create + seed (idempotent: drops and rebuilds)

Real data: 25,070 Egyptian medicines (karem505/egyptian-drug-database, CC0), 47 interaction
pairs derived from openFDA labels, RxNorm CUIs.  Simulated: pharmacies, warehouses, users,
patients, prescriptions, stock levels (documented in README).
"""
import csv
import json
import os
import random
import secrets
from datetime import datetime, timedelta

from sqlalchemy import text

from . import core, security

DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "data")

PHARMACIES = [
    ("صيدلية النور", "PH-1001", "الغربية", "طنطا", "شارع البحر، أمام مسجد السيد البدوي", 30.7865, 31.0004, "040-3312345"),
    ("صيدلية الشفاء", "PH-1002", "الغربية", "طنطا", "شارع الجيش، بجوار مستشفى طنطا العام", 30.7920, 31.0010, "040-3345678"),
    ("صيدلية الرحمة", "PH-1003", "الدقهلية", "المنصورة", "شارع الجمهورية، المشاية السفلية", 31.0409, 31.3785, "050-2211234"),
    ("صيدلية الدلتا", "PH-1004", "الدقهلية", "المنصورة", "شارع الجيش، أمام جامعة المنصورة", 31.0450, 31.3820, "050-2245678"),
    ("صيدلية مصر", "PH-1005", "القاهرة", "مدينة نصر", "شارع عباس العقاد، بجوار المحطة", 30.0511, 31.3656, "02-24701234"),
    ("صيدلية العروبة", "PH-1006", "القاهرة", "مصر الجديدة", "شارع الحجاز، مصر الجديدة", 30.0900, 31.3300, "02-24156789"),
    ("صيدلية المعادي", "PH-1007", "القاهرة", "المعادي", "شارع 9، المعادي", 29.9603, 31.2569, "02-23589123"),
    ("صيدلية الجيزة", "PH-1008", "الجيزة", "الدقي", "شارع التحرير، الدقي", 30.0384, 31.2122, "02-33367890"),
    ("صيدلية أكتوبر", "PH-1009", "الجيزة", "6 أكتوبر", "الحي الأول، 6 أكتوبر", 29.9285, 30.9188, "02-38351122"),
    ("صيدلية الإسكندرية", "PH-1010", "الإسكندرية", "سموحة", "شارع فوزي معاذ، سموحة", 31.2079, 29.9500, "03-4271234"),
    ("صيدلية البحيرة", "PH-1011", "البحيرة", "دمنهور", "شارع عبد السلام الشاذلي", 31.0341, 30.4682, "045-3311223"),
    ("صيدلية الشرقية", "PH-1012", "الشرقية", "الزقازيق", "شارع الجيش، الزقازيق", 30.5877, 31.5020, "055-2345671"),
    ("صيدلية الصعيد", "PH-1013", "أسيوط", "أسيوط", "شارع الجمهورية، أسيوط", 27.1809, 31.1837, "088-2312345"),
    ("صيدلية الأقصر", "PH-1014", "الأقصر", "الأقصر", "شارع المدينة، الأقصر", 25.6872, 32.6396, "095-2367890"),
    ("صيدلية بورسعيد", "PH-1015", "بورسعيد", "بورسعيد", "شارع الجمهورية، بورسعيد", 31.2653, 32.3019, "066-3221456"),
]

WAREHOUSES = [
    ("مخزن الدلتا المركزي", "WH-2001", "الغربية", "طنطا", 30.7900, 31.0100, "040-3399000"),
    ("مخزن القاهرة المركزي", "WH-2002", "القاهرة", "العبور", 30.2200, 31.4700, "02-44661234"),
    ("مخزن الإسكندرية", "WH-2003", "الإسكندرية", "العامرية", 31.0200, 29.8000, "03-4455667"),
    ("مخزن الصعيد", "WH-2004", "أسيوط", "أسيوط", 27.1900, 31.1700, "088-2399001"),
]

USERS = [
    ("admin", "admin123", "إدارة المنظومة", "admin", None, None),
    ("tanta.nour", "pharm123", "د. هشام عبد العال", "pharmacist", 0, None),
    ("tanta.shifa", "pharm123", "د. ريهام فتحي", "pharmacist", 1, None),
    ("mansoura.rahma", "pharm123", "د. أحمد الشربيني", "pharmacist", 2, None),
    ("cairo.misr", "pharm123", "د. نهى كمال", "pharmacist", 4, None),
    ("maadi", "pharm123", "د. عمرو سليم", "pharmacist", 6, None),
    ("alex.smouha", "pharm123", "د. مروة إبراهيم", "pharmacist", 9, None),
    ("wh.delta", "wh123", "أ. سامي الجندي", "warehouse", None, 0),
    ("wh.cairo", "wh123", "أ. منال رشدي", "warehouse", None, 1),
]

DOCTORS = [
    ("د. شريف عبد الحميد", "EG-112233", "باطنة", "عيادة النيل - طنطا", "01001234567"),
    ("د. هاني الشاذلي", "EG-445566", "قلب وأوعية دموية", "مركز القلب - طنطا", "01102345678"),
    ("د. منى القاضي", "EG-778899", "أطفال", "عيادة الأطفال - المنصورة", "01203456789"),
    ("د. نبيل عطية", "EG-334455", "مخ وأعصاب", "عيادة الأعصاب - القاهرة", "01004567890"),
    ("د. سلمى فؤاد", "EG-998877", "جلدية", "مركز الجلدية - القاهرة", "01105678901"),
    ("د. طارق منصور", "EG-556677", "عظام", "عيادة العظام - الإسكندرية", "01206789012"),
]

PATIENTS = [
    ("PT-100001", "أحمد محمود سيد", "male", 1985, [], ["metformin", "bisoprolol"], ["diabetes", "hypertension"], "مريض سكري وضغط منتظم"),
    ("PT-100002", "منى عبد الرحمن", "female", 1992, ["penicillin"], [], ["pregnancy"], "حامل في الشهر الخامس"),
    ("PT-100003", "محمود السيد حسن", "male", 1950, [], ["warfarin"], ["atrial_fibrillation", "ckd"], "مريض سيولة - متابعة INR"),
    ("PT-100004", "سارة خالد إبراهيم", "female", 2001, ["nsaid"], [], [], "حساسية من مضادات الالتهاب"),
    ("PT-100005", "يوسف إبراهيم", "male", 1978, [], ["salbutamol"], ["asthma"], "ربو شعبي"),
    ("PT-100006", "فاطمة الزهراء سعيد", "female", 1968, [], ["metformin", "insulin human"], ["diabetes", "ckd"], "سكري من النوع الثاني"),
    ("PT-100007", "عمر طارق", "male", 1995, [], [], [], ""),
    ("PT-100008", "هدى صابر", "female", 1988, [], ["levothyroxine"], ["hypothyroid"], "قصور غدة درقية"),
    ("PT-100009", "كريم مصطفى", "male", 2010, [], [], ["asthma"], "طفل - 16 سنة"),
    ("PT-100010", "نادية فؤاد", "female", 1955, [], ["aspirin", "atorvastatin"], ["ihd"], "قسطرة قلبية سابقة"),
    ("PT-100011", "طارق عبد الله", "male", 1990, [], ["tramadol"], ["chronic_pain"], "ألم مزمن بالظهر"),
    ("PT-100012", "إيمان حسن", "female", 1999, ["sulfa"], [], ["pregnancy"], "حامل في الشهر الثالث"),
]

PRESCRIPTIONS = [
    ("RX-2026-0001", "PT-100001", "EG-112233", 1, 0, [
        ("panadol-extra-500mg", "قرص كل 6 ساعات عند اللزوم", 20),
        ("congestal-20tabs", "قرص كل 8 ساعات", 15),
        ("zaditen-1mg", "قرص مرتين يومياً", 20)], None),
    ("RX-2026-0002", "PT-100001", "EG-445566", 1, 1, [
        ("glucophage-500mg", "قرص مرتين يومياً بعد الأكل", 60),
        ("concor-5mg", "قرص صباحاً", 30),
        ("norvasc-5mg", "قرص مساءً", 30),
        ("aspocid-75mg", "قرص بعد الغداء", 30)],
     (0, {"glucophage-500mg": 60, "concor-5mg": 30}, 1)),
    ("RX-2026-0003", "PT-100003", "EG-445566", 1, 0, [
        ("haemofarin-5mg", "قرص مساءً حسب نتيجة INR", 30),
        ("aspocid-75mg", "قرص بعد الغداء", 30),
        ("brufen-400mg", "قرص كل 8 ساعات بعد الأكل", 21)], None),
    ("RX-2026-0004", "PT-100011", "EG-334455", 1, 0, [
        ("tramal-50mg", "كبسولة كل 12 ساعة عند الألم الشديد", 20)], None),
    ("RX-2026-0005", "PT-100004", "EG-112233", 1, 2, [
        ("zithromax-500mg", "قرص يومياً لمدة 3 أيام", 3),
        ("brufen-400mg", "قرص كل 8 ساعات", 21)],
     (2, {"zithromax-500mg": 3, "brufen-400mg": 21}, 2)),
    ("RX-2026-0006", "PT-100007", "EG-112233", 1, 40, [
        ("augmentin-1gm", "قرص كل 12 ساعة", 14)], None),
    ("RX-2026-0007", "PT-100002", "EG-112233", 1, 0, [
        ("augmentin-1gm", "قرص كل 12 ساعة", 14),
        ("brufen-400mg", "قرص كل 8 ساعات", 21),
        ("zithromax-500mg", "قرص يومياً 3 أيام", 3)], None),
    ("RX-2026-0008", "PT-100006", "EG-445566", 1, 1, [
        ("lantus-100iu", "٨ وحدات تحت الجلد مساءً", 1),
        ("glucophage-500mg", "قرص مرتين يومياً", 60),
        ("amaryl-2mg", "قرص صباحاً", 30)], (4, {"lantus-100iu": 1}, 1)),
    ("RX-2026-0009", "PT-100008", "EG-334455", 0, 0, [
        ("xanax-05mg", "نصف قرص مساءً", 30)], None),
    ("RX-2026-0010", "PT-100010", "EG-778899", 1, 0, [
        ("aspocid-75mg", "قرص بعد الغداء", 30),
        ("plavix-75mg", "قرص بعد الفطار", 28),
        ("crestor-10mg", "قرص مساءً", 30),
        ("nexium-40mg", "قرص قبل الفطار", 14)], None),
    ("RX-2026-0011", "PT-100005", "EG-112233", 1, 0, [
        ("ventolin-100mcg", "بخة عند اللزوم", 1),
        ("symbicort-16045mcg", "بختين مرتين يومياً", 1)], None),
    ("RX-2026-0012", "PT-100009", "EG-778899", 1, 0, [
        ("zaditen-1mg", "قرص مساءً", 20),
        ("advohelix-120ml", "ملعقة صغيرة 3 مرات يومياً", 1)], None),
    ("RX-2026-0013", "PT-100012", "EG-445566", 1, 0, [
        ("cipro-500mg", "قرص كل 12 ساعة", 10),
        ("flagyl-500mg", "قرص كل 8 ساعات", 20)], None),
    ("RX-2026-0014", "PT-100004", "EG-556677", 1, 5, [
        ("cataflam-50mg", "قرص كل 12 ساعة بعد الأكل", 20)], None),
]

DDL_EXTRA = """
ALTER TABLE pharmacies ADD COLUMN IF NOT EXISTS geom geography(Point,4326);
ALTER TABLE warehouses ADD COLUMN IF NOT EXISTS geom geography(Point,4326);
CREATE INDEX IF NOT EXISTS idx_pharmacies_geom ON pharmacies USING GIST (geom);
CREATE INDEX IF NOT EXISTS idx_warehouses_geom ON warehouses USING GIST (geom);

CREATE OR REPLACE FUNCTION pharma_set_geom() RETURNS trigger AS $$
BEGIN
  NEW.geom := ST_SetSRID(ST_MakePoint(NEW.lon, NEW.lat), 4326)::geography;
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_pharmacies_geom ON pharmacies;
CREATE TRIGGER trg_pharmacies_geom BEFORE INSERT OR UPDATE ON pharmacies
  FOR EACH ROW EXECUTE FUNCTION pharma_set_geom();
DROP TRIGGER IF EXISTS trg_warehouses_geom ON warehouses;
CREATE TRIGGER trg_warehouses_geom BEFORE INSERT OR UPDATE ON warehouses
  FOR EACH ROW EXECUTE FUNCTION pharma_set_geom();
"""


def build(verbose: bool = True) -> None:
    engine = core.engine
    with engine.begin() as conn:
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS postgis"))
        conn.execute(text("DROP SCHEMA public CASCADE; CREATE SCHEMA public;"))
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS postgis"))
    core.Base.metadata.create_all(engine)
    with engine.begin() as conn:
        conn.execute(text(DDL_EXTRA))          # one block: the trigger body contains ';'

    Session = core.SessionLocal
    db = Session()
    try:
        for p in PHARMACIES:
            db.add(core.Pharmacy(name_ar=p[0], license_no=p[1], governorate=p[2], city=p[3], address=p[4],
                                 lat=p[5], lon=p[6], phone=p[7]))
        for w in WAREHOUSES:
            db.add(core.Warehouse(name_ar=w[0], license_no=w[1], governorate=w[2], city=w[3], lat=w[4],
                                  lon=w[5], phone=w[6]))
        db.flush()
        for username, password, name, role, ph, wh in USERS:
            db.add(core.User(username=username, password_hash=security.hash_password(password), full_name=name,
                             role=role, pharmacy_id=ph + 1 if ph is not None else None,
                             warehouse_id=wh + 1 if wh is not None else None))
        for d in DOCTORS:
            db.add(core.Doctor(full_name=d[0], license_no=d[1], specialty=d[2], clinic=d[3], phone=d[4]))
        db.flush()

        # ---- curated drugs + full catalogue + interactions
        catalog = json.load(open(os.path.join(DATA, "stock_catalog.json"), encoding="utf-8"))
        by_key: dict[str, int] = {}
        for d in catalog["drugs"]:
            drug = core.Drug(key=d["key"], trade_ar=d["trade_ar"], trade_en=d["trade_en"],
                             ingredient=d["ingredient"], ingredient_label=d["ingredient_label"],
                             strength=d["strength"], form_en=d["form_en"], form_ar=d["form_ar"],
                             manufacturer=d["manufacturer"], drug_class=d["drug_class"],
                             price_egp=d["price_egp"], legal_class=d["legal_class"],
                             legal_label_ar=d["legal_label_ar"], valid_days=d["prescription_valid_days"],
                             refills=d["refills_allowed"], rxcui=catalog["rxcui"].get(d["ingredient"]),
                             source="EDA catalogue (karem505/egyptian-drug-database, CC0)")
            db.add(drug)
            db.flush()
            by_key[d["key"]] = drug.id

        rows = []
        with open(os.path.join(DATA, "egyptian-drugs.csv"), newline="", encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                rows.append(dict(name_en=r["commercial_name_en"].strip(), name_ar=r["commercial_name_ar"].strip(),
                                 name_en_norm=_norm(r["commercial_name_en"]),
                                 name_ar_norm=_norm(r["commercial_name_ar"]),
                                 ingredient=r["scientific_name"].strip(),
                                 manufacturer=r["manufacturer"].strip(), drug_class=r["drug_class"].strip(),
                                 route=r["route"].strip(),
                                 price_egp=float(r["price_egp"]) if r["price_egp"] else None))
        db.bulk_insert_mappings(core.DrugCatalog, rows)

        inter = json.load(open(os.path.join(DATA, "interactions.json"), encoding="utf-8"))
        for p in inter["pairs"]:
            db.add(core.Interaction(a_ingredient=p["a"], b_ingredient=p["b"], severity=p["severity"],
                                    text_en=p["text_en"], source=p["source"],
                                    label_id=p.get("source_label_id", "")))
        db.flush()

        # ---- stock
        rng = random.Random(42)
        price = {d.key: d.price_egp for d in db.query(core.Drug).all()}
        for ph in range(1, len(PHARMACIES) + 1):
            for key, did in by_key.items():
                db.add(core.Stock(owner_type="pharmacy", owner_id=ph, drug_id=did,
                                  qty=rng.choice([0, 0, 12, 18, 24, 30, 40, 60, 80, 120, 150]),
                                  price_egp=price[key]))
        for wh in range(1, len(WAREHOUSES) + 1):
            for key, did in by_key.items():
                db.add(core.Stock(owner_type="warehouse", owner_id=wh, drug_id=did,
                                  qty=rng.choice([0, 200, 400, 800, 1200, 2500]), price_egp=price[key]))
        db.flush()

        def set_stock(key: str, owner_type: str, owner_id: int, qty: int) -> None:
            st = db.query(core.Stock).filter_by(owner_type=owner_type, owner_id=owner_id,
                                                drug_id=by_key[key]).one()
            st.qty = qty

        for key in by_key:                                     # flagship pharmacy fully stocked
            set_stock(key, "pharmacy", 1, rng.choice([30, 60, 90, 120]))
        set_stock("zithromax-500mg", "pharmacy", 5, 0)          # Nasr City lacks it
        set_stock("zithromax-500mg", "pharmacy", 7, 40)
        set_stock("zithromax-500mg", "pharmacy", 6, 24)
        set_stock("zithromax-500mg", "pharmacy", 3, 12)
        set_stock("lantus-100iu", "pharmacy", 3, 6)
        set_stock("lantus-100iu", "pharmacy", 4, 4)
        for key in ("xanax-05mg", "calmepam-3mg", "zodium-10mg", "tramal-50mg"):
            for ph in range(1, len(PHARMACIES) + 1):
                set_stock(key, "pharmacy", ph, rng.choice([0, 0, 0, 10, 20]))
        set_stock("tramal-50mg", "pharmacy", 1, 20)
        set_stock("xanax-05mg", "pharmacy", 1, 30)
        set_stock("lasix-40mg", "pharmacy", 1, 4)
        set_stock("lantus-100iu", "pharmacy", 1, 2)

        # ---- patients
        for code, name, gender, year, allergies, chronic, conditions, notes in PATIENTS:
            db.add(core.Patient(code=code, full_name=name, gender=gender, birth_year=year,
                                phone="0100" + code[-6:], allergies=json.dumps(allergies),
                                chronic_meds=json.dumps(chronic), conditions=json.dumps(conditions),
                                notes=notes))
        db.flush()

        # ---- prescriptions + seeded dispensings
        now = datetime.utcnow().replace(microsecond=0)
        doc_by_license = {d[1]: d for d in DOCTORS}
        for code, pcode, dlic, verified, days_ago, items, disp in PRESCRIPTIONS:
            patient = db.query(core.Patient).filter_by(code=pcode).one()
            doctor = db.query(core.Doctor).filter_by(license_no=dlic).one()
            presc = core.Prescription(code=code, qr_token=secrets.token_hex(8), patient_id=patient.id,
                                      doctor_id=doctor.id, doctor_name=doctor.full_name,
                                      doctor_license=dlic, signature_verified=bool(verified),
                                      issued_at=now - timedelta(days=days_ago), status="open", created_by=2)
            db.add(presc)
            db.flush()
            for key, dose, qty in items:
                db.add(core.PrescriptionItem(prescription_id=presc.id, drug_id=by_key[key], dose=dose,
                                             qty_prescribed=qty, qty_dispensed=0))
            db.flush()
            if disp:
                ph_idx, qtys, d_days = disp
                when = now - timedelta(days=d_days)
                dispensing = core.Dispensing(prescription_id=presc.id, pharmacy_id=ph_idx + 1, pharmacist_id=2,
                                             created_at=when, status="completed", total_egp=0,
                                             idem_key="seed-" + code)
                db.add(dispensing)
                db.flush()
                total = 0.0
                for key, q in qtys.items():
                    item = db.query(core.PrescriptionItem).filter_by(prescription_id=presc.id,
                                                                     drug_id=by_key[key]).one()
                    unit = price[key] or 0
                    total += unit * q
                    item.qty_dispensed += q
                    db.add(core.DispensingItem(dispensing_id=dispensing.id, prescription_item_id=item.id,
                                               drug_id=by_key[key], qty=q, unit_price=unit,
                                               line_total=round(unit * q, 2)))
                    st = db.query(core.Stock).filter_by(owner_type="pharmacy", owner_id=ph_idx + 1,
                                                        drug_id=by_key[key]).one()
                    st.qty = max(0, st.qty - q)
                    db.add(core.StockMovement(drug_id=by_key[key], qty=-q, from_type="pharmacy",
                                              from_id=ph_idx + 1, kind="dispense", ref=code, created_by=2,
                                              created_at=when))
                dispensing.total_egp = round(total, 2)
                db.flush()
                all_items = db.query(core.PrescriptionItem).filter_by(prescription_id=presc.id).all()
                if all(i.qty_dispensed >= i.qty_prescribed for i in all_items):
                    presc.status = "dispensed"
                elif any(i.qty_dispensed > 0 for i in all_items):
                    presc.status = "partially_dispensed"
                db.add(core.AuditLog(ts=when, user_id=2, pharmacy_id=ph_idx + 1, action="dispense",
                                     entity="prescription", entity_id=code, detail="صرف تجريبي"))
            if days_ago >= 30:
                presc.status = "expired"
        db.query(core.Prescription).filter_by(code="RX-2026-0014").update({"status": "cancelled"})
        db.add(core.BlockedAttempt(ts=now - timedelta(hours=2), user_id=3, pharmacy_id=2,
                                   prescription_id=6, reason="وصفة منتهية",
                                   detail="محاولة صرف RX-2026-0006 بعد انتهاء صلاحيتها"))
        db.add(core.BlockedAttempt(ts=now - timedelta(minutes=40), user_id=5, pharmacy_id=5,
                                   prescription_id=9, reason="دواء مؤثر عقلي بدون تحقق من توقيع الطبيب",
                                   detail="محاولة صرف XANAX بدون تأكيد التوقيع الإلكتروني"))
        db.commit()
        if verbose:
            print("seeded: %d pharmacies, %d warehouses, %d drugs, %d catalogue rows, %d interactions, %d prescriptions"
                  % (len(PHARMACIES), len(WAREHOUSES), len(by_key), len(rows), len(inter["pairs"]),
                     len(PRESCRIPTIONS)))
    finally:
        db.close()


def _norm(value: str) -> str:
    from .services import ar_norm
    return ar_norm(value)


if __name__ == "__main__":
    build()
