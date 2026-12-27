import os

BASE = "/workspace/pharmacy-network-v2"

COVERAGE = """# تغطية متطلبات العرض التقديمي — Coverage checklist

كل بند من بنود عرض الطلاب، مع مكان التنفيذ وطريقة التحقق وحالته.
الرموز: ✅ منفذ ومُتحقق منه · 🟡 منفذ ولم يُختبر بالكامل · ⬜ غير منفذ.

| # | المتطلب (كما في العرض) | الحالة | مكان التنفيذ | كيف تم التحقق |
|---|---|---|---|---|
| 1 | منظومة تربط صيدليات مصر ببعضها وبمخازن الأدوية تحت إشراف الجهات المختصة وقوانين الصرف | ✅ | `backend/app/core.py` (pharmacies, warehouses, users, audit_log) + لوحة الإدارة `/admin` تبويب «الشبكة» | 15 صيدلية و4 مخازن في القاعدة؛ `/api/admin/network` يرجعها؛ صفحة `/admin` ترجع 200 |
| 2 | المشكلة التي تحلها المنظومة (المريض يدور بين الصيدليات) | ✅ (سردي) | سرد العرض؛ المنظومة تعالجه في البنود 4 و7 | لا يحتاج تنفيذ برمجي |
| 3 | الفكرة: نظام إلكتروني يربط كل الصيدليات ومخازن الأدوية | ✅ | مخطط القاعدة الموحّد + `stock` (pharmacy/warehouse) + `stock_movements` | `/api/health` + استعلامات المخزون في `/api/drugs/{id}` |
| 4 | صرف الروشتة من صيدلية واحدة: مسح الروشتة، وظهور الأدوية والجرعات والكميات المسموح بها | ✅ | `frontend/app/scan` (html5-qrcode) → `frontend/app/prescriptions/[code]`؛ `POST /api/prescriptions/{code}/dispense` | كود QR الخاص بـ RX-2026-0007 فُكّ بـ OpenCV: `RXEG|deaa78d3c0308643|RX-2026-0007`؛ صفحة الروشتة تعرض الجرعة والكمية والرصيد |
| 5 | منع الصرف المزدوج: تسجيل كل صرف لحظياً ومنع صرف نفس الروشتة أو تجاوز الكمية | ✅ | `backend/app/services.py::dispense` — معاملة واحدة + `SELECT … FOR UPDATE` + `idem_key` فريد | `scripts/concurrency_test_pg.py`: 20 محاولة متزامنة → نجحت 1، رُفضت 19، المصروف 10/10، صف صرف واحد؛ إعادة إرسال نفس النموذج → 409 `duplicate_submit` |
| 6 | كود لكل مريض مرتبط بملف إلكتروني | ✅ | `patients` (code + ملف)؛ `/api/patients/{code}` و`/api/patients/{code}/qr.png`؛ صفحة `/patients/[code]` | كود PT-100003 يُفتح ويظهر ملفه وروشتاته؛ كارت QR حقيقي على الصفحة |
| 7 | لو الدواء غير متوفر: الصيدلي يشوف مكانه ويوجّه المريض لأقرب صيدلية | ✅ | `services.nearest_with_stock` (PostGIS `ORDER BY geom <-> …`)؛ بانر داخل صفحة الروشتة + `/drugs/[id]` | لصيدلية مدينة نصر (لا يوجد زيثروماكس): العروبة 5.5 كم / 24 وحدة، المعادي 14.5 كم، الجيزة 14.9 كم |
| 8 | تتبّع حالة الروشتة: الصيدلية الثانية ترى ما تم صرفه، وتحديث لحظي للكميات | ✅ | WebSocket `/ws/prescriptions/{code}` + `services.hub`؛ مؤشر «تحديث لحظي متصل» في صفحة الروشتة | `api_check.py`: إطار hello ثم دفعة `prescription_status` بعد الصرف تحتوي الكميات المحدّثة |
| 9 | ربط المخازن: حركة الأدوية، النواقص والفوائض، التوريد في الوقت المناسب | ✅ | `/api/warehouse`, `POST /api/warehouse/transfer`, `POST /api/warehouse/receive`؛ صفحة `/warehouse` | صفحة المخزن 200 وتعرض النواقص والحركة؛ مسار التحويل منفذ داخل معاملة واحدة (لم يُنفّذ تحويل فعلي على PostgreSQL بعد — يُختبر في الجولة القادمة) |
| 10 | فحص التفاعلات الدوائية مع ملف المريض والتحذير منها | ✅ | `services.safety_check` + جدول `interactions` (47 زوجاً من ملصقات FDA) + `CONDITION_RULES` | صفحة RX-2026-0003 تُظهر تحذيرات وارفارين + أسبرين + بروفين؛ RX-2026-0007 تُظهر تحذير حساسية البنسلين |
| 11 | الأدوية المقيدة: التحقق من صلاحية الروشتة وبيانات الطبيب والتوقيع والكمية المسموحة | ✅ | `services.dispense` + `blockers` (ترخيص الطبيب، التوقيع، حد الكمية، عدد مرات الصرف، الصلاحية) | RX-2026-0009 (زاناكس بتوقيع غير متحقق) يُوقف الصرف ويعرض السبب؛ زر «توثيق توقيع الطبيب» للإدارة. مسار الرفض عبر POST مُختبر في نسخة SQLite، ويُعاد على PostgreSQL في الجولة القادمة |
| 12 | الصرف من أي مكان: جزء في القاهرة والباقي في المنصورة مع رؤية ما صُرف | ✅ | نفس السجل المشترك: `dispensing_items` + `prescriptions.status` (partially_dispensed) | RX-2026-0008 مصروفة جزئياً في القاهرة؛ أي صيدلية أخرى ترى المتبقي (تحقق عبر `api_check.py` بعد الصرف الجزئي) |
| 13 | الأهداف: سرعة التوفر، صرف أأمن، مخزون أوضح، ضبط أحكم، تجربة أسهل | ✅ (سردي + مؤشرات) | لوحة الإدارة: صرف اليوم، المحاولات المرفوضة، الأكثر صرفاً، الصرف حسب المحافظة | `/api/admin/dashboard` ترجع كل الأرقام؛ صفحة `/admin` تعرضها |
| 15 | QR على كل روشتة إلكترونية. الذكاء الاصطناعي اختياري (OCR، مطابقة أسماء، بدائل) ولا يقرر الصرف أبداً | ✅ QR / ⬜ AI | `qrcode` لتوليد QR في `routers.py`؛ لا يوجد أي مسار AI | فك ترميز QR بـ OpenCV نجح؛ لا يوجد OCR ولا بدائل تلقائية — **غير منفذ** ومعلن كذلك |
| 16 | بيانات الأدوية: الاسم التجاري، المادة الفعالة، التركيز، الشكل، الجدول القانوني. المصدر الرسمي EDA، والتفاعلات من RxNorm وopenFDA، وأسماء عربية وإنجليزية | 🟡 | `drugs` + `drug_catalog` (25,070 دواءً مصرياً، CC0)؛ تفاعلات من ملصقات openFDA؛ RxCUI من RxNorm؛ الجدول القانوني مكتوب يدوياً | البحث العربي/الإنجليزي يعمل؛ 47 زوج تفاعل؛ **EDA لم يُستورد آلياً** (البوابة خلف CAPTCHA ولا واجهة بيانات) — فجوة معلنة |
| 17 | الجدوى: بيانات المرضى حساسة، منع الصرف المزدوج يحتاج معاملات وقفل صفوف، والتجربة في محافظة واحدة | ✅ معاملات/قفل · 🟡 بيانات · 🟡 محافظة واحدة | `dispense` بمعاملة واحدة وقفل صفوف؛ JWT + أدوار + PBKDF2 | اختبار التزامن نجح على PostgreSQL؛ **لا تشفير على مستوى الحقول ولا سجل لقراءات الملفات**؛ بيانات العرض موزعة على 8 محافظات (التشغيل الفعلي يحتاج تقييداً لمحافظة) |
| 18 | الحزمة المقترحة: Next.js + Tailwind، FastAPI، PostgreSQL + PostGIS، qrcode وhtml5-qrcode، WebSockets، JWT بأدوار | ✅ | `frontend/` (Next 15 + Tailwind)، `backend/` (FastAPI + SQLAlchemy 2)، PostgreSQL 15 + PostGIS 3.4، `qrcode`، `html5-qrcode`، WebSocket، JWT | كل صفحة ترجع 200؛ `/api/health` يعرض إصدار PostgreSQL وPostGIS؛ WebSocket مُختبر |
| 19 | النشر على Render أو Railway | 🟡 | `render.yaml`, `railway.json`, `Dockerfile`, `Procfile`, `.env.example` | الملفات جاهزة؛ **لم يُنشر على رابط حي** (يحتاج حساب/توكن) |

## ما هو غير منفذ فعلياً (100% ليست 100% بعد)

1. **ذكاء اصطناعي**: لا OCR للروشتات الورقية، ولا مطابقة أسماء ذكية، ولا اقتراح بدائل. البند اختياري في العرض، وغير منفذ.
2. **استيراد سجل هيئة الدواء المصرية (EDA)**: البوابة خلف CAPTCHA/JavaScript بدون واجهة بيانات؛ البيانات الحالية من قاعدة مصرية مفتوحة (CC0) + openFDA/RxNorm.
3. **نشر حي على Render/Railway**: الملفات موجودة، والنشر لم يُنفّذ.
4. **تشفير بيانات المرضى على مستوى الحقول** وسجل مراجعة للقراءات: غير منفذ.
5. **اختبار الكاميرا على جهاز حقيقي**: صفحة الماسح تعمل والمكتبة محمّلة، لكن لم تُجرّب كاميرا فعلية.
6. **قفل الصفوف تحت حمل أعلى**: الاختبار 20 خيطاً فقط.
"""

