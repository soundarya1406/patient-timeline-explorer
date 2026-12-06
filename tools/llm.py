"""LLM summaries of a patient chart. Standard library only.
Setup: copy .env.example to .env and paste ONE API key. Then run:  python3 server.py
Other commands:  python3 tools/llm.py --check | --list-models | --prompt S01"""
import hashlib, json, os, re, sys, time, urllib.request, urllib.error
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
PROVIDERS = {  # base url, key variable, model preferences (substrings, first match wins), words that disqualify a model id
    "gemini": ("https://generativelanguage.googleapis.com/v1beta/openai", "GEMINI_API_KEY", ["gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-3-flash", "gemini-2.5-flash", "flash"], ["image", "tts", "embed", "audio", "live", "vision", "robotics", "thinking"]),
    "groq": ("https://api.groq.com/openai/v1", "GROQ_API_KEY", ["llama-3.3-70b", "gpt-oss-120b", "qwen3-32b", "llama-4", "llama-3.1-8b"], ["guard", "whisper", "tts", "playai", "distil", "compound", "allam"]),
    "openrouter": ("https://openrouter.ai/api/v1", "OPENROUTER_API_KEY", ["llama-3.3-70b-instruct:free", "gpt-oss-120b:free", "qwen3", "gemma", ":free"], ["vision", "image", "embed"]),
    "anthropic": ("https://api.anthropic.com/v1", "ANTHROPIC_API_KEY", ["claude-haiku-5-5"], []),
    "custom": (None, "CUSTOM_API_KEY", [], []), "mock": (None, None, [], [])}
VITALS = {"Systolic blood pressure", "Diastolic blood pressure", "Heart rate", "Body weight"}
def env(name, default=""):
    if name in os.environ: return os.environ[name].strip()
    f = ROOT / ".env"
    if f.exists():
        for line in f.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                if k.strip() == name: return v.strip().strip('"').strip("'")
    return default
def config():
    prov = env("PROVIDER").lower()
    if not prov:  # use whichever key is present
        prov = next((p for p in ("gemini", "groq", "openrouter", "anthropic") if env(PROVIDERS[p][1])), "")
    if not prov: return dict(provider="", ready=False, error="No API key found. Copy .env.example to .env, paste one key, save, and restart the server.")
    if prov not in PROVIDERS: return dict(provider=prov, ready=False, error=f"Unknown PROVIDER '{prov}'. Use one of: {', '.join(PROVIDERS)}.")
    base, keyvar, prefs, bad = PROVIDERS[prov]
    if prov == "custom": base = env("CUSTOM_BASE_URL")
    # Hosted deployments can use one provider-neutral secret name. Local .env
    # provider-specific keys continue to take precedence.
    key = (env(keyvar) or env("PTX_API_KEY")) if keyvar else ""
    if keyvar and not key: return dict(provider=prov, ready=False, error=f"PROVIDER is {prov} but no {keyvar} or PTX_API_KEY is configured.")
    if prov == "custom" and not base: return dict(provider=prov, ready=False, error="PROVIDER=custom needs CUSTOM_BASE_URL in .env.")
    return dict(provider=prov, ready=True, base=base, key=key, model=env("MODEL") or ("mock-model" if prov == "mock" else ""), prefs=prefs, bad=bad)
def http(url, headers, body=None, timeout=120):
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body is not None else None, headers=dict({"Content-Type": "application/json", "User-Agent": "ptx/1.0"}, **headers), method="POST" if body is not None else "GET")
    with urllib.request.urlopen(req, timeout=timeout) as r: return json.loads(r.read().decode("utf-8"))
def auth(cfg): return {"x-api-key": cfg["key"], "anthropic-version": "2023-06-01"} if cfg["provider"] == "anthropic" else {"Authorization": "Bearer " + cfg["key"]}
class LLMError(Exception): pass
def explain(e, cfg):
    if isinstance(e, urllib.error.HTTPError):
        code = e.code; detail = ""
        try: detail = e.read().decode("utf-8", "ignore")[:200].replace(cfg.get("key", "~~~"), "***")
        except Exception: pass
        if code in (401, 403): return f"The {cfg['provider']} API key was rejected ({code}). Check the key in .env."
        if code == 404:
            hint = "Remove MODEL from .env to auto-pick one, or run: python3 tools/llm.py --list-models"
            # Keep the provider's explanation: a 404 can also mean the key or
            # endpoint cannot use the requested model, even when it is listable.
            return f"Model '{cfg.get('model')}' was not found at {cfg['provider']}. {detail or hint}"
        if code == 413: return "The chart was too large for this provider's free tier. Try PROVIDER=gemini (much larger limit) or CHART_MODE=compact."
        if code == 429: return "Rate limit reached on the free tier. Wait a minute and try again, or use another provider."
        return f"{cfg['provider']} returned HTTP {code}. {detail}"
    return f"Could not reach {cfg['provider']}: {e}"
