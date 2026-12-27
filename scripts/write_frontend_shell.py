import os

BASE = "/workspace/pharmacy-network-v2/frontend"

FILES = {
"components/Shell.tsx": '''"use client";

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
    <div className="min-h-screen flex">
      <aside className="w-64 shrink-0 bg-gradient-to-b from-teal-900 via-teal-800 to-teal-700 text-teal-50 p-4 sticky top-0 h-screen overflow-y-auto">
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

      <div className="flex-1 min-w-0 flex flex-col">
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
        <main className="p-6 max-w-[1240px] w-full">{children}</main>
      </div>
    </div>
  );
}
''',

"app/page.tsx": '''"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/lib/auth";
import { Spinner } from "@/components/ui";

export default function Home() {
  const { user, loading } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (loading) return;
    if (!user) router.replace("/login");
    else if (user.role === "admin") router.replace("/admin");
    else if (user.role === "warehouse") router.replace("/warehouse");
    else router.replace("/dashboard");
  }, [user, loading, router]);

  return <Spinner label="جاري التحويل…" />;
}
''',

"app/login/page.tsx": '''"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/lib/auth";
import { Alert } from "@/components/ui";

const DEMO = [
  { role: "صيدلي", user: "tanta.nour", pass: "pharm123", place: "صيدلية النور — طنطا" },
  { role: "صيدلي", user: "cairo.misr", pass: "pharm123", place: "صيدلية مصر — مدينة نصر" },
  { role: "مخزن", user: "wh.delta", pass: "wh123", place: "مخزن الدلتا المركزي" },
  { role: "إدارة", user: "admin", pass: "admin123", place: "لوحة الإدارة" },
];

export default function LoginPage() {
  const { login, user } = useAuth();
  const router = useRouter();
  const [username, setUsername] = useState("tanta.nour");
  const [password, setPassword] = useState("pharm123");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (user) router.replace(user.role === "admin" ? "/admin" : user.role === "warehouse" ? "/warehouse" : "/dashboard");
  }, [user, router]);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      const u = await login(username, password);
      router.replace(u.role === "admin" ? "/admin" : u.role === "warehouse" ? "/warehouse" : "/dashboard");
    } catch (err: any) {
      setError(err?.message || "تعذر تسجيل الدخول");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="min-h-screen grid place-items-center p-6 bg-[radial-gradient(1200px_600px_at_80%_-10%,#0f4c47,#062e2c_60%)]">
      <div className="w-full max-w-md bg-white rounded-3xl p-8 shadow-2xl">
        <div className="flex items-center gap-3 mb-6">
          <div className="h-11 w-11 rounded-2xl bg-gradient-to-br from-teal-500 to-teal-600 grid place-items-center text-xl text-white">✚</div>
          <div>
            <div className="font-bold leading-tight">منظومة ربط الصيدليات<br />ومخازن الأدوية في مصر</div>
            <div className="text-xs text-slate-500">تحت إشراف الجهات المختصة ووفقاً لقوانين الصرف</div>
          </div>
        </div>
        {error && <Alert kind="err">{error}</Alert>}
        <form onSubmit={submit}>
          <div className="mb-3">
            <label className="label" htmlFor="u">اسم المستخدم</label>
            <input id="u" className="input" value={username} onChange={(e) => setUsername(e.target.value)} autoComplete="username" required />
          </div>
          <div className="mb-4">
            <label className="label" htmlFor="p">كلمة المرور</label>
            <input id="p" className="input" type="password" value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="current-password" required />
          </div>
          <button className="btn w-full" type="submit" disabled={busy}>{busy ? "جاري الدخول…" : "دخول"}</button>
        </form>
        <div className="mt-5 border-t border-dashed border-slate-200 pt-4 text-xs text-slate-500 space-y-1">
          <div className="font-bold text-slate-600">حسابات العرض التجريبي:</div>
          {DEMO.map((d) => (
            <button key={d.user} type="button" onClick={() => { setUsername(d.user); setPassword(d.pass); }}
              className="block w-full text-right hover:text-teal-700">
              {d.role}: <span className="mono">{d.user} / {d.pass}</span> — {d.place}
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}
''',

"app/dashboard/page.tsx": '''"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import Shell from "@/components/Shell";
import { Card, Empty, PageHead, Spinner, Stat, Table, StatusBadge } from "@/components/ui";
import { api, ago, fmtDate, money } from "@/lib/api";

type Dash = {
  pharmacy: { full_name: string; pharmacy_name: string; city: string; governorate: string };
  stats: {
    today_count: number; today_total: number; blocked_today: number;
    low_stock: { drug_id: number; trade_ar: string; qty: number }[];
    recent: { code: string; created_at: string; total_egp: number; status: string; patient: string }[];
  };
};

export default function Dashboard() {
  const [data, setData] = useState<Dash | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api<Dash>("/api/pharmacy/dashboard").then(setData).catch((e) => setError(e.message));
  }, []);

  return (
    <Shell>
      <PageHead
        title="لوحة التحكم"
        sub={data ? `${data.pharmacy.pharmacy_name} — ${data.pharmacy.city}، ${data.pharmacy.governorate}` : "…"}
        actions={<>
          <Link className="btn" href="/scan">⛶ صرف روشتة بالماسح</Link>
          <Link className="btn-ghost" href="/prescriptions">الروشتات</Link>
        </>}
      />
      {error && <div className="text-red-700 text-sm mb-3">{error}</div>}
      {!data ? <Spinner /> : (
        <>
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-5">
            <Stat label="روشتات مصروفة اليوم" value={data.stats.today_count} sub="سجل الصرف اليومي" />
            <Stat label="قيمة الصرف اليوم" value={money(data.stats.today_total)} sub="إجمالي الفواتير" />
            <Stat label="أصناف على وشك النفاد" value={data.stats.low_stock.length} sub="رصيد 10 وحدات أو أقل" tone="amber" />
            <Stat label="محاولات صرف مرفوضة اليوم" value={data.stats.blocked_today} sub="منع الصرف المزدوج والكميات" tone="red" />
          </div>
          <div className="grid lg:grid-cols-[1.6fr_1fr] gap-4">
            <Card title="آخر عمليات الصرف" sub="تظهر في كل صيدلية في الشبكة">
              <Table headers={["الوقت", "الروشتة", "المريض", "القيمة", "الحالة"]} empty={data.stats.recent.length === 0}>
                {data.stats.recent.map((r) => (
                  <tr key={r.code + r.created_at}>
                    <td className="td whitespace-nowrap">{fmtDate(r.created_at)}</td>
                    <td className="td"><Link className="mono text-teal-700" href={`/prescriptions/${r.code}`}>{r.code}</Link></td>
                    <td className="td">{r.patient}</td>
                    <td className="td mono">{money(r.total_egp)}</td>
                    <td className="td"><StatusBadge status={r.status === "completed" ? "dispensed" : "partially_dispensed"} /></td>
                  </tr>
                ))}
              </Table>
            </Card>
            <Card title="تنبيهات المخزون" sub="أقل من 10 وحدات">
              {data.stats.low_stock.length === 0 ? <Empty>المخزون بحالة جيدة</Empty> : (
                <ul className="divide-y divide-slate-100">
                  {data.stats.low_stock.map((d) => (
                    <li key={d.drug_id} className="flex items-center justify-between py-2 text-sm">
                      <Link className="hover:text-teal-700" href={`/drugs/${d.drug_id}`}>{d.trade_ar}</Link>
                      <span className={`mono ${d.qty === 0 ? "text-red-700" : "text-amber-700"}`}>{d.qty}</span>
                    </li>
                  ))}
                </ul>
              )}
            </Card>
          </div>
          <Card title="كيف تعمل المنظومة؟" className="mt-4">
            <ol className="list-decimal pr-5 space-y-1 text-sm text-slate-700">
              <li>الصيدلي يمسح كود QR على الروشتة الإلكترونية أو يدخل رقمها.</li>
              <li>المنظومة تعرض الأدوية والجرعات والكميات المسموح بها، وتفحص التفاعلات وحساسية المريض.</li>
              <li>عند تأكيد الصرف يُسجَّل كل صنف لحظياً، ولا يمكن صرف نفس الكمية مرتين.</li>
              <li>لو الدواء غير متوفر، تعرض المنظومة أقرب صيدلية بها الدواء مع المسافة.</li>
            </ol>
          </Card>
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
