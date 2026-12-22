import tempfile
import unittest
from pathlib import Path

from scripts.check_package_links import (
    LINK_ALLOWLIST,
    check_package,
    is_local_reference,
    resolve_local_path,
)


class CheckPackageLinksTests(unittest.TestCase):
    def test_is_local_reference(self):
        self.assertFalse(is_local_reference("https://example.test/page"))
        self.assertFalse(is_local_reference("//cdn.example/asset.css"))
        self.assertFalse(is_local_reference("#section"))
        self.assertTrue(is_local_reference("../css/style.css"))
        self.assertTrue(is_local_reference("page.html"))

    def test_resolve_relative_paths(self):
        page = Path("documentation/2.2.0/config.html")
        resolved = resolve_local_path(page, "../../css/enterprise.css")
        self.assertEqual(resolved.as_posix(), "css/enterprise.css")

    def test_detects_missing_target(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "index.html").write_text(
                '<html><body><a href="missing.html">x</a></body></html>',
                encoding="utf-8",
            )
            errors = check_package(root)
            self.assertEqual(len(errors), 1)
            self.assertIn("missing.html", errors[0])

    def test_allowlist_is_documented_and_explicit(self):
        self.assertIsInstance(LINK_ALLOWLIST, frozenset)


if __name__ == "__main__":
    unittest.main()