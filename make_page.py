"""Save a copy of MLX-Serve's web page that accepts reference images for MiniMax H3-Image.

Run it on the computer that opens the page. Nothing on the server is changed.

Usage:
    python make_page.py [--server URL] [--output FILE]
"""

import argparse
import sys
import urllib.error
import urllib.request
from pathlib import Path

from page_patch import DEFAULT_SERVER, PageMismatchError, normalize_server, patch_page

DEFAULT_OUTPUT = "MLX-Serve-Studio.html"
TIMEOUT_SECONDS = 20


def fetch_page(server):
    with urllib.request.urlopen(f"{server}/", timeout=TIMEOUT_SECONDS) as response:
        return response.read().decode("utf-8")


def parse_args(argv):
    parser = argparse.ArgumentParser(
        description="Save a copy of MLX-Serve's web page that accepts reference images for MiniMax H3-Image."
    )
    parser.add_argument("--server", default=DEFAULT_SERVER, help="MLX-Serve's address (default: %(default)s)")
    parser.add_argument(
        "--output", type=Path, default=Path(DEFAULT_OUTPUT), help="file to write (default: %(default)s)"
    )
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    try:
        server = normalize_server(args.server)
        page = patch_page(fetch_page(server), server)
        args.output.write_bytes(page.encode("utf-8"))
    except PageMismatchError as error:
        print(f"This version of MLX-Serve's page isn't supported: {error}", file=sys.stderr)
    except urllib.error.URLError as error:
        print(f"Can't read the page from {args.server}: {error.reason}", file=sys.stderr)
    except (OSError, ValueError) as error:
        print(f"Can't make the page: {error}", file=sys.stderr)
    else:
        print(f"Wrote {args.output.resolve()}")
        return 0
    print("Nothing was written.", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
