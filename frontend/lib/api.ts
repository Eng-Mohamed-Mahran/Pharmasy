"use client";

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
  return `${Number(value).toFixed(2).replace(/\.00$/, "")} ج.م`;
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