def list_models(cfg):
    if cfg["provider"] in ("mock",): return ["mock-model"]
    if cfg["provider"] == "anthropic": d = http(cfg["base"] + "/models", auth(cfg)); return [m["id"] for m in d.get("data", [])]
    d = http(cfg["base"] + "/models", auth(cfg)); return [m["id"].replace("models/", "") for m in d.get("data", d.get("models", []))]
def pick_model(cfg):
    if cfg["model"]: return cfg["model"]
    if cfg["provider"] == "anthropic": return cfg["prefs"][0]
    try: ids = [m for m in list_models(cfg) if not any(b in m.lower() for b in cfg["bad"])]
    except (urllib.error.URLError, TimeoutError, OSError) as e: raise LLMError(explain(e, cfg))
    for pref in cfg["prefs"]:
        hit = [m for m in ids if pref in m.lower()]
        if hit: return sorted(hit, key=len)[0]
    if ids: return ids[0]
    raise LLMError("The provider returned no usable models. Set MODEL in .env.")
# ---------- prompt ----------
def keep_ids(rows):  # compact mode: first, last 3, and every out-of-range result
    out_ = {r["id"] for r in rows if isinstance(r.get("lo"), (int, float)) and isinstance(r.get("hi"), (int, float)) and (r["value"] < r["lo"] or r["value"] > r["hi"])}
    return out_ | {rows[0]["id"]} | {r["id"] for r in rows[-3:]}
def in_period(r, rng):
    a, b = rng
    if r["type"] == "event" and "-D" in r["id"]: return True  # background conditions always stay
    if r["type"] == "med": return r["date"] <= b and (r.get("end") or "9999-12-31") >= a
    return a <= r["date"] <= b
def chart_text(p, mode="compact", rng=None):
    R = [r for r in p["records"] if not rng or in_period(r, rng)]; sx = {"F": "female", "M": "male"}.get(p.get("sex"), ""); L = [f'PATIENT: {p.get("age", "adult")}-year-old {sx}. Allergies: {", ".join(p.get("allergies") or []) or "none recorded"}.']
    L.append("CONDITIONS: " + ("; ".join(r["name"].replace("Condition: ", "") for r in R if r["type"] == "event" and "-D" in r["id"]) or "none recorded"))
    L.append("MEDICATIONS (id | drug and dose | start | stop):"); L += [f'{r["id"]} | {r["name"]} {r["dose"]} | {r["date"]} | {r.get("end") or "ongoing"}' for r in R if r["type"] == "med"]
    L.append("ENCOUNTERS (id | date | type | reason):"); L += [f'{r["id"]} | {r["date"]} | {r["name"]} | {r.get("note", "")}' for r in sorted((r for r in R if r["type"] == "event" and "-D" not in r["id"]), key=lambda r: r["date"])]
    L.append("RESULTS (id | date | test | value unit | reference range):")
    for n in dict.fromkeys(r["name"] for r in R if r["type"] == "lab"):
        rows = sorted((r for r in R if r["type"] == "lab" and r["name"] == n), key=lambda r: r["date"]); keep = None
        if mode == "compact" and len(rows) > 8:
            keep = keep_ids(rows)
            if n in VITALS: vs = sorted(rows, key=lambda r: r["value"]); keep = {r["id"] for r in rows[-3:]} | {vs[0]["id"], vs[-1]["id"]}
        for r in rows:
            if keep is None or r["id"] in keep:
                rng = f'{r["lo"]}-{r["hi"]}' if isinstance(r.get("lo"), (int, float)) and isinstance(r.get("hi"), (int, float)) else "none"
                L.append(f'{r["id"]} | {r["date"]} | {n} | {r["value"]} {r["unit"]} | {rng}')
    L.append("DOCTOR NOTES (id | date | type | author | text):"); L += [f'{r["id"]} | {r["date"]} | {r["name"]} | {r["author"]} | {r["text"]}' for r in sorted((r for r in R if r["type"] == "note"), key=lambda r: r["date"])]
    return "\n".join(L)
