#!/usr/bin/env python3
"""Build a static website package for GitHub Pages (preview or production).

Output is written outside the repository tree by default (../dist/<mode>).
"""

from __future__ import annotations

import argparse
import re
import shutil
import sys
from pathlib import Path

# Import sibling modules when run as a script from the repository root.
_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from scripts.generate_sitemap import (  # noqa: E402
    generate_sitemap,
    public_url_for_page,
)

PRODUCTION_BASE_URL = "https://webharvest.org"
SITEMAP_LINE = f"Sitemap: {PRODUCTION_BASE_URL}/sitemap.xml"

STALE_ROBOTS_SITEMAP_COMMENT = (
    "# No sitemap is advertised until a production hostname is explicitly selected."
)

ROOT_HTML_PAGES = (
    "about.html",
    "cli.html",
    "ide.html",
    "index.html",
    "news.html",
    "plugins.html",
    "support.html",
)

ROOT_PUBLISH_FILES = (
    "robots.txt",
    "favicon.ico",
    "LICENSE",
    "NOTICE",
)

PUBLISH_DIRECTORIES = (
    "css",
    "js",
    "images",
    "licences",
    "documentation",
    "examples",
    "news",
)

EXCLUDED_TOP_LEVEL_NAMES = frozenset(
    {
        ".github",
        ".git",
        ".gitignore",
        "scripts",
        "tests",
        "dist",
        "README.md",
        "DOMAIN.md",
        "MIGRATION-INVENTORY.md",
        "SOURCE-SNAPSHOT.md",
    }
)

ROBOTS_META_PATTERN = re.compile(
    r"<meta\s+[^>]*\bname\s*=\s*[\"']robots[\"'][^>]*>",
    re.IGNORECASE,
)
GOOGLEBOT_META_PATTERN = re.compile(
    r"<meta\s+[^>]*\bname\s*=\s*[\"']googlebot[\"'][^>]*>",
    re.IGNORECASE,
)

PREVIEW_ROBOTS_META = '<meta name="robots" content="noindex, nofollow" />'

CANONICAL_LINK_PATTERN = re.compile(
    r"<link\s+[^>]*\brel\s*=\s*[\"']canonical[\"'][^>]*>",
    re.IGNORECASE,
)
ROBOTS_NAME_META_PATTERN = re.compile(
    r"<meta\s+[^>]*\bname\s*=\s*[\"']robots[\"'][^>]*>",
    re.IGNORECASE,
)


def default_output_dir(repo_root: Path, mode: str) -> Path:
    return repo_root.parent / "dist" / mode


def iter_publish_sources(repo_root: Path) -> list[Path]:
    """Return every source path that belongs in the published package."""
    sources: list[Path] = []
    for name in ROOT_PUBLISH_FILES + ROOT_HTML_PAGES:
        path = repo_root / name
        if not path.is_file():
            raise FileNotFoundError(f"Expected publish file missing: {name}")
        sources.append(path)
    for directory in PUBLISH_DIRECTORIES:
        path = repo_root / directory
        if not path.is_dir():
            raise FileNotFoundError(f"Expected publish directory missing: {directory}")
        sources.extend(sorted(path.rglob("*")))
    return [path for path in sources if path.is_file()]


