# رفع منظومة الصيدليات على Render — خطوات بالترتيب

الملفات اللي جوه الـzip ده هي اللي ترفعها. متحملش الـzip نفسه.

1. فك الضغط عندك. هيطلع عندك: `backend/` و `frontend/` و `data/` و `render.yaml` وملفات تانية.
2. افتح الرابط ده:
   https://github.com/Eng-Mohamed-Mahran/Pharmasy/upload/main
   اسحب كل اللي فكيته (الفولدرات والملفات مع بعض) وارميه في الصفحة، واستنى لحد ما الرفع يخلص (٦٨ ملف). انزل تحت واضغط **Commit changes**.
3. افتح:
   https://dashboard.render.com/blueprints
   واضغط **New Blueprint Instance**.
4. أول مرة هيعرض عليك توصيل GitHub: اضغط **Configure account** ثم اختار **Only select repositories** واختار **Pharmasy** ثم **Install**. ارجع لـ Render واختار الريبو **Pharmasy** من القايمة.
5. سيب **Blueprint Name** زي ما هو، **Branch: main**، **Blueprint Path: render.yaml**. اضغط **Apply**.
6. استنى ٥–١٠ دقايق. هيتعمل تلقائي: `pharmacy-db` (Postgres 15) و `pharmacy-nour-api` و `pharmacy-nour-web`.
7. اللينكات:
   - الموقع: https://pharmacy-nour-web.onrender.com
   - تأكد إن السيرفر شغال: https://pharmacy-nour-api.onrender.com/api/health
8. الدخول: `tanta.nour` / `pharm123` (صيدلي) — أو `admin` / `admin123` (إدارة).

## ملاحظات
- أول فتحة بعد فترة سكون بتاخد ٣٠–٦٠ ثانية، لأن الباقة المجانية بتنام.
- كل تشغيل بيعمل seed من الأول، يعني بيانات العرض بترجع لحالتها الأصلية وأي بيانات تتكتب بتضيع عند إعادة التشغيل.
- قاعدة البيانات المجانية بتقعد ٣٠ يوم من إنشائها.

## English summary
Unzip, upload the 68 files at https://github.com/Eng-Mohamed-Mahran/Pharmasy/upload/main (not the zip itself), commit, then
https://dashboard.render.com/blueprints -> New Blueprint Instance -> connect GitHub (grant access to Pharmasy) -> pick the repo -> Apply.
Site: https://pharmacy-nour-web.onrender.com  API health: https://pharmacy-nour-api.onrender.com/api/health
Logins: tanta.nour / pharm123, admin / admin123.
