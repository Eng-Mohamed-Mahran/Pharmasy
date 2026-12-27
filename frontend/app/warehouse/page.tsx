"use client";

import { useCallback, useEffect, useState } from "react";
import Shell from "@/components/Shell";
import { Alert, Badge, Card, PageHead, Spinner, Stat, Table } from "@/components/ui";
import { api, fmtDate } from "@/lib/api";

type WH = {
  warehouse: { id: number; name_ar: string; governorate: string; city: string };
  stock: { drug: { id: number; trade_ar: string; strength: string }; qty: number }[];
  movements: { created_at: string; trade_ar: string; qty: number; kind: string; ref: string }[];
  pharmacies: { id: number; name_ar: string; city: string }[];
};

export default function WarehousePage() {
  const [data, setData] = useState<WH | null>(null);
  const [drugs, setDrugs] = useState<{ id: number; trade_ar: string; strength: string }[]>([]);
  const [form, setForm] = useState({ drug_id: "", pharmacy_id: "", qty: 20, note: "" });
  const [notice, setNotice] = useState<{ kind: "ok" | "err"; text: string } | null>(null);
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    const [wh, list] = await Promise.all([api<WH>("/api/warehouse"), api<any[]>("/api/drugs/network")]);
    setData(wh);
    setDrugs(list);
    setForm((f) => ({ ...f, drug_id: f.drug_id || String(list[0]?.id || ""), pharmacy_id: f.pharmacy_id || String(wh.pharmacies[0]?.id || "") }));
  }, []);

  useEffect(() => { load().catch((e) => setNotice({ kind: "err", text: e.message })); }, [load]);

  async function transfer(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setNotice(null);
    try {
      const res = await api<{ message: string }>("/api/warehouse/transfer", {
        method: "POST",
        body: JSON.stringify({ drug_id: Number(form.drug_id), pharmacy_id: Number(form.pharmacy_id), qty: Number(form.qty), note: form.note }),
      });
      setNotice({ kind: "ok", text: res.message });
      await load();
    } catch (e: any) {
      setNotice({ kind: "err", text: e.message });
    } finally {
      setBusy(false);
    }
  }

  const shortages = data ? data.stock.filter((s) => s.qty <= 50).slice(0, 8) : [];
  const totalUnits = data ? data.stock.reduce((sum, s) => sum + s.qty, 0) : 0;

  return (
    <Shell>
      <PageHead title="لوحة المخزن" sub={data ? `${data.warehouse.name_ar} — ${data.warehouse.city}` : ""} />
      {notice && <Alert kind={notice.kind}>{notice.text}</Alert>}
      {!data ? <Spinner /> : (
        <>
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-4 mb-5 [&>*]:min-w-0">
            <Stat label="أصناف متوفرة" value={data.stock.filter((s) => s.qty > 0).length} sub="في رصيد المخزن" />
            <Stat label="إجمالي الوحدات" value={totalUnits.toLocaleString("ar-EG")} sub="كل الأصناف" />
            <Stat label="أصناف تحتاج توريد" value={shortages.length} sub="أقل من 50 وحدة" tone="amber" />
            <Stat label="صيدليات مرتبطة" value={data.pharmacies.length} sub="يمكن التوريد لها" />
          </div>

          <div className="grid lg:grid-cols-2 gap-4 [&>*]:min-w-0">
            <Card title="نواقص المخزن">
              <Table headers={["الدواء", "الرصيد"]} empty={shortages.length === 0}>
                {shortages.map((s) => (
                  <tr key={s.drug.id}>
                    <td className="td">{s.drug.trade_ar}<div className="text-[11px] text-slate-400">{s.drug.strength}</div></td>
                    <td className="td mono">{s.qty}</td>
                  </tr>
                ))}
              </Table>
            </Card>
            <Card title="تحويل رصيد إلى صيدلية" sub="عملية واحدة داخل معاملة قاعدة بيانات">
              <form onSubmit={transfer} className="space-y-3">
                <div>
                  <label className="label">الدواء</label>
                  <select className="input" value={form.drug_id} onChange={(e) => setForm({ ...form, drug_id: e.target.value })}>
                    {drugs.map((d) => <option key={d.id} value={d.id}>{d.trade_ar} — {d.strength}</option>)}
                  </select>
                </div>
                <div>
                  <label className="label">إلى صيدلية</label>
                  <select className="input" value={form.pharmacy_id} onChange={(e) => setForm({ ...form, pharmacy_id: e.target.value })}>
                    {data.pharmacies.map((p) => <option key={p.id} value={p.id}>{p.name_ar} — {p.city}</option>)}
                  </select>
                </div>
                <div className="grid grid-cols-2 gap-3">
                  <div><label className="label">الكمية</label><input className="input" type="number" min={1} value={form.qty} onChange={(e) => setForm({ ...form, qty: Number(e.target.value) })} /></div>
                  <div><label className="label">ملاحظة</label><input className="input" value={form.note} onChange={(e) => setForm({ ...form, note: e.target.value })} placeholder="أمر توريد" /></div>
                </div>
                <button className="btn" type="submit" disabled={busy}>{busy ? "جاري التحويل…" : "تنفيذ التحويل"}</button>
              </form>
            </Card>
          </div>

          <Card title="حركة الأدوية" className="mt-4">
            <Table headers={["التاريخ", "الدواء", "الكمية", "النوع", "المرجع"]} empty={data.movements.length === 0}>
              {data.movements.map((m, i) => (
                <tr key={i}>
                  <td className="td whitespace-nowrap">{fmtDate(m.created_at)}</td>
                  <td className="td">{m.trade_ar}</td>
                  <td className="td mono">{m.qty > 0 ? `+${m.qty}` : m.qty}</td>
                  <td className="td"><Badge cls={m.kind === "receive" ? "bg-emerald-50 text-emerald-700 border-emerald-200" : "bg-blue-50 text-blue-700 border-blue-200"}>
                    {m.kind === "receive" ? "توريد" : m.kind === "transfer" ? "تحويل" : m.kind}</Badge></td>
                  <td className="td text-xs text-slate-500">{m.ref || "—"}</td>
                </tr>
              ))}
            </Table>
          </Card>
        </>
      )}
    </Shell>
  );
}
