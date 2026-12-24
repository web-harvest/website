import re
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from scripts.build_website import (
    CANONICAL_LINK_PATTERN,
    EXCLUDED_TOP_LEVEL_NAMES,
    PREVIEW_ROBOTS_META,
    STALE_ROBOTS_SITEMAP_COMMENT,
    apply_preview_robots_to_html,
    build_package,
    canonical_href_for_html,
    default_output_dir,
    iter_publish_sources,
)
from scripts.check_package_links import check_package
from scripts.generate_sitemap import SITEMAP_NS

REPO_ROOT = Path(__file__).resolve().parents[1]
ROBOTS_META_PATTERN = re.compile(
    r"<meta\s+[^>]*\bname\s*=\s*[\"']robots[\"'][^>]*>",
    re.IGNORECASE,
)


class BuildWebsiteTests(unittest.TestCase):
    def test_publish_inventory_matches_repository(self):
        sources = iter_publish_sources(REPO_ROOT)
        self.assertGreater(len(sources), 0)
        for path in sources:
            self.assertTrue(path.is_file())
            rel = path.relative_to(REPO_ROOT)
            self.assertNotIn(rel.parts[0], EXCLUDED_TOP_LEVEL_NAMES)

    def test_default_output_is_outside_repo(self):
        output = default_output_dir(REPO_ROOT, "preview")
        self.assertEqual(output, REPO_ROOT.parent / "dist" / "preview")
        self.assertFalse(str(output).startswith(str(REPO_ROOT)))

    def test_canonical_href_for_html_pages(self):
        self.assertEqual(
            canonical_href_for_html("index.html"),
            "https://webharvest.org/",
        )
        self.assertEqual(
            canonical_href_for_html("ide.html"),
            "https://webharvest.org/ide.html",
        )
        self.assertEqual(
            canonical_href_for_html("documentation/index.html"),
            "https://webharvest.org/documentation/index.html",
        )

    def test_preview_applies_single_noindex_robots_meta(self):
        sample = "<html><head><meta charset='utf-8'></head><body></body></html>"
        updated = apply_preview_robots_to_html(sample)
        matches = ROBOTS_META_PATTERN.findall(updated)
        self.assertEqual(len(matches), 1)
        self.assertIn("noindex", updated.lower())
        self.assertIn(PREVIEW_ROBOTS_META, updated)

    def test_preview_and_production_packages(self):
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            preview = base / "preview"
            production = base / "production"
            preview_count = build_package(REPO_ROOT, preview, "preview")
            production_count = build_package(REPO_ROOT, production, "production")
            self.assertEqual(preview_count, 80)
            self.assertEqual(production_count, 80)

            for html_path in preview.rglob("*.html"):
                rel = html_path.relative_to(preview).as_posix()
                text = html_path.read_text(encoding="utf-8")
                robots = ROBOTS_META_PATTERN.findall(text)
                self.assertEqual(len(robots), 1, msg=html_path.name)
                self.assertIn("noindex", robots[0].lower())
                canonicals = CANONICAL_LINK_PATTERN.findall(text)
                self.assertEqual(len(canonicals), 1, msg=rel)
                expected = canonical_href_for_html(rel)
                self.assertIn(f'href="{expected}"', canonicals[0], msg=rel)
            self.assertFalse((preview / "sitemap.xml").exists())
            source_robots = (REPO_ROOT / "robots.txt").read_bytes()
            self.assertEqual(
                (preview / "robots.txt").read_bytes(),
                source_robots,
            )

            for html_path in production.rglob("*.html"):
                rel = html_path.relative_to(production).as_posix()
                text = html_path.read_text(encoding="utf-8")
                canonicals = CANONICAL_LINK_PATTERN.findall(text)
                self.assertEqual(len(canonicals), 1, msg=rel)
                expected = canonical_href_for_html(rel)
                self.assertIn(f'href="{expected}"', canonicals[0], msg=rel)
            self.assertTrue((production / "sitemap.xml").is_file())
            robots_text = (production / "robots.txt").read_text(encoding="utf-8")
            self.assertNotIn(STALE_ROBOTS_SITEMAP_COMMENT, robots_text)
            sitemap_lines = [
                line
                for line in robots_text.splitlines()
                if line.strip().lower().startswith("sitemap:")
            ]
            self.assertEqual(len(sitemap_lines), 1)
            self.assertEqual(
                sitemap_lines[0],
                "Sitemap: https://webharvest.org/sitemap.xml",
            )
            self.assertNotIn(
                "Sitemap:",
                (REPO_ROOT / "robots.txt").read_text(encoding="utf-8"),
            )

            document = ET.parse(production / "sitemap.xml")
            locations = {
                node.text
                for node in document.findall(f".//{{{SITEMAP_NS}}}loc")
            }
            self.assertTrue(locations)
            for loc in locations:
                self.assertTrue(loc.startswith("https://webharvest.org/"))
            self.assertIn("https://webharvest.org/", locations)
            self.assertNotIn("https://webharvest.org/index.html", locations)

            for package in (preview, production):
                self.assertTrue(
                    (package / "favicon.ico").is_file(),
                    msg=f"{package.name} missing favicon.ico",
                )
                og_image = package / "images" / "og-webharvest.png"
                self.assertTrue(og_image.is_file(), msg=f"{package.name} missing og image")
                self.assertGreater(og_image.stat().st_size, 10_000)

            for package in (preview, production):
                for forbidden in (
                    ".github",
                    "scripts",
                    "tests",
                    "README.md",
                    "DOMAIN.md",
                ):
                    self.assertFalse(any(package.rglob(forbidden)))

                errors = check_package(package)
                self.assertEqual(errors, [], msg=f"{package.name}: {errors[:3]}")


if __name__ == "__main__":
    unittest.main()