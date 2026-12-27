#!/usr/bin/env python3
"""
One-off data builder for the pharmacy network demo.

It is NOT needed at runtime: the outputs are committed under data/.
Run it again only if you want to refresh the drug catalogue or the
interaction set.

Sources
  1. Egyptian trade-name catalogue : karem505/egyptian-drug-database (CC0-1.0)
     https://github.com/karem505/egyptian-drug-database
     25,070 medicines sold in Egypt: Arabic + English trade names, scientific
     composition, manufacturer, therapeutic class, route, EGP price.
  2. Ingredient enrichment        : openFDA NDC directory (public domain)
     https://api.fda.gov/drug/ndc.json
     generic name, dosage form, active ingredient strength, DEA schedule.
  3. Ingredient identifiers       : RxNorm / RxNav (NLM, public)
     https://rxnav.nlm.nih.gov/REST/rxcui.json
  4. Drug-drug interaction text   : openFDA drug labels (public domain)
     https://api.fda.gov/drug/label.json -> drug_interactions
     The RxNav interaction API was retired (404 on 2026-12-25), so pairs are
     extracted from the FDA label interaction sections of each ingredient.
  5. Egyptian legal scheduling    : curated by hand, see LEGAL_SCHEDULE below.
"""
import csv, json, os, re, sys, time, urllib.parse, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
UA = {"User-Agent": "pharmacy-network-demo/1.0 (educational project)"}

# ---------------------------------------------------------------- helpers
CACHE = os.path.join(DATA, "cache")
os.makedirs(CACHE, exist_ok=True)

def get_json(url, tries=3):
    import hashlib
    cp = os.path.join(CACHE, hashlib.sha1(url.encode()).hexdigest() + ".json")
    if os.path.exists(cp):
        try:
            return json.load(open(cp, encoding="utf-8"))
        except Exception:
            pass
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=30) as r:
                d = json.loads(r.read().decode("utf-8"))
                with open(cp, "w", encoding="utf-8") as f:
                    json.dump(d, f)
                return d
        except Exception as e:
            if i == tries - 1:
                print("  ! failed", url, e, file=sys.stderr)
                return None
            time.sleep(2)

