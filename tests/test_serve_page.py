import contextlib
import http.client
import io
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from test_page_patch import sample_page

import serve_page


class FakeMLXServe(BaseHTTPRequestHandler):
    """Answers like MLX-Serve: a page, an echo, and a reply that arrives in two parts."""

    def do_GET(self):
        if self.path == "/slow":
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"first")
            self.server.first_part_read.wait(5)
            self.wfile.write(b"second")
            return
        self.reply(200 if self.path == "/" else 404, self.server.page)

    def do_POST(self):
        body = self.rfile.read(int(self.headers["Content-Length"]))
        self.reply(200, self.path.encode() + b" " + body)

    def reply(self, status, body):
        self.send_response(status)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        pass


class ServerTests(unittest.TestCase):
    def setUp(self):
        self.upstream = ThreadingHTTPServer(("127.0.0.1", 0), FakeMLXServe)
        self.upstream.page = sample_page().encode()
        self.upstream.first_part_read = threading.Event()
        self.server = serve_page.create_server(f"http://127.0.0.1:{self.upstream.server_port}", 0)
        for server in (self.upstream, self.server):
            threading.Thread(target=server.serve_forever, args=(0.01,), daemon=True).start()
            self.addCleanup(server.server_close)
            self.addCleanup(server.shutdown)

    def request(self, method, path, body=None):
        connection = http.client.HTTPConnection("127.0.0.1", self.server.server_port, timeout=10)
        self.addCleanup(connection.close)
        connection.request(method, path, body)
        return connection.getresponse()

    def test_changes_the_page(self):
        response = self.request("GET", "/")
        body = response.read()
        self.assertIn(b"minimax_h3_image", body)
        self.assertEqual(int(response.headers["Content-Length"]), len(body))

    def test_serves_the_original_page_when_it_does_not_match(self):
        self.upstream.page = b"a new version"
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(self.request("GET", "/").read(), b"a new version")

    def test_passes_requests_on(self):
        body = b"x" * (serve_page.CHUNK_BYTES * 2 + 1)
        self.assertEqual(self.request("POST", "/v1/test?a=1", body).read(), b"/v1/test?a=1 " + body)

    def test_passes_errors_on(self):
        self.assertEqual(self.request("GET", "/missing").status, 404)

    def test_does_not_hold_back_a_reply_in_progress(self):
        response = self.request("GET", "/slow")
        self.assertEqual(response.read1(100), b"first")
        self.upstream.first_part_read.set()
        self.assertEqual(response.read(), b"second")

    def test_reports_when_mlx_serve_is_not_running(self):
        self.upstream.shutdown()
        self.upstream.server_close()
        self.assertEqual(self.request("GET", "/").status, 502)

    def test_listens_only_on_this_computer(self):
        self.assertEqual(self.server.server_address[0], "127.0.0.1")


if __name__ == "__main__":
    unittest.main()