def copy_package(repo_root: Path, output_dir: Path) -> None:
    if output_dir.exists():
        shutil.rmtree(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    for name in ROOT_PUBLISH_FILES + ROOT_HTML_PAGES:
        shutil.copy2(repo_root / name, output_dir / name)
    for directory in PUBLISH_DIRECTORIES:
        shutil.copytree(
            repo_root / directory,
            output_dir / directory,
            dirs_exist_ok=True,
        )


def canonical_href_for_html(relative_posix: str) -> str:
    """Self-referencing canonical URL for a published HTML file."""
    return public_url_for_page(PRODUCTION_BASE_URL, relative_posix)


def apply_canonical_to_html(content: str, canonical_href: str) -> str:
    """Ensure exactly one canonical link with the given href."""
    tag = f'<link rel="canonical" href="{canonical_href}" />'
    if CANONICAL_LINK_PATTERN.search(content):
        return CANONICAL_LINK_PATTERN.sub(tag, content, count=1)
    robots_match = ROBOTS_NAME_META_PATTERN.search(content)
    if robots_match:
        insert_at = robots_match.end()
        return content[:insert_at] + f"\n    {tag}" + content[insert_at:]
    head_match = re.search(r"<head[^>]*>", content, re.IGNORECASE)
    if not head_match:
        raise ValueError("HTML document has no <head> element")
    insert_at = head_match.end()
    return content[:insert_at] + f"\n    {tag}" + content[insert_at:]


def apply_canonical_links(output_dir: Path) -> None:
    for html_path in sorted(output_dir.rglob("*.html")):
        relative = html_path.relative_to(output_dir).as_posix()
        original = html_path.read_text(encoding="utf-8")
        href = canonical_href_for_html(relative)
        html_path.write_text(apply_canonical_to_html(original, href), encoding="utf-8")


def apply_preview_robots_to_html(content: str) -> str:
    without = GOOGLEBOT_META_PATTERN.sub("", content)
    without = ROBOTS_META_PATTERN.sub("", without)
    head_match = re.search(r"<head[^>]*>", without, re.IGNORECASE)
    if not head_match:
        raise ValueError("HTML document has no <head> element")
    insert_at = head_match.end()
    return without[:insert_at] + f"\n    {PREVIEW_ROBOTS_META}" + without[insert_at:]


def apply_preview_mode(output_dir: Path) -> None:
    for html_path in sorted(output_dir.rglob("*.html")):
        original = html_path.read_text(encoding="utf-8")
        html_path.write_text(apply_preview_robots_to_html(original), encoding="utf-8")


def strip_stale_robots_sitemap_comment(robots_text: str) -> str:
    """Remove the obsolete no-sitemap comment from a production package only."""
    lines = [
        line
        for line in robots_text.splitlines()
        if line != STALE_ROBOTS_SITEMAP_COMMENT
    ]
    return "\n".join(lines).rstrip() + "\n"


def apply_production_mode(output_dir: Path) -> None:
    sitemap_path = output_dir / "sitemap.xml"
    generate_sitemap(output_dir, PRODUCTION_BASE_URL, sitemap_path)

    robots_path = output_dir / "robots.txt"
    robots_text = strip_stale_robots_sitemap_comment(
        robots_path.read_text(encoding="utf-8")
    )
    sitemap_lines = [
        line
        for line in robots_text.splitlines()
        if line.strip().lower().startswith("sitemap:")
    ]
    if not sitemap_lines:
        robots_text = robots_text.rstrip() + "\n" + SITEMAP_LINE + "\n"
    robots_path.write_text(robots_text, encoding="utf-8")


def build_package(repo_root: Path, output_dir: Path, mode: str) -> int:
    if mode not in {"preview", "production"}:
        raise ValueError(f"unsupported mode: {mode}")

    copy_package(repo_root, output_dir)
    apply_canonical_links(output_dir)

    if mode == "preview":
        apply_preview_mode(output_dir)
    else:
        apply_production_mode(output_dir)

    html_count = len(list(output_dir.rglob("*.html")))
    print(f"Built {mode} package at {output_dir} ({html_count} HTML files)")
    return html_count


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "mode",
        choices=("preview", "production"),
        help="preview: noindex HTML; production: sitemap and indexing metas unchanged",
    )
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=_REPO_ROOT,
        help="Repository root (default: parent of scripts/)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="Output directory (default: <repo-parent>/dist/<mode>)",
    )
    args = parser.parse_args()

    output = args.output or default_output_dir(args.repo_root, args.mode)
    build_package(args.repo_root.resolve(), output.resolve(), args.mode)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())