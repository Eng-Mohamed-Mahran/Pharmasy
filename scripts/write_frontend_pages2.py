import os

BASE = "/workspace/pharmacy-network-v2/frontend"

FILES = {
"app/patients/page.tsx": '''"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import Shell from "@/components/Shell";
import { Alert, Badge, Card, PageHead, Spinner, Table } from "@/components/ui";
import { api } from "@/lib/api";

type Patient = { id: number; code: string; full_name: string; gender: string; birth_year: number | null;
                 phone: string; allergies: string[]; chronic_meds: string[]; conditions: string[] };

export default function PatientsPage() {
  const [rows, setRows] = useState<Patient[] | null>(null);
  const [q, setQ] = useState("");
  const [notice, setNotice] = useState("");
  const [form, setForm] = useState({ full_name: "", gender: "male", birth_year: "", phone: "", allergies: "", chronic: "", conditions: "" });

  useEffect(() => {
    api<Patient[]>(`/api/patients?q=${encodeURIComponent(q)}`).then(setRows).catch(() => setRows([]));
  }, [q]);

  async function create(e: React.FormEvent) {
    e.preventDefault();
    setNotice("");
    try {
      const split = (v: string) => v.split(",").map((s) => s.trim()).filter(Boolean);
      const res = await api<{ code: string; message: string }>("/api/patients", {
        method: "POST",
        body: JSON.stringify({
          full_name: form.full_name,
          gender: form.gender,
          birth_year: form.birth_year ? Number(form.birth_year) : null,
          phone: form.phone,
          allergies: split(form.allergies),
          chronic_meds: split(form.chronic),
          conditions: split(form.conditions),
        }),
      });
      setNotice(res.message);
      setForm({ full_name: "", gender: "male", birth_year: "", phone: "", allergies: "", chronic: "", conditions: "" });
      setRows(await api<Patient[]>("/api/patients"));
    } catch (e: any) {
      setNotice(e.message);
    }
  }

  return (
    <Shell>
      <PageHead title="ملفات المرضى" sub="لكل مريض كود ثابت مرتبط بملف إلكتروني" />
      <Card title="بحث">
        <input className="input max-w-sm" placeholder="اسم، كود، أو هاتف" value={q} onChange={(e) => setQ(e.target.value)} />
      </Card>
      <Card title="المرضى" className="mt-4">
        {!rows ? <Spinner /> : (
          <Table headers={["الكود", "الاسم", "النوع", "السن", "حساسية", "حالات"]} empty={rows.length === 0}>
            {rows.map((p) => (
              <tr key={p.code}>
                <td className="td mono"><Link className="text-teal-700" href={`/patients/${p.code}`}>{p.code}</Link></td>
                <td className="td">{p.full_name}</td>
                <td className="td">{p.gender === "female" ? "أنثى" : "ذكر"}</td>
                <td className="td mono">{p.birth_year ? new Date().getFullYear() - p.birth_year : "—"}</td>
                <td className="td">{p.allergies.length ? p.allergies.map((a) => <Badge key={a} cls="bg-red-50 text-red-700 border-red-200 ml-1">{a}</Badge>) : "—"}</td>
                <td className="td">{p.conditions.join("، ") || "—"}</td>
              </tr>
            ))}
          </Table>
        )}
      </Card>
      <Card title="إضافة مريض جديد" sub="الكود يُصدر تلقائياً" className="mt-4">
        {notice && <Alert kind="ok">{notice}</Alert>}
        <form onSubmit={create} className="grid md:grid-cols-3 gap-3">
          <div><label className="label">اسم المريض</label><input className="input" required value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} /></div>
          <div><label className="label">النوع</label>
            <select className="input" value={form.gender} onChange={(e) => setForm({ ...form, gender: e.target.value })}>
              <option value="male">ذكر</option><option value="female">أنثى</option>
            </select></div>
          <div><label className="label">سنة الميلاد</label><input className="input" type="number" value={form.birth_year} onChange={(e) => setForm({ ...form, birth_year: e.target.value })} /></div>
          <div><label className="label">الهاتف</label><input className="input" value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} /></div>
          <div><label className="label">حساسية (مفصولة بفاصلة)</label><input className="input" placeholder="penicillin, nsaid" value={form.allergies} onChange={(e) => setForm({ ...form, allergies: e.target.value })} /></div>
          <div><label className="label">أدوية دائمة</label><input className="input" placeholder="metformin, warfarin" value={form.chronic} onChange={(e) => setForm({ ...form, chronic: e.target.value })} /></div>
          <div className="md:col-span-2"><label className="label">حالات مزمنة</label><input className="input" placeholder="asthma, ckd, pregnancy" value={form.conditions} onChange={(e) => setForm({ ...form, conditions: e.target.value })} /></div>
          <div className="flex items-end"><button className="btn w-full" type="submit">إصدار كود مريض جديد</button></div>
        </form>
      </Card>
    </Shell>
  );
}
''',

"app/patients/[code]/page.tsx": '''"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import Shell from "@/components/Shell";
import { Badge, Card, PageHead, Spinner, StatusBadge, Table } from "@/components/ui";
import { API, api, fmtDate } from "@/lib/api";

type Detail = {
  code: string; full_name: string; gender: string; birth_year: number | null; phone: string;
  allergies: string[]; chronic_meds: string[]; conditions: string[]; notes: string;
  prescriptions: { code: string; status: string; issued_at: string; doctor: string; items: number }[];
};

export default function PatientPage() {
  const { code } = useParams<{ code: string }>();
  const [data, setData] = useState<Detail | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api<Detail>(`/api/patients/${code}`).then(setData).catch((e) => setError(e.message));
  }, [code]);

  return (
    <Shell>
      <PageHead title={data?.full_name || "ملف المريض"} sub={`ملف المريض الإلكتروني · ${code}`}
        actions={<Link className="btn-ghost btn-sm" href="/patients">كل المرضى</Link>} />
      {error && <div className="text-red-700 text-sm">{error}</div>}
      {!data ? <Spinner /> : (
        <div className="grid lg:grid-cols-[1.6fr_1fr] gap-4">
          <div className="space-y-4">
            <Card title="بيانات المريض">
              <div className="rounded-xl bg-teal-50 border border-teal-100 p-4 text-sm space-y-1">
                <div className="font-bold text-base">{data.full_name} <span className="mono text-xs text-slate-500">{data.code}</span></div>
                <div className="text-xs text-slate-600">
                  {[data.gender === "female" ? "أنثى" : "ذكر",
                    data.birth_year ? `${new Date().getFullYear() - data.birth_year} سنة` : "", data.phone].filter(Boolean).join(" · ")}
                </div>
                <div className="text-xs"><span className="text-slate-500">حساسية: </span>
                  {data.allergies.length ? data.allergies.map((a) => <Badge key={a} cls="bg-red-50 text-red-700 border-red-200 ml-1">{a}</Badge>) : "لا يوجد"}</div>
                <div className="text-xs"><span className="text-slate-500">أدوية دائمة: </span>{data.chronic_meds.join("، ") || "لا يوجد"}</div>
                <div className="text-xs"><span className="text-slate-500">حالات مزمنة: </span>{data.conditions.join("، ") || "لا يوجد"}</div>
                {data.notes && <div className="text-xs"><span className="text-slate-500">ملاحظات: </span>{data.notes}</div>}
              </div>
            </Card>
            <Card title="الروشتات">
              <Table headers={["الروشتة", "التاريخ", "الطبيب", "أصناف", "الحالة"]} empty={data.prescriptions.length === 0}>
                {data.prescriptions.map((p) => (
                  <tr key={p.code}>
                    <td className="td mono"><Link className="text-teal-700" href={`/prescriptions/${p.code}`}>{p.code}</Link></td>
                    <td className="td whitespace-nowrap">{fmtDate(p.issued_at)}</td>
                    <td className="td">{p.doctor || "—"}</td>
                    <td className="td mono">{p.items}</td>
                    <td className="td"><StatusBadge status={p.status} /></td>
                  </tr>
                ))}
              </Table>
            </Card>
          </div>
          <Card title="كود المريض" sub="يعرضه المريض في أي صيدلية للوصول لملفه">
            <div className="text-center">
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img src={`${API}/api/prescriptions/RX-2026-0001/qr.png`} alt="qr" className="w-40 h-40 mx-auto opacity-0 absolute" />
              <div className="rounded-xl border border-dashed border-slate-300 p-6">
                <div className="mono text-lg font-bold text-teal-700">{data.code}</div>
                <div className="text-xs text-slate-500 mt-1">{data.full_name}</div>
              </div>
            </div>
          </Card>
        </div>
      )}
    </Shell>
  );
}
''',

"app/drugs/page.tsx": '''"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import Shell from "@/components/Shell";
import { Card, PageHead, Spinner, Table } from "@/components/ui";
import { api, money } from "@/lib/api";

type Row = { id: number; name_en: string; name_ar: string; ingredient: string; manufacturer: string;
             drug_class: string; price_egp: number | null };
type Res = { total: number; page: number; per: number; results: Row[] };

export default function DrugsPage() {
  const [q, setQ] = useState("");
  const [page, setPage] = useState(1);
  const [data, setData] = useState<Res | null>(null);

  useEffect(() => {
    api<Res>(`/api/drugs?q=${encodeURIComponent(q)}&page=${page}`).then(setData).catch(() => setData(null));
  }, [q, page]);

  const pages = data ? Math.max(1, Math.ceil(data.total / data.per)) : 1;

  return (
    <Shell>
      <PageHead title="دليل الأدوية المصري" sub="بحث بالاسم العربي أو الإنجليزي أو المادة الفعالة — 25,070 دواءً مسجلاً في مصر" />
      <Card>
        <div className="flex gap-2 mb-4">
          <input className="input max-w-md" placeholder="مثال: بنادول أو paracetamol" value={q}
            onChange={(e) => { setQ(e.target.value); setPage(1); }} />
        </div>
        {!data ? <Spinner /> : (
          <>
            <div className="text-xs text-slate-500 mb-2">{data.total.toLocaleString("ar-EG")} نتيجة · صفحة {data.page} من {pages}</div>
            <Table headers={["الاسم التجاري", "المادة الفعالة", "الشركة", "التصنيف", "السعر"]} empty={data.results.length === 0}>
              {data.results.map((r) => (
                <tr key={r.id}>
                  <td className="td"><b>{r.name_en}</b><div className="text-[11px] text-slate-500">{r.name_ar}</div></td>
                  <td className="td text-xs">{r.ingredient || "—"}</td>
                  <td className="td text-xs">{r.manufacturer || "—"}</td>
                  <td className="td text-xs">{r.drug_class || "—"}</td>
                  <td className="td mono">{money(r.price_egp)}</td>
                </tr>
              ))}
            </Table>
            <div className="flex gap-2 mt-3">
              <button className="btn-ghost btn-sm" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>السابق</button>
              <button className="btn-ghost btn-sm" disabled={page >= pages} onClick={() => setPage((p) => p + 1)}>التالي</button>
            </div>
          </>
        )}
      </Card>
    </Shell>
  );
}
''',

"app/drugs/[id]/page.tsx": '''"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Shell from "@/components/Shell";
import { Badge, Card, PageHead, SeverityBadge, Spinner, Table } from "@/components/ui";
import { api, money } from "@/lib/api";

type Drug = {
  id: number; trade_ar: string; trade_en: string; ingredient: string; ingredient_label: string;
  strength: string; form_ar: string; manufacturer: string; drug_class: string; price_egp: number;
  legal_class: string; legal_label_ar: string; rxcui: string | null;
  interactions: { a: string; b: string; severity: string; text_en: string; source: string }[];
  availability: { name: string; city: string; qty: number; distance_km: number | null; price_egp: number; owner_type: string }[];
};

export default function DrugPage() {
  const { id } = useParams<{ id: string }>();
  const [drug, setDrug] = useState<Drug | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api<Drug>(`/api/drugs/${id}`).then(setDrug).catch((e) => setError(e.message));
  }, [id]);

  return (
    <Shell>
      <PageHead title={drug?.trade_ar || "دواء"} sub={drug ? `${drug.trade_en} · ${drug.strength}` : ""} />
      {error && <div className="text-red-700 text-sm">{error}</div>}
      {!drug ? <Spinner /> : (
        <div className="grid lg:grid-cols-[1.6fr_1fr] gap-4">
          <div className="space-y-4">
            <Card title="بيانات الدواء">
              <dl className="grid md:grid-cols-2 gap-x-6 gap-y-1 text-sm">
                {[
                  ["الاسم العربي", drug.trade_ar], ["الاسم الإنجليزي", drug.trade_en],
                  ["المادة الفعالة", drug.ingredient_label || drug.ingredient], ["التركيز", drug.strength],
                  ["الشكل الدوائي", drug.form_ar], ["الشركة", drug.manufacturer],
                  ["التصنيف", drug.drug_class], ["السعر الرسمي", money(drug.price_egp)],
                  ["الجدول القانوني", drug.legal_label_ar || "بدون جدول"], ["RxNorm CUI", drug.rxcui || "—"],
                ].map(([k, v]) => (
                  <div key={k} className="flex gap-2 py-1 border-b border-slate-100">
                    <dt className="text-slate-500 min-w-[110px]">{k}</dt><dd>{v || "—"}</dd>
                  </div>
                ))}
              </dl>
            </Card>
            <Card title="التفاعلات المسجلة" sub="مستخرجة من ملصقات FDA">
              <Table headers={["الخطورة", "الزوج", "الوصف"]} empty={drug.interactions.length === 0}>
                {drug.interactions.map((i, idx) => (
                  <tr key={idx}>
                    <td className="td"><SeverityBadge severity={i.severity} /></td>
                    <td className="td text-xs">{i.a} + {i.b}</td>
                    <td className="td text-xs">{i.text_en.slice(0, 160)}…</td>
                  </tr>
                ))}
              </Table>
            </Card>
          </div>
          <Card title="الرصيد في الشبكة" sub="مرتبة بالمسافة (PostGIS)">
            <Table headers={["الجهة", "المدينة", "المسافة", "الرصيد"]} empty={drug.availability.length === 0}>
              {drug.availability.map((a, i) => (
                <tr key={i}>
                  <td className="td text-xs">{a.owner_type === "pharmacy" ? "🏥" : "🏭"} {a.name}</td>
                  <td className="td text-xs">{a.city}</td>
                  <td className="td mono text-xs">{a.distance_km !== null ? `${a.distance_km} كم` : "—"}</td>
                  <td className="td mono text-xs">{a.qty}</td>
                </tr>
              ))}
            </Table>
            {drug.legal_class !== "none" && (
              <div className="mt-3"><Badge cls="bg-amber-50 text-amber-700 border-amber-200">دواء {drug.legal_label_ar}</Badge></div>
            )}
          </Card>
        </div>
      )}
    </Shell>
  );
}
''',

"app/inventory/page.tsx": '''"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import Shell from "@/components/Shell";
import { Badge, Card, PageHead, Spinner, Table } from "@/components/ui";
import { api, money } from "@/lib/api";

type Row = { drug: { id: number; trade_ar: string; trade_en: string; strength: string; legal_class: string }; qty: number; price_egp: number };

export default function InventoryPage() {
  const [rows, setRows] = useState<Row[] | null>(null);
  const [error, setError] = useState("");
  useEffect(() => {
    api<Row[]>("/api/pharmacy/inventory").then(setRows).catch((e) => setError(e.message));
  }, []);
  return (
    <Shell>
      <PageHead title="مخزون الصيدلية" sub="كل صنف ورصيده الحالي — يتحدث بعد كل عملية صرف" />
      {error && <div className="text-red-700 text-sm mb-2">{error}</div>}
      <Card>
        {!rows ? <Spinner /> : (
          <Table headers={["الدواء", "التركيز", "الرصيد", "السعر", "الحالة"]} empty={rows.length === 0}>
            {rows.map((r) => (
              <tr key={r.drug.id}>
                <td className="td"><Link className="text-teal-700" href={`/drugs/${r.drug.id}`}>{r.drug.trade_ar}</Link>
                  <div className="text-[11px] text-slate-400 mono">{r.drug.trade_en.slice(0, 40)}</div></td>
                <td className="td text-xs">{r.drug.strength}</td>
                <td className="td mono">{r.qty}</td>
                <td className="td mono">{money(r.price_egp)}</td>
                <td className="td">
                  {r.qty === 0 ? <Badge cls="bg-red-50 text-red-700 border-red-200">نافد</Badge>
                    : r.qty <= 10 ? <Badge cls="bg-amber-50 text-amber-700 border-amber-200">قليل</Badge>
                    : <Badge cls="bg-emerald-50 text-emerald-700 border-emerald-200">متوفر</Badge>}
                </td>
              </tr>
            ))}
          </Table>
        )}
      </Card>
    </Shell>
  );
}
''',
}

for path, content in FILES.items():
    full = os.path.join(BASE, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as fh:
        fh.write(content)
    print("wrote", path)
