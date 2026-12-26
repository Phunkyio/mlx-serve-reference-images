"""The changes that add a reference image field for MiniMax H3-Image to MLX-Serve's web page."""

import json
from urllib.parse import urlsplit

DEFAULT_SERVER = "http://127.0.0.1:11234"

# The most images the model accepts in one request.
MAX_IMAGES = 16

# The settings the page needs to show for the model: edits with references, a fixed six-step
# schedule, and no guidance or variation controls, which the model refuses.
H3_IMAGE_PROFILE = (
    "if(t===`minimax_h3_image`)return{family:`h3`,edit:!0,variation:!1,guidance:!1,guidanceDefault:1,"
    "negativeDefault:``,transparent:!1,weights:0,fixed:!0,quality:[6,6,6,6],defaultSteps:6,maxSteps:6,"
    f"alignment:32,min:256,max:2048,resolutions:Bo,refs:{MAX_IMAGES}}};"
)


class PageMismatchError(Exception):
    """The page's code is not what the changes were written for."""


def normalize_server(url):
    """Return the server's base URL without a trailing slash, or raise ValueError."""
    parts = urlsplit(url.strip())
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise ValueError(f"not an http or https address: {url}")
    if parts.username or parts.password or parts.query or parts.fragment:
        raise ValueError("use only the address and port, for example http://127.0.0.1:11234")
    return f"{parts.scheme}://{parts.netloc}{parts.path.rstrip('/')}"


def build_changes(server=None):
    """Return (old, new) pairs. Each old text must appear in the page exactly once.

    Pass the server's address only for a page that will be opened from a file.
    """
    changes = [
        # Give the model a settings profile, which makes the image field appear.
        (
            "function qo(e){if(!e?.capabilities.includes(`image`))return null;let t=e.architecture??``,",
            "function qo(e){if(!e?.capabilities.includes(`image`))return null;let t=e.architecture??``;"
            + H3_IMAGE_PROFILE
            + "let ",
        ),
        # Clicking an image inserts the name the model expects.
        (
            "i=ts(Z(`image %@`,[e+1]),t.value,",
            "i=ts(z(r).profile?.family===`h3`?`<Picture ${e+1}>`:Z(`image %@`,[e+1]),t.value,",
        ),
        # Raise the limit of four images, set in three places, for this model only.
        ("r=(this.editing?4:1)-this.refs.length", "r=(this.editing?t.refs??4:1)-this.refs.length"),
        ("f=A(()=>(z(r).editing?4:1)-z(u).length)", "f=A(()=>(z(r).editing?z(a)?.refs??4:1)-z(u).length)"),
        (
            "if(n.length>4)throw Error(Z(`Use at most four images (source plus three references).`));",
            "if(n.length>(o.refs??4))throw Error("
            "o.refs?`Use at most ${o.refs} images.`:Z(`Use at most four images (source plus three references).`));",
        ),
        ("<title>MLX Serve Studio</title>", "<title>MLX Serve Studio (reference images)</title>"),
    ]
    if server is not None:
        # A page opened from a file can't work out the server's address by itself.
        # "<" is escaped so the address can't close the page's script tag.
        server_literal = json.dumps(server).replace("<", "\\u003c")
        changes.append(("Ra=e=>e.origin+La(e.pathname)", f"Ra=e=>{server_literal}"))
    return changes


def patch_page(page, server=None):
    """Return the changed page, or raise PageMismatchError if any change doesn't fit."""
    for old, new in build_changes(server):
        count = page.count(old)
        if count != 1:
            raise PageMismatchError(f"expected 1 match but found {count} for: {old[:60]}")
        page = page.replace(old, new)
    return page
