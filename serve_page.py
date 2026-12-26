"""Serve MLX-Serve's web page with a reference image field for MiniMax H3-Image.

Run it on the computer that runs MLX-Serve. It listens on its own port, passes every request on to
MLX-Serve, and changes only the web page. MLX-Serve itself is not changed.

Usage:
    python3 serve_page.py [--server URL] [--port PORT]
"""

import argparse
import http.client
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

from page_patch import DEFAULT_SERVER, PageMismatchError, normalize_server, patch_page

# MLX-Serve trusts requests from its own computer, and everything passed on by this server looks
# like one. Listening anywhere else would extend that trust to the network.
HOST = "127.0.0.1"
DEFAULT_PORT = 11235
CONNECT_TIMEOUT_SECONDS = 10
CHUNK_BYTES = 64 * 1024

# Headers that describe one connection and must not be passed on.
CONNECTION_HEADERS = {
    "connection",
    "keep-alive",
    "proxy-authenticate",
    "proxy-authorization",
    "te",
    "trailer",
    "transfer-encoding",
    "upgrade",
}


class RequestBody:
    """Read exactly one request's body from a connection."""

    def __init__(self, stream, length):
        self.stream = stream
        self.remaining = length

    def read(self, size=-1):
        if size < 0 or size > self.remaining:
            size = self.remaining
        data = self.stream.read(size) if size else b""
        self.remaining -= len(data)
        return data


def change_page(body):
    """Return the changed page, or the original one if the changes don't fit."""
    try:
        return patch_page(body.decode("utf-8")).encode("utf-8")
    except (PageMismatchError, UnicodeDecodeError) as error:
        print(f"Serving the original page, because this version isn't supported: {error}", file=sys.stderr, flush=True)
        return body


class Handler(BaseHTTPRequestHandler):
    server_version = "MLXServeReferenceImages"
    protocol_version = "HTTP/1.1"

    def forward(self):
        self.close_connection = True
        if self.headers.get("Transfer-Encoding"):
            self.send_error(411, "Send a Content-Length header")
            return
        try:
            length = int(self.headers.get("Content-Length") or 0)
            if length < 0:
                raise ValueError
        except ValueError:
            self.send_error(400, "Invalid Content-Length header")
            return

        is_page = self.command in ("GET", "HEAD") and urlsplit(self.path).path == "/"
        target = self.server.target
        connection_class = http.client.HTTPSConnection if target.scheme == "https" else http.client.HTTPConnection
        upstream = connection_class(target.hostname, target.port, timeout=CONNECT_TIMEOUT_SECONDS)
        try:
            try:
                upstream.connect()
                # Replies can take minutes, so only connecting has a time limit.
                upstream.sock.settimeout(None)
                self.send_upstream(upstream, target, length, is_page)
                response = upstream.getresponse()
                body = change_page(response.read()) if is_page and response.status == 200 else None
            except (OSError, http.client.HTTPException) as error:
                self.send_error(502, "Can't reach MLX-Serve", str(error))
                return
            self.relay(response, body)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass  # The browser left. Closing the connection below tells MLX-Serve.
        finally:
            upstream.close()

    def send_upstream(self, upstream, target, length, is_page):
        # The page's size has to be known, so it is always fetched in full.
        method = "GET" if is_page else self.command
        upstream.putrequest(method, target.path + self.path, skip_host=True, skip_accept_encoding=True)
        for name, value in self.headers.items():
            if name.lower() in CONNECTION_HEADERS or (is_page and name.lower() == "accept-encoding"):
                continue
            upstream.putheader(name, value)
        upstream.putheader("Connection", "close")
        upstream.endheaders()
        body = RequestBody(self.rfile, length)
        while True:
            chunk = body.read(CHUNK_BYTES)
            if not chunk:
                break
            upstream.send(chunk)

    def relay(self, response, body):
        self.send_response_only(response.status, response.reason)
        for name, value in response.getheaders():
            if name.lower() in CONNECTION_HEADERS or (body is not None and name.lower() == "content-length"):
                continue
            self.send_header(name, value)
        if body is not None:
            self.send_header("Content-Length", str(len(body)))
        self.send_header("Connection", "close")
        self.end_headers()
        if body is not None:
            if self.command != "HEAD":
                self.wfile.write(body)
            return
        while True:
            # read1 returns what has arrived, so progress and chat text aren't held back.
            chunk = response.read1(CHUNK_BYTES)
            if not chunk:
                break
            self.wfile.write(chunk)

    do_GET = do_HEAD = do_POST = do_PUT = do_PATCH = do_DELETE = do_OPTIONS = forward

    def log_message(self, format, *args):
        """Keep no record of requests."""


def create_server(target_url, port):
    server = ThreadingHTTPServer((HOST, port), Handler)
    server.daemon_threads = True
    server.target = urlsplit(target_url)
    return server


def parse_args(argv):
    parser = argparse.ArgumentParser(
        description="Serve MLX-Serve's web page with a reference image field for MiniMax H3-Image."
    )
    parser.add_argument("--server", default=DEFAULT_SERVER, help="MLX-Serve's address (default: %(default)s)")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help="port to listen on (default: %(default)s)")
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    try:
        server = create_server(normalize_server(args.server), args.port)
    except (OSError, OverflowError, ValueError) as error:
        print(f"Can't start: {error}", file=sys.stderr)
        return 1
    print(f"Open http://{HOST}:{server.server_port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
