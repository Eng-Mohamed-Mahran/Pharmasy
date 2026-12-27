"use client";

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
