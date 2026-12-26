import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import page_patch

SERVER = "http://127.0.0.1:11234"


def sample_page():
    """A stand-in for the real page, with each piece of code the changes look for."""
    return "\n".join(old for old, _ in page_patch.build_changes(SERVER))


class PatchPageTests(unittest.TestCase):
    def test_applies_every_change(self):
        page = page_patch.patch_page(sample_page(), SERVER)
        for _, new in page_patch.build_changes(SERVER):
            self.assertIn(new, page)

    def test_keeps_the_page_address_without_a_server(self):
        self.assertIn("Ra=e=>e.origin+La(e.pathname)", page_patch.patch_page(sample_page()))

    def test_rejects_a_page_with_missing_code(self):
        with self.assertRaises(page_patch.PageMismatchError):
            page_patch.patch_page("<title>MLX Serve Studio</title>", SERVER)

    def test_rejects_a_page_with_repeated_code(self):
        with self.assertRaises(page_patch.PageMismatchError):
            page_patch.patch_page(sample_page() * 2, SERVER)

    def test_address_cannot_close_the_script_tag(self):
        self.assertNotIn("</script>", page_patch.patch_page(sample_page(), "http://localhost/</script>"))


class NormalizeServerTests(unittest.TestCase):
    def test_removes_trailing_slash(self):
        self.assertEqual(page_patch.normalize_server(SERVER + "/"), SERVER)

    def test_rejects_unusable_addresses(self):
        for url in ("127.0.0.1:11234", "file:///page.html", "http://", "http://a:b@host", "http://host/?q=1"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                page_patch.normalize_server(url)


if __name__ == "__main__":
    unittest.main()