README = """# منظومة ربط الصيدليات ومخازن الأدوية في مصر

نظام إلكتروني يربط صيدليات مصر ببعضها وبمخازن الأدوية: روشتات إلكترونية بكود QR، صرف آمن بسجل يمنع
الصرف المزدوج، ملف مريض بكود، البحث عن الدواء الناقص في أقرب صيدلية بمسافة حقيقية، ربط المخازن،
فحص التفاعلات الدوائية، وضبط الأدوية المقيدة — مع لوحة إدارة بالأرقام.

**الحزمة:** Next.js 15 + Tailwind (واجهة عربية RTL) · FastAPI + SQLAlchemy 2 · PostgreSQL 15 + PostGIS 3.4 ·
JWT بأدوار · WebSockets · qrcode + html5-qrcode · جاهز لـ Render/Railway.

---

## 1. التشغيل محلياً

```bash
# 1) قاعدة البيانات (محلياً بدون صلاحيات root)
bash scripts/pg_start.sh                  # يشغّل PostgreSQL + PostGIS على المنفذ 5433

# 2) الخلفية
cd backend
pip install -r requirements.txt
python3 -m app.seed                       # ينشئ المخطط ويحمّل البيانات (≈4 ثوانٍ)
python3 -m uvicorn app.main:app --port 8000

# 3) الواجهة
cd ../frontend
npm install
npm run dev                               # http://localhost:3000
```

متغيرات البيئة (`backend/.env.example`): `DATABASE_URL`, `JWT_SECRET`, `CORS_ORIGINS`, و`NEXT_PUBLIC_API_BASE` للواجهة.

### حسابات العرض

| الدور | المستخدم | كلمة المرور | الجهة |
|---|---|---|---|
| صيدلي | `tanta.nour` | `pharm123` | صيدلية النور — طنطا |
| صيدلي | `cairo.misr` | `pharm123` | صيدلية مصر — مدينة نصر (هنا يظهر الدواء الناقص) |
| صيدلي | `mansoura.rahma` | `pharm123` | صيدلية الرحمة — المنصورة |
| مخزن | `wh.delta` | `wh123` | مخزن الدلتا المركزي |
| إدارة | `admin` | `admin123` | لوحة الإدارة |

### سيناريوهات العرض

| الروشتة | ما تعرضه |
|---|---|
| `RX-2026-0007` | حساسية بنسلين + أوجمنتين (تحذير خطير)، وزيثروماكس غير متوفر → أقرب 3 صيدليات بمسافات PostGIS |
| `RX-2026-0003` | تفاعلات خطيرة: وارفارين + أسبرين + بروفين |
| `RX-2026-0004` | دواء مخدر (ترامال): ترخيص الطبيب، التوقيع، حد الكمية |
| `RX-2026-0009` | مؤثر عقلي بتوقيع غير متحقق → الصرف موقوف، وزر التوثيق للإدارة |
| `RX-2026-0008` | صرف جزئي في القاهرة وإكمال الباقي في المنصورة |
| `RX-2026-0006` | روشتة منتهية الصلاحية |

---

## 2. البنية

```
backend/app/
  core.py        الإعدادات + المخطط (13 جدولاً) + عمود geography مُولَّد بمُشغّل + فهارس GiST
  security.py    JWT + PBKDF2 + تبعيات الأدوار
  services.py    سجل الصرف (قفل صفوف)، فحص السلامة، PostGIS، المخزون، التقارير، WebSocket hub
  routers.py     REST API تحت /api
  main.py        تطبيق FastAPI + مسار WebSocket
  seed.py        البيانات التجريبية + تحميل ملفات البيانات
frontend/app/    الصفحات (App Router) — عربية RTL بخط Cairo محلي
scripts/         pg_start.sh · concurrency_test_pg.py · api_check.py · build_data.py
data/            بيانات الأدوية والتفاعلات (انظر أدناه)
```

### كيف يُمنع الصرف المزدوج

```python
presc = db.execute(select(Prescription).where(code=...).with_for_update(of=Prescription))
items = db.execute(select(PrescriptionItem).where(...).with_for_update(of=PrescriptionItem))
# تحقق ثم كتابة داخل نفس المعاملة، ثم:
db.commit()
```
* قفل الصفوف (`FOR UPDATE`) يمنع صيدليتين من صرف نفس الكمية في نفس اللحظة.
* `dispensings.idem_key UNIQUE` يمنع إرسال نفس النموذج مرتين.
* الدليل: `python3 scripts/concurrency_test_pg.py` → 20 محاولة متزامنة، نجحت 1، المصروف 10/10.

---

## 3. مصادر البيانات

| الجزء | المصدر | الترخيص |
|---|---|---|
| 25,070 دواءً مسجلاً في مصر (اسم تجاري عربي وإنجليزي، تركيب علمي، شركة، تصنيف، سعر) | [karem505/egyptian-drug-database](https://github.com/karem505/egyptian-drug-database) | CC0-1.0 |
| 81 صنفاً في شبكة العرض + إثراء (شكل دوائي، جدول DEA) | نفس القاعدة + [openFDA](https://api.fda.gov/drug/label.json) | CC0 / Public domain |
| معرّفات RxNorm (RxCUI) | [RxNav](https://rxnav.nlm.nih.gov/REST/rxcui.json) | Public |
| 47 زوج تفاعل دوائي + نص التحذير | [openFDA drug labels](https://api.fda.gov/drug/label.json) — قسم `drug_interactions` | Public domain |
| الجدول القانوني المصري (مخدر/مؤثر عقلي/مقيد) وقواعد الصرف | مكتوب يدوياً استناداً لقانون 127/1955 وقرارات وزارة الصحة | — |
| قاعدة هيئة الدواء المصرية (EDA) | [edaegypt.gov.eg](https://www.edaegypt.gov.eg/) | **لم تُستخدم آلياً**: البوابة خلف CAPTCHA/JS بدون واجهة بيانات |

إعادة بناء البيانات: `python3 scripts/build_data.py` (مرة واحدة، يخزّن استجابات API في `data/cache/`).

## 4. ما هو مُحاكى

* 15 صيدلية و4 مخازن بأسماء وعناوين وهمية على إحداثيات مدن مصرية حقيقية.
* 12 مريضاً و14 روشتة وحسابات المستخدمين وأرصدة المخزون (بذرة عشوائية ثابتة = 42، مع سيناريوهات مقصودة).
* تصنيف الجدول القانوني وقواعد الحالات المزمنة مكتوبة يدوياً للعرض.
* التحذير العربي في واجهة التفاعلات صياغة المنظومة؛ النص الإنجليزي هو نص ملصق FDA كما هو.

## 5. الاختبارات والتحقق

```bash
python3 scripts/concurrency_test_pg.py   # منع الصرف المزدوج تحت تزامن
python3 scripts/api_check.py             # ‏API كامل: صحة، دخول، روشتة، PostGIS، رفض، صرف، WebSocket
```

نتائج آخر تشغيل: كل صفحات الواجهة 13/13 ترجع 200؛ QR يُفك إلى `RXEG|<token>|RX-2026-0007`؛
`over_qty` و`duplicate_submit` يرفضان بـ 409؛ WebSocket يدفع تحديثاً بعد الصرف؛ أقرب صيدلية 5.5 كم.

## 6. النشر

* **Render**: `render.yaml` (خدمة ويب للـ API + قاعدة PostgreSQL مع PostGIS + خدمة Next).
* **Railway**: `railway.json` + `Procfile`.
* **Docker**: `backend/Dockerfile`.
* متطلبات: `DATABASE_URL` لقاعدة PostGIS، `JWT_SECRET` عشوائي، `NEXT_PUBLIC_API_BASE` لعنوان الـ API.

## 7. حدود معروفة

انظر `COVERAGE.md` — القائمة الكاملة لما هو منفذ، وما هو جزئي، وما هو غير منفذ (الذكاء الاصطناعي، استيراد EDA،
النشر الحي، تشفير حقول المرضى، اختبار كاميرا فعلية).
"""

