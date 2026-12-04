"""Validates a dataset file. Usage: python3 tools/validate_dataset.py data/dataset_v2.js [--stats]
Checks structure, IDs, dates, plausible ranges, note-vs-record consistency, ground-truth links."""
import re, sys, json, statistics as st, datetime as dt
sys.path.insert(0, "tools")
from verify import load, out
BOUNDS = {"Creatinine": (.3, 12), "Potassium": (2, 8), "Sodium": (110, 160), "Glucose": (40, 600), "Urea nitrogen": (2, 150), "Hemoglobin": (5, 20), "White blood cell count": (1, 40), "Hemoglobin A1c": (3, 15),
          "Systolic blood pressure": (70, 220), "Diastolic blood pressure": (40, 130), "Heart rate": (35, 180), "Body weight": (30, 200), "Body mass index": (10, 70)}
LO, HI = "2025-11-01", "2026-11-05"; ISO = re.compile(r"^\d{4}-\d{2}-\d{2}$")
def days(a, b): return abs((dt.date.fromisoformat(a) - dt.date.fromisoformat(b)).days)

def signature(p):
    """Does the generated chart actually show its scenario? Returns a problem string or None."""
    R = p["records"]; g = lambda n: [r["value"] for r in sorted((r for r in R if r["name"] == n), key=lambda r: r["date"])]
    cr, k, na, hb, wb, a1, wt = g("Creatinine"), g("Potassium"), g("Sodium"), g("Hemoglobin"), g("White blood cell count"), g("Hemoglobin A1c"), g("Body weight")
    has = lambda kind: any(r["type"] == "event" and r["name"] == kind for r in R); s = p["scenario"]
    rules = {"NSAID kidney injury": lambda: max(cr) >= 1.7 and max(k) >= 5.2 and max(cr) - cr[-1] >= .3 and has("ED visit"),
          "Hyperkalaemia after dose increase": lambda: max(k) >= 5.5 and k[-1] <= 5.1 and has("ED visit"),
          "Dehydration kidney injury": lambda: max(cr) >= 1.6 * cr[0] and cr[-1] <= 1.3 * cr[0] and has("ED visit"),
          "Antibiotic kidney injury": lambda: max(cr) >= 2.0 and max(wb) >= 13 and has("Hospital admission") and bool(p["allergies"]),
          "Slow CKD progression": lambda: cr[-1] - cr[0] >= .3 and max(hb[:3]) - min(hb) >= 1.5 and cr[0] > 1.2,
          "Poorly controlled diabetes": lambda: a1[0] >= 8.8 and a1[-1] <= 7.8,
          "Heart failure admission": lambda: max(wt) - wt[0] >= 3.5 and min(k) <= 3.4 and min(na) <= 133 and has("Hospital admission"),
          "Thiazide hyponatraemia": lambda: min(na) <= 130 and na[-1] >= 135 and has("ED visit"),
          "Stable control": lambda: max(cr) <= 1.2 and max(k) <= 5.1 and min(k) >= 3.5 and not has("ED visit") and not has("Hospital admission"),
          "Iron deficiency anaemia": lambda: max(hb[:4]) - min(hb) >= 3.0}
    ok = rules.get(s, lambda: True)()
    return None if ok else f'scenario "{s}" is not visible in the data'
