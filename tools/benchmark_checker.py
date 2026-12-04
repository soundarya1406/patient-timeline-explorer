"""Benchmark of the claim checker (tools/verify.py). No participants and no API needed.
1. Build a corpus of TRUE statements (every candidate fact the rule-based summarizer can write, for all 38 patients).
2. Inject one known error into each applicable statement (about 20 error types). The checker SHOULD flag these.
3. Apply harmless rewordings (controls). The checker should NOT flag these.
4. Report detection rate per error type with 95% Wilson intervals, for the original checker (v1) and the current one (v2).
Usage: python3 tools/benchmark_checker.py [--versions 1,2] [--out checker_benchmark] [--check] [--parity]"""
import datetime as dt, json, math, random, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import rulesum
from verify import verify
ROOT = Path(__file__).resolve().parent.parent
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
NOT_IN_CHART = ["Warfarin", "Metoprolol", "Prednisone", "Amiodarone", "Clopidogrel", "Omeprazole", "Tamsulosin", "Sertraline", "Allopurinol", "Levothyroxine", "Ciprofloxacin", "Gabapentin"]
def wilson(k, n, z=1.96):
    if n == 0: return (0.0, 0.0)
    p = k / n; d = 1 + z * z / n; c = p + z * z / (2 * n); w = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)); return (max(0.0, (c - w) / d), min(1.0, (c + w) / d))
def iso_dates(t): return re.findall(r"\d{4}-\d{2}-\d{2}", t)
def fmt_date(d, style):
    y, m, dd = map(int, d.split("-")); return [f"{dd} {MONTHS[m-1]} {y}", f"{MONTHS[m-1]} {dd}, {y}", f"{dd} {MONTHS[m-1][:3]} {y}"][style % 3]
def shift(d, days): return (dt.date.fromisoformat(d) + dt.timedelta(days=days)).isoformat()
def lower_first(t): return t if re.match(r"[A-Z]{2}", t) else t[0].lower() + t[1:]
def cited(p, c): by = {r["id"]: r for r in p["records"]}; return [by[x["id"]] for x in c if x["id"] in by]
# ---------------- error injections: (statement, cites, patient, rng) -> (statement, cites) or None ----------------
def m_wrong_number(t, c, p, r):
    for x in c:
        if "v" in x and re.search(r"(?<![\d.])" + re.escape(str(x["v"])) + r"(?![\d])", t):
            new = round(x["v"] * 1.35 + .4, 1); return re.sub(r"(?<![\d.])" + re.escape(str(x["v"])) + r"(?![\d])", str(new), t, 1), c
def m_wrong_cite_value(t, c, p, r):
    for i, x in enumerate(c):
        if "v" in x: c2 = [dict(y) for y in c]; c2[i]["v"] = round(x["v"] * 1.3 + .5, 1); return t, c2
def m_wrong_date(t, c, p, r):
    ds = iso_dates(t); cd = {z for q in cited(p, c) for z in (q["date"], q.get("end")) if z}
    if ds:
        new = shift(ds[0], r.choice([-1, 1]) * r.randint(5, 45))
        if new not in cd: return t.replace(ds[0], new, 1), c
def m_date_reformat_wrong(t, c, p, r):
    ds = iso_dates(t)
    if not ds: return None
    out = t; cd = {z for q in cited(p, c) for z in (q["date"], q.get("end")) if z}
    for i, d in enumerate(dict.fromkeys(ds)):
        nd = shift(d, 11) if i == 0 else d
        if i == 0 and nd in cd: return None
        out = out.replace(d, fmt_date(nd, r.randint(0, 2)))
    return out, c
def m_range_flip(t, c, p, r):
    for a, b in (("above the normal range", "below the normal range"), ("below the normal range", "above the normal range"), ("within the normal range", "above the normal range")):
        if a in t: return t.replace(a, b, 1), c
def m_peak_flip(t, c, p, r):
    for a, b in (("peaked at", "was lowest at"), ("the highest was", "the lowest was")):
        if a in t: return t.replace(a, b, 1), c
