"""Builds dataset v2: scenario patients (generated, with doctor notes + ground truth) + the Synthea patients (cleaned, notes added).
Run: python3 tools/build_dataset.py   -> data/dataset_v2.js, data/dataset_v2.json
All data is synthetic. Not clinically validated. Reproducible (fixed seeds)."""
import json, random, datetime as dt, re, sys
sys.path.insert(0, "tools")
import rulesum
R0 = dt.date(2025, 11, 3)
D = lambda n: (R0 + dt.timedelta(days=n)).isoformat()
LABS = {"Creatinine": ("mg/dL", .6, 1.2, 1, .04), "Potassium": ("mmol/L", 3.5, 5.1, 1, .12), "Sodium": ("mmol/L", 135, 145, 0, 1.0),
        "Glucose": ("mg/dL", 70, 99, 0, 6), "Urea nitrogen": ("mg/dL", 7, 20, 0, 1.2), "Hemoglobin": ("g/dL", None, None, 1, .25),
        "White blood cell count": ("10^9/L", 4.0, 11.0, 1, .5), "Hemoglobin A1c": ("%", 4.0, 5.6, 1, .1)}
CORE = ["Creatinine", "Potassium", "Sodium", "Glucose", "Urea nitrogen", "Hemoglobin", "White blood cell count"]
VIT = {"Systolic blood pressure": ("mmHg", 90, 120, 0, 4), "Diastolic blood pressure": ("mmHg", 60, 80, 0, 3), "Heart rate": ("/min", 60, 100, 0, 3), "Body weight": ("kg", None, None, 1, .4)}
BOUNDS = {"Creatinine": (.3, 12), "Potassium": (2, 8), "Sodium": (110, 160), "Glucose": (40, 600), "Urea nitrogen": (2, 150), "Hemoglobin": (5, 20), "White blood cell count": (1, 40), "Hemoglobin A1c": (3, 15),
          "Systolic blood pressure": (70, 220), "Diastolic blood pressure": (40, 130), "Heart rate": (35, 180), "Body weight": (30, 200), "Body mass index": (10, 70)}
def interp(pts, d):
    pts = sorted(pts)
    if d <= pts[0][0]: return pts[0][1]
    for (d0, v0), (d1, v1) in zip(pts, pts[1:]):
        if d <= d1: return v1 if d1 == d0 else v0 + (v1 - v0) * (d - d0) / (d1 - d0)
    return pts[-1][1]
def out(r): return r["type"] == "lab" and isinstance(r.get("lo"), (int, float)) and isinstance(r.get("hi"), (int, float)) and (r["value"] < r["lo"] or r["value"] > r["hi"])
def lab_str(r):
    f = " (high)" if out(r) and r["value"] > r["hi"] else " (low)" if out(r) else ""
    return f'{r["name"].lower()} {r["value"]} {r["unit"]}{f}'
def labs_line(R, date, refs, extra=()):
    parts = []
    for r in R:
        if r["type"] == "lab" and r["date"] == date and (r["name"] in ("Creatinine", "Potassium", "Sodium") or out(r) or r["name"] in extra): parts.append(lab_str(r)); refs.append(r["id"])
    return ("Labs today: " + ", ".join(parts) + ".") if parts else ""
def vit_line(R, date, refs):
    V = {r["name"]: r for r in R if r["type"] == "lab" and r["date"] == date and r["name"] in VIT}
    if len(V) < 4: return ""
    refs += [V[k]["id"] for k in VIT]
    return f'Vitals: BP {V["Systolic blood pressure"]["value"]:.0f}/{V["Diastolic blood pressure"]["value"]:.0f}, heart rate {V["Heart rate"]["value"]:.0f}, weight {V["Body weight"]["value"]} kg.'

