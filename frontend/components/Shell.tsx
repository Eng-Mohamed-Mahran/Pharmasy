"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect } from "react";
import { useAuth } from "@/lib/auth";
import { Spinner } from "./ui";

const NAV: Record<string, { group: string; items: { href: string; label: string; icon: string }[] }[]> = {
  pharmacist: [
    { group: "نظرة عامة", items: [
      { href: "/dashboard", label: "لوحة التحكم", icon: "▤" },
      { href: "/scan", label: "صرف روشتة", icon: "⛶" },
    ]},
    { group: "العمل اليومي", items: [
      { href: "/prescriptions", label: "الروشتات", icon: "▦" },
      { href: "/patients", label: "المرضى", icon: "☺" },
      { href: "/drugs", label: "دليل الأدوية", icon: "⌕" },
    ]},
    { group: "الصيدلية", items: [{ href: "/inventory", label: "مخزون الصيدلية", icon: "▩" }] },
  ],
  warehouse: [
    { group: "المخزن", items: [
      { href: "/warehouse", label: "لوحة المخزن", icon: "▤" },
      { href: "/drugs", label: "دليل الأدوية", icon: "⌕" },
    ]},
  ],
  admin: [
    { group: "الإدارة", items: [
      { href: "/admin", label: "لوحة الإدارة", icon: "▤" },
      { href: "/prescriptions", label: "الروشتات", icon: "▦" },
      { href: "/drugs", label: "دليل الأدوية", icon: "⌕" },
    ]},
  ],
};

export default function Shell({ children }: { children: React.ReactNode }) {
  const { user, loading, logout } = useAuth();
  const router = useRouter();
  const pathname = usePathname();

  useEffect(() => {
    if (!loading && !user) router.replace("/login");
  }, [loading, user, router]);

  if (loading) return <Spinner label="جاري التحقق من الجلسة…" />;
  if (!user) return <Spinner label="جاري التحويل لتسجيل الدخول…" />;

  const groups = NAV[user.role] || [];
  const place = user.pharmacy_name || user.warehouse_name || "الإدارة المركزية";
  const initials = user.full_name.split(" ").slice(0, 2).map((w) => w[0]).join("");

  return (
    <div className="min-h-screen lg:grid lg:grid-cols-[256px_minmax(0,1fr)]">
      <aside className="hidden lg:block bg-gradient-to-b from-teal-900 via-teal-800 to-teal-700 text-teal-50 p-4">
        <div className="flex items-center gap-3 px-2 pb-5">
          <div className="h-10 w-10 rounded-xl bg-gradient-to-br from-teal-500 to-teal-600 grid place-items-center text-xl shadow-lg">✚</div>
          <div>
            <div className="font-bold text-sm leading-tight">منظومة ربط الصيدليات<br />ومخازن الأدوية</div>
            <div className="text-[11px] text-teal-200/80">جمهورية مصر العربية</div>
          </div>
        </div>
        <nav className="space-y-1">
          {groups.map((g) => (
            <div key={g.group}>
              <div className="text-[11px] text-teal-200/60 px-3 mt-4 mb-1">{g.group}</div>
              {g.items.map((it) => {
                const active = pathname === it.href || (it.href !== "/dashboard" && pathname.startsWith(it.href));
                return (
                  <Link key={it.href} href={it.href}
                    className={`flex items-center gap-2.5 rounded-xl px-3 py-2 text-sm transition ${
                      active ? "bg-white/15 text-white font-semibold" : "text-teal-100/90 hover:bg-white/10"}`}>
                    <span className="w-5 text-center opacity-80">{it.icon}</span>
                    {it.label}
                  </Link>
                );
              })}
            </div>
          ))}
        </nav>
        <div className="mt-6 rounded-xl bg-white/10 p-3 text-xs">
          <div className="font-bold text-white">{place}</div>
          <div className="text-teal-200/80">{user.governorate || ""}</div>
        </div>
      </aside>

      <div className="flex flex-col min-w-0">
        <header className="sticky top-0 z-20 bg-white/90 backdrop-blur border-b border-slate-200 px-6 py-3 flex items-center justify-between">
          <div className="text-sm text-slate-500">{place}</div>
          <div className="flex items-center gap-3">
            <div className="text-left">
              <div className="text-sm font-bold">{user.full_name}</div>
              <div className="text-[11px] text-slate-500">{user.role_label}</div>
            </div>
            <div className="h-9 w-9 rounded-full bg-teal-100 text-teal-700 grid place-items-center text-xs font-bold">{initials}</div>
            <button onClick={logout} className="btn-ghost btn-sm">خروج</button>
          </div>
        </header>
        <nav className="lg:hidden flex gap-1 overflow-x-auto border-b border-slate-200 bg-white px-3 py-2">
          {groups.flatMap((g) => g.items).map((it) => {
            const active = pathname === it.href;
            return (
              <Link key={it.href} href={it.href}
                className={`whitespace-nowrap rounded-lg px-3 py-1.5 text-xs font-semibold ${
                  active ? "bg-teal-600 text-white" : "bg-slate-100 text-slate-700"}`}>
                {it.icon} {it.label}
              </Link>
            );
          })}
        </nav>
        <main className="p-4 sm:p-6 w-full max-w-[1240px] min-w-0">{children}</main>
      </div>
    </div>
  );
}
