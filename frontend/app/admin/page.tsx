"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import Shell from "@/components/Shell";
import { Alert, Badge, Bars, Card, PageHead, Spinner, Stat, Table } from "@/components/ui";
import { STATUS_META, api, fmtDate, money } from "@/lib/api";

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
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-4 mb-4 [&>*]:min-w-0">
            <Stat label="صيدليات مرتبطة" value={dash.pharmacies} sub={`${dash.warehouses} مخزن أدوية`} />
            <Stat label="روشتات إلكترونية" value={dash.prescriptions} sub={`${dash.dispensings} عملية صرف`} />
            <Stat label="صرف اليوم" value={dash.today} sub="على مستوى الشبكة" />
            <Stat label="محاولات مرفوضة" value={dash.blocked} sub="منع الصرف المزدوج والكميات" tone="red" />
          </div>
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-4 mb-4 [&>*]:min-w-0">
            <Stat label="مرضى بكود" value={dash.patients} sub="ملفات إلكترونية" />
            <Stat label="أصناف في الدليل" value={dash.catalog.toLocaleString("ar-EG")} sub={`${dash.drugs} صنف له رصيد بالشبكة`} />
            <Stat label="قيمة الصرف الكلي" value={money(dash.value)} sub="كل الفواتير المسجلة" />
            <Stat label="أدوية مقيدة مصروفة" value={dash.controlled.length} sub="مخدر/مؤثر عقلي/مقيد" tone="amber" />
          </div>
          <div className="grid lg:grid-cols-2 gap-4 [&>*]:min-w-0">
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
                    <span>{STATUS_META[s.status]?.label ?? s.status}</span><span className="mono">{s.n}</span>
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
