"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import Shell from "@/components/Shell";
import { Alert, Card, PageHead, Spinner } from "@/components/ui";
import { api } from "@/lib/api";

type Patient = { code: string; full_name: string };
type Doctor = { id: number; full_name: string; license_no: string; specialty: string };
type Drug = { id: number; trade_ar: string; strength: string; legal_label_ar: string };

type Row = { key: number; drug_id: string; dose: string; qty: number };

export default function NewPrescriptionPage() {
  const router = useRouter();
  const [patients, setPatients] = useState<Patient[]>([]);
  const [doctors, setDoctors] = useState<Doctor[]>([]);
  const [drugs, setDrugs] = useState<Drug[]>([]);
  const [patient, setPatient] = useState("");
  const [doctor, setDoctor] = useState("");
  const [verified, setVerified] = useState(true);
  const [notes, setNotes] = useState("");
  const [rows, setRows] = useState<Row[]>([{ key: 1, drug_id: "", dose: "", qty: 10 }]);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      api<Patient[]>("/api/patients"),
      api<Doctor[]>("/api/doctors"),
      api<Drug[]>("/api/drugs/network"),
    ]).then(([p, d, dr]) => {
      setPatients(p);
      setDoctors(d);
      setDrugs(dr);
      setPatient(p[0]?.code || "");
      setDoctor(String(d[0]?.id || ""));
      setRows([{ key: 1, drug_id: String(dr[0]?.id || ""), dose: "", qty: 10 }]);
    }).catch((e) => setError(e.message)).finally(() => setLoading(false));
  }, []);

  function update(key: number, patch: Partial<Row>) {
    setRows((prev) => prev.map((r) => (r.key === key ? { ...r, ...patch } : r)));
  }

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    const items = rows.filter((r) => r.drug_id && r.qty > 0).map((r) => ({
      drug_id: Number(r.drug_id), dose: r.dose, qty: Number(r.qty),
    }));
    if (!patient || items.length === 0) {
      setError("اختر المريض وأضف صنفاً واحداً على الأقل بكمية صحيحة");
      return;
    }
    setBusy(true);
    try {
      const res = await api<{ code: string }>("/api/prescriptions", {
        method: "POST",
        body: JSON.stringify({
          patient_code: patient,
          doctor_id: doctor ? Number(doctor) : null,
          signature_verified: verified,
          notes,
          items,
        }),
      });
      router.push(`/prescriptions/${res.code}`);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <Shell>
      <PageHead title="روشتة إلكترونية جديدة" sub="تُصدر كود QR تلقائياً ويمكن صرفها من أي صيدلية في الشبكة"
        actions={<Link className="btn-ghost btn-sm" href="/prescriptions">كل الروشتات</Link>} />
      {error && <Alert kind="err">{error}</Alert>}
      {loading ? <Spinner /> : (
        <Card>
          <form onSubmit={submit} className="space-y-4">
            <div className="grid md:grid-cols-3 gap-3">
              <div>
                <label className="label">المريض</label>
                <select className="input" value={patient} onChange={(e) => setPatient(e.target.value)}>
                  {patients.map((p) => <option key={p.code} value={p.code}>{p.full_name} — {p.code}</option>)}
                </select>
              </div>
              <div>
                <label className="label">الطبيب</label>
                <select className="input" value={doctor} onChange={(e) => setDoctor(e.target.value)}>
                  {doctors.map((d) => <option key={d.id} value={d.id}>{d.full_name} — {d.license_no}</option>)}
                </select>
              </div>
              <div>
                <label className="label">ملاحظات</label>
                <input className="input" value={notes} onChange={(e) => setNotes(e.target.value)} placeholder="اختياري" />
              </div>
            </div>

            <label className="flex items-center gap-2 text-sm font-semibold">
              <input type="checkbox" checked={verified} onChange={(e) => setVerified(e.target.checked)} className="h-4 w-4" />
              تم التحقق من توقيع/ختم الطبيب على الروشتة الورقية
            </label>

            <div className="rounded-xl border border-slate-200 overflow-x-auto">
              <table className="w-full">
                <thead>
                  <tr>
                    <th className="th">الدواء</th><th className="th">الجرعة</th><th className="th">الكمية</th><th className="th"></th>
                  </tr>
                </thead>
                <tbody>
                  {rows.map((r) => (
                    <tr key={r.key}>
                      <td className="td">
                        <select className="input" value={r.drug_id} onChange={(e) => update(r.key, { drug_id: e.target.value })}>
                          {drugs.map((d) => (
                            <option key={d.id} value={d.id}>
                              {d.trade_ar} — {d.strength}{d.legal_label_ar && d.legal_label_ar !== "بدون جدول" ? ` (${d.legal_label_ar})` : ""}
                            </option>
                          ))}
                        </select>
                      </td>
                      <td className="td"><input className="input" placeholder="قرص كل ٨ ساعات" value={r.dose} onChange={(e) => update(r.key, { dose: e.target.value })} /></td>
                      <td className="td"><input className="input w-24" type="number" min={1} value={r.qty} onChange={(e) => update(r.key, { qty: Number(e.target.value) })} /></td>
                      <td className="td">
                        <button type="button" className="btn-ghost btn-sm" onClick={() => setRows((p) => p.filter((x) => x.key !== r.key))}>حذف</button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="flex flex-wrap items-center gap-3">
              <button type="button" className="btn-ghost"
                onClick={() => setRows((p) => [...p, { key: Date.now(), drug_id: String(drugs[0]?.id || ""), dose: "", qty: 10 }])}>
                ＋ إضافة صنف
              </button>
              <button className="btn" type="submit" disabled={busy}>{busy ? "جاري الإصدار…" : "إصدار الروشتة وتوليد QR"}</button>
            </div>
            <p className="text-[11px] text-slate-500">
              الأدوية المقيدة (مخدر/مؤثر عقلي) تحتاج رقم ترخيص الطبيب وتحقّق التوقيع، وإلا تُرفض في لحظة الصرف.
            </p>
          </form>
        </Card>
      )}
    </Shell>
  );
}