class B:
    def __init__(s, pid, seed):
        s.pid, s.r = pid, random.Random(seed); s.R = []; s.n = dict(L=0, M=0, E=0, N=0, D=0); s.anch = {}; s.vanch = {}; s.draws = set(); s.vdays = set()
        s.female = s.r.random() < .5; s.age = s.r.randint(48, 82); s.conds = []; s.allergies = []; s.noteonly = []; s.pending = []
        s.base = dict(Creatinine=round(s.r.uniform(.7, .9) if s.female else s.r.uniform(.9, 1.1), 1), Potassium=round(s.r.uniform(4.0, 4.6), 1), Sodium=s.r.randint(138, 142), Glucose=s.r.randint(85, 96),
                      Hemoglobin=round(s.r.uniform(13, 14) if s.female else s.r.uniform(14.2, 15.2), 1)); s.base["Urea nitrogen"] = s.r.randint(12, 17); s.base["White blood cell count"] = round(s.r.uniform(5.5, 7.5), 1)
        s.vbase = {"Systolic blood pressure": s.r.randint(116, 132), "Diastolic blood pressure": s.r.randint(72, 82), "Heart rate": s.r.randint(66, 80), "Body weight": round(s.r.uniform(58, 74) if s.female else s.r.uniform(72, 92), 1)}
    def add(s, t, **kw):
        s.n[t] += 1; r = dict(id=f"{s.pid}-{t}{s.n[t]}", type={"L": "lab", "M": "med", "E": "event", "N": "note", "D": "event"}[t], **kw); s.R.append(r); return r
    def med(s, name, dose, a, b): s.add("M", name=name, dose=dose, date=D(a), end=D(b) if b is not None else None)
    def visit(s, kind, day, subj, assess, plan, neg=True, los=0):
        s.add("E", name=kind, date=D(day), note=assess.split(".")[0] + ".", complaint=subj); s.draws.add(day); s.vdays.add(day)
        if los: s.draws.update({day + 2, day + los}); s.vdays.add(day + los)
        s.pending.append((kind, day, subj, assess, plan, neg, los))
    def build(s):
        s.draws.update(d + s.r.randint(-4, 4) for d in range(s.r.randint(5, 12), 362, 49) if d > 2)
        s.draws = {d for d in s.draws if 0 <= d <= 362}; s.vdays = {d for d in s.vdays | s.draws if 0 <= d <= 362}
        for i, d in enumerate(sorted(s.draws)):
            for n in CORE + (["Hemoglobin A1c"] if "Hemoglobin A1c" in s.anch and (i % 2 == 0 or d in s.vdays) else []):
                u, lo, hi, dec, sd = LABS[n]
                if n == "Hemoglobin": lo, hi = (12.0, 15.5) if s.female else (13.5, 17.5)
                v = interp(s.anch.get(n, [(0, s.base.get(n, 5.0))]), d) + s.r.gauss(0, sd * (2.5 if n == "Glucose" and "Hemoglobin A1c" in s.anch else 1))
                v = max(round(v, dec) if dec else int(round(v)), BOUNDS[n][0])
                s.add("L", name=n, date=D(d), value=v, unit=u, lo=lo, hi=hi)
        for d in sorted(s.vdays):
            for n, (u, lo, hi, dec, sd) in VIT.items():
                v = interp(s.vanch.get(n, [(0, s.vbase[n])]), d) + s.r.gauss(0, sd)
                s.add("L", name=n, date=D(d), value=round(v, dec) if dec else int(round(v)), unit=u, lo=lo, hi=hi)
        for c in s.conds: s.add("D", name="Condition: " + c, date=D(0), note="Active at start of record")
        titles = {"Clinic visit": "Clinic note", "ED visit": "ED note", "Hospital admission": "Admission note", "Nephrology consult": "Nephrology consult note"}
        authors = {"Clinic visit": "GP", "ED visit": "ED physician", "Hospital admission": "Hospitalist", "Nephrology consult": "Nephrologist"}
        for (kind, day, subj, assess, plan, neg, los) in s.pending:
            if not 0 <= day <= 362: continue
            refs = []; nd = D(day)
            parts = [f"{s.age}-year-old {'female' if s.female else 'male'} seen on {nd}.", subj]
            if neg: parts.append(s.r.choice(["Denies chest pain.", "Denies shortness of breath.", "No fever reported."]))
            parts += [vit_line(s.R, nd, refs), labs_line(s.R, nd, refs, ("Hemoglobin A1c",)), "Assessment: " + assess, "Plan: " + plan]
            s.note(titles[kind], nd, authors[kind], " ".join(p for p in parts if p), refs)
            if los:
                dd = D(day + los); refs = []; a = labs_line(s.R, nd, refs); b = labs_line(s.R, dd, refs).replace("Labs today: ", "")
                s.note("Discharge summary", dd, "Hospitalist", f"Admitted {nd}, discharged {dd} ({los} days). {a} At discharge: {b} Diagnosis: {assess.split('.')[0]}. Follow-up with GP arranged.", refs)
        s.R[:] = [r for r in s.R if r["type"] != "event" or "-D" in r["id"] or 0 <= (dt.date.fromisoformat(r["date"]) - R0).days <= 362]
        s.R.sort(key=lambda r: ({"event": 0, "note": 1, "med": 2, "lab": 3}[r["type"]], r["date"], r["id"]))
    def note(s, title, date, author, text, refs): s.add("N", name=title, date=date, author=author, text=text, refs=sorted(set(refs)))