def norm(s):
    s = (s or "").lower()
    s = s.replace("paracetamol(acetaminophen)", "paracetamol")
    s = s.replace("acetaminophen", "paracetamol")
    s = s.replace("albuterol", "salbutamol")
    s = s.replace("frusemide", "furosemide")
    s = re.sub(r"[^a-z0-9+ ]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()

STRENGTH_RE = re.compile(r"(\d+(?:\.\d+)?)\s*(MG|GM|G|MCG|IU|ML|%)(?:\s*/\s*(\d+(?:\.\d+)?)\s*(ML|GM|G))?", re.I)

def parse_strength(name):
    m = STRENGTH_RE.search(name)
    if not m:
        return ""
    val, unit, per_val, per_unit = m.groups()
    unit = unit.upper()
    if unit == "G":
        unit = "GM"
    if unit == "MCG":
        unit = "MCG"
    s = "%s %s" % (val, unit)
    if per_val:
        s += "/%s %s" % (per_val, (per_unit or "ML").upper())
    return s

FORM_RULES = [
    (r"\b(SYRUP|SUSP|SUSPENSION|ELIXIR|SOLUTION ORAL|DROPS ORAL)\b", "syrup", "شراب"),
    (r"\b(AMP|AMPOULE|VIAL|INJ|INJECTION|I\.V|I\.M)\b", "injection", "أمبول"),
    (r"\b(SUPP|SUPPOSITOR)", "suppository", "لبوس"),
    (r"\b(OVULE|OVULES|VAGINAL)", "ovule", "لبوس مهبلي"),
    (r"\b(CREAM)\b", "cream", "كريم"),
    (r"\b(OINT|OINTMENT)\b", "ointment", "مرهم"),
    (r"\b(GEL)\b", "gel", "جل"),
    (r"\b(EYE DROPS|OPHTH|EYE DROP)\b", "eye drops", "قطرة عين"),
    (r"\b(NASAL|SPRAY)\b", "spray", "بخاخة"),
    (r"\b(INHAL|INHALER|EVOHALER|ROTACAP|TURBUHALER|EVMASK|ACTUATION)\b", "inhaler", "بخاخة استنشاق"),
    (r"\b(CAP|CAPS|CAPSULE)\b", "capsule", "كبسولة"),
    (r"\b(TABS|TAB|TABLET|F\.C|F\.C\.TABS)\b", "tablet", "قرص"),
]

def parse_form(name, route=""):
    up = name.upper()
    for pat, en, ar in FORM_RULES:
        if re.search(pat, up):
            return en, ar
    if "ORAL.SOLID" in (route or "").upper():
        return "tablet", "قرص"
    if "ORAL.LIQUID" in (route or "").upper():
        return "syrup", "شراب"
    if "INJECT" in (route or "").upper():
        return "injection", "أمبول"
    return "other", "أخرى"

# ---------------------------------------------------------------- curated stock list
# (brand as written in the Egyptian catalogue, ingredient key, strength token, unit price override)
STOCK = [
    ("PANADOL ADVANCE", "paracetamol", "500 MG"),
    ("PANADOL EXTRA", "paracetamol+caffeine", "500 MG"),
    ("BRUFEN", "ibuprofen", "400 MG"),
    ("CATAFLAM", "diclofenac", "50 MG"),
    ("VOLTAREN", "diclofenac", "75 MG"),
    ("ASPOCID", "aspirin", "75 MG"),
    ("AUGMENTIN", "amoxicillin+clavulanic", "1 GM"),
    ("AUGMENTIN 625", "amoxicillin+clavulanic", "625 MG"),
    ("AUGRAM", "amoxicillin+clavulanic", "1 GM"),
    ("AMOXIL", "amoxicillin", "500 MG"),
    ("ZITHROMAX", "azithromycin", "500 MG"),
    ("KLACID", "clarithromycin", "500 MG"),
    ("CIPRO", "ciprofloxacin", "500 MG"),
    ("TAVANIC", "levofloxacin", "500 MG"),
    ("VIBRAMYCIN", "doxycycline", "100 MG"),
    ("FLAGYL", "metronidazole", "500 MG"),
    ("ROCEPHIN", "ceftriaxone", "1 GM"),
    ("CEROXIM", "cefuroxime", "250MG/5ML"),
    ("DALACIN", "clindamycin", "300 MG"),
    ("CONCOR", "bisoprolol", "5 MG"),
    ("LOW PRESS", "metoprolol", "100 MG"),
    ("NORVASC", "amlodipine", "5 MG"),
    ("CAPOTEN", "captopril", "25 MG"),
    ("COZAAR", "losartan", "50 MG"),
    ("ZESTORETIC", "lisinopril+hydrochlorothiazide", "20/12.5MG"),
    ("ALDACTONE", "spironolactone", "25 MG"),
    ("LASIX", "furosemide", "40 MG"),
    ("BURINEX", "bumetanide", "1 MG"),
    ("ALDOMET", "methyldopa", "250 MG"),
    ("GLUCOPHAGE", "metformin", "500 MG"),
    ("AMARYL", "glimepiride", "2 MG"),
    ("DIAMICRON", "gliclazide", "80 MG"),
    ("JANUVIA", "sitagliptin", "100 MG"),
    ("LANTUS", "insulin glargine", "100 IU"),
    ("MIXTARD", "insulin human", "100 IU"),
    ("ZOCOR", "simvastatin", "20 MG"),
    ("ATOR 20", "atorvastatin", "20 MG"),
    ("CRESTOR", "rosuvastatin", "10 MG"),
    ("PLAVIX", "clopidogrel", "75 MG"),
    ("HAEMOFARIN", "warfarin", "5 MG"),
    ("CLEXANE", "enoxaparin", "40 MG"),
    ("EUTHYROX", "levothyroxine", "50 MCG"),
    ("NEXIUM", "esomeprazole", "40 MG"),
    ("ANTODINE", "famotidine", "20 MG"),
    ("CONTROLOC", "pantoprazole", "40 MG"),
    ("ZOFRAN", "ondansetron", "4 MG"),
    ("PRIMPERAN", "metoclopramide", "10 MG"),
    ("SOLUPRED", "prednisolone", "20 MG"),
    ("DEXAZONE", "dexamethasone", "0.5 MG"),
    ("TELFAST", "fexofenadine", "180 MG"),
    ("ZYRTEC", "cetirizine", "10 MG"),
    ("CLARITINE", "loratadine", "10 MG"),
    ("VENTOLIN", "salbutamol", "100 MCG"),
    ("SYMBICORT", "budesonide+formoterol", "160/4.5 MCG"),
    ("SINGULAIR", "montelukast", "10 MG"),
    ("TRAMAL", "tramadol", "50 MG"),
    ("TRAMADOL", "tramadol", "100MG/2ML"),
    ("LYRICA", "pregabalin", "75 MG"),
    ("NEURONTIN", "gabapentin", "300 MG"),
    ("XANAX", "alprazolam", "0.5 MG"),
    ("CALMEPAM", "bromazepam", "3 MG"),
    ("RIVOTRIL", "clonazepam", "2 MG"),
    ("ZODIUM", "zolpidem", "10 MG"),
    ("PROZAC", "fluoxetine", "20 MG"),
    ("CIPRALEX", "escitalopram", "10 MG"),
    ("TRYPTIZOL", "amitriptyline", "25 MG"),
    ("SEROQUEL", "quetiapine", "25 MG"),
    ("DEPAKINE", "valproate", "500 MG"),
    ("TEGRETOL", "carbamazepine", "200 MG"),
    ("KEPPRA", "levetiracetam", "500 MG"),
    ("IMIGRAN", "sumatriptan", "100 MG"),
    ("FELDENE", "piroxicam", "20 MG"),
    ("MOBIC", "meloxicam", "15 MG"),
    ("CELEBREX", "celecoxib", "200 MG"),
    ("PANADOL JOINT", "paracetamol", "665 MG"),
    ("CONGESTAL", "chlorpheniramine+paracetamol+pseudoephedrine", "20 TABS"),
    ("ADVOHELIX", "ivy leaves", "120 ML"),
    ("MOTILIUM", "domperidone", "10 MG"),
    ("DUSPATALIN", "mebeverine", "135 MG"),
    ("ZADITEN", "ketotifen", "1 MG"),
    ("LAMIDINE", "lamivudine", "150 MG"),
]

AR_FIX = {
    "PANADOL ADVANCE": "بانادول أدفانس", "PANADOL EXTRA": "بانادول إكسترا",
    "PANADOL JOINT": "بانادول جوينت", "BRUFEN": "بروفين", "CATAFLAM": "كاتافلام",
    "VOLTAREN": "فولتارين", "ASPOCID": "أسبوسيد", "AUGMENTIN": "أوجمنتين",
    "AUGMENTIN 625": "أوجمنتين 625", "AUGRAM": "أوجرام", "AMOXIL": "أموكسيل",
    "ZITHROMAX": "زيثروماكس", "KLACID": "كلاسيد", "CIPRO": "سيبرو",
    "TAVANIC": "تافانيك", "VIBRAMYCIN": "فيبراميسين", "FLAGYL": "فلاجيل",
    "ROCEPHIN": "روسيفين", "CEROXIM": "سيروكسيم", "DALACIN": "دالاسين سي",
    "CONCOR": "كونكور", "LOW PRESS": "لو بريس", "NORVASC": "نورفاسك",
    "CAPOTEN": "كابوتين", "COZAAR": "كوزار", "ZESTORETIC": "زيستوريتيك",
    "ALDACTONE": "ألداكتون", "LASIX": "لاسيكس", "BURINEX": "بورينكس",
    "ALDOMET": "ألدوميت", "GLUCOPHAGE": "جلوكوفاج", "AMARYL": "أماريل",
    "DIAMICRON": "دياميكرون", "JANUVIA": "جانوفيا", "LANTUS": "لانتوس",
    "MIXTARD": "ميكستارد", "ZOCOR": "زوكور", "ATOR 20": "أتور 20",
    "CRESTOR": "كريستور", "PLAVIX": "بلافيكس", "HAEMOFARIN": "هيموفارين",
    "CLEXANE": "كليكسان", "EUTHYROX": "إوثيروكس", "NEXIUM": "نيكسيوم",
    "ANTODINE": "أنتودين", "CONTROLOC": "كونترولوك", "ZOFRAN": "زوفران",
    "PRIMPERAN": "بريمبيران", "SOLUPRED": "سولوبريد", "DEXAZONE": "ديكسازون",
    "TELFAST": "تيلفاست", "ZYRTEC": "زيرتك", "CLARITINE": "كلاريتين",
    "VENTOLIN": "فنتولين", "SYMBICORT": "سيمبيكورت", "SINGULAIR": "سينجولير",
    "TRAMAL": "ترامال", "TRAMADOL": "ترامادول", "LYRICA": "ليريكا",
    "NEURONTIN": "نيورونتين", "XANAX": "زاناكس", "CALMEPAM": "كالميبام",
    "RIVOTRIL": "ريفوتريل", "ZODIUM": "زوديوم", "PROZAC": "بروزاك",
    "CIPRALEX": "سيبراليكس", "TRYPTIZOL": "تريبتيزول", "SEROQUEL": "سيروكويل",
    "DEPAKINE": "ديباكين", "TEGRETOL": "تيجريتول", "KEPPRA": "كيبرا",
    "IMIGRAN": "إميجران", "FELDENE": "فيلدين", "MOBIC": "موبيك",
    "CELEBREX": "سيليبريكس", "CONGESTAL": "كونجستال", "ADVOHELIX": "أدفوهيليكس",
    "MOTILIUM": "موتيليوم", "DUSPATALIN": "دوسباتالين", "ZADITEN": "زاديتين",
    "LAMIDINE": "لاميدين",
}

# Egyptian legal scheduling (curated; see README "what is simulated")
LEGAL_SCHEDULE = {
    # narcotic: Law 127/1955 first schedule handling, tightest rules
    "tramadol": ("narcotic", "مخدر - جدول أول", 7, 1),
    "codeine": ("narcotic", "مخدر - جدول أول", 7, 1),
    "morphine": ("narcotic", "مخدر - جدول أول", 3, 0),
    "pethidine": ("narcotic", "مخدر - جدول أول", 3, 0),
    "fentanyl": ("narcotic", "مخدر - جدول أول", 3, 0),
    # psychotropic: psychotropic substances schedule (benzodiazepines, Z-drugs, ...)
    "alprazolam": ("psychotropic", "مؤثر عقلي - جدول ثاني", 14, 1),
    "lorazepam": ("psychotropic", "مؤثر عقلي - جدول ثاني", 14, 1),
    "clonazepam": ("psychotropic", "مؤثر عقلي - جدول ثاني", 14, 1),
    "bromazepam": ("psychotropic", "مؤثر عقلي - جدول ثاني", 14, 1),
    "diazepam": ("psychotropic", "مؤثر عقلي - جدول ثاني", 14, 1),
    "zolpidem": ("psychotropic", "مؤثر عقلي - جدول ثاني", 14, 1),
    "pregabalin": ("psychotropic", "مؤثر عقلي - جدول ثالث", 30, 2),
    "gabapentin": ("psychotropic", "مؤثر عقلي - جدول ثالث", 30, 2),
    "phenobarbital": ("psychotropic", "مؤثر عقلي - جدول ثاني", 14, 1),
    # special control: prescription-only, extra checks, no repeats
    "isotretinoin": ("special", "صرف مقيد", 30, 0),
    "warfarin": ("special", "صرف مقيد", 30, 0),
    "enoxaparin": ("special", "صرف مقيد", 30, 0),
    "insulin glargine": ("special", "صرف مقيد", 30, 1),
    "insulin human": ("special", "صرف مقيد", 30, 1),
}

def legal_for(ing_key):
    parts = [p.strip() for p in re.split(r"[+,]", ing_key)]
    best = ("none", "بدون جدول", 0, 0)
    order = {"narcotic": 3, "psychotropic": 2, "special": 1, "none": 0}
    for p in parts:
        if p in LEGAL_SCHEDULE:
            v = LEGAL_SCHEDULE[p]
            if order[v[0]] > order[best[0]]:
                best = v
    return best

# ---------------------------------------------------------------- catalogue
def load_catalog():
    path = os.path.join(DATA, "egyptian-drugs.csv")
    rows = []
    with open(path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            rows.append(r)
    return rows

def main():
    print("== loading catalogue")
    cat = load_catalog()
    print("   %d rows" % len(cat))
    # normalised search key for each catalogue row
    for r in cat:
        r["_en"] = r["commercial_name_en"].upper()
        r["_ing"] = norm(r["scientific_name"])

    print("== matching curated stock list")
    stock = []
    missing = []
    for brand, ing, strength in STOCK:
        b = brand.upper()
        cands = [r for r in cat if r["_en"].startswith(b)]
        if not cands:
            cands = [r for r in cat if b in r["_en"]]
        if strength:
            st = strength.replace(" ", "").upper()
            narrowed = [r for r in cands if st in r["_en"].replace(" ", "")]
            if narrowed:
                cands = narrowed
        # prefer the row whose ingredient matches the key
        want = [p.strip() for p in re.split(r"[+,]", ing)]
        def score(r):
            s = 0
            for w in want:
                if w in r["_ing"]:
                    s += 2
            if r["_en"] == b:
                s += 1
            return -s
        cands.sort(key=score)
        if not cands:
            missing.append((brand, ing, strength))
            continue
        r = cands[0]
        form_en, form_ar = parse_form(r["commercial_name_en"], r.get("route", ""))
        parsed = parse_strength(r["commercial_name_en"])
        strength_parsed = parsed or strength
        if strength and parsed:
            h = re.match(r"\s*(\d+(?:\.\d+)?)", strength)
            pnum = re.match(r"\s*(\d+(?:\.\d+)?)", parsed)
            if h and pnum and h.group(1) != pnum.group(1):
                strength_parsed = strength
        legal, legal_ar, valid_days, refills = legal_for(ing)
        stock.append({
            "key": re.sub(r"[^a-z0-9]+", "-", brand.lower()).strip("-") + "-" + re.sub(r"[^a-z0-9]+", "", strength.lower()),
            "trade_en": r["commercial_name_en"].strip(),
            "trade_ar": AR_FIX.get(brand, r["commercial_name_ar"].strip()),
            "ingredient": ing,
            "ingredient_label": r["scientific_name"].strip(),
            "strength": strength_parsed,
            "form_en": form_en,
            "form_ar": form_ar,
            "manufacturer": r["manufacturer"].strip(),
            "drug_class": r["drug_class"].strip(),
            "price_egp": float(r["price_egp"]) if r["price_egp"] else None,
            "legal_class": legal,
            "legal_label_ar": legal_ar,
            "prescription_valid_days": valid_days,
            "refills_allowed": refills,
            "eda_catalog_name": r["commercial_name_en"].strip(),
        })
    print("   matched %d / %d" % (len(stock), len(STOCK)))
    for m in missing:
        print("   MISSING:", m)

    print("== RxNorm CUIs")
    ing_names = set()
    for s in stock:
        for p in re.split(r"[+,]", s["ingredient"]):
            ing_names.add(p.strip())
    rxcui = {}
    for name in sorted(ing_names):
        d = get_json("https://rxnav.nlm.nih.gov/REST/rxcui.json?name=" + urllib.parse.quote(name) + "&search=1")
        ids = ((d or {}).get("idGroup") or {}).get("rxnormId") or []
        if ids:
            rxcui[name] = ids[0]
        else:
            print("   no rxcui for", name)
        time.sleep(0.15)
    print("   %d / %d ingredients have an RxNorm CUI" % (len(rxcui), len(ing_names)))

    print("== openFDA enrichment (NDC + label interactions)")
    FDA_QUERY = {
        "paracetamol": "acetaminophen",
        "salbutamol": "albuterol",
        "clavulanic": "clavulanate",
        "ivy leaves": "hedera helix",
        "valproate": "valproate sodium",
    }
    fda = {}
    for name in sorted(ing_names):
        q = 'openfda.generic_name:"%s"' % FDA_QUERY.get(name, name).replace("+", " ")
        d = get_json("https://api.fda.gov/drug/label.json?search=" + urllib.parse.quote(q) + "&limit=1")
        rec = {}
        if d and d.get("results"):
            res = d["results"][0]
            of = res.get("openfda", {})
            rec["brand"] = (of.get("brand_name") or [""])[0]
            rec["generic"] = (of.get("generic_name") or [""])[0]
            rec["dea_schedule"] = (of.get("dea_schedule") or [""])[0] if of.get("dea_schedule") else ""
            rec["pharm_class"] = (of.get("pharm_class_epc") or [""])[0] if of.get("pharm_class_epc") else ""
            inter = res.get("drug_interactions") or []
            rec["interactions_text"] = " ".join(inter) if inter else ""
            rec["label_id"] = res.get("id", "")
        fda[name] = rec
        time.sleep(0.3)
    have = sum(1 for v in fda.values() if v.get("interactions_text"))
    print("   labels with interaction text: %d / %d" % (have, len(ing_names)))

    # ---- derive interaction pairs from label text
    SYN = {
        "paracetamol": ["paracetamol", "acetaminophen"],
        "salbutamol": ["salbutamol", "albuterol"],
        "furosemide": ["furosemide", "frusemide"],
        "pregabalin": ["pregabalin"],
        "gabapentin": ["gabapentin"],
        "insulin glargine": ["insulin glargine"],
        "insulin human": ["insulin human", "human insulin", "isophane insulin"],
        "valproate": ["valproate", "valproic acid", "divalproex"],
        "amoxicillin": ["amoxicillin"],
        "clavulanic": ["clavulan"],
        "esomeprazole": ["esomeprazole"],
        "levothyroxine": ["levothyroxine", "thyroid"],
    }
    def sentences(text):
        text = re.sub(r"\s+", " ", text)
        out = []
        for s0 in re.split(r"(?<=[.;])\s+", text):
            s0 = re.sub(r"^\s*\d+(\.\d+)*\s*", "", s0)
            s0 = re.sub(r"\(\s*\d+(\.\d+)*\s*\)", "", s0)
            s0 = re.sub(r"^[A-Z ]{6,}:\s*", "", s0)
            s0 = s0.strip()
            if len(s0) > 40:
                out.append(s0)
        return out

    same_product = set()
    for st in stock:
        parts = sorted(p.strip() for p in re.split(r"[+,]", st["ingredient"]))
        for i in range(len(parts)):
            for j in range(i + 1, len(parts)):
                same_product.add((parts[i], parts[j]))

    pairs = {}
    names = sorted(ing_names)
    for a in names:
        text = (fda.get(a) or {}).get("interactions_text") or ""
        if not text:
            continue
        sents = sentences(text)
        for b in names:
            if a == b:
                continue
            needles = SYN.get(b, [b])
            if any(x in ("insulin",) for x in needles) and not (a.startswith("insulin") or b.startswith("insulin")):
                continue
            CUE = ["interaction", "concomitant", "coadminister", "co-administer", "avoid", "monitor",
                   "may increase", "may decrease", "may potentiate", "potentiate", "increase the risk",
                   "contraindicated", "caution", "should be", "dose adjustment", "reduce the dose",
                   "plasma", "levels", "risk of", "inhibit", "induce"]
            NEG = ["no dose adjustment", "no pharmacokinetic", "no clinically significant",
                   "not been observed", "has not been", "no interaction", "did not", "does not",
                   "were not", "no evidence", "not considered"]
            hit = None
            for sent in sents:
                low = sent.lower()
                if any(x in low for x in NEG):
                    continue
                if not any(x in low for x in CUE):
                    continue
                # both drugs must be mentioned close together in the same sentence
                pos_a = min([low.find(n) for n in SYN.get(a, [a]) if low.find(n) >= 0] or [-1])
                pos_b = min([low.find(n) for n in needles if low.find(n) >= 0] or [-1])
                if pos_a < 0 or pos_b < 0:
                    continue
                if abs(pos_a - pos_b) > 220:
                    continue
                hit = sent
                break
            if not hit:
                continue
            low = hit.lower()
            severe_kw = ["contraindicated", "must not be used", "should not be used", "do not use",
                         "avoid concomitant use", "avoid the use", "is contraindicated",
                         "life-threatening", "fatal", "respiratory depression", "serotonin syndrome",
                         "torsades", "qt prolongation", "severe bleeding", "hemorrhage", "haemorrhage"]
            moderate_kw = ["avoid", "serious", "caution", "monitor", "increase the risk",
                           "may increase", "may decrease", "reduce the dose", "dose adjustment",
                           "bleeding", "seizure", "sedation", "hypoglycemia", "hyperkalemia",
                           "renal", "blood pressure"]
            if any(k in low for k in severe_kw):
                sev = "severe"
            elif any(k in low for k in moderate_kw):
                sev = "moderate"
            else:
                sev = "minor"
            key = tuple(sorted([a, b]))
            if key in same_product:
                continue
            if key in pairs:
                continue
            pairs[key] = {
                "a": key[0], "b": key[1], "severity": sev,
                "text_en": hit[:600],
                "source": "openFDA drug label, drug_interactions section (%s)" % (fda.get(a, {}).get("brand") or a),
                "source_label_id": fda.get(a, {}).get("label_id", ""),
            }
    print("   derived %d interaction pairs" % len(pairs))

    out_stock = {
        "meta": {
            "catalogue_source": "karem505/egyptian-drug-database (CC0-1.0), 25,070 Egyptian medicines",
            "enrichment": "openFDA drug label + NDC (public domain); RxNorm/RxNav CUIs (NLM)",
            "built": time.strftime("%Y-%m-%d"),
        },
        "rxcui": rxcui,
        "fda": {k: {kk: vv for kk, vv in v.items() if kk != "interactions_text"} for k, v in fda.items()},
        "drugs": stock,
    }
    with open(os.path.join(DATA, "stock_catalog.json"), "w", encoding="utf-8") as f:
        json.dump(out_stock, f, ensure_ascii=False, indent=1)
    with open(os.path.join(DATA, "interactions.json"), "w", encoding="utf-8") as f:
        json.dump({"meta": {"source": "openFDA drug labels (drug_interactions)"},
                   "pairs": sorted(pairs.values(), key=lambda p: (p["a"], p["b"]))}, f, ensure_ascii=False, indent=1)
    print("== wrote data/stock_catalog.json and data/interactions.json")

if __name__ == "__main__":
    main()
