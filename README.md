# منظومة ربط الصيدليات ومخازن الأدوية في مصر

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