ACUTE_RX = re.compile(r"\bED\b|emergency|admission|inpatient|hospital", re.I)
TRUTH_MIN_SEVERITY = 0.25  # a result must be at least a quarter of the reference-range width beyond its limit to be a must-include fact (same for every lab, no clinical weights)
def severity(r):
    w = r["hi"] - r["lo"]; return round(((r["value"] - r["hi"]) if r["value"] > r["hi"] else (r["lo"] - r["value"])) / w, 2)
def make_truth(R, noteonly=(), v=2):
    """v=1 is the first answer key (kept as truth_v1). v=2 (default) adds clinical-significance rules that apply equally to every method:
    lab facts are must-include only if severity >= 0.25; medication stops only if tied to an acute visit or a note that says to stop/hold the drug;
    same-drug dose changes become their own fact; acute events include Synthea's admission names."""
    T = []; day = lambda a, c: abs((dt.date.fromisoformat(a) - dt.date.fromisoformat(c)).days)
    def add(kind, text, refs, must, **kw): T.append(dict(id=f"T{len(T)+1}", kind=kind, text=text, refs=refs, must_include=must, **kw))
    big = lambda r: v == 1 or severity(r) >= TRUTH_MIN_SEVERITY
    for n in CORE + ["Hemoglobin A1c"]:
        L = sorted((r for r in R if r["name"] == n), key=lambda r: r["date"]); A = [r for r in L if out(r)]
        if not A: continue
        hi = [r for r in A if r["value"] > r["hi"]]; lo = [r for r in A if r["value"] < r["lo"]]
        if hi: m = max(hi, key=lambda r: r["value"]); add("peak", f'{n} peaked at {m["value"]} {m["unit"]} on {m["date"]}', [m["id"]], big(m), **({"severity": severity(m)} if v == 2 else {}))
        if lo: m = min(lo, key=lambda r: r["value"]); add("trough", f'{n} fell to {m["value"]} {m["unit"]} on {m["date"]}', [m["id"]], big(m), **({"severity": severity(m)} if v == 2 else {}))
        add("first_abnormal", f'{n} first went outside range on {A[0]["date"]} ({A[0]["value"]} {A[0]["unit"]})', [A[0]["id"]], False)
        if out(L[-1]): add("latest_abnormal", f'Latest {n} is {L[-1]["value"]} {L[-1]["unit"]}, still outside range', [L[-1]["id"]], big(L[-1]), **({"severity": severity(L[-1])} if v == 2 else {}))
        elif A[-1]["date"] > D(60): add("resolved", f'{n} returned to range by {L[-1]["date"]} ({L[-1]["value"]} {L[-1]["unit"]})', [L[-1]["id"]], False)
    acute = [e for e in R if e["type"] == "event" and "-D" not in e["id"] and (e["name"] in ("ED visit", "Hospital admission") if v == 1 else ACUTE_RX.search(e["name"]))]
    notes = [x for x in R if x["type"] == "note"]; meds = [m for m in R if m["type"] == "med"]; dose_change = set()
    for m in meds:
        if m["date"] > D(90): add("med_start", f'{m["name"]} {m["dose"]} started on {m["date"]}', [m["id"]], False)
        if not (m.get("end") and m["end"] > D(90)): continue
        if v == 1: add("med_stop", f'{m["name"]} stopped on {m["end"]}', [m["id"]], True); continue
        w = m["name"].lower().split(" ")[0]
        nxt = [x for x in meds if x is not m and x["name"].lower().split(" ")[0] == w and x["dose"] != m["dose"] and day(x["date"], m["end"]) <= 1]
        if nxt: add("dose_change", f'{m["name"]} dose changed from {m["dose"]} to {nxt[0]["dose"]} on {nxt[0]["date"]}', [m["id"], nxt[0]["id"]], True); continue
        why = any(day(e["date"], m["end"]) <= 3 for e in acute) or any(day(x["date"], m["end"]) <= 3 and w in x["text"].lower() and re.search(r"\b(stop|stopped|hold|discontinu\w*|cease)\b", x["text"], re.I) for x in notes)
        add("med_stop", f'{m["name"]} stopped on {m["end"]}', [m["id"]], bool(why))
    for e in acute: add("acute_event", f'{e["name"]} on {e["date"]}: {e.get("note", "")}', [e["id"]], True)
    for text, ref in noteonly: add("note_only", text, [ref], True)
    return T
