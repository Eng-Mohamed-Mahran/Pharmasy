"use client";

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
