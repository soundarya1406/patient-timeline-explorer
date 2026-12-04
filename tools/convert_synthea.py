"""Converts a Synthea CSV export into the prototype's patient format.
Usage: python3 tools/convert_synthea.py path/to/synthea/output/csv [max_patients]
Needs: patients.csv, observations.csv, medications.csv, encounters.csv (Synthea CSV exporter).
Picks patients with both creatinine and potassium results. Check the output by eye."""
import csv, json, sys, os
d = sys.argv[1]; cap = int(sys.argv[2]) if len(sys.argv) > 2 else 8
rd = lambda f: list(csv.DictReader(open(os.path.join(d, f), encoding="utf-8")))
day = lambda s: (s or "")[:10] or None
LABS = {"creatinine": ("Creatinine","mg/dL",.6,1.2,"CR"), "potassium": ("Potassium","mmol/L",3.5,5.0,"K")}
obs, meds, encs, pts = rd("observations.csv"), rd("medications.csv"), rd("encounters.csv"), {p["Id"]: p for p in rd("patients.csv")}
def lab_of(desc):
    for key, v in LABS.items():
        if key in desc.lower(): return v
out = []
for pid, p in pts.items():
    rows = {}
    for o in obs:
        if o["PATIENT"] == pid and (L := lab_of(o["DESCRIPTION"])):
            try: rows.setdefault(L[0], []).append((day(o["DATE"]), round(float(o["VALUE"]), 1), L))
            except ValueError: pass
    if len(rows) < 2: continue
    R = []
    for nm, lst in rows.items():
        for n, (dt, v, L) in enumerate(sorted(lst), 1):
            R.append(dict(id=f"{L[4]}{n}", type="lab", name=nm, date=dt, value=v, unit=L[1], lo=L[2], hi=L[3]))
    for n, m in enumerate(sorted((m for m in meds if m["PATIENT"] == pid), key=lambda m: m["START"]), 1):
        R.append(dict(id=f"M{n}", type="med", name=m["DESCRIPTION"][:40], dose="see record", date=day(m["START"]), end=day(m.get("STOP"))))
    for n, e in enumerate(sorted((e for e in encs if e["PATIENT"] == pid and e["ENCOUNTERCLASS"] in ("emergency","inpatient","ambulatory","wellness")), key=lambda e: e["START"])[-8:], 1):
        R.append(dict(id=f"E{n}", type="event", name=e["ENCOUNTERCLASS"].capitalize()+" visit", date=day(e["START"]), note=e.get("REASONDESCRIPTION") or e["DESCRIPTION"]))
    out.append(dict(id=f"S{len(out)+1}", name=f'Synthea patient {len(out)+1}', dx="(see encounters)", records=R))
    if len(out) >= cap: break
json.dump(out, open("data/synthea_patients.json", "w"), indent=1)
print(len(out), "patients written to data/synthea_patients.json")
