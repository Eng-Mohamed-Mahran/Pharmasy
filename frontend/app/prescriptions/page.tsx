"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import Shell from "@/components/Shell";
import { Card, PageHead, Spinner, StatusBadge, Table } from "@/components/ui";
import { api, ago, fmtDate, STATUS_META } from "@/lib/api";

type Row = {
  code: string; status: string; status_label: string; patient: string; patient_code: string;
  doctor: string; items: number; issued_at: string;
};

export default function PrescriptionsPage() {
  const [rows, setRows] = useState<Row[] | null>(null);
  const [q, setQ] = useState("");
  const [status, setStatus] = useState("");

  useEffect(() => {
    const params = new URLSearchParams();
    if (q) params.set("q", q);
    if (status) params.set("status", status);
    api<Row[]>(`/api/prescriptions?${params.toString()}`).then(setRows).catch(() => setRows([]));
  }, [q, status]);

  return (
    <Shell>
      <PageHead title="الروشتات الإلكترونية" sub="كل روشتة تحمل كود QR وتُسجَّل عمليات صرفها لحظياً"
        actions={<Link className="btn" href="/prescriptions/new">＋ روشتة جديدة</Link>} />
      <Card>
        <div className="flex flex-wrap gap-2 mb-4">
          <input className="input max-w-xs" placeholder="رقم الروشتة أو اسم المريض" value={q} onChange={(e) => setQ(e.target.value)} />
          <select className="input max-w-[180px]" value={status} onChange={(e) => setStatus(e.target.value)}>
            <option value="">كل الحالات</option>
            {Object.entries(STATUS_META).map(([k, v]) => <option key={k} value={k}>{v.label}</option>)}
          </select>
        </div>
        {!rows ? <Spinner /> : (
          <Table headers={["الروشتة", "المريض", "الطبيب", "أصناف", "التاريخ", "الحالة"]} empty={rows.length === 0}>
            {rows.map((r) => (
              <tr key={r.code}>
                <td className="td"><Link className="mono text-teal-700" href={`/prescriptions/${r.code}`}>{r.code}</Link></td>
                <td className="td">{r.patient}<div className="text-[11px] text-slate-400 mono">{r.patient_code}</div></td>
                <td className="td">{r.doctor || "—"}</td>
                <td className="td mono">{r.items}</td>
                <td className="td whitespace-nowrap">{ago(r.issued_at)}</td>
                <td className="td"><StatusBadge status={r.status} /></td>
              </tr>
            ))}
          </Table>
        )}
      </Card>
    </Shell>
  );
}
