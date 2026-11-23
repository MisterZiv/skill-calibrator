#!/usr/bin/env python3
"""Serve a pass's review page from this computer and save every tap to marks.json in the pass folder.

For people who do not publish the page as a Claude artifact. Nothing leaves the machine.

Usage:
  python3 serve_review.py PASS_DIR [--port 8787] [--lan]

By default the page is reachable only from this computer. --lan also makes it reachable from
other devices on the same network (a phone on the same Wi-Fi). The address contains a random
key; anyone on that network who has the full address can read the page and change the marks,
so use --lan only on a network you trust, and stop the server (Ctrl-C) when the review is done.
"""
import argparse
import json
import os
import secrets
import socket
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

MAX_BODY = 256 * 1024


def lan_address():
    """This computer's address on the local network. Sends nothing."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    except OSError:
        return None
    finally:
        s.close()


def make_handler(pass_dir, key, ids, pass_id):
    page, marks = pass_dir / "page.html", pass_dir / "marks.json"

    class Handler(BaseHTTPRequestHandler):
        server_version = "skill-calibrator-review"

        def log_message(self, *args):
            pass

        def send(self, code, body, kind):
            data = body if isinstance(body, bytes) else body.encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Content-Security-Policy",
                             "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; "
                             "connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
            self.end_headers()
            self.wfile.write(data)

        def route(self):
            parts = self.path.split("?", 1)[0].strip("/").split("/")
            if not parts or not secrets.compare_digest(parts[0], key):
                return None
            return "/".join(parts[1:])

        def do_GET(self):
            route = self.route()
            if route == "":
                if not self.path.split("?", 1)[0].endswith("/"):
                    self.send_response(301)
                    self.send_header("Location", f"/{key}/")
                    self.end_headers()
                    return
                self.send(200, page.read_bytes(), "text/html; charset=utf-8")
            elif route == "marks":
                self.send(200, marks.read_bytes() if marks.exists() else b"{}", "application/json")
            else:
                self.send(404, "Not found", "text/plain; charset=utf-8")

        def do_POST(self):
            if self.route() != "marks":
                return self.send(404, "Not found", "text/plain; charset=utf-8")
            try:
                length = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                length = -1
            if length <= 0 or length > MAX_BODY:
                return self.send(413, '{"error":"too large"}', "application/json")
            try:
                data = json.loads(self.rfile.read(length).decode("utf-8"))
                answers, comments = data.get("answers") or {}, data.get("comments") or {}
                ok = (isinstance(data, dict) and data.get("pass") == pass_id
                      and isinstance(answers, dict) and isinstance(comments, dict)
                      and all(k in ids and v in ("yes", "no", "") for k, v in answers.items())
                      and all(k in ids and isinstance(v, str) for k, v in comments.items())
                      and isinstance(data.get("overall", ""), str))
            except (ValueError, AttributeError):
                ok = False
            if not ok:
                return self.send(400, '{"error":"not a marks document for this pass"}', "application/json")
            clean = {"pass": pass_id, "answers": answers, "comments": comments, "none": bool(data.get("none")),
                     "overall": data.get("overall", ""), "savedAt": str(data.get("savedAt", ""))[:40]}
            tmp = marks.with_suffix(".json.tmp")
            tmp.write_text(json.dumps(clean, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            os.replace(tmp, marks)
            self.send(200, '{"saved":true}', "application/json")

    return Handler


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pass_dir")
    ap.add_argument("--port", type=int, default=8787)
    ap.add_argument("--lan", action="store_true", help="also reachable from other devices on this network")
    a = ap.parse_args()
    pass_dir = Path(a.pass_dir).expanduser().resolve()
    if not (pass_dir / "page.html").is_file():
        sys.exit(f"No page.html in {pass_dir}. Run build_page.py first.")
    data = json.loads((pass_dir / "proposals.json").read_text(encoding="utf-8"))
    ids = {p["id"] for p in data["proposals"]}

    key_file = pass_dir / ".review-key"
    key = key_file.read_text().strip() if key_file.exists() else secrets.token_urlsafe(12)
    key_file.write_text(key + "\n")
    os.chmod(key_file, 0o600)

    host = "0.0.0.0" if a.lan else "127.0.0.1"
    try:
        server = ThreadingHTTPServer((host, a.port), make_handler(pass_dir, key, ids, data["pass"]))
    except OSError as e:
        sys.exit(f"Could not start on port {a.port}: {e}. Try --port with another number.")
    print(f"On this computer:   http://127.0.0.1:{a.port}/{key}/", flush=True)
    if a.lan:
        ip = lan_address()
        if ip:
            print(f"On the same Wi-Fi:  http://{ip}:{a.port}/{key}/", flush=True)
        else:
            print("Could not work out this computer's network address.", flush=True)
    print(f"Marks are saved to {pass_dir / 'marks.json'} on every tap. Ctrl-C stops the server.", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
