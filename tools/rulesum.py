"""Rule-based summary with a note extractor. No AI: fixed, readable rules.
1. Find candidate facts: out-of-range results, acute visits, key medication changes, and sentences in doctor notes
   (over-the-counter drug use, allergies, the plan), skipping negated mentions ("no known allergies").
2. Score each candidate by simple rules (below), keep the best few (budget + per-category caps), show them in date order.
Every statement cites the records it came from, so the page's checker can verify it. Each also carries a plain "why" text.
Usage: python3 tools/rulesum.py S01"""
import re, sys, datetime as dt
from collections import Counter
CORE = ["Creatinine", "Potassium", "Sodium", "Glucose", "Urea nitrogen", "Hemoglobin", "White blood cell count", "Hemoglobin A1c"]
RISK = re.compile(r"ibuprofen|naproxen|diclofenac|ketorolac|celecoxib|meloxicam|pril\b|sartan\b|spironolactone|eplerenone|amiloride|triamterene|potassium chloride|thiazide|chlorthalidone|indapamide|gentamicin|tobramycin|amikacin|furosemide|insulin|metformin|digoxin|warfarin|lithium", re.I)
ACUTE = re.compile(r"\bED\b|emergency|admission|inpatient|hospital", re.I)
OTC = re.compile(r"over-the-counter|\bOTC\b|self-medicat", re.I); ALLERGY = re.compile(r"allerg", re.I)
NEG = re.compile(r"(no|not|denies|denied|without|never|negative|nil|none|nkda)")
# Hand-set clinical weight per lab: the same deviation matters more for potassium or sodium than for glucose. Severity = weight x (distance beyond the limit / width of the reference range).
WEIGHT = {"Potassium": 2.0, "Sodium": 2.0, "Creatinine": 1.0, "Hemoglobin": 1.0, "Hemoglobin A1c": 0.8, "White blood cell count": 0.8, "Urea nitrogen": 0.6, "Glucose": 0.5}; MIN_SEVERITY = 0.2
MIN_SCORE = 45  # candidates below this are not worth a sentence
BUDGET = 8; CAPS = {"acute": 2, "lab": 4, "med": 2, "noteonly": 2, "plan": 1}
def has_range(r): return isinstance(r.get("lo"), (int, float)) and isinstance(r.get("hi"), (int, float))
def out(r): return r["type"] == "lab" and has_range(r) and (r["value"] < r["lo"] or r["value"] > r["hi"])
def days(a, b): return abs((dt.date.fromisoformat(a) - dt.date.fromisoformat(b)).days)
def negated(sentence, m):
    """NegEx-style: a negation word within 5 words before the cue or 3 words after it, or the sentence opens with one."""
    near = sentence[:m.start()].split()[-5:] + sentence[m.end():].split()[:3]
    return any(NEG.fullmatch(w.strip(",.;:()").lower()) for w in near) or bool(re.match(r"\s*(no|denies|denied|negative)\b", sentence, re.I))
def sentences(text): return [s.strip() for s in re.split(r"(?<=[.!?])\s+(?=[A-Z])", text) if s.strip()]
def cue_sentences(text):
    """Sentences that mention over-the-counter use or allergies and are not negated. Returns [(cue name, sentence)]."""
    hits = []
    for s in sentences(text):
        for name, rx in (("otc", OTC), ("allergy", ALLERGY)):
            m = rx.search(s)
            if m and not negated(s, m): hits.append((name, s)); break
    return hits
