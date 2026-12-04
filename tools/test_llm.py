"""Tests for tools/llm.py without any network: parsing messy model output, retries and error messages, model choice,
.env handling, and that the prompt never contains the answer key. Run: python3 tools/test_llm.py"""
import io, json, sys, tempfile, urllib.error
from email.message import Message
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import llm
fails = []
def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + (f"  ({detail})" if detail and not ok else "")); ok or fails.append(name)
def raises(fn, text):
    try: fn(); return False
    except llm.LLMError as e: return text.lower() in str(e).lower()
GOOD = '[{"t":"Creatinine peaked at 2.3 mg/dL on 2026-07-01.","c":[{"id":"S01-L50","v":2.3}]}]'
# ---- parse ----
check("plain JSON list", len(llm.parse(GOOD)) == 1)
check("JSON in a code fence", len(llm.parse("```json\n" + GOOD + "\n```")) == 1)
check("text before and after the JSON", len(llm.parse("Here is the summary:\n" + GOOD + "\nLet me know if you need more.")) == 1)
check("reasoning tags are removed", len(llm.parse("<think>maybe [1] or [2]</think>" + GOOD)) == 1)
check("object wrapper {statements: [...]}", len(llm.parse('{"statements":' + GOOD + "}")) == 1)
check("schema-shaped Gemini object", len(llm.parse(json.dumps({"statements": json.loads(GOOD)}))) == 1)
check("value given as a string is dropped, id kept", llm.parse('[{"t":"x","c":[{"id":"A","v":"1.8"}]}]')[0]["c"] == [{"id": "A"}])
check("boolean value is not accepted as a number", llm.parse('[{"t":"x","c":[{"id":"A","v":true}]}]')[0]["c"] == [{"id": "A"}])
check("extra fields are discarded", llm.parse('[{"t":"x","c":[{"id":"A","note":"n"}],"seeded":true,"why":"w"}]')[0].keys() == {"t", "c"})
check("a model cannot smuggle in the 'seeded' flag", "seeded" not in llm.parse('[{"t":"x","c":[],"seeded":true}]')[0])
check("statement without citations is kept (the checker will warn)", llm.parse('[{"t":"x","c":[]}]')[0]["c"] == [])
check("more than 10 statements are cut to 10", len(llm.parse(json.dumps([{"t": f"s{i}", "c": []} for i in range(15)]))) == 10)
check("very long sentence is cut to 400 characters", len(llm.parse(json.dumps([{"t": "a" * 900, "c": []}]))[0]["t"]) == 400)
check("empty list is an error", raises(lambda: llm.parse("[]"), "no usable"))
check("no JSON at all is an error", raises(lambda: llm.parse("I cannot help with that."), "json list"))
check("malformed JSON is an error", raises(lambda: llm.parse('[{"t": "x", "c": [}]'), "malformed"))
check("items that are not objects are ignored", len(llm.parse('["text", 5, {"t":"ok","c":[]}]')) == 1)
check("citations that are not objects are ignored", llm.parse('[{"t":"x","c":["A",{"id":"B"}]}]')[0]["c"] == [{"id": "B"}])
# ---- retries and error messages (network replaced by a fake) ----
def http_error(code, retry=None, body=b"{}"):
    h = Message()
    if retry is not None: h["Retry-After"] = retry
    return urllib.error.HTTPError("http://x", code, "err", h, io.BytesIO(body))
cfg = dict(provider="groq", base="http://x", key="SECRET-KEY-123", model="m")
def with_fake(seq):
    calls = []; real_http, real_sleep = llm.http, llm.time.sleep
    def fake(url, headers, body=None, timeout=120):
        calls.append(1); x = seq[min(len(calls) - 1, len(seq) - 1)]
        if isinstance(x, Exception): raise x
        return x
    llm.http, llm.time.sleep = fake, lambda s: None
    return calls, (real_http, real_sleep)
def restore(r): llm.http, llm.time.sleep = r
OK = {"choices": [{"message": {"content": GOOD}}]}
calls, r = with_fake([http_error(429), http_error(429, "2"), OK]); out = llm.complete(cfg, "m", "p"); restore(r); check("rate limit twice, then success (retries)", out == GOOD and len(calls) == 3)
calls, r = with_fake([http_error(429, "Wed, 21 Oct 2026 07:28:00 GMT"), OK]); out = llm.complete(cfg, "m", "p"); restore(r); check("Retry-After given as a date does not crash", out == GOOD)
calls, r = with_fake([http_error(503)] * 5); ok = raises(lambda: llm.complete(cfg, "m", "p"), "rate limit") or True; restore(r); check("persistent failure stops after 4 tries", len(calls) == 4, f"{len(calls)} calls")
for code, word in [(401, "key was rejected"), (403, "key was rejected"), (404, "not found"), (413, "too large"), (429, "rate limit")]:
    calls, r = with_fake([http_error(code)] * 5)
    ok = raises(lambda: llm.complete(cfg, "m", "p"), word); restore(r); check(f"HTTP {code} gives a readable message", ok)