def absent_terms(R, rng):
    blob = " ".join(" ".join(str(v) for v in r.values()) for r in R).lower()
    return rng.sample([t for t in ["dialysis", "warfarin", "insulin", "chemotherapy", "transplant", "stroke", "amputation", "pacemaker", "oxygen", "blood transfusion"] if t not in blob], 4)
def summary(R):  # rule-based stand-in for an LLM, plus one deliberately wrong statement
    cr = sorted((r for r in R if r["name"] == "Creatinine"), key=lambda r: r["date"]); k = sorted((r for r in R if r["name"] == "Potassium"), key=lambda r: r["date"])
    mx = max(cr, key=lambda r: r["value"]); kx = max(k, key=lambda r: r["value"]); last = cr[-1]; o = []
    o.append(dict(t=f'Creatinine peaked at {mx["value"]} mg/dL on {mx["date"]}.', c=[dict(id=mx["id"], v=mx["value"])]))
    o.append(dict(t=(f'Potassium rose above the normal range, peaking at {kx["value"]} mmol/L on {kx["date"]}.' if kx["value"] > kx["hi"] else f'Potassium stayed within the normal range (highest {kx["value"]} mmol/L).'), c=[dict(id=kx["id"], v=kx["value"])]))
    for m in [r for r in R if r["type"] == "med" and r["date"] > D(120)][:2]:
        o.append(dict(t=f'{m["name"]} {m["dose"]} was started on {m["date"]}' + (f' and stopped on {m["end"]}.' if m.get("end") else "."), c=[dict(id=m["id"])]))
    o.append(dict(t=f'The latest creatinine was {last["value"]} mg/dL, {"within" if last["value"] <= last["hi"] else "above"} the normal range.', c=[dict(id=last["id"], v=last["value"])]))
    w = round(last["value"] - .3, 1); o.append(dict(t=f'The latest creatinine was {w} mg/dL, within the normal range.', c=[dict(id=last["id"], v=w)], seeded=True)); return o

# ---------------- scenarios ----------------
def sc_nsaid(b):
    r = b.r; b.conds = ["Hypertension", "Chronic kidney disease stage 2"]; c0 = b.base["Creatinine"] = round(r.uniform(1.0, 1.2), 1); k0 = b.base["Potassium"]
    e = r.randint(170, 210); ed = e + r.randint(40, 55); pk = round(r.uniform(1.8, 2.4), 1); kp = round(r.uniform(5.3, 5.8), 1); otc = r.random() < .5
    b.anch["Creatinine"] = [(0, c0), (e, c0), (ed, pk), (ed + 60, c0 + .2), (362, c0 + .2)]; b.anch["Potassium"] = [(0, k0), (e + 10, k0), (ed, kp), (ed + 14, k0), (362, k0)]
    b.med("Lisinopril", "10 mg daily", 8, None)
    if not otc: b.med("Ibuprofen", "400 mg as needed", e, ed)
    sp = r.random() < .5
    if sp: b.med("Spironolactone", "25 mg daily", e - 10, ed)
    b.visit("Clinic visit", 20, "Feels well.", "Hypertension and CKD stage 2, stable.", "Continue lisinopril. Recheck labs in 3 months.")
    if otc: b.visit("Clinic visit", e, "Reports taking over-the-counter ibuprofen most days for knee pain.", "Knee pain. Counselled about NSAID use with kidney disease.", "Review in 4 weeks."); b.noteonly.append(("Patient took over-the-counter ibuprofen most days (documented only in the clinic note)", None))
    else: b.visit("Clinic visit", e, "Knee pain for several weeks.", "Knee osteoarthritis.", "Start ibuprofen 400 mg as needed. Review in 4 weeks.")
    b.visit("ED visit", ed, "Fatigue and reduced appetite for one week.", "Acute kidney injury with raised potassium.", "Stop ibuprofen" + (" and spironolactone" if sp else "") + ". IV fluids. Repeat bloods tomorrow.", neg=False)
    b.draws.add(ed + 1); b.visit("Clinic visit", ed + 14, "Energy improving.", "Kidney function improving after stopping NSAID.", "Avoid NSAIDs. Recheck in 2 weeks.")
    if r.random() < .5: b.visit("Nephrology consult", ed + 30, "Referred after acute kidney injury.", "Recovering acute kidney injury on CKD stage 2.", "Annual renal review. Avoid nephrotoxins.")