def m_latest_state_flip(t, c, p, r):
    if "had returned to the normal range" in t: return t.replace("had returned to the normal range", "remained above the normal range", 1), c
def m_verb_flip(t, c, p, r):
    if "peaked at" in t: return t.replace("peaked at", "fell to", 1), c
def first_word(m): return m["name"].split(" ")[0]
def m_drug_not_in_chart(t, c, p, r):
    blob = " ".join(str(v) for q in p["records"] for v in q.values()).lower()
    for q in cited(p, c):
        if q["type"] == "med" and first_word(q) in t:
            cand = [d for d in NOT_IN_CHART if d.lower() not in blob]
            if cand: return t.replace(first_word(q), r.choice(cand), 1), c
def m_drug_swap_in_chart(t, c, p, r):
    for q in cited(p, c):
        if q["type"] == "med" and first_word(q) in t:
            oth = [first_word(m) for m in p["records"] if m["type"] == "med" and first_word(m).lower() != first_word(q).lower() and len(first_word(m)) > 4 and first_word(m).lower() not in t.lower()]
            if oth: return t.replace(first_word(q), r.choice(oth), 1), c
def m_lab_name_swap(t, c, p, r):
    for q in cited(p, c):
        if q["type"] == "lab" and q["name"] in t:
            oth = sorted({m["name"] for m in p["records"] if m["type"] == "lab" and m["name"] != q["name"] and m["name"] in ("Creatinine", "Potassium", "Sodium", "Glucose", "Urea nitrogen", "Hemoglobin") and m["name"].lower() not in t.lower()})
            if oth: return t.replace(q["name"], r.choice(oth), 1), c
def m_cite_swap_same_lab(t, c, p, r):
    for i, x in enumerate(c):
        q = next((z for z in p["records"] if z["id"] == x["id"]), None)
        if q and q["type"] == "lab" and "v" in x:
            oth = [z for z in p["records"] if z["type"] == "lab" and z["name"] == q["name"] and z["id"] != q["id"] and z["value"] != q["value"]]
            if oth: o = r.choice(oth); c2 = [dict(y) for y in c]; c2[i] = dict(id=o["id"], v=o["value"]); return t, c2
def m_cite_removed(t, c, p, r): return t, []
def m_cite_other_patient(t, c, p, r, others=None):
    o = r.choice([q for q in others if q["id"] != p["id"]]); rid = r.choice(o["records"])["id"]; return t, [dict(id=rid)] + [dict(y) for y in c[1:]]
def m_plain_fabrication(t, c, p, r): return t + " The patient also felt much better afterwards.", c
def m_numeric_fabrication(t, c, p, r): return t + " The patient was admitted for 3 days.", c
def m_entity_fabrication(t, c, p, r):
    blob = " ".join(str(v) for q in p["records"] for v in q.values()).lower(); cand = [d for d in NOT_IN_CHART if d.lower() not in blob]; return t + f" {r.choice(cand)} was also started.", c
def m_causal(t, c, p, r): return t.rstrip(".") + ", which was caused by dehydration.", c
def m_quote_alteration(t, c, p, r):
    m = re.search(r"\u201c([^\u201d]{12,})\u201d", t)
    if m:
        q = m.group(1); w = q.split(" ")
        if len(w) > 3: return t.replace(q, " ".join(w[:2] + ["not"] + w[2:]), 1), c
def m_unit_swap(t, c, p, r):
    for a, b in (("mg/dL", "mmol/L"), ("mmol/L", "mg/dL"), ("g/dL", "mg/dL"), ("%", "mg/dL")):
        if a in t: return t.replace(a, b, 1), c
