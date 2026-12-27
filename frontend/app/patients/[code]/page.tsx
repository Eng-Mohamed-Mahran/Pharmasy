"use client";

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
        <div className="grid lg:grid-cols-[minmax(0,1.6fr)_minmax(0,1fr)] gap-4 [&>*]:min-w-0">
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
              <img src={`${API}/api/patients/${data.code}/qr.png`} alt={`QR ${data.code}`}
                   className="w-44 h-44 mx-auto rounded-xl border border-slate-200" />
              <div className="mono text-lg font-bold text-teal-700 mt-2">{data.code}</div>
              <div className="text-xs text-slate-500">{data.full_name}</div>
              <p className="text-[11px] text-slate-400 mt-2">كود المريض يُمسح في أي صيدلية للوصول للملف بدون أوراق.</p>
            </div>
          </Card>
        </div>
      )}
    </Shell>
  );
}
