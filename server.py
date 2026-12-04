"""Local server: serves the page and keeps your API key out of the browser.
Run:  python3 server.py      then open http://127.0.0.1:8000
Standard library only. Listens on this computer only."""
import json, mimetypes, sys, threading, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent / "tools"))
import llm
ROOT = llm.ROOT; OK_EXT = {".html", ".js", ".css", ".json", ".txt", ".md", ".svg", ".ico"}; LOCK = threading.Lock()
class H(BaseHTTPRequestHandler):
    server_version = "ptx"
    def log_message(self, fmt, *a): pass
    def send(self, code, body, ctype="application/json"):
        b = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code); self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(len(b))); self.send_header("Cache-Control", "no-store"); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        path = self.path.split("?")[0]
        if path == "/api/status":
            c = llm.config(); return self.send(200, dict(ready=c["ready"], provider=c.get("provider", ""), model=c.get("model") or "auto", error=c.get("error", "")))
        rel = "index.html" if path == "/" else path.lstrip("/"); f = (ROOT / rel).resolve()
        parts = Path(rel).parts  # never serve dotfiles (.env), the tools folder, the server, or anything outside the project
        if ROOT not in f.parents or any(x.startswith(".") for x in parts) or parts[0] in ("tools",) or f.name == "server.py" or f.suffix not in OK_EXT or not f.is_file(): return self.send(404, {"error": "not found"})
        self.send(200, f.read_bytes(), (mimetypes.guess_type(str(f))[0] or "text/plain") + ("; charset=utf-8" if f.suffix in (".html", ".js", ".css", ".json", ".txt", ".md") else ""))
    def do_POST(self):
        if self.path != "/api/summarize": return self.send(404, {"error": "not found"})
        try:
            n = int(self.headers.get("Content-Length", 0))
            if n > 10000: return self.send(400, {"error": "request too large"})
            try: req = json.loads(self.rfile.read(n) or b"{}")
            except ValueError: return self.send(400, {"error": "request was not valid JSON"})
            if not isinstance(req, dict): return self.send(400, {"error": "request must be a JSON object"})
            p = next((x for x in llm.load_dataset() if x["id"] == req.get("patient_id")), None)
            if not p: return self.send(400, {"error": "unknown patient"})
            import re
            st, en = req.get("start"), req.get("end"); rng = None
            if st or en:
                if not (isinstance(st, str) and isinstance(en, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", st) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", en) and st <= en): return self.send(400, {"error": "bad period"})
                rng = (st, en)
            with LOCK: d = llm.summarize(p, force=bool(req.get("force")), rng=rng)  # one call at a time keeps free-tier limits safe
            self.send(200, d)
        except llm.LLMError as e: self.send(502, {"error": str(e)})
        except Exception as e: self.send(500, {"error": f"Server problem: {type(e).__name__}"})
if __name__ == "__main__":
    port = int(sys.argv[sys.argv.index("--port") + 1]) if "--port" in sys.argv else 8000; c = llm.config()
    print(f"Open http://127.0.0.1:{port}"); print("LLM:", f"{c['provider']} (ready)" if c["ready"] else c["error"])
    if "--no-browser" not in sys.argv: threading.Timer(.6, lambda: webbrowser.open(f"http://127.0.0.1:{port}")).start()
    try: ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
    except KeyboardInterrupt: print("\nStopped.")
