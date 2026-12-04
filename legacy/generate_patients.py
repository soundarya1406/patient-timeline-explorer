"""Builds hand-designed synthetic patients (NOT Synthea output) in the prototype's record format.
Run: python3 legacy/generate_patients.py  ->  legacy/patients_hand.json, legacy/patients_hand.js"""
import json, random
random.seed(7)
DRAW = ["2025-11-12","2026-01-14","2026-03-10","2026-05-12","2026-07-08","2026-08-12","2026-09-15","2026-10-20"]
TODAY = "2026-11-05"
# name, dx, creatinine x8, potassium x8, meds (drug, dose, start, stop), events (type, date, note)
S = [
 ("Synthetic patient A (68, F)","Hypertension, type 2 diabetes, CKD stage 2",
  [1.0,1.1,1.1,1.3,1.6,1.8,1.7,1.4],[4.2,4.3,4.4,4.8,5.3,5.6,5.2,4.7],
  [("Lisinopril","10 mg daily","2025-11-15","2026-05-10"),("Lisinopril","20 mg daily","2026-05-10",None),
   ("Ibuprofen","400 mg as needed","2026-06-20","2026-08-05"),("Spironolactone","25 mg daily","2026-06-01","2026-08-20")],
  [("Clinic visit","2026-03-10","Routine review. BP 138/84. Labs stable."),
   ("ED visit","2026-08-12","Fatigue and weakness. Potassium 5.6, creatinine 1.8. Spironolactone and ibuprofen stopped."),
   ("Nephrology referral","2026-09-02","Referred for declining kidney function.")]),
 ("Synthetic patient B (72, M)","Type 2 diabetes, CKD stage 3a",
  [1.3,1.3,1.4,1.4,1.5,1.5,1.5,1.6],[4.4,4.5,4.4,4.6,4.5,4.6,4.7,4.6],
  [("Losartan","50 mg daily","2025-11-10",None),("Metformin","500 mg twice daily","2025-11-10","2026-07-01")],
  [("Clinic visit","2026-01-14","Diabetes review. Kidney function slowly declining."),
   ("Clinic visit","2026-06-02","Discussed eGFR trend. Metformin to be reviewed."),
   ("Nephrology referral","2026-10-01","Referred for CKD progression.")]),
 ("Synthetic patient C (61, F)","Hypertension, heart failure",
  [0.9,0.9,1.0,1.0,1.0,1.1,1.0,1.0],[4.3,4.4,4.5,5.1,5.6,5.8,5.0,4.5],
  [("Lisinopril","10 mg daily","2025-11-15","2026-04-20"),("Lisinopril","40 mg daily","2026-04-20",None),
   ("Potassium chloride","20 mEq daily","2026-04-25","2026-08-14")],
  [("Clinic visit","2026-03-10","Heart failure review. Dose increase planned."),
   ("ED visit","2026-08-12","Palpitations. Potassium 5.8. Potassium supplement stopped."),
   ("Clinic visit","2026-09-15","Medication review after ED visit.")]),
 ("Synthetic patient D (55, M)","Hypertension",
  [0.9,1.0,0.9,0.9,1.0,1.9,1.1,1.0],[4.2,4.3,4.2,4.4,4.3,4.9,4.4,4.3],
  [("Hydrochlorothiazide","25 mg daily","2025-11-15",None)],
  [("ED visit","2026-08-12","Gastroenteritis, vomiting for 3 days. IV fluids given."),
   ("Clinic visit","2026-09-15","Follow-up. Recovered.")]),
 ("Synthetic patient E (77, F)","Hypertension, recurrent urinary infections",
  [1.0,1.0,1.1,1.1,1.2,2.4,1.9,1.3],[4.4,4.3,4.5,4.4,4.6,5.1,4.8,4.5],
  [("Amlodipine","5 mg daily","2025-11-10",None),("Gentamicin","5 mg/kg IV daily","2026-07-20","2026-08-05")],
  [("Hospital admission","2026-07-18","Urosepsis. IV antibiotics started."),
   ("Nephrology consult","2026-08-12","Acute kidney injury after antibiotics."),
   ("Clinic visit","2026-10-20","Kidney function improving.")]),
 ("Synthetic patient F (48, M)","Hyperlipidemia (control: stable labs)",
  [0.9,0.9,1.0,0.9,0.9,1.0,0.9,0.9],[4.3,4.2,4.4,4.3,4.2,4.4,4.3,4.3],
  [("Atorvastatin","20 mg daily","2025-11-10",None)],
  [("Clinic visit","2026-03-10","Annual review. No concerns.")]),
]
def j(base, d): return round(base + random.uniform(-d, d), 1)
def build(i, s):
    name, dx, cr, k, meds, evs = s
    R = []
    for n,(nm,vals,unit,lo,hi,pre) in enumerate([("Creatinine",cr,"mg/dL",.6,1.2,"CR"),("Potassium",k,"mmol/L",3.5,5.0,"K")]):
        for m,(d,v) in enumerate(zip(DRAW,vals)):
            R.append(dict(id=f"{pre}{m+1}",type="lab",name=nm,date=d,value=v,unit=unit,lo=lo,hi=hi))
    for m,(dr,do,a,b) in enumerate(meds): R.append(dict(id=f"M{m+1}",type="med",name=dr,dose=do,date=a,end=b))
    for m,(t,d,nt) in enumerate(evs): R.append(dict(id=f"E{m+1}",type="event",name=t,date=d,note=nt))
    return dict(id=f"P{i+1}",name=name,dx=dx,records=R)
