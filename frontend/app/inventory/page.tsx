"use client";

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
