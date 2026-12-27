import os

BASE = "/workspace/pharmacy-network-v2/frontend"

FILES = {
"lib/api.ts": '''"use client";

export const API = process.env.NEXT_PUBLIC_API_BASE || "http://127.0.0.1:8000";

export type Role = "pharmacist" | "warehouse" | "admin";

export type User = {
  id: number;
  username: string;
  full_name: string;
  role: Role;
  role_label: string;
  pharmacy_id?: number;
  pharmacy_name?: string;
  warehouse_id?: number;
  warehouse_name?: string;
  governorate?: string;
  city?: string;
  lat?: number;
  lon?: number;
};

export class ApiError extends Error {
  status: number;
  code: string;
  constructor(status: number, code: string, message: string) {
    super(message);
    this.status = status;
    this.code = code;
  }
}

const TOKEN_KEY = "pharma_token";

export function getToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(TOKEN_KEY);
}
export function setToken(token: string) {
  window.localStorage.setItem(TOKEN_KEY, token);
}
export function clearToken() {
  window.localStorage.removeItem(TOKEN_KEY);
}

export async function api<T>(path: string, options: RequestInit = {}): Promise<T> {
  const headers: Record<string, string> = { "Content-Type": "application/json", ...(options.headers as any) };
  const token = getToken();
  if (token) headers.Authorization = `Bearer ${token}`;
  const res = await fetch(`${API}${path}`, { ...options, headers, cache: "no-store" });
  const text = await res.text();
  let body: any = null;
  try {
    body = text ? JSON.parse(text) : null;
  } catch {
    body = { detail: text };
  }
  if (!res.ok) {
    const detail = body?.detail;
    const code = typeof detail === "object" && detail ? detail.code : "error";
    const message =
      typeof detail === "object" && detail
        ? detail.message
        : typeof detail === "string"
        ? detail
        : "حدث خطأ غير متوقع";
    if (res.status === 401) clearToken();
    throw new ApiError(res.status, code, message);
  }
  return body as T;
}

export function money(value: number | null | undefined): string {
  if (value === null || value === undefined) return "—";
  return `${Number(value).toFixed(2).replace(/\\.00$/, "")} ج.م`;
}

export function fmtDate(value?: string | null): string {
  if (!value) return "—";
  const d = new Date(value.length <= 19 ? value.replace(" ", "T") + "Z" : value);
  if (Number.isNaN(d.getTime())) return value;
  return d.toLocaleString("ar-EG", { dateStyle: "short", timeStyle: "short" });
}

export function ago(value?: string | null): string {
  if (!value) return "";
  const d = new Date(value.length <= 19 ? value.replace(" ", "T") + "Z" : value);
  const diff = (Date.now() - d.getTime()) / 60000;
  if (diff < 60) return `منذ ${Math.max(1, Math.round(diff))} دقيقة`;
  if (diff < 1440) return `منذ ${Math.round(diff / 60)} ساعة`;
  return `منذ ${Math.round(diff / 1440)} يوم`;
}

export const STATUS_META: Record<string, { label: string; cls: string }> = {
  open: { label: "بانتظار الصرف", cls: "bg-blue-50 text-blue-700 border-blue-200" },
  partially_dispensed: { label: "مصروفة جزئياً", cls: "bg-amber-50 text-amber-700 border-amber-200" },
  dispensed: { label: "مصروفة", cls: "bg-emerald-50 text-emerald-700 border-emerald-200" },
  cancelled: { label: "ملغاة", cls: "bg-slate-100 text-slate-600 border-slate-200" },
  expired: { label: "منتهية", cls: "bg-red-50 text-red-700 border-red-200" },
};

export const SEVERITY_META: Record<string, { label: string; cls: string; box: string }> = {
  severe: { label: "خطير", cls: "bg-red-50 text-red-700 border-red-200", box: "border-red-200 bg-red-50/40" },
  moderate: { label: "متوسط", cls: "bg-amber-50 text-amber-700 border-amber-200", box: "border-amber-200 bg-amber-50/40" },
  minor: { label: "بسيط", cls: "bg-slate-100 text-slate-600 border-slate-200", box: "border-slate-200" },
};
''',

"lib/auth.tsx": '''"use client";

import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { api, clearToken, getToken, setToken, type User } from "./api";

type AuthState = {
  user: User | null;
  loading: boolean;
  login: (username: string, password: string) => Promise<User>;
  logout: () => void;
  refresh: () => Promise<void>;
};

const AuthContext = createContext<AuthState>({
  user: null,
  loading: true,
  login: async () => {
    throw new Error("not ready");
  },
  logout: () => {},
  refresh: async () => {},
});

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  const refresh = useCallback(async () => {
    if (!getToken()) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const me = await api<User>("/api/auth/me");
      setUser(me);
    } catch {
      clearToken();
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  const login = useCallback(async (username: string, password: string) => {
    const res = await api<{ access_token: string; user: User }>("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({ username, password }),
    });
    setToken(res.access_token);
    setUser(res.user);
    return res.user;
  }, []);

  const logout = useCallback(() => {
    clearToken();
    setUser(null);
    window.location.href = "/login";
  }, []);

  const value = useMemo(() => ({ user, loading, login, logout, refresh }), [user, loading, login, logout, refresh]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  return useContext(AuthContext);
}
''',

"components/ui.tsx": '''"use client";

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
    <div className="overflow-x-auto rounded-xl border border-slate-200">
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
''',
}

for path, content in FILES.items():
    full = os.path.join(BASE, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as fh:
        fh.write(content)
    print("wrote", path)
