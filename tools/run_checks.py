"""Runs every automated check and prints PASS / FAIL / SKIP. Run from the project folder: python3 tools/run_checks.py"""
import json, shutil, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; PY = sys.executable
def run(args, **kw): return subprocess.run([PY, *args], cwd=ROOT, capture_output=True, text=True, **kw)
def have(mod): return subprocess.run([PY, "-c", f"import {mod}"], capture_output=True).returncode == 0
rows = []
def step(name, fn):
    try: ok, note = fn()
    except Exception as e: ok, note = False, f"{type(e).__name__}: {e}"
    rows.append((name, "SKIP" if ok is None else "PASS" if ok else "FAIL", note)); print(f"{rows[-1][1]:5s} {name}  {note}", flush=True)
def validator(): r = run(["tools/validate_dataset.py", "data/dataset_v2.js"]); return r.returncode == 0, r.stdout.strip().splitlines()[0]
def rules(): r = run(["tools/test_rulesum.py"]); return r.returncode == 0, r.stdout.strip().splitlines()[-2] if r.returncode == 0 else r.stdout[-200:]
def llmtests(): r = run(["tools/test_llm.py"]); return r.returncode == 0, r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr[-150:]
def bench():
    args = ["tools/benchmark_checker.py", "--versions", "2", "--out", "checks_bench", "--check"] + (["--parity"] if have("playwright") else []); r = run(args); out = r.stdout.strip().splitlines()
    return r.returncode == 0, " | ".join(l for l in out if l.startswith(("BENCHMARK", "PARITY"))) or r.stderr[-150:]
def bn():
    if not (have("numpy") and shutil.which("node")): return None, "needs numpy and Node"
    r = run(["tools/check_bn.py"]); return r.returncode == 0, r.stdout.strip().splitlines()[-2]
def evalcheck():
    r = run(["tools/run_eval.py", "--source", "basic,rule", "--out", "checks"]); d = json.loads((ROOT / "data/eval/checks.json").read_text()); rate = []
    for rows_ in d.values():
        n = sum(x["n"] for x in rows_.values()); rate.append(sum(x["verified"] for x in rows_.values()) / n)
    return r.returncode == 0 and all(x == 1 for x in rate), "every rule-based statement passes the checker" if all(x == 1 for x in rate) else f"verified rates {rate}"
def ui():
    if not have("playwright"): return None, "needs: pip install playwright; playwright install chromium"
    r = run(["tools/ui_checks.py"]); fails = [l for l in r.stdout.splitlines() if l.startswith("FAIL")]; return r.returncode == 0, (r.stdout.strip().splitlines()[-1] if r.returncode == 0 else (fails[0] if fails else r.stderr.strip().splitlines()[-1][:160]))
for n, f in [("dataset validator", validator), ("rule-based summarizer and note extractor tests", rules), ("LLM module tests (parsing, retries, errors, model choice, prompt leakage)", llmtests), ("belief network engine vs brute force", bn), ("claim checker benchmark (error injection, false alarms, page parity)", bench), ("rule-based statements all verified", evalcheck), ("browser checks", ui)]: step(n, f)
print(f"\n{sum(r[1]=='PASS' for r in rows)} passed, {sum(r[1]=='FAIL' for r in rows)} failed, {sum(r[1]=='SKIP' for r in rows)} skipped"); sys.exit(1 if any(r[1] == "FAIL" for r in rows) else 0)