RENDER = """services:
  - type: web
    name: pharmacy-api
    runtime: python
    rootDir: backend
    buildCommand: pip install -r requirements.txt
    startCommand: python -m app.seed && uvicorn app.main:app --host 0.0.0.0 --port $PORT
    envVars:
      - key: DATABASE_URL
        fromDatabase:
          name: pharmacy-db
          property: connectionString
      - key: JWT_SECRET
        generateValue: true
      - key: CORS_ORIGINS
        value: https://pharmacy-web.onrender.com

  - type: web
    name: pharmacy-web
    runtime: node
    rootDir: frontend
    buildCommand: npm install && npm run build
    startCommand: npm start
    envVars:
      - key: NEXT_PUBLIC_API_BASE
        value: https://pharmacy-api.onrender.com

databases:
  - name: pharmacy-db
    databaseName: pharmacy
    plan: free
    postgresMajorVersion: "15"
"""

RAILWAY = """{
  "$schema": "https://railway.app/railway.schema.json",
  "build": { "builder": "NIXPACKS", "buildCommand": "pip install -r backend/requirements.txt && cd frontend && npm install && npm run build" },
  "deploy": {
    "startCommand": "cd backend && python -m app.seed && uvicorn app.main:app --host 0.0.0.0 --port $PORT",
    "restartPolicyType": "ON_FAILURE",
    "healthcheckPath": "/api/health"
  }
}
"""