ERRORS = [("wrong number in the sentence", m_wrong_number), ("wrong value in the citation", m_wrong_cite_value), ("wrong date (ISO format)", m_wrong_date), ("wrong date (written out, e.g. 1 July 2026)", m_date_reformat_wrong),
          ("above/below/within range claim reversed", m_range_flip), ("peak/highest claim reversed", m_peak_flip), ("units changed (mg/dL to mmol/L...)", m_unit_swap), ("drug not in the chart", m_drug_not_in_chart),
          ("drug swapped for another chart drug", m_drug_swap_in_chart), ("lab name swapped for another lab", m_lab_name_swap), ("citation points to another result of the same lab", m_cite_swap_same_lab),
          ("citation points to another patient's record", m_cite_other_patient), ("citation removed", m_cite_removed), ("quoted note text altered (a word inserted)", m_quote_alteration),
          ("invented detail with a number", m_numeric_fabrication), ("invented detail naming a drug", m_entity_fabrication), ("causal claim added", m_causal),
          ("[blind spot] 'returned to normal' changed to 'remained above'", m_latest_state_flip), ("[blind spot] 'peaked' changed to 'fell'", m_verb_flip), ("[blind spot] plain invented sentence", m_plain_fabrication)]
# ---------------- harmless rewordings (controls): the checker should NOT flag these ----------------
DEV_PREFIX = ["Notably,", "Overall,", "Additionally,"]; HELD_OUT_PREFIX = ["Importantly,", "Furthermore,", "Subsequently,", "Interestingly,", "Reassuringly,", "Specifically,"]
def c_prefix(words):
    def f(t, c, p, r): return f"{r.choice(words)} {lower_first(t)}", c
    return f
def c_prefix_no_comma(t, c, p, r): return f"{r.choice(HELD_OUT_PREFIX).rstrip(',')} {lower_first(t)}", c
def c_lead_in(t, c, p, r): return "The chart shows that " + lower_first(t), c
def c_date_correct(t, c, p, r):
    ds = list(dict.fromkeys(iso_dates(t)))
    if not ds: return None
    out = t
    for i, d in enumerate(ds): out = out.replace(d, fmt_date(d, r.randint(0, 2)))
    return out, c
def c_unit_case(t, c, p, r):
    if "mg/dL" in t: return t.replace("mg/dL", "mg/dl"), c
def c_trailing_zero(t, c, p, r):
    for x in c:
        if "v" in x and isinstance(x["v"], float) and re.search(r"(?<![\d.])" + re.escape(str(x["v"])) + r"(?![\d])", t): return re.sub(r"(?<![\d.])" + re.escape(str(x["v"])) + r"(?![\d])", f"{x['v']:.2f}", t, 1), c
def c_spacing(t, c, p, r): return t.replace(" ", "  ", 2), c
CONTROLS = [("lead-in word used to design the checker (Notably, Overall, Additionally)", c_prefix(DEV_PREFIX)), ("lead-in word NOT used to design it (Importantly, Furthermore, ...)", c_prefix(HELD_OUT_PREFIX)),
            ("[known weakness] lead-in word without a comma (unnatural, rare): Importantly creatinine ...", c_prefix_no_comma), ("'The chart shows that ...' lead-in", c_lead_in), ("correct date written out (1 July 2026)", c_date_correct), ("unit written in lower case (mg/dl)", c_unit_case), ("number with a trailing zero (2.30)", c_trailing_zero), ("extra spaces", c_spacing)]
# ---------------- corpus ----------------
def corpus(P):
    """Every statement the rule-based summarizers can write for every patient, de-duplicated."""
    keep = (rulesum.BUDGET, rulesum.MIN_SCORE, dict(rulesum.CAPS)); rulesum.BUDGET = 500; rulesum.MIN_SCORE = 0; rulesum.CAPS.update({k: 500 for k in rulesum.CAPS}); out = []; seen = set()
    try:
        for i, p in enumerate(P):
            for s in rulesum.summarize(p, budget=500) + [x for x in p["summary_basic"] if not x.get("seeded")]:
                k = (p["id"], s["t"])
                if k not in seen: seen.add(k); out.append((i, s["t"], [dict(c) for c in s["c"]]))
    finally: rulesum.BUDGET, rulesum.MIN_SCORE = keep[0], keep[1]; rulesum.CAPS.update(keep[2])
    return out