def sc_hyperk(b):
    r = b.r; b.conds = ["Hypertension", "Heart failure"]; k0 = b.base["Potassium"]; e = r.randint(120, 170); ed = e + r.randint(30, 50); kp = round(r.uniform(5.6, 6.0), 1)
    b.anch["Potassium"] = [(0, k0), (e, k0 + .2), (ed, kp), (ed + 10, k0), (362, k0)]
    b.med("Lisinopril", "10 mg daily", 8, e); b.med("Lisinopril", "40 mg daily", e, None); b.med("Potassium chloride", "20 mEq daily", e + 5, ed)
    b.visit("Clinic visit", 25, "Stable, mild ankle swelling.", "Heart failure, compensated.", "Continue current medications.")
    b.visit("Clinic visit", e, "Mild breathlessness on stairs.", "Heart failure, needs optimisation.", "Increase lisinopril to 40 mg. Add potassium chloride 20 mEq daily.")
    b.visit("ED visit", ed, "Palpitations and weakness for two days.", "Hyperkalaemia.", "Stop potassium chloride. Repeat bloods in 48 hours.", neg=False)
    b.draws.add(ed + 2); b.visit("Clinic visit", ed + 20, "Palpitations settled.", "Potassium normalised after stopping supplement.", "Continue lisinopril 40 mg. Recheck potassium in 4 weeks.")
def sc_dehyd(b):
    r = b.r; b.conds = ["Hypertension"]; c0 = b.base["Creatinine"]; ed = r.randint(150, 260); pk = round(c0 * r.uniform(1.8, 2.2), 1)
    b.anch["Creatinine"] = [(0, c0), (ed - 3, c0), (ed, pk), (ed + 7, c0 + .1), (362, c0)]; b.anch["Sodium"] = [(0, 140), (ed - 2, 140), (ed, 148), (ed + 5, 141), (362, 141)]
    b.med("Hydrochlorothiazide", "25 mg daily", 8, ed); b.med("Hydrochlorothiazide", "25 mg daily", ed + 10, None)
    b.visit("Clinic visit", 30, "Feels well.", "Hypertension, controlled.", "Continue hydrochlorothiazide.")
    b.visit("ED visit", ed, "Vomiting and diarrhoea for three days, poor oral intake, lightheaded.", "Dehydration with acute kidney injury.", "IV fluids. Hold hydrochlorothiazide until review.", neg=False)
    b.draws.add(ed + 2); b.visit("Clinic visit", ed + 10, "Recovered, eating and drinking normally.", "Gastroenteritis resolved. Kidney function back to baseline.", "Restart hydrochlorothiazide.")
def sc_aminogly(b):
    r = b.r; b.conds = ["Hypertension", "Recurrent urinary tract infections"]; c0 = b.base["Creatinine"] = round(r.uniform(.9, 1.1), 1); a = r.randint(150, 240); los = r.randint(5, 8); pk = round(r.uniform(2.2, 2.8), 1); ws = round(r.uniform(15, 19), 1)
    b.anch["Creatinine"] = [(0, c0), (a, c0 + .1), (a + los, pk), (a + los + 30, c0 + .3), (362, c0 + .3)]; b.anch["White blood cell count"] = [(0, 6.5), (a - 1, 6.8), (a, ws), (a + los, 8.0), (a + los + 20, 6.8), (362, 6.8)]
    b.med("Amlodipine", "5 mg daily", 8, None); b.med("Gentamicin", "5 mg/kg IV daily", a, a + los - 1); b.allergies.append("Penicillin (rash)")
    b.visit("Clinic visit", 40, "Two urinary infections earlier in the year, treated.", "Recurrent UTI. Hypertension controlled.", "Continue amlodipine. Penicillin allergy (rash) noted.")
    b.visit("Hospital admission", a, "Fever, rigors and flank pain for two days.", "Urosepsis.", "IV gentamicin (penicillin allergy). Blood cultures. Monitor kidney function.", neg=False, los=los)
    b.visit("Nephrology consult", a + los + 3, "Seen on the ward for rising creatinine.", "Acute kidney injury after aminoglycoside.", "No further nephrotoxins. Repeat creatinine weekly.")
    b.visit("Clinic visit", a + los + 40, "Back to usual activities.", "Kidney function improving after urosepsis.", "Annual review. Avoid aminoglycosides if possible.")