RULES = """You are helping clinicians review a SYNTHETIC patient chart (research prototype). Summarize ONLY what is stated in the CHART below.
Rules:
1. Use only facts written in the chart. Do not add diagnoses, causes, risks, advice, or anything from general medical knowledge.
2. Each statement is one short factual sentence and cites the chart rows it relies on, by id.
3. Copy numbers, dates and drug names exactly as written in the cited rows. When a statement quotes a lab or vital value, put that value in "v" next to the id.
4. A doctor's note may contain facts that are not in the other rows. You may state them and cite the note id.
5. If something is not in the chart, leave it out. Do not guess.
6. Cover what matters most: out-of-range or changing results (peak, lowest, latest), medication starts and stops, emergency visits or admissions, and facts found only in notes. Write 5 to 8 statements.
Return only an object with a "statements" array. Each statement has "t" (one short sentence) and "c" (citations with an "id" and optional numeric "v").
"""
def build_prompt(p, mode="compact", rng=None):
    extra = f"\nIMPORTANT: Summarize only the period {rng[0]} to {rng[1]}. The chart below has been limited to that period.\n" if rng else ""
    return RULES + extra + "\nCHART:\n" + chart_text(p, mode, rng)
# ---------- calling ----------
GEMINI_RESPONSE_FORMAT = {
    "type": "json_schema",
    "json_schema": {
        "name": "patient_chart_summary",
        "strict": True,
        "schema": {
            "type": "object",
            "properties": {
                "statements": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "t": {"type": "string"},
                            "c": {
                                "type": "array",
                                "items": {
                                    "type": "object",
                                    "properties": {
                                        "id": {"type": "string"},
                                        "v": {"type": ["number", "null"]},
                                    },
                                    "required": ["id", "v"],
                                    "additionalProperties": False,
                                },
                            },
                        },
                        "required": ["t", "c"],
                        "additionalProperties": False,
                    },
                }
            },
            "required": ["statements"],
            "additionalProperties": False,
        },
    },
}
def complete(cfg, model, prompt):
    for attempt in range(4):
        try:
            if cfg["provider"] == "anthropic":
                d = http(cfg["base"] + "/messages", auth(cfg), {"model": model, "max_tokens": 1800, "temperature": 0, "messages": [{"role": "user", "content": prompt}]}); return d["content"][0]["text"]
            body = {"model": model, "temperature": 0, "max_tokens": 1800, "messages": [{"role": "user", "content": prompt}]}
            if cfg["provider"] == "gemini": body["response_format"] = GEMINI_RESPONSE_FORMAT
            d = http(cfg["base"] + "/chat/completions", auth(cfg), body); return d["choices"][0]["message"]["content"] or ""
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503) and attempt < 3: time.sleep(retry_after(e, attempt)); continue
            raise LLMError(explain(e, dict(cfg, model=model)))
        except (urllib.error.URLError, TimeoutError, OSError) as e: raise LLMError(explain(e, cfg))
def retry_after(e, attempt):  # Retry-After can be seconds or a date; fall back to exponential backoff, never wait more than a minute
    try: return min(60.0, max(0.0, float(e.headers.get("Retry-After"))))
    except (TypeError, ValueError): return float(2 ** (attempt + 2))
def parse(text):
    t = re.sub(r"<think>.*?</think>", "", text, flags=re.S).strip(); t = re.sub(r"^```(?:json)?|```$", "", t.strip(), flags=re.M).strip()
    try:
        raw = json.loads(t)
        if isinstance(raw, dict): raw = raw.get("statements")
    except json.JSONDecodeError:
        i, j = t.find("["), t.rfind("]")
        if i < 0 or j < i: raise LLMError("The model did not return a JSON list. Try again, or choose a different model.")
        try: raw = json.loads(t[i:j + 1])
        except json.JSONDecodeError: raise LLMError("The model returned malformed JSON. Try again, or choose a different model.")
    if not isinstance(raw, list): raise LLMError("The model did not return a JSON list. Try again, or choose a different model.")
    out = []
    for s in raw[:10]:
        if isinstance(s, dict) and isinstance(s.get("t"), str) and isinstance(s.get("c", []), list):
            c = [{k: x[k] for k in ("id", "v") if k in x and (k == "id" and isinstance(x[k], str) or k == "v" and isinstance(x[k], (int, float)) and not isinstance(x[k], bool))} for x in s["c"] if isinstance(x, dict) and isinstance(x.get("id"), str)]
            out.append({"t": s["t"].strip()[:400], "c": c})
    if not out: raise LLMError("The model returned no usable statements.")
    return out
