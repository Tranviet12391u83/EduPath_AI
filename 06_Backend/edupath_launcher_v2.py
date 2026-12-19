import sys
import json
import time
import socket
import subprocess
import urllib.request
import urllib.error
import webbrowser
from pathlib import Path
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler

ROOT = Path(r"D:\EduPath_AI")
PY = ROOT / ".venv" / "Scripts" / "python.exe"
FRONT = ROOT / "07_Frontend"
BACKEND = "http://127.0.0.1:8000"
FRONTEND = "http://127.0.0.1:5501"
JUPYTER = "http://127.0.0.1:8888"

def request(url, timeout=3):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, b""
    except Exception:
        return 0, b""

def port_busy(port):
    with socket.socket() as s:
        return s.connect_ex(("127.0.0.1", port)) == 0

def catalog_ok():
    status, body = request(BACKEND + "/api/eaut/programs")
    if status != 200:
        return False
    try:
        data = json.loads(body)
        programs = data.get("programs", [])
        return (
            data.get("total") == 20
            and len(programs) == 20
        )
    except Exception:
        return False

def frontend_ok():
    status, _ = request(FRONTEND + "/eaut.html")
    api_status, body = request(FRONTEND + "/api/eaut/programs")
    try:
        data = json.loads(body)
        return (
            status == 200
            and api_status == 200
            and data.get("total") == 20
            and len(data.get("programs", [])) == 20
        )
    except Exception:
        return False

class ProxyHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(FRONT), **kwargs)

    def do_GET(self):
        if self.path.startswith("/api/"):
            self.proxy_api()
        else:
            super().do_GET()

    def do_POST(self):
        if self.path.startswith("/api/"):
            self.proxy_api()
        else:
            self.send_error(405)

    def do_PUT(self):
        if self.path.startswith("/api/"):
            self.proxy_api()
        else:
            self.send_error(405)

    def do_PATCH(self):
        if self.path.startswith("/api/"):
            self.proxy_api()
        else:
            self.send_error(405)

    def do_DELETE(self):
        if self.path.startswith("/api/"):
            self.proxy_api()
        else:
            self.send_error(405)

    def proxy_api(self):
        import http.client

        length = int(self.headers.get("Content-Length", "0"))
        if length > 10 * 1024 * 1024:
            self.send_error(413)
            return

        body = self.rfile.read(length) if length else None
        headers = {}

        for key in ("Content-Type", "Authorization",
                    "X-Device-Token", "X-CSRF-Token"):
            if key in self.headers:
                headers[key] = self.headers[key]

        try:
            conn = http.client.HTTPConnection(
                "127.0.0.1", 8000, timeout=30
            )
            conn.request(
                self.command, self.path,
                body=body, headers=headers
            )
            response = conn.getresponse()
            data = response.read()

            self.send_response(response.status)
            excluded = {
                "transfer-encoding", "connection",
                "content-length", "server", "date"
            }
            for key, value in response.getheaders():
                if key.lower() not in excluded:
                    self.send_header(key, value)

            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            conn.close()
        except Exception as exc:
            self.send_error(502, str(exc))

def start_service(label, args, cwd):
    flags = getattr(subprocess, "CREATE_NEW_CONSOLE", 0)
    process = subprocess.Popen(
        [str(PY), *args],
        cwd=str(cwd),
        creationflags=flags
    )
    print(f"START: {label} PID={process.pid}", flush=True)
    return process

def wait_for(check, seconds=25):
    for _ in range(seconds):
        if check():
            return True
        time.sleep(1)
    return False

def main():
    print("====================================")
    print(" EDUPATH AI - UNIFIED LAUNCHER V2")
    print("====================================")

    if not PY.is_file():
        print("FAIL: Python missing")
        return 1

    # Backend
    print("\n[1/4] Backend")
    if catalog_ok():
        print("PASS: Backend 8000 - 20 programs")
    elif port_busy(8000):
        print("FAIL: Port 8000 occupied by incompatible backend")
        print("Do not terminate it automatically.")
        return 1
    else:
        start_service(
            "Backend",
            ["-m", "uvicorn", "06_Backend.main:app",
             "--app-dir", str(ROOT),
             "--host", "127.0.0.1",
             "--port", "8000"],
            ROOT
        )
        if not wait_for(catalog_ok):
            print("FAIL: Backend API unavailable")
            return 1
        print("PASS: Backend - 20 programs")

    # Frontend reverse proxy
    print("\n[2/4] Frontend")
    if frontend_ok():
        print("PASS: Frontend 5501 + API proxy")
    elif port_busy(5501):
        print("FAIL: Port 5501 occupied by old frontend")
        print("Close only the old Live Server / HTTP server")
        print("on port 5501, then run this BAT again.")
        return 1
    else:
        start_service(
            "Frontend Proxy",
            [str(Path(__file__).resolve()), "--proxy"],
            ROOT
        )
        if not wait_for(frontend_ok):
            print("FAIL: Frontend proxy unavailable")
            return 1
        print("PASS: Frontend + API proxy")

    # JupyterLab
    print("\n[3/4] JupyterLab")
    if port_busy(8888):
        print("PASS: Port 8888 already active")
    else:
        try:
            start_service(
                "JupyterLab",
                ["-m", "jupyter", "lab",
                 "--ip=127.0.0.1",
                 "--port=8888",
                 "--ServerApp.port_retries=0",
                 "--no-browser"],
                ROOT
            )
            if wait_for(lambda: port_busy(8888), 15):
                print("PASS: JupyterLab port 8888")
            else:
                print("WARN: JupyterLab not ready")
        except Exception as exc:
            print("WARN: JupyterLab:", exc)

    # Open browser
    print("\n[4/4] Opening dashboard")
    webbrowser.open(FRONTEND + "/eaut.html")

    try:
        result = subprocess.run(
            [str(PY), "-m", "jupyter", "server", "list", "--json"],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            timeout=8
        )
        for line in result.stdout.splitlines():
            try:
                server = json.loads(line)
                if server.get("port") != 8888:
                    continue
                token = server.get("token", "")
                url = JUPYTER + "/lab"
                if token:
                    url += "?token=" + token
                webbrowser.open(url)
                break
            except (ValueError, TypeError):
                pass
    except Exception:
        print("WARN: Could not open authenticated Jupyter URL")

    print("\n====================================")
    print(" PASS: EDUPATH AI READY")
    print(" Backend :", BACKEND)
    print(" Frontend:", FRONTEND + "/eaut.html")
    print(" Jupyter :", JUPYTER + "/lab")
    print("====================================")
    return 0

if __name__ == "__main__":
    if "--proxy" in sys.argv:
        server = ThreadingHTTPServer(
            ("127.0.0.1", 5501), ProxyHandler
        )
        print("Frontend proxy listening on 5501", flush=True)
        server.serve_forever()
    else:
        sys.exit(main())