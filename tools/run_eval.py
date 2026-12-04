"""Scores summaries on the dataset: checker results, ground-truth recall, hallucinated 'absent' terms, coverage.
Usage: python3 tools/run_eval.py [--source basic|rule|llm|both|all, or a comma list such as basic,rule] [--split dev|test|all] [--out NAME] [--truth v1|v2] [--min-severity 0.25] [--origin scenario|synthea] [--ids S01,S02] [--limit N] [--force] [--delay 2]
'rule' needs no key. 'llm' uses your .env key (or PROVIDER=mock). Results go to data/eval/."""
import json, re, sys, time, statistics as st
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import llm
from verify import verify, coverage
TKEY = "truth"; MINSEV = None  # which answer key; optional severity threshold for lab facts
def is_must(t): return t["severity"] >= MINSEV if (MINSEV is not None and "severity" in t and t["kind"] in ("peak", "trough", "latest_abnormal")) else t["must_include"]
def score(p, stm):
    R = p["records"]; res = [(s, *verify(s, R)) for s in stm]; ok = [s for s, E, W in res if not E]; cited = {c["id"] for s in ok for c in s["c"]}; types = {}
    for _, E, _w in res:
        for e in E: types[e[0]] = types.get(e[0], 0) + 1
    must = [t for t in p[TKEY] if is_must(t)]; kinds = {}
    for t in must: k = kinds.setdefault(t["kind"], [0, 0]); k[1] += 1; k[0] += any(r in cited for r in t["refs"])
    no = [t for t in must if t["kind"] == "note_only"]; cov = coverage(R, ok)
    blob = " ".join(s["t"].lower() for s in stm); hits = [w for w in p["absent_terms"] if re.search(r"\b" + re.escape(w) + r"\b", blob)]
    return dict(n=len(stm), verified=len(ok), uncited=sum(1 for s in stm if not s["c"]), types=types, recall=(sum(any(r in cited for r in t["refs"]) for t in must) / len(must)) if must else None,
                note_only_recall=(sum(any(r in cited for r in t["refs"]) for t in no) / len(no)) if no else None, absent_hits=hits, coverage=(sum(i["hit"] for i in cov) / len(cov)) if cov else None, kinds=kinds)
def agg(rows):
    m = lambda k: (round(st.mean(r[k] for r in rows if r[k] is not None), 3) if any(r[k] is not None for r in rows) else None); types = {}
    for r in rows:
        for k, v in r["types"].items(): types[k] = types.get(k, 0) + v
    n = sum(r["n"] for r in rows)
    kinds = {}
    for r in rows:
        for k, (h, t) in r["kinds"].items(): x = kinds.setdefault(k, [0, 0]); x[0] += h; x[1] += t
    return dict(kinds=kinds, patients=len(rows), statements=n, verified_rate=round(sum(r["verified"] for r in rows) / n, 3) if n else None, failure_types=types, must_include_recall=m("recall"), note_only_recall=m("note_only_recall"),
                coverage=m("coverage"), patients_with_hallucinated_term=sum(1 for r in rows if r["absent_hits"]), uncited_statements=sum(r["uncited"] for r in rows))
def main(a):
    arg = lambda k, d=None: a[a.index(k) + 1] if k in a else d
    global TKEY, MINSEV
    TKEY = "truth_v1" if arg("--truth") == "v1" else "truth"; MINSEV = float(arg("--min-severity")) if arg("--min-severity") else None
    P = llm.load_dataset(); split = arg("--split", "all"); ids = arg("--ids")
    if ids: P = [p for p in P if p["id"] in ids.split(",")]
    elif split != "all": P = [p for p in P if p["split"] == split]
    if arg("--origin"): P = [p for p in P if p["source"] == arg("--origin")]  # scenario or synthea
    if arg("--limit"): P = P[:int(arg("--limit"))]
    src = arg("--source", "both"); srcs = {"all": {"basic", "rule", "llm"}, "both": {"rule", "llm"}}.get(src, set(src.split(","))); delay = float(arg("--delay", 2)); out = {}; Path("data/eval").mkdir(parents=True, exist_ok=True)
    if "basic" in srcs: out["rule-based, basic (2 labs, no notes)"] = {p["id"]: score(p, p["summary_basic"][:-1]) for p in P}
    if "rule" in srcs: out["rule-based, smart (with note extractor)"] = {p["id"]: score(p, [s for s in p["summary"] if not s.get("seeded")]) for p in P}
    if "llm" in srcs:
        cfg = llm.config()
        if not cfg["ready"]: print(cfg["error"]); sys.exit(1)
        res = {}; label = None
        for i, p in enumerate(P):
            try:
                d = llm.summarize(p, force="--force" in a); label = f'{d["provider"]}:{d["model"]}' + (" (MOCK, not a real model)" if d.get("mock") else ""); res[p["id"]] = score(p, d["statements"])
                print(f'  {p["id"]}: {res[p["id"]]["verified"]}/{res[p["id"]]["n"]} verified' + (" (cached)" if d["cached"] else "")); 
                if not d["cached"] and i < len(P) - 1: time.sleep(delay)
            except llm.LLMError as e: print(f'  {p["id"]}: FAILED - {e}')
        if res: out[label] = res
    lines = [f"# Evaluation ({len(P)} patients, split={split})", "", "| Method | Patients | Statements | Verified | Must-include recall | Note-only recall | Key-finding coverage | Patients with an absent term | Failure types |", "|---|---|---|---|---|---|---|---|---|"]
    for name, rows in out.items():
        g = agg(list(rows.values())); f = lambda x: "n/a" if x is None else f"{x*100:.0f}%"
        lines.append(f'| {name} | {g["patients"]} | {g["statements"]} | {f(g["verified_rate"])} | {f(g["must_include_recall"])} | {f(g["note_only_recall"])} | {f(g["coverage"])} | {g["patients_with_hallucinated_term"]} | {g["failure_types"] or "none"} |')
    ks = sorted({k for rows in out.values() for r in rows.values() for k in r["kinds"]}); lines += ["", "Recall by fact type (facts found / facts in the answer key):", "", "| Method | " + " | ".join(ks) + " |", "|---|" + "---|" * len(ks)]
    for name, rows in out.items():
        g = agg(list(rows.values())); lines.append(f"| {name} | " + " | ".join(f'{g["kinds"][k][0]}/{g["kinds"][k][1]}' if k in g["kinds"] else "-" for k in ks) + " |")
    lines.insert(1, f"Answer key: {TKEY}" + (f", lab facts must be at least {MINSEV} of the reference-range width beyond the limit" if MINSEV is not None else "") + ".")
    txt = "\n".join(lines); print("\n" + txt)
    Path(f"data/eval/{arg('--out', 'latest')}.md").write_text(txt + "\n\nVerified = statements with no checker errors. Recall = share of must-include ground-truth facts cited by a verified statement.\n", encoding="utf-8")
    Path(f"data/eval/{arg('--out', 'latest')}.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
if __name__ == "__main__": main(sys.argv[1:])
