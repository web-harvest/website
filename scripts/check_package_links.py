#!/usr/bin/env python3
"""Verify local href/src attributes in a built package resolve under a subpath base."""

from __future__ import annotations

import argparse
import re
import sys
from html.parser import HTMLParser
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urlparse

# Documented allowlist for local href/src values that do not resolve to a file
# in the package but are intentionally unchanged in the site sources.
LINK_ALLOWLIST: frozenset[tuple[str, str]] = frozenset()

SKIP_SCHEMES = frozenset(
    {"http", "https", "mailto", "tel", "javascript", "data"}
)
ATTR_RE = re.compile(
    r"\b(href|src)\s*=\s*(\"([^\"]*)\"|'([^']*)')",
    re.IGNORECASE,
)
SRCSET_RE = re.compile(
    r"\bsrcset\s*=\s*(\"([^\"]*)\"|'([^']*)')",
    re.IGNORECASE,
)


def parse_srcset(value: str) -> list[str]:
    urls: list[str] = []
    for part in value.split(","):
        token = part.strip().split(None, 1)[0] if part.strip() else ""
        if token:
            urls.append(token)
    return urls


def is_local_reference(url: str) -> bool:
    if not url or url.startswith("#"):
        return False
    if url.startswith("//"):
        return False
    parsed = urlparse(url)
    if parsed.scheme:
        return parsed.scheme.lower() not in SKIP_SCHEMES
    if parsed.netloc:
        return False
    return True


def resolve_local_path(page_relative: PurePosixPath, target: str) -> PurePosixPath:
    decoded = unquote(urlparse(target).path)
    joined = (page_relative.parent / decoded).as_posix()
    normalized = PurePosixPath(joined)
    parts: list[str] = []
    for segment in normalized.parts:
        if segment == "..":
            if parts:
                parts.pop()
        elif segment not in ("", "."):
            parts.append(segment)
    return PurePosixPath(*parts) if parts else PurePosixPath(".")


def candidate_paths(package_root: Path, relative: PurePosixPath) -> list[Path]:
    rel_str = relative.as_posix()
    candidates = [package_root / rel_str]
    if rel_str.endswith("/") or relative == PurePosixPath("."):
        directory = package_root / rel_str.rstrip("/")
        candidates.append(directory / "index.html")
    else:
        candidates.append(package_root / rel_str / "index.html")
    return candidates


def path_exists(package_root: Path, relative: PurePosixPath) -> bool:
    return any(path.is_file() for path in candidate_paths(package_root, relative))


def collect_references(html_path: Path, package_root: Path) -> list[tuple[str, str]]:
    text = html_path.read_text(encoding="utf-8")
    page_relative = PurePosixPath(html_path.relative_to(package_root).as_posix())
    refs: list[tuple[str, str]] = []

    for match in ATTR_RE.finditer(text):
        attribute = match.group(1).lower()
        value = match.group(3) if match.group(3) is not None else match.group(4)
        if is_local_reference(value):
            refs.append((attribute, value))

    for match in SRCSET_RE.finditer(text):
        value = match.group(2) if match.group(2) is not None else match.group(3)
        for url in parse_srcset(value):
            if is_local_reference(url):
                refs.append(("srcset", url))

    return refs


def check_package(
    package_root: Path,
    *,
    subpath: str = "/website/",
) -> list[str]:
    """Return human-readable errors (empty if all checks pass)."""
    package_root = package_root.resolve()
    errors: list[str] = []
    _ = subpath  # documented deploy base; relative links do not need rewriting.

    for html_path in sorted(package_root.rglob("*.html")):
        page_key = html_path.relative_to(package_root).as_posix()
        for attribute, url in collect_references(html_path, package_root):
            fragment = urlparse(url).fragment
            path_only = url.split("#", 1)[0]
            if not path_only:
                if fragment:
                    continue
                path_only = url
            resolved = resolve_local_path(PurePosixPath(page_key), path_only)
            if (page_key, url) in LINK_ALLOWLIST or (page_key, path_only) in LINK_ALLOWLIST:
                continue
            if not path_exists(package_root, resolved):
                errors.append(
                    f"{page_key}: {attribute}={url!r} -> {resolved.as_posix()} missing"
                )
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "package_root",
        type=Path,
        help="Root of a built website package",
    )
    parser.add_argument(
        "--subpath",
        default="/website/",
        help="URL base path used when served (default: /website/)",
    )
    args = parser.parse_args()

    errors = check_package(args.package_root, subpath=args.subpath)
    if errors:
        for line in errors:
            print(line, file=sys.stderr)
        print(f"{len(errors)} broken local reference(s)", file=sys.stderr)
        return 1
    print(f"All local references resolve under {args.subpath}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())