def mock_statements(p, rng=None):  # no API call: plumbing test. Mostly true, plus one wrong value and one invented drug, so the checker has something to catch.
    by = {r["id"]: r for r in p["records"]}; out = []
    for t in [t for t in p["truth"] if t["must_include"] and (not rng or all(i in by and in_period(by[i], rng) for i in t["refs"]))][:5]:
        c = [dict(id=i, **({"v": by[i]["value"]} if by[i]["type"] == "lab" else {})) for i in t["refs"] if i in by]
        out.append({"t": t["text"] + ".", "c": c})
    cr = sorted((r for r in p["records"] if r["name"] == "Creatinine" and (not rng or in_period(r, rng))), key=lambda r: r["date"])
    if cr: out.append({"t": f'The latest creatinine was {cr[-1]["value"] + 0.4:.1f} mg/dL.', "c": [{"id": cr[-1]["id"], "v": round(cr[-1]["value"] + 0.4, 1)}]})
    md = next((r for r in p["records"] if r["type"] == "med" and (not rng or in_period(r, rng))), None)
    if md: out.append({"t": f'Naproxen was started on {md["date"]}.', "c": [{"id": md["id"]}]})
    return out
def cache_file(provider, model, patient_id, mode, rkey=""):
    name = re.sub(r"[^A-Za-z0-9._-]+", "_", f"{provider}__{model}__{patient_id}__{mode}__{rkey}")
    # Append the extension as text: Path.with_suffix() treats the first dot
    # in a dotted model id as the extension and makes patients collide.
    return ROOT / "data" / "llm_cache" / f"{name}.json"
def summarize(p, force=False, mode=None, rng=None):
    cfg = config()
    if not cfg["ready"]: raise LLMError(cfg["error"])
    mode = mode or env("CHART_MODE", "compact"); prompt = build_prompt(p, mode, rng); rkey = f"{rng[0]}_{rng[1]}" if rng else ""; sha = hashlib.sha1(prompt.encode()).hexdigest()[:10]
    model = "mock-model" if cfg["provider"] == "mock" else pick_model(cfg)
    f = cache_file(cfg["provider"], model, p["id"], mode, rkey)
    if f.exists() and not force:
        d = json.loads(f.read_text(encoding="utf-8"))
        if d.get("prompt_sha") == sha: return dict(d, cached=True)
    t0 = time.time(); stm = mock_statements(p, rng) if cfg["provider"] == "mock" else parse(complete(cfg, model, prompt))
    d = dict(statements=stm, provider=cfg["provider"], model=model, mode=mode, prompt_chars=len(prompt), seconds=round(time.time() - t0, 1), prompt_sha=sha, patient_id=p["id"], range=rkey, mock=cfg["provider"] == "mock")
    f.parent.mkdir(parents=True, exist_ok=True); f.write_text(json.dumps(d, indent=1), encoding="utf-8"); return dict(d, cached=False)
def load_dataset():
    return json.loads((ROOT / "data" / "dataset_v2.json").read_text(encoding="utf-8"))
if __name__ == "__main__":
    a = sys.argv[1:]; cfg = config()
    if "--prompt" in a: p = next(x for x in load_dataset() if x["id"] == a[a.index("--prompt") + 1]); s = build_prompt(p); print(s); print(f"\n[{len(s)} characters, roughly {len(s)//4} tokens]"); sys.exit()
    if not cfg["ready"]: print(cfg["error"]); sys.exit(1)
    try:
        if "--list-models" in a:
            try: print("\n".join(list_models(cfg)))
            except (urllib.error.URLError, TimeoutError, OSError) as e: raise LLMError(explain(e, cfg))
        else:
            m = pick_model(cfg); print(f"provider: {cfg['provider']}\nmodel: {m}"); r = complete(cfg, m, 'Reply with only this JSON: [{"t":"ok","c":[]}]') if cfg["provider"] != "mock" else "ok"; print("reply:", r.strip()[:80]); print("Key works.")
    except LLMError as e: print("Problem:", e); sys.exit(1)
