"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import Shell from "@/components/Shell";
import { Card, Empty, PageHead, Spinner, Stat, Table, StatusBadge } from "@/components/ui";
import { api, ago, fmtDate, money } from "@/lib/api";

type Dash = {
  pharmacy: { full_name: string; pharmacy_name: string; city: string; governorate: string };
  stats: {
    today_count: number; today_total: number; blocked_today: number;
    low_stock: { drug_id: number; trade_ar: string; qty: number }[];
    recent: { code: string; created_at: string; total_egp: number; status: string; patient: string }[];
  };
};

export default function Dashboard() {
  const [data, setData] = useState<Dash | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api<Dash>("/api/pharmacy/dashboard").then(setData).catch((e) => setError(e.message));
  }, []);

  return (
    <Shell>
      <PageHead
        title="لوحة التحكم"
        sub={data ? `${data.pharmacy.pharmacy_name} — ${data.pharmacy.city}، ${data.pharmacy.governorate}` : "…"}
        actions={<>
          <Link className="btn" href="/scan">⛶ صرف روشتة بالماسح</Link>
          <Link className="btn-ghost" href="/prescriptions">الروشتات</Link>
        </>}
      />
      {error && <div className="text-red-700 text-sm mb-3">{error}</div>}
      {!data ? <Spinner /> : (
        <>
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-4 mb-5 [&>*]:min-w-0">
            <Stat label="روشتات مصروفة اليوم" value={data.stats.today_count} sub="سجل الصرف اليومي" />
            <Stat label="قيمة الصرف اليوم" value={money(data.stats.today_total)} sub="إجمالي الفواتير" />
            <Stat label="أصناف على وشك النفاد" value={data.stats.low_stock.length} sub="رصيد 10 وحدات أو أقل" tone="amber" />
            <Stat label="محاولات صرف مرفوضة اليوم" value={data.stats.blocked_today} sub="منع الصرف المزدوج والكميات" tone="red" />
          </div>
          <div className="grid lg:grid-cols-[minmax(0,1.6fr)_minmax(0,1fr)] gap-4 [&>*]:min-w-0">
            <Card title="آخر عمليات الصرف" sub="تظهر في كل صيدلية في الشبكة">
              <Table headers={["الوقت", "الروشتة", "المريض", "القيمة", "الحالة"]} empty={data.stats.recent.length === 0}>
                {data.stats.recent.map((r) => (
                  <tr key={r.code + r.created_at}>
                    <td className="td whitespace-nowrap">{fmtDate(r.created_at)}</td>
                    <td className="td"><Link className="mono text-teal-700" href={`/prescriptions/${r.code}`}>{r.code}</Link></td>
                    <td className="td">{r.patient}</td>
                    <td className="td mono">{money(r.total_egp)}</td>
                    <td className="td"><StatusBadge status={r.status === "completed" ? "dispensed" : "partially_dispensed"} /></td>
                  </tr>
                ))}
              </Table>
            </Card>
            <Card title="تنبيهات المخزون" sub="أقل من 10 وحدات">
              {data.stats.low_stock.length === 0 ? <Empty>المخزون بحالة جيدة</Empty> : (
                <ul className="divide-y divide-slate-100">
                  {data.stats.low_stock.map((d) => (
                    <li key={d.drug_id} className="flex items-center justify-between py-2 text-sm">
                      <Link className="hover:text-teal-700" href={`/drugs/${d.drug_id}`}>{d.trade_ar}</Link>
                      <span className={`mono ${d.qty === 0 ? "text-red-700" : "text-amber-700"}`}>{d.qty}</span>
                    </li>
                  ))}
                </ul>
              )}
            </Card>
          </div>
          <Card title="كيف تعمل المنظومة؟" className="mt-4">
            <ol className="list-decimal pr-5 space-y-1 text-sm text-slate-700">
              <li>الصيدلي يمسح كود QR على الروشتة الإلكترونية أو يدخل رقمها.</li>
              <li>المنظومة تعرض الأدوية والجرعات والكميات المسموح بها، وتفحص التفاعلات وحساسية المريض.</li>
              <li>عند تأكيد الصرف يُسجَّل كل صنف لحظياً، ولا يمكن صرف نفس الكمية مرتين.</li>
              <li>لو الدواء غير متوفر، تعرض المنظومة أقرب صيدلية بها الدواء مع المسافة.</li>
            </ol>
          </Card>
        </>
      )}
    </Shell>
  );
}
