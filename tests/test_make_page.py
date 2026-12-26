import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from test_page_patch import SERVER, sample_page

import make_page


class MainTests(unittest.TestCase):
    def run_main(self, page):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "page.html"
            silent = io.StringIO()
            with mock.patch.object(make_page, "fetch_page", return_value=page):
                with contextlib.redirect_stdout(silent), contextlib.redirect_stderr(silent):
                    code = make_page.main(["--server", SERVER, "--output", str(output)])
            return code, output.exists()

    def test_writes_the_page(self):
        self.assertEqual(self.run_main(sample_page()), (0, True))

    def test_writes_nothing_when_the_page_does_not_match(self):
        self.assertEqual(self.run_main("something else"), (1, False))


if __name__ == "__main__":
    unittest.main()
