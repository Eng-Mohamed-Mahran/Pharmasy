import os

BASE = "/workspace/pharmacy-network-v2/frontend"

FILES = {
"app/warehouse/page.tsx": '''"use client";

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
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-5">
            <Stat label="أصناف متوفرة" value={data.stock.filter((s) => s.qty > 0).length} sub="في رصيد المخزن" />
            <Stat label="إجمالي الوحدات" value={totalUnits.toLocaleString("ar-EG")} sub="كل الأصناف" />
            <Stat label="أصناف تحتاج توريد" value={shortages.length} sub="أقل من 50 وحدة" tone="amber" />
            <Stat label="صيدليات مرتبطة" value={data.pharmacies.length} sub="يمكن التوريد لها" />
          </div>

          <div className="grid lg:grid-cols-[1fr_1fr] gap-4">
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
''',

"app/admin/page.tsx": '''"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import Shell from "@/components/Shell";
import { Alert, Badge, Bars, Card, PageHead, Spinner, Stat, Table } from "@/components/ui";
import { api, fmtDate, money } from "@/lib/api";

type Dash = {
  pharmacies: number; warehouses: number; drugs: number; catalog: number; patients: number;
  prescriptions: number; dispensings: number; blocked: number; today: number; value: number;
  by_status: { status: string; n: number }[];
  by_governorate: { governorate: string; n: number; value: number }[];
  top_drugs: { trade_ar: string; legal_class: string; qty: number }[];
  controlled: { created_at: string; code: string; patient: string; trade_ar: string; legal_class: string; qty: number; pharmacy: string }[];
  blocked_recent: { ts: string; reason: string; detail: string; code: string }[];
  audit: { ts: string; action: string; entity: string; detail: string; user: string }[];
};

const TABS = [
  ["overview", "نظرة عامة"], ["network", "الشبكة"], ["users", "المستخدمون"],
  ["audit", "سجل الصرف"], ["blocked", "محاولات مرفوضة"], ["controlled", "الأدوية المقيدة"],
] as const;

export default function AdminPage() {
  const [tab, setTab] = useState<string>("overview");
  const [dash, setDash] = useState<Dash | null>(null);
  const [network, setNetwork] = useState<any>(null);
  const [users, setUsers] = useState<any[]>([]);
  const [audit, setAudit] = useState<any[]>([]);
  const [blocked, setBlocked] = useState<any[]>([]);
  const [error, setError] = useState("");

  useEffect(() => {
    api<Dash>("/api/admin/dashboard").then(setDash).catch((e) => setError(e.message));
  }, []);
  useEffect(() => {
    if (tab === "network" && !network) api<any>("/api/admin/network").then(setNetwork).catch((e) => setError(e.message));
    if (tab === "users" && users.length === 0) api<any[]>("/api/admin/users").then(setUsers).catch((e) => setError(e.message));
    if (tab === "audit" && audit.length === 0) api<any[]>("/api/admin/audit").then(setAudit).catch((e) => setError(e.message));
    if (tab === "blocked" && blocked.length === 0) api<any[]>("/api/admin/blocked").then(setBlocked).catch((e) => setError(e.message));
  }, [tab, network, users, audit, blocked]);

  return (
    <Shell>
      <PageHead title="لوحة الإدارة" sub="أرقام المنظومة كلها: الصرف، الالتزام، الأدوية المقيدة، ومحاولات الصرف المرفوضة" />
      {error && <Alert kind="err">{error}</Alert>}
      <div className="flex flex-wrap gap-2 mb-4">
        {TABS.map(([key, label]) => (
          <button key={key} onClick={() => setTab(key)}
            className={`rounded-xl px-3 py-1.5 text-sm font-semibold border ${tab === key ? "bg-teal-600 text-white border-teal-600" : "bg-white border-slate-200 text-slate-700 hover:bg-teal-50"}`}>
            {label}
          </button>
        ))}
      </div>

      {!dash ? <Spinner /> : tab === "overview" ? (
        <>
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-4">
            <Stat label="صيدليات مرتبطة" value={dash.pharmacies} sub={`${dash.warehouses} مخزن أدوية`} />
            <Stat label="روشتات إلكترونية" value={dash.prescriptions} sub={`${dash.dispensings} عملية صرف`} />
            <Stat label="صرف اليوم" value={dash.today} sub="على مستوى الشبكة" />
            <Stat label="محاولات مرفوضة" value={dash.blocked} sub="منع الصرف المزدوج والكميات" tone="red" />
          </div>
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-4">
            <Stat label="مرضى بكود" value={dash.patients} sub="ملفات إلكترونية" />
            <Stat label="أصناف في الدليل" value={dash.catalog.toLocaleString("ar-EG")} sub={`${dash.drugs} صنف له رصيد بالشبكة`} />
            <Stat label="قيمة الصرف الكلي" value={money(dash.value)} sub="كل الفواتير المسجلة" />
            <Stat label="أدوية مقيدة مصروفة" value={dash.controlled.length} sub="مخدر/مؤثر عقلي/مقيد" tone="amber" />
          </div>
          <div className="grid lg:grid-cols-2 gap-4">
            <Card title="الصرف حسب المحافظة">
              <Bars items={dash.by_governorate.map((g) => ({ label: g.governorate, value: g.n }))} />
            </Card>
            <Card title="الأكثر صرفاً">
              <Bars items={dash.top_drugs.map((d) => ({ label: d.trade_ar, value: d.qty }))} />
            </Card>
            <Card title="حالات الروشتات">
              <div className="space-y-1 text-sm">
                {dash.by_status.map((s) => (
                  <div key={s.status} className="flex justify-between border-b border-slate-100 py-1">
                    <span>{s.status}</span><span className="mono">{s.n}</span>
                  </div>
                ))}
              </div>
            </Card>
            <Card title="آخر المحاولات المرفوضة" sub="كل محاولة مرفوضة تُسجل تلقائياً">
              <Table headers={["الوقت", "الروشتة", "السبب"]} empty={dash.blocked_recent.length === 0}>
                {dash.blocked_recent.map((b, i) => (
                  <tr key={i}><td className="td whitespace-nowrap">{fmtDate(b.ts)}</td>
                    <td className="td mono">{b.code || "—"}</td><td className="td text-xs">{b.reason}</td></tr>
                ))}
              </Table>
            </Card>
          </div>
        </>
      ) : tab === "network" ? (
        !network ? <Spinner /> : (
          <div className="space-y-4">
            <Card title="الصيدليات المرتبطة">
              <Table headers={["الصيدلية", "الترخيص", "الموقع", "الهاتف", "أصناف", "عمليات صرف"]} empty={network.pharmacies.length === 0}>
                {network.pharmacies.map((p: any) => (
                  <tr key={p.id}><td className="td">{p.name_ar}</td><td className="td mono text-xs">{p.license_no}</td>
                    <td className="td text-xs">{p.city} · {p.governorate}</td><td className="td mono text-xs">{p.phone}</td>
                    <td className="td mono">{p.skus}</td><td className="td mono">{p.dispensings}</td></tr>
                ))}
              </Table>
            </Card>
            <Card title="مخازن الأدوية">
              <Table headers={["المخزن", "الترخيص", "الموقع"]} empty={network.warehouses.length === 0}>
                {network.warehouses.map((w: any) => (
                  <tr key={w.id}><td className="td">{w.name_ar}</td><td className="td mono text-xs">{w.license_no}</td>
                    <td className="td text-xs">{w.city} · {w.governorate}</td></tr>
                ))}
              </Table>
            </Card>
          </div>
        )
      ) : tab === "users" ? (
        !users.length ? <Spinner /> : (
          <Card title="المستخدمون">
            <Table headers={["الاسم", "اسم الدخول", "الدور", "الجهة", "الحالة"]} empty={users.length === 0}>
              {users.map((u: any) => (
                <tr key={u.id}><td className="td">{u.full_name}</td><td className="td mono text-xs">{u.username}</td>
                  <td className="td"><Badge cls="bg-blue-50 text-blue-700 border-blue-200">{u.role_label}</Badge></td>
                  <td className="td text-xs">{u.place || "—"}</td>
                  <td className="td">{u.active ? <Badge cls="bg-emerald-50 text-emerald-700 border-emerald-200">نشط</Badge> : <Badge cls="bg-red-50 text-red-700 border-red-200">موقوف</Badge>}</td></tr>
              ))}
            </Table>
            <p className="text-xs text-slate-500 mt-3">كلمات المرور مخزنة بـ PBKDF2-SHA256، والجلسات JWT موقعة وتنتهي بعد ١٢ ساعة.</p>
          </Card>
        )
      ) : tab === "audit" ? (
        !audit.length ? <Spinner /> : (
          <Card title="سجل الصرف والأحداث">
            <Table headers={["الوقت", "المستخدم", "الصيدلية", "الإجراء", "التفصيل"]} empty={audit.length === 0}>
              {audit.map((a: any, i: number) => (
                <tr key={i}><td className="td whitespace-nowrap">{fmtDate(a.ts)}</td><td className="td text-xs">{a.user || "—"}</td>
                  <td className="td text-xs">{a.pharmacy || "—"}</td><td className="td text-xs">{a.action}</td>
                  <td className="td text-xs">{a.detail}</td></tr>
              ))}
            </Table>
          </Card>
        )
      ) : tab === "blocked" ? (
        !blocked.length ? <Spinner /> : (
          <Card title="محاولات الصرف المرفوضة" sub="منع الصرف المزدوج، تجاوز الكميات، والأدوية المقيدة بدون تحقق">
            <Table headers={["الوقت", "الروشتة", "الصيدلية", "السبب", "التفصيل"]} empty={blocked.length === 0}>
              {blocked.map((b: any, i: number) => (
                <tr key={i}><td className="td whitespace-nowrap">{fmtDate(b.ts)}</td>
                  <td className="td mono text-xs">{b.code || "—"}</td><td className="td text-xs">{b.pharmacy || "—"}</td>
                  <td className="td"><Badge cls="bg-red-50 text-red-700 border-red-200">{b.reason}</Badge></td>
                  <td className="td text-xs">{b.detail}</td></tr>
              ))}
            </Table>
          </Card>
        )
      ) : (
        <div className="space-y-4">
          <Card title="سجل الأدوية المقيدة" sub="كل صرف لدواء مخدر أو مؤثر عقلي أو مقيد">
            <Table headers={["الوقت", "الروشتة", "المريض", "الدواء", "الكمية", "الصيدلية"]} empty={dash.controlled.length === 0}>
              {dash.controlled.map((c, i) => (
                <tr key={i}><td className="td whitespace-nowrap">{fmtDate(c.created_at)}</td>
                  <td className="td mono text-xs"><Link className="text-teal-700" href={`/prescriptions/${c.code}`}>{c.code}</Link></td>
                  <td className="td text-xs">{c.patient}</td><td className="td text-xs">{c.trade_ar}</td>
                  <td className="td mono">{c.qty}</td><td className="td text-xs">{c.pharmacy}</td></tr>
              ))}
            </Table>
          </Card>
          <Card title="قواعد الصرف المطبقة">
            <ul className="list-disc pr-5 text-sm space-y-1 text-slate-700">
              <li>لازم رقم ترخيص طبيب مسجل + تحقق من التوقيع الإلكتروني قبل الصرف.</li>
              <li>حد أقصى للكمية في الروشتة الواحدة: مخدر ٣٠ وحدة، مؤثر عقلي ٩٠ وحدة.</li>
              <li>صلاحية الروشتة: مخدر ٧ أيام، مؤثر عقلي ١٤ يوماً، مقيد ٣٠ يوماً.</li>
              <li>عدد مرات الصرف محدود لكل صنف، وأي محاولة زيادة تُرفض وتُسجل.</li>
            </ul>
          </Card>
        </div>
      )}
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
