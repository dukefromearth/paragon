"""Optional in-memory semantic search for the same local HTML."""

from http.server import BaseHTTPRequestHandler, HTTPServer
from contextlib import closing
import json
import secrets
import webbrowser

from catalog import ROOT
import search
import vectors


def start(data, port, no_open):
    route = "/" + secrets.token_urlsafe(16) + "/"
    page = (
        (ROOT / "Paragon.html")
        .read_bytes()
        .replace(b"<body>", b'<body data-mode="live">', 1)
    )

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def reply(self, mime, content):
            self.send_response(200)
            self.send_header("Content-Type", mime + "; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)

        def do_GET(self):
            if self.path != route or self.headers.get("Host") != host:
                return self.send_error(404)
            self.reply("text/html", page)

        def do_POST(self):
            if (
                self.path != route + "search"
                or self.headers.get("Host") != host
                or self.headers.get("Origin") != "http://" + host
            ):
                return self.send_error(403)
            try:
                count = int(self.headers.get("Content-Length", "0"))
                if count < 1 or count > 2048:
                    return self.send_error(400)
                query = self.rfile.read(count).decode("utf-8")
                rows = search.find(data, conn, query, semantic)
                self.reply("application/json", json.dumps(rows).encode())
            except ValueError:
                self.send_error(400)

    with (
        closing(vectors.connect(data)) as conn,
        HTTPServer(("127.0.0.1", port), Handler) as server,
    ):
        semantic = vectors.Semantic(conn)
        semantic.model = vectors.encoder()
        host = "127.0.0.1:" + str(server.server_port)
        url = "http://" + host + route
        print(url, flush=True)
        if not no_open:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