def check(P):
    err = []; e = lambda p, m: err.append(f'{p["id"]}: {m}')
    if len({p["id"] for p in P}) != len(P): err.append("duplicate patient ids")
    for p in P:
        for k in ("id", "name", "records", "summary", "truth", "truth_v1", "split", "source", "absent_terms", "family_history", "social_history"):
            if k not in p: e(p, f"missing field {k}")
        R = p["records"]; ids = [r["id"] for r in R]; byid = {r["id"]: r for r in R}
        if len(ids) != len(set(ids)): e(p, "duplicate record ids")
        seen = set()
        for r in R:
            t = r["type"]
            if t not in ("lab", "med", "event", "note"): e(p, f'{r["id"]}: bad type {t}'); continue
            if not ISO.match(str(r.get("date", ""))) or not (LO <= r["date"] <= HI): e(p, f'{r["id"]}: date {r.get("date")} outside {LO}..{HI}')
            if t == "event" and ("-D" in r["id"]) != r["name"].startswith("Condition") and p["source"] == "scenario": e(p, f'{r["id"]}: "-D" id used wrongly')
            if t == "lab":
                if not isinstance(r["value"], (int, float)): e(p, f'{r["id"]}: non-numeric value'); continue
                lo, hi = BOUNDS.get(r["name"], (-1e9, 1e9))
                if not lo <= r["value"] <= hi: e(p, f'{r["id"]}: {r["name"]} {r["value"]} implausible')
                if r["name"] in BOUNDS and r["name"] not in ("Body weight",) and not (isinstance(r.get("lo"), (int, float)) and isinstance(r.get("hi"), (int, float))): e(p, f'{r["id"]}: {r["name"]} has no reference range')
                if (r["name"], r["date"]) in seen: e(p, f'{r["id"]}: duplicate {r["name"]} on {r["date"]}')
                seen.add((r["name"], r["date"]))
            if t == "med":
                if not r.get("name") or not r.get("dose"): e(p, f'{r["id"]}: med missing name or dose')
                if r.get("end") and r["end"] < r["date"]: e(p, f'{r["id"]}: med ends before it starts')
            if t == "note":
                if len(r["text"]) < 60: e(p, f'{r["id"]}: note too short')
                for ref in r["refs"]:
                    if ref not in byid: e(p, f'{r["id"]}: note cites missing record {ref}')
                for seg in re.findall(r"(?:Labs today:|At discharge:)(.*?)\.(?= |$)", r["text"]):
                    for n, v in re.findall(r"(creatinine|potassium|sodium|glucose|urea nitrogen|hemoglobin a1c|hemoglobin|white blood cell count) (\d+\.?\d*)", seg):
                        if not any(q["type"] == "lab" and q["name"].lower() == n and q["value"] == float(v) and days(q["date"], r["date"]) <= 12 for q in R): e(p, f'{r["id"]}: note says {n} {v}, no matching lab near {r["date"]}')
                m = re.search(r"BP (\d+)/(\d+)", r["text"])
                if m and not any(q["name"] == "Systolic blood pressure" and q["value"] == float(m.group(1)) and q["date"] == r["date"] for q in R): e(p, f'{r["id"]}: BP in note does not match vitals')
        for tr in p["truth"] + p["truth_v1"]:
            if tr["kind"] in ("peak", "trough", "latest_abnormal") and "severity" in tr and tr["must_include"] != (tr["severity"] >= 0.25): e(p, f'truth {tr["id"]}: must_include does not match its severity')
            for ref in tr["refs"]:
                if ref not in byid: e(p, f'truth {tr["id"]} cites missing record {ref}')
        for s in p["summary"]:
            for c in s["c"]:
                if c["id"] not in byid: e(p, f'summary cites missing record {c["id"]}')
        if sum(1 for s in p["summary"] if s.get("seeded")) != 1: e(p, "summary must contain exactly one seeded statement")
        blob = " ".join(" ".join(str(v) for v in r.values()) for r in R).lower()
        for term in p["absent_terms"]:
            if term in blob: e(p, f'absent term "{term}" appears in the chart')
        if p["source"] == "scenario":
            if len({r["date"] for r in R if r["name"] == "Creatinine"}) < 8: e(p, "fewer than 8 creatinine results")
            if sum(1 for r in R if r["type"] == "note") < 2: e(p, "fewer than 2 notes")
            sg = signature(p)
            if sg: e(p, sg)
            if not any(t["must_include"] for t in p["truth"]) and "Stable control" not in p["scenario"]: e(p, "no must-include ground-truth facts")
    return err
def stats(P):
    S = [p for p in P if p["source"] == "scenario"]; cnt = lambda p, t: sum(1 for r in p["records"] if r["type"] == t)
    lab_pp = [cnt(p, "lab") for p in P]; notes = [cnt(p, "note") for p in P]; words = [len(r["text"].split()) for p in P for r in p["records"] if r["type"] == "note"]
    L = [r for p in P for r in p["records"] if r["type"] == "lab" and isinstance(r.get("lo"), (int, float))]
    return dict(patients=len(P), synthea=sum(p["source"] == "synthea" for p in P), scenario=len(S), records=sum(len(p["records"]) for p in P), labs=sum(lab_pp), meds=sum(cnt(p, "med") for p in P),
                events=sum(cnt(p, "event") for p in P), notes=sum(notes), notes_per_patient=(min(notes), st.median(notes), max(notes)), note_words=(min(words), st.median(words), max(words)),
                labs_per_patient=(min(lab_pp), st.median(lab_pp), max(lab_pp)), abnormal_share=round(sum(out(r) for r in L) / len(L), 3), truth_facts=sum(len(p["truth"]) for p in P),
                must_include=sum(sum(t["must_include"] for t in p["truth"]) for p in P), dev=sum(p["split"] == "dev" for p in P), test=sum(p["split"] == "test" for p in P),
                cleaned=dict(implausible=sum(p.get("cleaning", {}).get("removed_implausible", 0) for p in P), same_day_duplicates=sum(p.get("cleaning", {}).get("removed_same_day_duplicates", 0) for p in P)),
                scenarios={k: sum(1 for p in S if p["scenario"] == k) for k in dict.fromkeys(p["scenario"] for p in S)})
if __name__ == "__main__":
    P = load(sys.argv[1]); err = check(P)
    print(f"{len(P)} patients checked: {len(err)} problems"); [print(" -", x) for x in err[:40]]
    if "--stats" in sys.argv: print(json.dumps(stats(P), indent=1))
    sys.exit(1 if err else 0)
