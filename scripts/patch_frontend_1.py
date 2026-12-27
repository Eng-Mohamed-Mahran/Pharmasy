import os

BASE = "/workspace/pharmacy-network-v2"

# ---------------------------------------------------------------- backend additions
p = os.path.join(BASE, "backend/app/routers.py")
s = open(p, encoding="utf-8").read()
if "/doctors" not in s:
    s = s.replace('''# --------------------------------------------------------------------------- patients''',
'''@api.get("/doctors")
def list_doctors(db: Session = Depends(core.get_db)):
    rows = db.execute(select(core.Doctor).order_by(core.Doctor.full_name)).scalars().all()
    return [{"id": d.id, "full_name": d.full_name, "license_no": d.license_no,
             "specialty": d.specialty, "clinic": d.clinic} for d in rows]


# --------------------------------------------------------------------------- patients''')
if "patients/{code}/qr.png" not in s:
    s = s.replace('''# --------------------------------------------------------------------------- drugs''',
'''@api.get("/patients/{code}/qr.png")
def patient_qr(code: str, db: Session = Depends(core.get_db)):
    """The patient's own code as a scannable QR (shown at the counter)."""
    patient = db.execute(select(core.Patient).where(core.Patient.code == code)).scalar_one_or_none()
    if not patient:
        raise HTTPException(404, "المريض غير موجود")
    img = qrcode.make("PTEG|%s" % patient.code, box_size=10, border=2)
    import io
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return Response(buf.getvalue(), media_type="image/png")


# --------------------------------------------------------------------------- drugs''')
    open(p, "w", encoding="utf-8").write(s)
    print("backend: doctors + patient qr endpoints added")

# ---------------------------------------------------------------- Shell mobile nav
p = os.path.join(BASE, "frontend/components/Shell.tsx")
s = open(p, encoding="utf-8").read()
if "lg:hidden" not in s:
    s = s.replace('''        <main className="p-4 sm:p-6''',
'''        <nav className="lg:hidden flex gap-1 overflow-x-auto border-b border-slate-200 bg-white px-3 py-2">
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
        <main className="p-4 sm:p-6''')
    open(p, "w", encoding="utf-8").write(s)
    print("shell: mobile nav added")

# ---------------------------------------------------------------- verify-signature action + patient QR card
p = os.path.join(BASE, "frontend/app/prescriptions/[code]/page.tsx")
s = open(p, encoding="utf-8").read()
if "verifySignature" not in s:
    s = s.replace('''  const closed = presc &&''',
'''  async function verifySignature() {
    if (!presc) return;
    setBusy(true);
    try {
      const res = await api<{ message: string }>(`/api/admin/prescriptions/${presc.code}/verify`, { method: "POST" });
      setNotice({ kind: "ok", text: res.message });
      await load();
    } catch (e: any) {
      setNotice({ kind: "err", text: e.message });
    } finally {
      setBusy(false);
    }
  }

  const closed = presc &&''')
    s = s.replace('''                  {presc.signature_verified ? <Badge cls="bg-emerald-50 text-emerald-700 border-emerald-200">توقيع الطبيب مُتحقق</Badge>
                    : <Badge cls="bg-red-50 text-red-700 border-red-200">توقيع غير مُتحقق</Badge>}''',
'''                  {presc.signature_verified ? <Badge cls="bg-emerald-50 text-emerald-700 border-emerald-200">توقيع الطبيب مُتحقق</Badge>
                    : <Badge cls="bg-red-50 text-red-700 border-red-200">توقيع غير مُتحقق</Badge>}
                  {!presc.signature_verified && user?.role === "admin" && (
                    <button className="btn btn-sm" onClick={verifySignature} disabled={busy}>توثيق توقيع الطبيب</button>
                  )}''')
    s = s.replace('import { API, api, ago, fmtDate, getToken, money } from "@/lib/api";',
                  'import { API, api, ago, fmtDate, getToken, money } from "@/lib/api";\nimport { useAuth } from "@/lib/auth";')
    s = s.replace('  const params = useParams<{ code: string }>();',
                  '  const { user } = useAuth();\n  const params = useParams<{ code: string }>();')
    open(p, "w", encoding="utf-8").write(s)
    print("prescription page: admin verify-signature action added")

# ---------------------------------------------------------------- real patient QR card
p = os.path.join(BASE, "frontend/app/patients/[code]/page.tsx")
s = open(p, encoding="utf-8").read()
if "patients/${data.code}/qr.png" not in s:
    s = s.replace('''            <div className="text-center">
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img src={`${API}/api/prescriptions/RX-2026-0001/qr.png`} alt="qr" className="w-40 h-40 mx-auto opacity-0 absolute" />
              <div className="rounded-xl border border-dashed border-slate-300 p-6">
                <div className="mono text-lg font-bold text-teal-700">{data.code}</div>
                <div className="text-xs text-slate-500 mt-1">{data.full_name}</div>
              </div>
            </div>''',
'''            <div className="text-center">
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img src={`${API}/api/patients/${data.code}/qr.png`} alt={`QR ${data.code}`}
                   className="w-44 h-44 mx-auto rounded-xl border border-slate-200" />
              <div className="mono text-lg font-bold text-teal-700 mt-2">{data.code}</div>
              <div className="text-xs text-slate-500">{data.full_name}</div>
              <p className="text-[11px] text-slate-400 mt-2">كود المريض يُمسح في أي صيدلية للوصول للملف بدون أوراق.</p>
            </div>''')
    open(p, "w", encoding="utf-8").write(s)
    print("patient page: real QR card")
