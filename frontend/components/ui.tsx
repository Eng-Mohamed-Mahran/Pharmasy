"use client";

import { SEVERITY_META, STATUS_META, money } from "@/lib/api";

export function Card({ title, sub, actions, children, className = "" }: {
  title?: string; sub?: string; actions?: React.ReactNode; children: React.ReactNode; className?: string;
}) {
  return (
    <section className={`card p-5 ${className}`}>
      {(title || actions) && (
        <div className="flex items-start justify-between gap-3 mb-4">
          <div>
            {title && <h2 className="text-base font-bold">{title}</h2>}
            {sub && <p className="text-xs text-slate-500 mt-0.5">{sub}</p>}
          </div>
          <div className="flex gap-2 shrink-0">{actions}</div>
        </div>
      )}
      {children}
    </section>
  );
}

export function Stat({ label, value, sub, tone = "" }: { label: string; value: React.ReactNode; sub?: string; tone?: string }) {
  const color = tone === "red" ? "text-red-700" : tone === "amber" ? "text-amber-700" : "text-teal-700";
  return (
    <div className="card p-4">
      <div className="text-xs text-slate-500">{label}</div>
      <div className={`text-2xl font-bold ${color}`}>{value}</div>
      {sub && <div className="text-[11px] text-slate-400">{sub}</div>}
    </div>
  );
}

export function Badge({ children, cls = "bg-teal-50 text-teal-700 border-teal-100" }: { children: React.ReactNode; cls?: string }) {
  return <span className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-[11px] font-semibold ${cls}`}>{children}</span>;
}

export function StatusBadge({ status }: { status: string }) {
  const meta = STATUS_META[status] || { label: status, cls: "bg-slate-100 text-slate-600 border-slate-200" };
  return <Badge cls={meta.cls}>{meta.label}</Badge>;
}

export function SeverityBadge({ severity }: { severity: string }) {
  const meta = SEVERITY_META[severity] || SEVERITY_META.minor;
  return <Badge cls={meta.cls}>{meta.label}</Badge>;
}

export function PageHead({ title, sub, actions }: { title: string; sub?: string; actions?: React.ReactNode }) {
  return (
    <div className="flex flex-wrap items-start justify-between gap-3 mb-5">
      <div>
        <h1 className="text-xl font-bold">{title}</h1>
        {sub && <p className="text-sm text-slate-500">{sub}</p>}
      </div>
      <div className="flex flex-wrap gap-2">{actions}</div>
    </div>
  );
}

export function Table({ headers, children, empty }: { headers: string[]; children: React.ReactNode; empty?: boolean }) {
  return (
    <div className="overflow-x-auto max-w-full rounded-xl border border-slate-200">
      <table className="w-full border-collapse">
        <thead>
          <tr>{headers.map((h) => <th key={h} className="th">{h}</th>)}</tr>
        </thead>
        <tbody>
          {empty ? (
            <tr><td className="td text-center text-slate-500 py-8" colSpan={headers.length}>لا توجد بيانات</td></tr>
          ) : (
            children
          )}
        </tbody>
      </table>
    </div>
  );
}

export function Empty({ children }: { children: React.ReactNode }) {
  return <div className="text-center text-sm text-slate-500 py-8">{children}</div>;
}

export function Spinner({ label = "جاري التحميل…" }: { label?: string }) {
  return (
    <div className="flex items-center justify-center gap-2 py-10 text-sm text-slate-500">
      <span className="h-3 w-3 animate-ping rounded-full bg-teal-500" />
      {label}
    </div>
  );
}

export function Alert({ kind = "info", children }: { kind?: "info" | "ok" | "warn" | "err"; children: React.ReactNode }) {
  const cls = {
    ok: "bg-emerald-50 border-emerald-200 text-emerald-900",
    err: "bg-red-50 border-red-200 text-red-900",
    warn: "bg-amber-50 border-amber-200 text-amber-900",
    info: "bg-blue-50 border-blue-200 text-blue-900",
  }[kind];
  return <div className={`rounded-xl border px-4 py-3 text-sm mb-3 ${cls}`}>{children}</div>;
}

export function Money({ value }: { value: number | null | undefined }) {
  return <span className="mono">{money(value)}</span>;
}

export function Bars({ items, unit = "" }: { items: { label: string; value: number }[]; unit?: string }) {
  const max = Math.max(1, ...items.map((i) => i.value));
  return (
    <div className="space-y-2">
      {items.length === 0 && <Empty>لا بيانات</Empty>}
      {items.map((i) => (
        <div key={i.label} className="grid grid-cols-[130px_1fr_60px] items-center gap-2 text-xs">
          <span className="truncate">{i.label}</span>
          <span className="h-2 rounded-full bg-slate-100 overflow-hidden">
            <span className="block h-full rounded-full bg-gradient-to-l from-teal-500 to-teal-700"
                  style={{ width: `${Math.max(3, (i.value / max) * 100)}%` }} />
          </span>
          <span className="text-slate-500 mono">{i.value}{unit}</span>
        </div>
      ))}
    </div>
  );
}