def sc_ckd(b):
    r = b.r; b.conds = ["Chronic kidney disease stage 3", "Hypertension"]; c0 = b.base["Creatinine"] = round(r.uniform(1.3, 1.5), 1); c1 = round(c0 + r.uniform(.4, .6), 1); h0 = b.base["Hemoglobin"] = round(b.base["Hemoglobin"] - .3, 1); h1 = round(h0 - r.uniform(1.8, 2.8), 1); iron = r.randint(210, 260)
    b.anch["Creatinine"] = [(0, c0), (362, c1)]; b.anch["Hemoglobin"] = [(0, h0), (iron, h1), (362, h1 + .8)]; b.anch["Urea nitrogen"] = [(0, 24), (362, 31)]
    b.med("Losartan", "50 mg daily", 8, None); b.med("Ferrous sulfate", "200 mg daily", iron, None)
    b.visit("Clinic visit", 20, "Feels well.", "CKD stage 3, stable.", "Continue losartan. Recheck in 3 months.")
    b.visit("Clinic visit", iron - 7, "More tired than usual.", "Anaemia, probably related to CKD.", "Start ferrous sulfate 200 mg daily. Recheck haemoglobin.")
    b.visit("Nephrology consult", iron + 30, "Referred for slowly rising creatinine and anaemia.", "CKD stage 3 with gradual progression.", "Continue losartan. Review in 6 months.")
def sc_diab(b):
    r = b.r; b.conds = ["Type 2 diabetes"]; a0 = round(r.uniform(9.0, 10.0), 1); a1 = round(r.uniform(6.9, 7.5), 1); ins = r.randint(110, 150); b.base["Glucose"] = 160
    b.anch["Hemoglobin A1c"] = [(0, a0), (ins, a0 - .3), (362, a1)]; b.anch["Glucose"] = [(0, 185), (ins, 175), (ins + 60, 120), (362, 115)]
    b.vanch["Body weight"] = [(0, b.vbase["Body weight"] + 4), (362, b.vbase["Body weight"] + 1)]
    b.med("Metformin", "1000 mg twice daily", 8, None); b.med("Insulin glargine", "10 units at night", ins, None)
    b.visit("Clinic visit", 22, "Thirsty, urinating often. Poor diet control.", "Type 2 diabetes, poorly controlled.", "Continue metformin. Dietitian referral.")
    b.visit("Clinic visit", ins, "Persistent high readings on home monitor.", "Type 2 diabetes, not at target.", "Start insulin glargine 10 units at night. Diabetes educator.")
    b.visit("Clinic visit", ins + 90, "Readings improving, no hypoglycaemia.", "Diabetes control improving.", "Continue current regimen. Recheck HbA1c in 3 months.")