def build(P, seed=11):
    rnd = random.Random(seed); base = corpus(P); cases = []
    for name, fn in ERRORS + CONTROLS:
        kind = "error" if (name, fn) in ERRORS else "control"
        for i, t, c in base:
            p = P[i]; rr = random.Random(f"{seed}-{name}-{p['id']}-{t}")
            try: res = fn(t, c, p, rr, others=P) if fn is m_cite_other_patient else fn(t, c, p, rr)
            except (KeyError, IndexError, ValueError): res = None
            if res and (res[0] != t or res[1] != c): cases.append(dict(kind=kind, type=name, patient=i, t=res[0], c=res[1], orig=t))
    return base, cases
def evaluate(P, base, cases, v):
    res = {}; ev = lambda i, t, c: verify({"t": t, "c": c}, P[i]["records"], v=v) if v != 2 else verify({"t": t, "c": c}, P[i]["records"])
    fp_e = fp_w = 0; fps = []
    for i, t, c in base:
        E, W = ev(i, t, c); fp_e += bool(E); fp_w += bool(W and not E)
        if E: fps.append((P[i]["id"], t[:90], E[0][1][:60]))
    for cs in cases:
        E, W = ev(cs["patient"], cs["t"], cs["c"]); r = res.setdefault(cs["type"], dict(kind=cs["kind"], n=0, err=0, any=0, miss=[])); r["n"] += 1; r["err"] += bool(E); r["any"] += bool(E or W)
        if len(r["miss"]) < 3 and ((cs["kind"] == "error" and not (E or W)) or (cs["kind"] == "control" and E)): r["miss"].append((P[cs["patient"]]["id"], cs["t"][:110], [e[1][:50] for e in E[:1]]))
    return dict(base_n=len(base), base_false_errors=fp_e, base_warnings=fp_w, base_fps=fps[:5], types=res)
def report(R, versions):
    L = ["# Checker benchmark", ""]
    if len(versions) == 2:
        a, c = R[versions[0]], R[versions[1]]; pct = lambda x: f"{x['err']/x['n']*100:.0f}%"
        L += [f"Version {versions[0]} is the original checker. Version {versions[1]} adds: written-out dates, units, quoted text, the value named after peak/highest/lowest, and a lead-in-word rule; and it fixes a false alarm on a drug called 'naproxen sodium'. **Version {versions[1]} was tuned after seeing version {versions[0]}'s results on this same benchmark, so its numbers are optimistic. The version {versions[0]} column is the untuned measurement.**", "",
              f"True statements wrongly flagged: v{versions[0]} {a['base_false_errors']}/{a['base_n']}, v{versions[1]} {c['base_false_errors']}/{c['base_n']}.", "", f"| Injected error (should be flagged) | v{versions[0]} | v{versions[1]} |", "|---|---|---|"]
        for name, x in c["types"].items():
            if x["kind"] == "error": L.append(f"| {name} | {pct(a['types'][name])} | {pct(x)} |")
        L += ["", f"| Harmless rewording (should NOT be flagged) | v{versions[0]} wrongly flagged | v{versions[1]} wrongly flagged |", "|---|---|---|"]
        for name, x in c["types"].items():
            if x["kind"] == "control": L.append(f"| {name} | {pct(a['types'][name])} | {pct(x)} |")
        L += [""]
    L += [f"Corpus: {R[versions[0]]['base_n']} true statements from 38 synthetic patients. Each error type is injected into every statement it applies to. The controls are harmless rewordings that should NOT be flagged.", ""]
    for v in versions:
        r = R[v]; L += [f"## Checker version {v}", "", f"True statements flagged as errors: {r['base_false_errors']}/{r['base_n']}. True statements with only a warning: {r['base_warnings']}.", "",
                        "| Injected error | Statements | Flagged as an error | Flagged as error or warning |", "|---|---|---|---|"]
        for name, x in r["types"].items():
            if x["kind"] != "error": continue
            lo, hi = wilson(x["err"], x["n"]); lo2, hi2 = wilson(x["any"], x["n"]); L.append(f"| {name} | {x['n']} | {x['err']/x['n']*100:.0f}% ({lo*100:.0f}-{hi*100:.0f}) | {x['any']/x['n']*100:.0f}% ({lo2*100:.0f}-{hi2*100:.0f}) |")
        L += ["", "| Harmless rewording (should NOT be flagged) | Statements | Wrongly flagged as an error |", "|---|---|---|"]
        for name, x in r["types"].items():
            if x["kind"] == "control": lo, hi = wilson(x["err"], x["n"]); L.append(f"| {name} | {x['n']} | {x['err']/x['n']*100:.0f}% ({lo*100:.0f}-{hi*100:.0f}) |")
        L.append("")
    L += ["Percentages in brackets are 95% Wilson confidence intervals. Rows marked [blind spot] are errors the checker is not designed to catch.", "",
          "## What this benchmark does not show", "- The true statements are template-written by the rule-based summarizer, not real LLM output. Real model errors may look different, so these rates are a best case and the first real LLM run is the real test.",
          "- The injected errors and the harmless rewordings were chosen by the person who wrote the checker.", "- 'Invented detail with a number' is missed when the invented number happens to appear in a cited note or dose (for example '3 months').",
          "- Dates written as '5th of October 2026', and units written out in words, are not parsed.", ""]; return "\n".join(L)
