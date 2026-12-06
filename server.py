"""Local/server-hosted app and LLM proxy (Python standard library only).
Local: python server.py. Hosting: set HOST=0.0.0.0 and PORT (provided by host).
"""
import datetime, hmac, json, mimetypes, os, re, sys, threading, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent / "tools"))
import llm

ROOT = llm.ROOT
OK_EXT = {".html", ".js", ".css", ".json", ".txt", ".md", ".svg", ".ico"}
LOCK = threading.Lock()
COUNTS = {"day": "", "n": 0}
MAX_BODY = 10000

def hosted(): return os.environ.get("PTX_REQUIRE_DEMO_CODE", "").lower() in ("1", "true", "yes")
def demo_code(): return os.environ.get("PTX_DEMO_CODE", "")
def daily_limit():
    try: return max(1, min(100, int(os.environ.get("PTX_LLM_DAILY_LIMIT", "25"))))
    except ValueError: return 25

class H(BaseHTTPRequestHandler):
    server_version = "ptx"
    def log_message(self, fmt, *a): pass
    def send(self, code, body, ctype="application/json", extra=()):
        b = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code); self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(len(b)))
        self.send_header("Cache-Control", "no-store"); self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        for k, v in extra: self.send_header(k, str(v))
        self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path == "/api/status":
            c = llm.config(); required = hosted()
            access_ok = not required or bool(demo_code())
            error = c.get("error", "") if c["ready"] else "LLM provider is not configured."
            if required and not access_ok: error = "Hosted demo access is not configured."
            return self.send(200, dict(ready=c["ready"] and access_ok, provider=c.get("provider", ""), model=c.get("model") or "auto", error=error, requires_demo_code=required))
        rel = "index.html" if path == "/" else path.lstrip("/"); f = (ROOT / rel).resolve(); parts = Path(rel).parts
        if not parts or ROOT not in f.parents or any(x.startswith(".") for x in parts) or parts[0] == "tools" or f.name == "server.py" or f.suffix not in OK_EXT or not f.is_file(): return self.send(404, {"error": "not found"})
        self.send(200, f.read_bytes(), (mimetypes.guess_type(str(f))[0] or "text/plain") + ("; charset=utf-8" if f.suffix in (".html", ".js", ".css", ".json", ".txt", ".md") else ""))
    def do_POST(self):
        if self.path != "/api/summarize": return self.send(404, {"error": "not found"})
        if hosted():
            secret = demo_code()
            if not secret: return self.send(503, {"error": "Hosted demo access is not configured."})
            supplied = self.headers.get("X-PTX-Demo-Code", "")
            if not hmac.compare_digest(supplied, secret): return self.send(403, {"error": "A valid hosted demo code is required."})
        try:
            raw_n = self.headers.get("Content-Length")
            if raw_n is None or not raw_n.isdigit(): return self.send(400, {"error": "invalid content length"})
            n = int(raw_n)
            if n > MAX_BODY: return self.send(413, {"error": "request too large"})
            try: req = json.loads(self.rfile.read(n))
            except (ValueError, UnicodeDecodeError): return self.send(400, {"error": "request was not valid JSON"})
            if not isinstance(req, dict): return self.send(400, {"error": "request must be a JSON object"})
            if "force" in req and not isinstance(req["force"], bool): return self.send(400, {"error": "force must be boolean"})
            p = next((x for x in llm.load_dataset() if x["id"] == req.get("patient_id")), None)
            if not p: return self.send(400, {"error": "unknown patient"})
            st, en = req.get("start"), req.get("end"); rng = None
            if st is not None or en is not None:
                try:
                    if not isinstance(st, str) or not isinstance(en, str) or datetime.date.fromisoformat(st).isoformat() != st or datetime.date.fromisoformat(en).isoformat() != en or st > en: raise ValueError()
                except ValueError: return self.send(400, {"error": "bad period"})
                rng = (st, en)
            with LOCK:
                if hosted():
                    day = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
                    if COUNTS["day"] != day: COUNTS.update(day=day, n=0)
                    if COUNTS["n"] >= daily_limit():
                        remain = (datetime.datetime.combine(datetime.date.fromisoformat(day) + datetime.timedelta(days=1), datetime.time(), datetime.timezone.utc) - datetime.datetime.now(datetime.timezone.utc)).total_seconds()
                        return self.send(429, {"error": "Hosted demo daily request limit reached. Try again tomorrow."}, extra=(("Retry-After", max(1, int(remain))),))
                # Count each authorized attempt, including provider failures, so
                # retries cannot bypass the demo quota.
                if hosted(): COUNTS["n"] += 1
                d = llm.summarize(p, force=req.get("force", False), rng=rng)
            self.send(200, d)
        except llm.LLMError as e: self.send(502, {"error": str(e)})
        except Exception as e: self.send(500, {"error": f"Server problem: {type(e).__name__}"})

if __name__ == "__main__":
    port = int(os.environ.get("PORT", sys.argv[sys.argv.index("--port") + 1] if "--port" in sys.argv else "8000"))
    host = os.environ.get("HOST", "127.0.0.1"); c = llm.config()
    print(f"Listening on {host}:{port}"); print("LLM:", f"{c['provider']} (ready)" if c["ready"] else c["error"])
    if "--no-browser" not in sys.argv and host in ("127.0.0.1", "localhost"): threading.Timer(.6, lambda: webbrowser.open(f"http://127.0.0.1:{port}")).start()
    try: ThreadingHTTPServer((host, port), H).serve_forever()
    except KeyboardInterrupt: print("\nStopped.")
