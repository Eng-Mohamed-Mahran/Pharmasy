import os

BASE = "/workspace/pharmacy-network-v2/frontend"

FILES = {
"app/scan/page.tsx": '''"use client";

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
      <div className="grid lg:grid-cols-[1.6fr_1fr] gap-4">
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
''',

"app/prescriptions/page.tsx": '''"use client";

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
      <PageHead title="الروشتات الإلكترونية" sub="كل روشتة تحمل كود QR وتُسجَّل عمليات صرفها لحظياً" />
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
''',

"app/prescriptions/[code]/page.tsx": '''"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import Shell from "@/components/Shell";
import { Alert, Badge, Card, PageHead, SeverityBadge, Spinner, StatusBadge, Table } from "@/components/ui";
import { API, api, ago, fmtDate, getToken, money } from "@/lib/api";

type Item = {
  id: number; dose: string; qty_prescribed: number; qty_dispensed: number; remaining: number;
  stock_qty: number | null;
  drug: { id: number; trade_ar: string; trade_en: string; strength: string; ingredient: string;
          legal_class: string; legal_label_ar: string; price_egp: number; form_ar: string };
};
type Nearest = { name: string; city: string; qty: number; distance_km: number | null; phone: string };
type Presc = {
  code: string; status: string; status_label: string;
  patient: { code: string; full_name: string; gender: string; birth_year: number; phone: string;
             allergies: string[]; chronic_meds: string[]; conditions: string[]; notes: string };
  doctor_name: string; doctor_license: string; signature_verified: boolean;
  issued_at: string; age_days: number; valid_days: number; qr_payload: string;
  items: Item[];
  warnings: { kind: string; severity: string; title: string; detail: string; source: string }[];
  blockers: { reason: string; detail: string }[];
  nearest: Record<string, Nearest[]>;
  dispensings: { id: number; created_at: string; pharmacy: string; total_egp: number;
                 items: { trade_ar: string; qty: number }[] }[];
};

export default function PrescriptionPage() {
  const params = useParams<{ code: string }>();
  const code = params.code;
  const [presc, setPresc] = useState<Presc | null>(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState<{ kind: "ok" | "err"; text: string } | null>(null);
  const [qtys, setQtys] = useState<Record<number, number>>({});
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const [live, setLive] = useState(false);
  const idem = useRef<string>(Math.random().toString(36).slice(2) + Date.now().toString(36));

  const load = useCallback(async () => {
    try {
      const data = await api<Presc>(`/api/prescriptions/${code}`);
      setPresc(data);
      setQtys((prev) => {
        const next: Record<number, number> = {};
        for (const it of data.items) {
          const max = Math.min(it.remaining, it.stock_qty ?? 0);
          next[it.id] = prev[it.id] !== undefined ? Math.min(prev[it.id], max) : Math.max(0, max);
        }
        return next;
      });
    } catch (e: any) {
      setError(e.message);
    }
  }, [code]);

  useEffect(() => { void load(); }, [load]);

  // live updates over the socket
  useEffect(() => {
    const token = getToken();
    if (!token) return;
    const wsBase = API.replace(/^http/, "ws");
    let socket: WebSocket | null = null;
    let closed = false;
    try {
      socket = new WebSocket(`${wsBase}/ws/prescriptions/${code}?token=${token}`);
      socket.onopen = () => setLive(true);
      socket.onclose = () => setLive(false);
      socket.onmessage = (event) => {
        const msg = JSON.parse(event.data);
        if (msg.type === "prescription_status" || msg.type === "hello") {
          setPresc((prev) => {
            if (!prev) return prev;
            return {
              ...prev,
              status: msg.status,
              status_label: msg.status,
              items: prev.items.map((it) => {
                const upd = msg.items?.[String(it.id)];
                return upd ? { ...it, qty_dispensed: upd.dispensed, remaining: upd.remaining } : it;
              }),
            };
          });
        }
      };
    } catch {
      setLive(false);
    }
    return () => {
      closed = true;
      socket?.close();
    };
  }, [code]);

  const total = useMemo(() => {
    if (!presc) return 0;
    return presc.items.reduce((sum, it) => sum + (qtys[it.id] || 0) * (it.drug.price_egp || 0), 0);
  }, [presc, qtys]);

  async function dispense() {
    if (!presc) return;
    setBusy(true);
    setNotice(null);
    try {
      const quantities: Record<string, number> = {};
      for (const [id, qty] of Object.entries(qtys)) if (qty > 0) quantities[id] = qty;
      const res = await api<{ message: string; status: string }>(`/api/prescriptions/${presc.code}/dispense`, {
        method: "POST",
        body: JSON.stringify({ quantities, note, idem_key: idem.current }),
      });
      setNotice({ kind: "ok", text: res.message });
      idem.current = Math.random().toString(36).slice(2) + Date.now().toString(36);
      await load();
    } catch (e: any) {
      setNotice({ kind: "err", text: e.message });
    } finally {
      setBusy(false);
    }
  }

  const closed = presc && (presc.status === "dispensed" || presc.status === "cancelled");
  const hasInput = Object.values(qtys).some((q) => q > 0);

  return (
    <Shell>
      {error && <Alert kind="err">{error}</Alert>}
      {!presc ? <Spinner /> : (
        <>
          <PageHead
            title={`روشتة ${presc.code}`}
            sub={`${presc.patient.full_name} · ${presc.doctor_name || "—"} · ${fmtDate(presc.issued_at)}`}
            actions={<>
              <span className="flex items-center gap-1 text-xs text-slate-500">
                <span className={`h-2 w-2 rounded-full ${live ? "bg-emerald-500 animate-pulse" : "bg-slate-300"}`} />
                {live ? "تحديث لحظي متصل" : "غير متصل"}
              </span>
              <a className="btn-ghost btn-sm" href={`${API}/api/prescriptions/${presc.code}/qr.png`} target="_blank" rel="noreferrer">تحميل QR</a>
              <Link className="btn-ghost btn-sm" href="/prescriptions">كل الروشتات</Link>
            </>}
          />

          <section className="card p-5 mb-4">
            <div className="flex flex-wrap items-center justify-between gap-4">
              <div>
                <div className="text-[11px] text-slate-500">روشتة إلكترونية</div>
                <div className="text-2xl font-bold text-teal-700 mono">{presc.code}</div>
                <div className="flex flex-wrap gap-2 mt-2">
                  <StatusBadge status={presc.status} />
                  {presc.signature_verified ? <Badge cls="bg-emerald-50 text-emerald-700 border-emerald-200">توقيع الطبيب مُتحقق</Badge>
                    : <Badge cls="bg-red-50 text-red-700 border-red-200">توقيع غير مُتحقق</Badge>}
                  {presc.age_days > presc.valid_days ? <Badge cls="bg-red-50 text-red-700 border-red-200">منتهية</Badge>
                    : <Badge cls="bg-slate-100 text-slate-600 border-slate-200">سارية</Badge>}
                </div>
                <div className="text-xs text-slate-500 mt-2">
                  الطبيب: <b>{presc.doctor_name || "—"}</b> · ترخيص <span className="mono">{presc.doctor_license || "—"}</span> ·
                  صادرة {fmtDate(presc.issued_at)} ({ago(presc.issued_at)}) · الصلاحية {presc.valid_days} يوم
                </div>
              </div>
              <div className="text-center rounded-xl border border-dashed border-slate-300 p-2">
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img src={`${API}/api/prescriptions/${presc.code}/qr.png`} alt={`QR ${presc.code}`} className="w-40 h-40" />
                <div className="text-[10px] text-slate-400 mono break-all max-w-[170px]">{presc.qr_payload}</div>
              </div>
            </div>
          </section>

          {notice && <Alert kind={notice.kind}>{notice.text}</Alert>}

          <div className="grid lg:grid-cols-[1.6fr_1fr] gap-4">
            <div className="space-y-4">
              <Card title="أصناف الروشتة" sub="الجرعات والكميات المسموح بها كما كتبها الطبيب">
                <div className="divide-y divide-slate-100">
                  {presc.items.map((it) => {
                    const pct = Math.round((it.qty_dispensed / it.qty_prescribed) * 100);
                    const missing = (it.stock_qty ?? 0) < it.remaining;
                    return (
                      <div key={it.id} className="py-3">
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="font-bold">{it.drug.trade_ar}</span>
                          <span className="text-[11px] text-slate-500">{it.drug.strength} · {it.drug.form_ar}</span>
                          {it.drug.legal_class !== "none" && (
                            <Badge cls="bg-amber-50 text-amber-700 border-amber-200">{it.drug.legal_label_ar}</Badge>
                          )}
                        </div>
                        <div className="text-[11px] text-slate-500">
                          {it.dose || "—"} · المادة الفعالة: {it.drug.ingredient} · السعر {money(it.drug.price_egp)}
                        </div>
                        <div className="grid grid-cols-4 gap-2 mt-2 text-sm">
                          <div><div className="text-[11px] text-slate-500">المطلوب</div><b>{it.qty_prescribed}</b></div>
                          <div><div className="text-[11px] text-slate-500">تم صرفه</div><b>{it.qty_dispensed}</b></div>
                          <div><div className="text-[11px] text-slate-500">المتبقي</div><b>{it.remaining}</b></div>
                          <div><div className="text-[11px] text-slate-500">رصيد صيدليتك</div><b>{it.stock_qty ?? "—"}</b></div>
                        </div>
                        <div className="h-1.5 rounded-full bg-slate-100 mt-2 overflow-hidden">
                          <div className={`h-full rounded-full ${it.remaining === 0 ? "bg-emerald-500" : "bg-teal-500"}`} style={{ width: `${pct}%` }} />
                        </div>
                        {missing && presc.nearest[String(it.id)]?.length > 0 && (
                          <div className="mt-2 rounded-xl border border-amber-200 bg-amber-50 px-3 py-2 text-xs">
                            <b>الدواء ناقص في صيدليتك</b> — أقرب صيدليات بها رصيد:{" "}
                            {presc.nearest[String(it.id)].map((n) => (
                              <span key={n.name}>
                                {n.name} ({n.city}{n.distance_km ? ` · ${n.distance_km} كم` : ""} · {n.qty} وحدة){" · "}
                              </span>
                            ))}
                            <Link className="text-teal-700 underline" href={`/drugs/${it.drug.id}`}>كل الصيدليات</Link>
                          </div>
                        )}
                      </div>
                    );
                  })}
                </div>
              </Card>

              <Card title="فحص السلامة قبل الصرف"
                sub="تفاعلات دوائية (ملصقات FDA) · حساسية المريض · حالات مزمنة · تكرار المادة الفعالة · قواعد الأدوية المقيدة">
                {presc.warnings.length === 0 ? (
                  <Alert kind="ok">لا توجد تحذيرات: لا تفاعلات مسجلة، لا حساسية، والجرعات مطابقة.</Alert>
                ) : (
                  <div className="space-y-2">
                    {presc.warnings.map((w, i) => (
                      <div key={i} className={`rounded-xl border px-3 py-2 ${
                        w.severity === "severe" ? "border-red-200 bg-red-50/50" :
                        w.severity === "moderate" ? "border-amber-200 bg-amber-50/50" : "border-slate-200"}`}>
                        <div className="flex items-center gap-2 text-sm font-bold"><SeverityBadge severity={w.severity} /> {w.title}</div>
                        <div className="text-xs text-slate-700 mt-1">{w.detail}</div>
                        <div className="text-[10px] text-slate-400 mt-0.5">{w.source}</div>
                      </div>
                    ))}
                  </div>
                )}
              </Card>

              <Card title="صرف الأدوية">
                {presc.blockers.length > 0 ? (
                  <Alert kind="err">
                    <b>الصرف موقوف:</b>
                    <ul className="list-disc pr-5 mt-1">
                      {presc.blockers.map((b, i) => <li key={i}>{b.reason} — {b.detail}</li>)}
                    </ul>
                  </Alert>
                ) : closed ? (
                  <Alert kind="info">الروشتة {presc.status === "dispensed" ? "مصروفة بالكامل" : "ملغاة"} — لا يوجد ما يُصرف.</Alert>
                ) : (
                  <>
                    <Table headers={["الدواء", "المتبقي", "الكمية المصروفة الآن", "رصيد الصيدلية"]}>
                      {presc.items.filter((i) => i.remaining > 0).map((it) => {
                        const max = Math.min(it.remaining, it.stock_qty ?? 0);
                        return (
                          <tr key={it.id}>
                            <td className="td">{it.drug.trade_ar}<div className="text-[11px] text-slate-400">{it.drug.strength}</div></td>
                            <td className="td mono">{it.remaining}</td>
                            <td className="td">
                              <input className="input w-20 text-center mono" type="number" min={0} max={max}
                                value={qtys[it.id] ?? 0}
                                onChange={(e) => setQtys((p) => ({ ...p, [it.id]: Math.max(0, Math.min(max, Number(e.target.value))) }))} />
                            </td>
                            <td className="td mono">{it.stock_qty ?? 0}</td>
                          </tr>
                        );
                      })}
                    </Table>
                    <div className="mt-3">
                      <label className="label" htmlFor="note">ملاحظة على الصرف (اختياري)</label>
                      <input id="note" className="input" value={note} onChange={(e) => setNote(e.target.value)}
                        placeholder="مثال: صرف باقي الروشتة بعد نقل الرصيد" />
                    </div>
                    <div className="flex items-center justify-between border-t border-slate-200 mt-3 pt-3 font-bold">
                      <span>إجمالي الفاتورة التقديري</span>
                      <span className="mono">{money(total)}</span>
                    </div>
                    <div className="flex items-center gap-3 mt-3">
                      <button className="btn" onClick={dispense} disabled={busy || !hasInput}>
                        {busy ? "جاري الصرف…" : "✔ تأكيد الصرف وتسجيله في السجل"}
                      </button>
                      <span className="text-[11px] text-slate-500">كل صرف يُسجَّل لحظياً ولا يمكن صرف نفس الكمية مرتين.</span>
                    </div>
                  </>
                )}
              </Card>
            </div>

            <div className="space-y-4">
              <Card title="ملف المريض" actions={<Link className="btn-ghost btn-sm" href={`/patients/${presc.patient.code}`}>الملف الكامل</Link>}>
                <div className="rounded-xl bg-teal-50 border border-teal-100 p-3 text-sm space-y-1">
                  <div className="font-bold">{presc.patient.full_name} <span className="mono text-xs text-slate-500">{presc.patient.code}</span></div>
                  <div className="text-xs text-slate-600">{[presc.patient.gender === "female" ? "أنثى" : "ذكر", presc.patient.birth_year ? `${new Date().getFullYear() - presc.patient.birth_year} سنة` : "", presc.patient.phone].filter(Boolean).join(" · ")}</div>
                  <div className="text-xs"><span className="text-slate-500">حساسية: </span>
                    {presc.patient.allergies.length ? presc.patient.allergies.map((a) => <Badge key={a} cls="bg-red-50 text-red-700 border-red-200 ml-1">{a}</Badge>) : "لا يوجد"}
                  </div>
                  <div className="text-xs"><span className="text-slate-500">أدوية دائمة: </span>
                    {presc.patient.chronic_meds.length ? presc.patient.chronic_meds.join("، ") : "لا يوجد"}
                  </div>
                  <div className="text-xs"><span className="text-slate-500">حالات مزمنة: </span>
                    {presc.patient.conditions.length ? presc.patient.conditions.join("، ") : "لا يوجد"}
                  </div>
                </div>
              </Card>
              <Card title="سجل الصرف على هذه الروشتة" sub="أي صيدلية في الشبكة ترى نفس السجل">
                {presc.dispensings.length === 0 ? <div className="text-sm text-slate-500">لم يتم صرف أي صنف بعد</div> : (
                  <ul className="space-y-2 text-sm">
                    {presc.dispensings.map((d) => (
                      <li key={d.id} className="rounded-xl border border-slate-200 p-2">
                        <div className="flex justify-between text-xs text-slate-500">
                          <span>{fmtDate(d.created_at)}</span><span>{d.pharmacy}</span>
                        </div>
                        <div className="text-xs mt-1">{d.items.map((i) => `${i.trade_ar} ×${i.qty}`).join("، ")}</div>
                        <div className="text-xs font-bold mono mt-1">{money(d.total_egp)}</div>
                      </li>
                    ))}
                  </ul>
                )}
              </Card>
            </div>
          </div>
        </>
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