def questions(p):
    R=p["records"]; labs=lambda n:[r for r in R if r["name"]==n]
    cr,k=labs("Creatinine"),labs("Potassium")
    hi=[r for r in k if r["value"]>r["hi"]]
    mx=max(cr,key=lambda r:r["value"])
    on=[f'{m["name"]} {m["dose"]}' for m in R if m["type"]=="med" and m["date"]<=mx["date"] and (m["end"] is None or m["end"]>=mx["date"])]
    return [
     dict(q="When did potassium first go above the normal range?",a=hi[0]["date"] if hi else "Never"),
     dict(q="What was the highest creatinine value, and when?",a=f'{mx["value"]} mg/dL on {mx["date"]}'),
     dict(q=f'Which medications were active on {mx["date"]}?',a=on),
     dict(q="Was the last creatinine result within the normal range?",a="Yes" if cr[-1]["value"]<=cr[-1]["hi"] else "No")]
P=[build(i,s) for i,s in enumerate(S)]
for i,p in enumerate(P): p["id"]=f"H{i+1}"; p["name"]=p["name"].replace("Synthetic patient","Hand-made patient")
for p in P: p["questions"]=questions(p)

def summary(p):
    R=p["records"]; cr=[r for r in R if r["name"]=="Creatinine"]; k=[r for r in R if r["name"]=="Potassium"]
    mx=max(cr,key=lambda r:r["value"]); kx=max(k,key=lambda r:r["value"]); last=cr[-1]; out=[]
    out.append(dict(t=f'Creatinine peaked at {mx["value"]} mg/dL on {mx["date"]}.',c=[dict(id=mx["id"],v=mx["value"])]))
    if kx["value"]>kx["hi"]: out.append(dict(t=f'Potassium rose above the normal range, peaking at {kx["value"]} mmol/L on {kx["date"]}.',c=[dict(id=kx["id"],v=kx["value"])]))
    else: out.append(dict(t=f'Potassium stayed within the normal range (highest {kx["value"]} mmol/L).',c=[dict(id=kx["id"],v=kx["value"])]))
    for m in [r for r in R if r["type"]=="med" and r["date"]>"2026-03-10"][:2]:
        out.append(dict(t=f'{m["name"]} {m["dose"]} was started on {m["date"]}'+(f' and stopped on {m["end"]}.' if m["end"] else '.'),c=[dict(id=m["id"])]))
    st="within" if last["value"]<=last["hi"] else "above"
    out.append(dict(t=f'The latest creatinine was {last["value"]} mg/dL, {st} the normal range.',c=[dict(id=last["id"],v=last["value"])]))
    wrong=round(last["value"]-0.3,1)
    out.append(dict(t=f'The latest creatinine was {wrong} mg/dL, within the normal range.',c=[dict(id=last["id"],v=wrong)],seeded=True))
    return out
for p in P: p["summary"]=summary(p)
json.dump(P,open("legacy/patients_hand.json","w"),indent=1)
open("legacy/patients_hand.js","w").write("const PATIENTS_HAND = "+json.dumps(P)+";\n")
print(len(P),"patients;",sum(len(p["records"]) for p in P),"records")
for p in P: print(p["id"],p["name"],"->",p["questions"][0]["a"],"|",p["questions"][1]["a"],"|",p["questions"][3]["a"])
