"use client";

import { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import Shell from "@/components/Shell";
import { Card, PageHead, StatusBadge, Table } from "@/components/ui";
import { api, fmtDate } from "@/lib/api";

type Row = { code: string; status: string; status_label: string; patient: string };

export default function ScanPage() {
  const router = useRouter();
  const scannerRef = useRef<any>(null);
  const [state, setState] = useState("جاهز");
  const [manual, setManual] = useState("");
  const [rows, setRows] = useState<Row[]>([]);
  const [error, setError] = useState("");

  useEffect(() => {
    api<Row[]>("/api/prescriptions?status=open").then(setRows).catch((e) => setError(e.message));
    return () => {
      if (scannerRef.current) {
        scannerRef.current.stop?.().catch(() => {});
      }
    };
  }, []);

  async function start() {
    setError("");
    try {
      const mod = await import("html5-qrcode");
      const Html5Qrcode = (mod as any).Html5Qrcode || (mod as any).default?.Html5Qrcode;
      const scanner = new Html5Qrcode("reader");
      scannerRef.current = scanner;
      await scanner.start(
        { facingMode: "environment" },
        { fps: 10, qrbox: 250 },
        async (text: string) => {
          setState("تم قراءة الكود");
          try {
            const res = await api<{ code: string }>(`/api/scan?payload=${encodeURIComponent(text)}`);
            await scanner.stop();
            router.push(`/prescriptions/${res.code}`);
          } catch {
            setState("كود غير معروف");
          }
        },
        () => {}
      );
      setState("الكاميرا تعمل");
    } catch (e: any) {
      setState("تعذر تشغيل الكاميرا");
      setError("المتصفح لم يمنح صلاحية الكاميرا. استخدم الإدخال اليدوي بالأسفل.");
    }
  }

  async function stop() {
    try {
      await scannerRef.current?.stop?.();
      setState("متوقف");
    } catch {}
  }

  function submitManual(e: React.FormEvent) {
    e.preventDefault();
    const code = manual.trim();
    if (!code) return;
    router.push(`/prescriptions/${code}`);
  }

  return (
    <Shell>
      <PageHead title="صرف روشتة" sub="امسح كود QR بالكاميرا أو أدخل رقم الروشتة يدوياً" />
      <div className="grid lg:grid-cols-[minmax(0,1.6fr)_minmax(0,1fr)] gap-4 [&>*]:min-w-0">
        <Card title="الماسح الضوئي" actions={<span className="text-xs text-slate-500">{state}</span>}>
          <div id="reader" className="min-h-[320px] rounded-xl overflow-hidden bg-teal-900 grid place-items-center text-teal-100/70 text-sm p-6">
            اضغط «تشغيل الكاميرا» ووجّه الروشتة نحو الكاميرا
          </div>
          <div className="flex gap-2 mt-3">
            <button className="btn" onClick={start} type="button">▶ تشغيل الكاميرا</button>
            <button className="btn-ghost" onClick={stop} type="button">■ إيقاف</button>
          </div>
          {error && <p className="text-xs text-amber-700 mt-2">{error}</p>}
          <p className="text-[11px] text-slate-500 mt-2">الماسح يعمل داخل المتصفح (html5-qrcode). لو الكاميرا غير متاحة، استخدم الإدخال اليدوي.</p>
        </Card>
        <div className="space-y-4">
          <Card title="إدخال يدوي">
            <form onSubmit={submitManual} className="flex gap-2">
              <input className="input mono" placeholder="RX-2026-0007" value={manual} onChange={(e) => setManual(e.target.value)} />
              <button className="btn" type="submit">بحث</button>
            </form>
          </Card>
          <Card title="روشتات بانتظار الصرف">
            <Table headers={["الروشتة", "المريض", "الحالة"]} empty={rows.length === 0}>
              {rows.slice(0, 8).map((r) => (
                <tr key={r.code}>
                  <td className="td"><Link className="mono text-teal-700" href={`/prescriptions/${r.code}`}>{r.code}</Link></td>
                  <td className="td">{r.patient}</td>
                  <td className="td"><StatusBadge status={r.status} /></td>
                </tr>
              ))}
            </Table>
          </Card>
        </div>
      </div>
    </Shell>
  );
}