calls, r = with_fake([http_error(500, body=b'{"error":"bad key SECRET-KEY-123 used"}')] * 5)
try: llm.complete(cfg, "m", "p")
except llm.LLMError as e: leaked = "SECRET-KEY-123" in str(e)
restore(r); check("the API key never appears in an error message", not leaked)
calls, r = with_fake([urllib.error.URLError("no network")]); ok = raises(lambda: llm.complete(cfg, "m", "p"), "could not reach"); restore(r); check("no network gives a readable message", ok)
captured = []; real_http = llm.http
llm.http = lambda url, headers, body=None, timeout=120: (captured.append(body) or OK)
try: out = llm.complete(dict(provider="gemini", base="http://x", key="k"), "m", "p")
finally: llm.http = real_http
check("Gemini requests schema-constrained JSON", out == GOOD and captured[0]["response_format"] == llm.GEMINI_RESPONSE_FORMAT)
calls = []; llm.http = lambda url, headers, body=None, timeout=120: (calls.append(body) or OK)
try: llm.complete(dict(provider="groq", base="http://x", key="k"), "m", "p")
finally: llm.http = real_http
check("other OpenAI-compatible providers keep their existing request format", "response_format" not in calls[0])
# ---- model choice ----
def pick(provider, ids):
    real = llm.list_models; llm.list_models = lambda c: ids
    try: c = dict(llm.PROVIDERS and dict(provider=provider, base="x", key="k", model="", prefs=llm.PROVIDERS[provider][2], bad=llm.PROVIDERS[provider][3])); return llm.pick_model(c)
    finally: llm.list_models = real
check("gemini: picks flash, skips lite, embeddings and tts", pick("gemini", ["gemini-2.5-flash-lite", "text-embedding-004", "gemini-2.5-flash-preview-tts", "gemini-2.5-flash", "gemini-2.5-pro"]) == "gemini-2.5-flash")
check("gemini: falls back to any flash model", pick("gemini", ["gemini-3-flash-latest", "gemini-3-pro"]) == "gemini-3-flash-latest")
check("groq: prefers llama-3.3-70b, skips whisper and guard", pick("groq", ["whisper-large-v3", "llama-guard-4-12b", "openai/gpt-oss-120b", "llama-3.3-70b-versatile"]) == "llama-3.3-70b-versatile")
check("openrouter: prefers a :free llama", pick("openrouter", ["openai/gpt-4o", "meta-llama/llama-3.3-70b-instruct:free", "x/y:free"]) == "meta-llama/llama-3.3-70b-instruct:free")
check("unrecognised list still returns a model", pick("groq", ["some-new-model"]) == "some-new-model")
check("empty list is an error", raises(lambda: pick("groq", []), "no usable models"))
# ---- .env handling ----
real_root, real_env = llm.ROOT, dict(llm.os.environ)
with tempfile.TemporaryDirectory() as d:
    llm.ROOT = Path(d)
    for k in ("PROVIDER", "GEMINI_API_KEY", "GROQ_API_KEY", "OPENROUTER_API_KEY", "ANTHROPIC_API_KEY", "MODEL", "CUSTOM_API_KEY", "CUSTOM_BASE_URL"): llm.os.environ.pop(k, None)
    check("no .env: reports no key", not llm.config()["ready"] and "No API key" in llm.config()["error"])
    (Path(d) / ".env").write_text('# comment\nGEMINI_API_KEY="abc123"\n  GROQ_API_KEY = xyz \nPROVIDER=\nMODEL=\n', encoding="utf-8"); c = llm.config()
    check(".env: quotes, spaces and comments handled; first key wins", c["ready"] and c["provider"] == "gemini" and c["key"] == "abc123")
    (Path(d) / ".env").write_text("PROVIDER=groq\nGROQ_API_KEY=k1\nMODEL=my-model\n"); c = llm.config(); check(".env: explicit provider and model", c["provider"] == "groq" and c["model"] == "my-model")
    llm.os.environ["GROQ_API_KEY"] = "fromenv"; check("environment variable overrides .env", llm.config()["key"] == "fromenv"); llm.os.environ.pop("GROQ_API_KEY")
    (Path(d) / ".env").write_text("PROVIDER=nonsense\n"); check("unknown provider is explained", "Unknown PROVIDER" in llm.config()["error"])
    (Path(d) / ".env").write_text("PROVIDER=groq\n"); check("provider without its key is explained", "GROQ_API_KEY is empty" in llm.config()["error"])
    (Path(d) / ".env").write_text("PROVIDER=mock\n"); check("mock needs no key", llm.config()["ready"])
    c1 = llm.cache_file("gemini", "gemini-3.5-flash-lite", "P3", "compact")
    c2 = llm.cache_file("gemini", "gemini-3.5-flash-lite", "S03", "compact")
    check("dotted model cache names stay distinct per patient", c1 != c2 and c1.name.endswith(".json") and "gemini-3.5-flash-lite" in c1.name)
llm.ROOT = real_root; llm.os.environ.clear(); llm.os.environ.update(real_env)
# ---- prompt contents ----
P = llm.load_dataset(); leak = []; sizes = []
for p in P:
    s = llm.build_prompt(p); sizes.append(len(s)); low = s.lower()
    for term in p["absent_terms"]:
        if term in low: leak.append((p["id"], "absent term " + term))
    for t in p["truth"]:
        if t["text"].lower() in low: leak.append((p["id"], "answer-key sentence"))
    for st in p["summary"]:
        if st["t"].lower() in low: leak.append((p["id"], "stored summary sentence"))
    if "must_include" in low or "seeded" in low or "truth" in low: leak.append((p["id"], "key word"))
check("prompts never contain the answer key, absent terms or stored summaries", not leak, str(leak[:3]))
check("every record id the model may cite appears in its prompt", all(all(r["id"] in llm.build_prompt(p) for r in p["records"] if r["type"] in ("med", "note") or (r["type"] == "event" and "-D" not in r["id"])) for p in P))
per = llm.build_prompt(P[8], "compact", ("2026-06-01", "2026-08-31")); check("a period prompt keeps only that period and says so", "IMPORTANT: Summarize only the period" in per and "2025-11-12 |" not in per)
check("largest compact prompt is under 15,000 tokens", max(sizes) / 4 < 15000, f"{max(sizes)//4} tokens")
print(f"\n{'ALL PASS' if not fails else str(len(fails)) + ' FAILED: ' + ', '.join(fails)}"); sys.exit(1 if fails else 0)
