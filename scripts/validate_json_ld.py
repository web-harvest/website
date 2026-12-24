#!/usr/bin/env python3
"""Validate JSON-LD blocks embedded in static HTML pages."""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path

JSON_LD_SCRIPT_PATTERN = re.compile(
    r'<script\s+type=["\']application/ld\+json["\']\s*>(.*?)</script>',
    re.DOTALL | re.IGNORECASE,
)

# Legacy processor docs used broken multi-line description strings.
_BROKEN_DESCRIPTION_PATTERN = re.compile(
    r'("description"\s*:\s*")([\s\S]*?)("\s*,\s*\n\s*"(?:author|datePublished))',
)

_DISALLOWED_HTML_TAG_PATTERN = re.compile(
    r"</?(?:code|strong|em|a|span|div|p|br|ul|ol|li)\b",
    re.IGNORECASE,
)


def strip_html_to_plain_text(value: str) -> str:
    """Return plain text with no HTML markup and normalized whitespace."""
    normalized = value
    normalized = re.sub(
        r"<code\b[^>]*>([\s\S]*?)</code>",
        r"\1",
        normalized,
        flags=re.IGNORECASE,
    )
    normalized = re.sub(
        r"<strong\b[^>]*>([\s\S]*?)</strong>",
        r"\1",
        normalized,
        flags=re.IGNORECASE,
    )
    normalized = re.sub(r"<br\s*/?>", " ", normalized, flags=re.IGNORECASE)
    unescaped = html.unescape(normalized)
    return re.sub(r"\s+", " ", unescaped).strip()


def normalize_json_ld_description_field(block: str) -> str:
    """Repair known-invalid multi-line description strings in a JSON-LD block."""

    def _replace(match: re.Match[str]) -> str:
        prefix, body, suffix = match.group(1), match.group(2), match.group(3)
        cleaned = strip_html_to_plain_text(body)
        return f"{prefix}{json.dumps(cleaned)[1:-1]}{suffix}"

    return _BROKEN_DESCRIPTION_PATTERN.sub(_replace, block)


def extract_json_ld_blocks(html_text: str) -> list[str]:
    return [match.group(1).strip() for match in JSON_LD_SCRIPT_PATTERN.finditer(html_text)]


def parse_json_ld_block(raw_block: str) -> object:
    try:
        return json.loads(raw_block)
    except json.JSONDecodeError:
        repaired = normalize_json_ld_description_field(raw_block)
        return json.loads(repaired)


def validate_html_file(path: Path) -> list[str]:
    text = path.read_text(encoding="utf-8")
    errors: list[str] = []
    blocks = extract_json_ld_blocks(text)
    if not blocks:
        return errors
    for index, raw in enumerate(blocks, start=1):
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as exc:
            errors.append(f"{path}: block {index}: invalid JSON ({exc})")
            continue
        description = data.get("description")
        if isinstance(description, str):
            if "\n" in description or "\r" in description:
                errors.append(f"{path}: block {index}: description contains raw newlines")
            if _DISALLOWED_HTML_TAG_PATTERN.search(description):
                errors.append(f"{path}: block {index}: description contains HTML tags")
    return errors


def fix_html_file(path: Path) -> bool:
    """Normalize invalid JSON-LD description fields; return True if the file changed."""
    original = path.read_text(encoding="utf-8")
    updated = original
    changed = False

    def _fix_block(match: re.Match[str]) -> str:
        nonlocal changed
        raw = match.group(1).strip()
        original_block = match.group(0)
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            repaired_text = normalize_json_ld_description_field(raw)
            try:
                parsed = json.loads(repaired_text)
            except json.JSONDecodeError as exc:
                raise ValueError(f"Could not repair JSON-LD in {path}: {exc}") from exc
        description = parsed.get("description")
        if isinstance(description, str):
            parsed["description"] = strip_html_to_plain_text(description)
        serialized = json.dumps(parsed, indent=2, ensure_ascii=False)
        indented = "\n".join(
            "    " + line if line else line for line in serialized.splitlines()
        )
        new_block = f'    <script type="application/ld+json">\n{indented}\n    </script>'
        if new_block != original_block:
            changed = True
        return new_block

    updated = JSON_LD_SCRIPT_PATTERN.sub(_fix_block, updated)
    if changed and updated != original:
        path.write_text(updated, encoding="utf-8")
    return changed


def iter_html_files(root: Path) -> list[Path]:
    return sorted(path for path in root.rglob("*.html") if path.is_file())


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parents[1],
        help="Repository root containing HTML files (default: parent of scripts/)",
    )
    parser.add_argument(
        "--fix",
        action="store_true",
        help="Repair known JSON-LD description issues in place (processor docs).",
    )
    args = parser.parse_args(argv)

    html_files = iter_html_files(args.root)
    if args.fix:
        fixed = sum(1 for path in html_files if fix_html_file(path))
        print(f"Updated JSON-LD in {fixed} HTML file(s).")
        html_files = iter_html_files(args.root)

    all_errors: list[str] = []
    for path in html_files:
        all_errors.extend(validate_html_file(path))

    if all_errors:
        for message in all_errors:
            print(message, file=sys.stderr)
        return 1

    block_count = sum(
        len(extract_json_ld_blocks(path.read_text(encoding="utf-8")))
        for path in html_files
    )
    print(f"Validated {block_count} JSON-LD block(s) in {len(html_files)} HTML file(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())