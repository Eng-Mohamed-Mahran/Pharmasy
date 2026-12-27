"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Shell from "@/components/Shell";
import { Badge, Card, PageHead, SeverityBadge, Spinner, Table } from "@/components/ui";
import { api, money } from "@/lib/api";

type Drug = {
  id: number; trade_ar: string; trade_en: string; ingredient: string; ingredient_label: string;
  strength: string; form_ar: string; manufacturer: string; drug_class: string; price_egp: number;
  legal_class: string; legal_label_ar: string; rxcui: string | null;
  interactions: { a: string; b: string; severity: string; text_en: string; source: string }[];
  availability: { name: string; city: string; qty: number; distance_km: number | null; price_egp: number; owner_type: string }[];
};

export default function DrugPage() {
  const { id } = useParams<{ id: string }>();
  const [drug, setDrug] = useState<Drug | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api<Drug>(`/api/drugs/${id}`).then(setDrug).catch((e) => setError(e.message));
  }, [id]);

  return (
    <Shell>
      <PageHead title={drug?.trade_ar || "دواء"} sub={drug ? `${drug.trade_en} · ${drug.strength}` : ""} />
      {error && <div className="text-red-700 text-sm">{error}</div>}
      {!drug ? <Spinner /> : (
        <div className="grid lg:grid-cols-[minmax(0,1.6fr)_minmax(0,1fr)] gap-4 [&>*]:min-w-0">
          <div className="space-y-4">
            <Card title="بيانات الدواء">
              <dl className="grid md:grid-cols-2 gap-x-6 gap-y-1 text-sm">
                {[
                  ["الاسم العربي", drug.trade_ar], ["الاسم الإنجليزي", drug.trade_en],
                  ["المادة الفعالة", drug.ingredient_label || drug.ingredient], ["التركيز", drug.strength],
                  ["الشكل الدوائي", drug.form_ar], ["الشركة", drug.manufacturer],
                  ["التصنيف", drug.drug_class], ["السعر الرسمي", money(drug.price_egp)],
                  ["الجدول القانوني", drug.legal_label_ar || "بدون جدول"], ["RxNorm CUI", drug.rxcui || "—"],
                ].map(([k, v]) => (
                  <div key={k} className="flex gap-2 py-1 border-b border-slate-100">
                    <dt className="text-slate-500 min-w-[110px]">{k}</dt><dd>{v || "—"}</dd>
                  </div>
                ))}
              </dl>
            </Card>
            <Card title="التفاعلات المسجلة" sub="مستخرجة من ملصقات FDA">
              <Table headers={["الخطورة", "الزوج", "الوصف"]} empty={drug.interactions.length === 0}>
                {drug.interactions.map((i, idx) => (
                  <tr key={idx}>
                    <td className="td"><SeverityBadge severity={i.severity} /></td>
                    <td className="td text-xs">{i.a} + {i.b}</td>
                    <td className="td text-xs">{i.text_en.slice(0, 160)}…</td>
                  </tr>
                ))}
              </Table>
            </Card>
          </div>
          <Card title="الرصيد في الشبكة" sub="مرتبة بالمسافة (PostGIS)">
            <Table headers={["الجهة", "المدينة", "المسافة", "الرصيد"]} empty={drug.availability.length === 0}>
              {drug.availability.map((a, i) => (
                <tr key={i}>
                  <td className="td text-xs">{a.owner_type === "pharmacy" ? "🏥" : "🏭"} {a.name}</td>
                  <td className="td text-xs">{a.city}</td>
                  <td className="td mono text-xs">{a.distance_km !== null ? `${a.distance_km} كم` : "—"}</td>
                  <td className="td mono text-xs">{a.qty}</td>
                </tr>
              ))}
            </Table>
            {drug.legal_class !== "none" && (
              <div className="mt-3"><Badge cls="bg-amber-50 text-amber-700 border-amber-200">دواء {drug.legal_label_ar}</Badge></div>
            )}
          </Card>
        </div>
      )}
    </Shell>
  );
}