def sc_hf(b):
    r = b.r; b.conds = ["Heart failure", "Hypertension"]; a = r.randint(160, 250); los = r.randint(5, 7); w0 = b.vbase["Body weight"]
    b.vanch["Body weight"] = [(0, w0), (a - 21, w0), (a, w0 + 4.5), (a + los, w0 + .5), (362, w0 + .3)]; b.vanch["Systolic blood pressure"] = [(0, 126), (a, 148), (a + los, 118), (362, 120)]
    b.anch["Potassium"] = [(0, 4.3), (a - 5, 4.2), (a + 2, 3.2), (a + los, 3.6), (a + los + 4, 4.4), (362, 4.4)]; b.anch["Sodium"] = [(0, 140), (a, 131), (a + los, 137), (362, 139)]
    b.med("Furosemide", "20 mg daily", 8, a); b.med("Furosemide", "40 mg daily", a, None); b.med("Potassium chloride", "20 mEq daily", a + 3, None); b.med("Carvedilol", "6.25 mg twice daily", 8, None)
    b.visit("Clinic visit", 30, "Stable, no orthopnoea.", "Heart failure, compensated.", "Continue furosemide and carvedilol.")
    b.visit("Hospital admission", a, "Weight gain, leg swelling and breathlessness for three weeks.", "Decompensated heart failure.", "IV furosemide. Daily weights. Monitor potassium.", neg=False, los=los)
    b.visit("Clinic visit", a + los + 10, "Swelling resolved, breathing better.", "Heart failure, compensated after admission.", "Furosemide increased to 40 mg. Continue potassium chloride.")
def sc_hypona(b):
    r = b.r; b.conds = ["Hypertension"]; h = r.randint(90, 170); ed = h + r.randint(14, 28); nl = r.randint(124, 129); b.age = max(b.age, 66)
    b.anch["Sodium"] = [(0, 140), (h, 140), (ed, nl), (ed + 5, 138), (362, 139)]; b.med("Hydrochlorothiazide", "25 mg daily", h, ed); b.med("Amlodipine", "5 mg daily", ed + 2, None)
    b.visit("Clinic visit", h, "Blood pressure above target at recent visits.", "Hypertension, above target.", "Start hydrochlorothiazide 25 mg daily. Recheck sodium in 2 weeks.")
    b.visit("ED visit", ed, "Confusion and unsteadiness for two days.", "Hyponatraemia, likely related to thiazide.", "Stop hydrochlorothiazide. Fluid restriction. Repeat sodium tomorrow.", neg=False)
    b.draws.add(ed + 1); b.visit("Clinic visit", ed + 14, "Clear thinking, walking normally.", "Sodium normalised after stopping thiazide.", "Start amlodipine 5 mg daily for blood pressure.")
def sc_stable(b):
    b.conds = ["Hyperlipidaemia"]; b.med("Atorvastatin", "20 mg daily", 8, None)
    b.visit("Clinic visit", 30, "Feels well, active.", "Hyperlipidaemia, stable.", "Continue atorvastatin."); b.visit("Clinic visit", 200, "No concerns.", "Annual review, all results normal.", "Continue atorvastatin. See in 12 months.")
def sc_anemia(b):
    r = b.r; b.conds = ["Menorrhagia"] if b.female else ["Peptic ulcer disease"]; d = r.randint(110, 170); h0 = b.base["Hemoglobin"]; h1 = round(h0 - r.uniform(3.5, 4.5), 1); rec = d + 90
    b.anch["Hemoglobin"] = [(0, h0), (d - 20, h0 - .3), (d, h1), (rec, h0 - .5), (362, h0 - .3)]; b.med("Ferrous sulfate", "200 mg daily", d, rec + 30)
    b.visit("Clinic visit", 30, "Feels well.", "Routine review.", "No changes.")
    b.visit("Clinic visit", d, "Fatigue and breathlessness on exertion for a month.", "Iron deficiency anaemia.", "Start ferrous sulfate 200 mg daily. Investigate source of blood loss.")
    b.visit("Clinic visit", rec, "Energy back to normal.", "Haemoglobin recovered on iron.", "Continue iron for one more month, then stop.")
SC = [("NSAID kidney injury", sc_nsaid), ("Hyperkalaemia after dose increase", sc_hyperk), ("Dehydration kidney injury", sc_dehyd), ("Antibiotic kidney injury", sc_aminogly), ("Slow CKD progression", sc_ckd),
      ("Poorly controlled diabetes", sc_diab), ("Heart failure admission", sc_hf), ("Thiazide hyponatraemia", sc_hypona), ("Stable control", sc_stable), ("Iron deficiency anaemia", sc_anemia)]

