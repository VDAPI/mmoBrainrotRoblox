"""Receives tools/anim/meshdump/dump.luau's posts from Studio on this computer and writes one zip.
python recv.py OUT_DIR   -> OUT_DIR/potwory-siatki.zip once DONE.txt arrives, then exits."""
import base64, http.server, os, sys, urllib.parse, zipfile

out = sys.argv[1]
os.makedirs(out, exist_ok=True)
parts, files = {}, {}


class H(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        u = urllib.parse.urlparse(self.path)
        name = os.path.basename(urllib.parse.unquote(u.path))
        q = urllib.parse.parse_qs(u.query)
        i, n = int(q["part"][0]), int(q["of"][0])
        got = parts.setdefault(name, {})
        got[i] = self.rfile.read(int(self.headers["Content-Length"]))
        self.send_response(200)
        self.send_header("Content-Length", "0")
        self.end_headers()
        if len(got) == n:
            data = b"".join(got[k] for k in sorted(got))
            if name.endswith(".rgb64"):
                name, data = name[:-2], base64.b64decode(data)
            files[name] = data
            print(name, len(data), flush=True)
            if name == "DONE.txt":
                with zipfile.ZipFile(os.path.join(out, "potwory-siatki.zip"), "w", zipfile.ZIP_DEFLATED) as z:
                    for k, v in files.items():
                        z.writestr(k, v)
                print(data.decode(), "\nZIP READY", flush=True)
                self.server.stop = True

    def log_message(self, *a):
        pass


s = http.server.HTTPServer(("127.0.0.1", 8765), H)
s.stop = False
while not s.stop:
    s.handle_request()
