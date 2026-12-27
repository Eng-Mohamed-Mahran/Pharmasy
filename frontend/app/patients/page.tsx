"use client";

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