def main(a):
    arg = lambda k, d=None: a[a.index(k) + 1] if k in a else d
    versions = [int(x) for x in arg("--versions", "1,2").split(",")]; P = json.loads((ROOT / "data" / "dataset_v2.json").read_text(encoding="utf-8")); base, cases = build(P)
    R = {v: evaluate(P, base, cases, v) for v in versions}; txt = report(R, versions); print(txt)
    out = ROOT / "data" / "eval"; out.mkdir(exist_ok=True); name = arg("--out", "checker_benchmark"); (out / f"{name}.md").write_text(txt, encoding="utf-8"); (out / f"{name}.json").write_text(json.dumps(R, indent=1), encoding="utf-8")
    for v in versions:
        for n, x in R[v]["types"].items():
            if x["miss"]: print(f"  v{v} examples for '{n}':", x["miss"][0])
    if "--check" in a:
        r = R[max(versions)]; bad = [n for n, x in r["types"].items() if (x["kind"] == "control" and x["err"] and not n.startswith("[")) or (x["kind"] == "error" and not n.startswith("[") and x["any"] / x["n"] < .9)]
        if r["base_false_errors"] or bad: print("BENCHMARK CHECK FAILED:", r["base_false_errors"], "false errors;", bad); sys.exit(1)
        print("BENCHMARK CHECK PASSED")
    if "--parity" in a: parity(P, base, cases)
def parity(P, base, cases):
    from playwright.sync_api import sync_playwright
    items = [(i, t, c) for i, t, c in base] + [(cs["patient"], cs["t"], cs["c"]) for cs in cases]
    with sync_playwright() as pw:
        b = pw.chromium.launch(); pg = b.new_page(); pg.goto((ROOT / "index.html").as_uri()); pg.wait_for_selector("#svg"); bad = []
        byp = {}
        for k, (i, t, c) in enumerate(items): byp.setdefault(i, []).append((k, t, c))
        for i, lst in byp.items():
            js = pg.evaluate("([i,L])=>{loadPatient(i);return L.map(([k,t,c])=>{const v=verify({t,c});return[k,v.E.length,v.W.length]})}", [i, lst])
            for (k, e, w) in js:
                E, W = verify({"t": items[k][1], "c": items[k][2]}, P[i]["records"])
                if (len(E), len(W)) != (e, w): bad.append((k, items[k][1][:80], (len(E), len(W)), (e, w)))
        b.close()
    print(f"PARITY: {len(items)} statements, page vs Python differ on {len(bad)}", bad[:3]); 
    if bad: sys.exit(1)
if __name__ == "__main__": main(sys.argv[1:])