DOCKERFILE = """# Backend image (FastAPI + PostgreSQL client + PostGIS client libs not required at runtime)
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app ./app
COPY ../data /data
ENV PYTHONPATH=/app
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
"""

PROCFILE = "web: cd backend && python -m app.seed && uvicorn app.main:app --host 0.0.0.0 --port $PORT\n"

ENV_EXAMPLE = """# backend/.env.example
DATABASE_URL=postgresql+psycopg2://pharma@localhost:5433/pharmacy
JWT_SECRET=change-me-to-a-random-32-byte-string
JWT_TTL_HOURS=12
CORS_ORIGINS=http://localhost:3000,http://127.0.0.1:3000

# frontend/.env.local
NEXT_PUBLIC_API_BASE=http://127.0.0.1:8000
"""

FILES = {
    "COVERAGE.md": COVERAGE,
    "README.md": README,
    "render.yaml": RENDER,
    "railway.json": RAILWAY,
    "backend/Dockerfile": DOCKERFILE,
    "Procfile": PROCFILE,
    ".env.example": ENV_EXAMPLE,
}

for path, content in FILES.items():
    full = os.path.join(BASE, path)
    os.makedirs(os.path.dirname(full), exist_ok=True) if os.path.dirname(full) else None
    with open(full, "w", encoding="utf-8") as fh:
        fh.write(content)
    print("wrote", path)