def short_name(name): return re.sub(r"[\s,;/(\[-]+$", "", " ".join(name.split()[:6]))
def summarize(p, budget=BUDGET):
    R = p["records"]; end = max(r["date"] for r in R); first = min(r["date"] for r in R); C = []
    rec = lambda d: max(0.0, 1 - days(end, d) / 365)
    def add(cat, score, t, cites, why):
        by = {r["id"]: r for r in R}; C.append(dict(cat=cat, score=round(score, 1), t=t, c=cites, why=why, a=min(by[c["id"]]["date"] for c in cites)))
    cite = lambda r: dict(id=r["id"], v=r["value"]) if r["type"] == "lab" else dict(id=r["id"])
    for n in CORE:  # --- out-of-range results ---
        L = sorted((r for r in R if r["type"] == "lab" and r["name"] == n and has_range(r)), key=lambda r: r["date"]); A = [r for r in L if out(r)]
        if not A: continue
        dev = lambda r: WEIGHT[n] * ((r["value"] - r["hi"]) if r["value"] > r["hi"] else (r["lo"] - r["value"])) / (r["hi"] - r["lo"])
        pk = max(A, key=dev); hi = pk["value"] > pk["hi"]; last = L[-1]; u = pk["unit"]; side = "above" if hi else "below"
        pv, pd_, lv, ld = pk["value"], pk["date"], last["value"], last["date"]
        if pk["id"] == last["id"]: t = f"The latest {n} was {lv} {u} on {ld}, {side} the normal range."
        elif all(out(r) and (r["value"] > r["hi"]) == hi for r in L): t = f'{n} was {side} the normal range at every result; the {"highest" if hi else "lowest"} was {pv} {u} on {pd_} and the latest {lv} {u} on {ld}.'
        elif out(last): t = f'{n} {"peaked" if hi else "was lowest"} at {pv} {u} on {pd_}, and the latest result ({lv} {u} on {ld}) is still {side} the normal range.'
        else: t = f'{n} {"peaked" if hi else "was lowest"} at {pv} {u} on {pd_}; by the latest result ({lv} {u} on {ld}) it had returned to the normal range.'
        if dev(pk) < MIN_SEVERITY: continue  # too mild to mention
        cites = [cite(pk)] + ([cite(last)] if last["id"] != pk["id"] else [])
        add("lab", 35 + 50 * min(1, dev(pk)) + (15 if out(last) else 0) + 20 * rec(pd_), t, cites, f'{n} was outside its range (severity {dev(pk):.2f}, weighted by clinical importance{", still abnormal at the latest result" if out(last) else ""}).')
    for e in (r for r in R if r["type"] == "event" and "-D" not in r["id"] and ACUTE.search(r["name"])):  # --- acute visits ---
        why_ = (e.get("complaint") or e.get("note") or "").strip().rstrip("."); add("acute", 100 + 20 * rec(e["date"]), f'{e["name"]} on {e["date"]}' + (f": {why_}." if why_ else "."), [cite(e)], "Emergency visit or admission.")
    for m in (r for r in R if r["type"] == "med" and (p.get("source") != "synthea" or RISK.search(r["name"]))):  # --- medications ---
        dose = "" if re.search(r"not recorded|see record", m.get("dose") or "", re.I) else m.get("dose") or ""; risky = bool(RISK.search(m["name"]))
        t = f'{short_name(m["name"])} {dose}'.strip() + f' was started on {m["date"]}' + (f' and stopped on {m["end"]}.' if m.get("end") else ".")
        baseline = days(first, m["date"]) <= 30 and not m.get("end")  # long-standing therapy, not a change
        add("med", 35 + (25 if risky else 0) + (10 if m.get("end") else 0) - (30 if baseline else 0) + 20 * rec(m.get("end") or m["date"]), t, [cite(m)], "Medication that can affect kidney function, electrolytes or glucose." if risky else "Medication change.")
    seen = set()
    for n in sorted((r for r in R if r["type"] == "note"), key=lambda r: r["date"], reverse=True):  # --- doctor notes ---
        for cue, s in cue_sentences(n["text"]):
            if s.lower() in seen: continue
            seen.add(s.lower()); add("noteonly", 90 + 20 * rec(n["date"]), f'The {n["name"]} of {n["date"]} records: \u201c{s}\u201d', [cite(n)], "Doctor's note mentions " + ("over-the-counter use" if cue == "otc" else "an allergy") + ", which the structured records may not show.")
        m = re.search(r"Plan:\s*(.+)$", n["text"])
        if m: add("plan", 50 + (15 if re.search(r"^(ED|Admission)", n["name"]) else 5 if "Nephrology" in n["name"] else 0) + 20 * rec(n["date"]), f'The {n["name"]} of {n["date"]} gives this plan: \u201c{m.group(1)[:200].strip()}\u201d', [cite(n)], "Plan written in the doctor's note.")
    C.sort(key=lambda x: -x["score"]); chosen = []; used = Counter()
    for x in C:
        if len(chosen) >= budget or x["score"] < MIN_SCORE: break
        if used[x["cat"]] >= CAPS[x["cat"]] or any(x["t"] == y["t"] for y in chosen): continue
        chosen.append(x); used[x["cat"]] += 1
    chosen.sort(key=lambda x: (x["a"], -x["score"]))
    return [dict(t=x["t"], c=x["c"], why=x["why"] + f' (score {x["score"]})') for x in chosen]
if __name__ == "__main__":
    import json; P = {p["id"]: p for p in json.load(open("data/dataset_v2.json"))}
    for s in summarize(P[sys.argv[1] if len(sys.argv) > 1 else "S01"]): print("-", s["t"], "\n    cites", [c["id"] for c in s["c"]], "|", s["why"])