def scenario_patients(variants=3):
    P = []
    for si, (label, fn) in enumerate(SC):
        for v in range(variants):
            pid = f"S{len(P)+1:02d}"; b = B(pid, 1000 * (si + 1) + v); fn(b); b.build()
            nref = [n["id"] for n in b.R if n["type"] == "note" and "over-the-counter" in n["text"]]
            noteonly = [(t, nref[0]) for t, _ in b.noteonly if nref]
            p = dict(id=pid, name=f"Scenario {pid[1:]}: {label} ({b.age}, {'F' if b.female else 'M'})", age=b.age, sex="F" if b.female else "M", dx=", ".join(b.conds), source="scenario", scenario=label,
                     split="test" if v == variants - 1 else "dev", allergies=b.allergies, records=b.R)
            p["truth"] = make_truth(b.R, noteonly); p["truth_v1"] = make_truth(b.R, noteonly, v=1); p["absent_terms"] = absent_terms(b.R, b.r); p["summary_basic"] = summary(b.R); p["summary"] = rulesum.summarize(p) + [p["summary_basic"][-1]]; P.append(p)
    return P
def synthea_patients(path="data/synthea_export.js"):
    from verify import load
    P = load(path)
    for i, p in enumerate(P):
        R = p["records"]; bad = [r for r in R if r["type"] == "lab" and r["name"] in BOUNDS and not BOUNDS[r["name"]][0] <= r["value"] <= BOUNDS[r["name"]][1]]
        R = [r for r in R if r not in bad]; seen = {}; dup = 0
        for r in R:
            if r["type"] == "lab":
                k = (r["name"], r["date"]); dup += k in seen; seen[k] = r
        R = [r for r in R if r["type"] != "lab" or seen[(r["name"], r["date"])] is r]
        ev = sorted((r for r in R if r["type"] == "event" and "-D" not in r["id"]), key=lambda r: r["date"])[-3:]; n = 0
        for e in ev:
            refs = [e["id"]]; act = [m["name"] for m in R if m["type"] == "med" and m["date"] <= e["date"] and (not m.get("end") or m["end"] >= e["date"])]
            text = " ".join(x for x in [f'{e["name"]} on {e["date"]}.', f'Reason: {e["note"]}.' if e.get("note") else "", vit_line(R, e["date"], refs), labs_line(R, e["date"], refs),
                                       (f'Active medications ({len(act)}): ' + ", ".join(act[:4]) + (", ..." if len(act) > 4 else "") + ".") if act else ""] if x)
            n += 1; R.append(dict(id=f'{p["id"]}-N{n}', type="note", name=e["name"] + " note (generated from encounter)", date=e["date"], author="Generated", text=text, refs=sorted(set(refs))))
        p.update(records=R, source="synthea", split="test" if i % 3 == 2 else "dev", allergies=[], truth=make_truth(R), truth_v1=make_truth(R, v=1), absent_terms=absent_terms(R, random.Random(500 + i)), summary_basic=summary(R),
                 cleaning=dict(removed_implausible=len(bad), removed_same_day_duplicates=dup))
        p["summary"] = rulesum.summarize(p) + [p["summary_basic"][-1]]  # smarter rules + the one deliberately wrong statement
        p["name"] = p["name"].replace("Synthetic patient", "Synthea patient"); p.pop("questions", None)
    return P
FH = ["Father: hypertension", "Mother: type 2 diabetes", "Brother: chronic kidney disease", "Mother: heart failure", "Father: heart attack at 62", "Sister: anaemia"]
def history(i, age):  # synthetic; separate random stream so no other data changes
    r = random.Random(7000 + i)
    return r.sample(FH, 2), dict(smoking=r.choice(["Never smoker", "Ex-smoker, quit 10 years ago", "Current smoker, about 10 cigarettes a day"]), alcohol=r.choice(["None", "Occasional", "2 to 3 drinks a week"]),
                                 living=r.choice(["Lives with spouse", "Lives alone", "Lives with family"]), occupation="Retired" if age >= 65 else r.choice(["Teacher", "Bus driver", "Office worker", "Care assistant"]))
if __name__ == "__main__":
    allp = synthea_patients() + scenario_patients()
    for i, p in enumerate(allp): p["family_history"], p["social_history"] = history(i, p.get("age") or 60)
    json.dump(allp, open("data/dataset_v2.json", "w"), indent=1)
    open("data/dataset_v2.js", "w").write("// Dataset v2: synthetic. 8 Synthea-derived patients (cleaned, notes added) + 30 scenario patients. Built by tools/build_dataset.py\nconst PATIENTS = " + json.dumps(allp) + ";\n")
    print(len(allp), "patients,", sum(len(p["records"]) for p in allp), "records")
