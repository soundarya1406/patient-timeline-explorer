"""Adds study questions (with answers) to Synthea-derived patients that have enough creatinine/potassium results.
Usage: python3 legacy/add_questions.py legacy/patients_synthea_raw.js out.js"""
import json, sys
src = open(sys.argv[1], encoding="utf-8").read()
head = "".join(l for l in src.splitlines(True) if l.lstrip().startswith("//"))
body = src[src.index("["): src.rindex("]") + 1]
P = json.loads(body)
for p in P:
    R = p["records"]; lab = lambda n: sorted((r for r in R if r["name"] == n), key=lambda r: r["date"])
    cr, k = lab("Creatinine"), lab("Potassium")
    if len(cr) < 8 or len(k) < 8: p["questions"] = []; continue
    hi = [r for r in k if r["value"] > r["hi"]]
    mx = max(r["value"] for r in cr); dates = [r["date"] for r in cr if r["value"] == mx]
    p["questions"] = [
      dict(q="When did potassium first go above the normal range?", a=hi[0]["date"] if hi else "Never"),
      dict(q="What was the highest creatinine value, and when?", a=f"{mx} mg/dL on " + " or ".join(dates)),
      dict(q="Was the last creatinine result within the normal range?", a="Yes" if cr[-1]["value"] <= cr[-1]["hi"] else "No"),
      dict(q="How many medications are still active (not stopped) at the end of the record?", a=str(sum(1 for r in R if r["type"] == "med" and not r["end"])))]
open(sys.argv[2], "w", encoding="utf-8").write(head + "const PATIENTS = " + json.dumps(P, indent=1) + ";\n")
print([(p["id"], len(p["questions"])) for p in P])
