#!/usr/bin/env python3
"""Dev server for the LexBear showcase preview.

Serves the repository root on 0.0.0.0:8000 and redirects "/" straight to
lexbear_showcase.html so the live preview opens the interactive rig.
"""
import http.server
import os
import socketserver

ROOT = os.path.dirname(os.path.abspath(__file__))
PORT = int(os.environ.get("PORT", "8000"))
TARGET = "/lexbear_showcase.html"


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=ROOT, **kw)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            self.send_response(302)
            self.send_header("Location", TARGET)
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            return
        super().do_GET()

    def end_headers(self):
        # Allow embedding the showcase in Arena preview iframes.
        self.send_header("X-Frame-Options", "ALLOWALL")
        self.send_header("Content-Security-Policy", "frame-ancestors *")
        super().end_headers()

    def log_message(self, fmt, *args):
        pass


class ReusableServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


if __name__ == "__main__":
    with ReusableServer(("0.0.0.0", PORT), Handler) as httpd:
        print(f"LexBear preview server: http://0.0.0.0:{PORT}/ -> {TARGET}")
        httpd.serve_forever()
