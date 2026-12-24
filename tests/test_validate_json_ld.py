import json
import re
import subprocess
import unittest
from pathlib import Path

from scripts.validate_json_ld import (
    JSON_LD_SCRIPT_PATTERN,
    extract_json_ld_blocks,
    strip_html_to_plain_text,
    validate_html_file,
)

REPO_ROOT = Path(__file__).resolve().parents[1]


class ValidateJsonLdTests(unittest.TestCase):
    def test_strip_html_preserves_processor_names(self):
        text = "The <code><config></code> processor handles settings."
        self.assertEqual(
            strip_html_to_plain_text(text),
            "The <config> processor handles settings.",
        )

    def test_all_site_json_ld_blocks_parse(self):
        errors: list[str] = []
        for html_path in sorted(REPO_ROOT.rglob("*.html")):
            errors.extend(validate_html_file(html_path))
        self.assertEqual(errors, [])

    def test_documentation_descriptions_are_single_line_plain_text(self):
        pattern = re.compile(r"</?(?:code|strong)\b", re.IGNORECASE)
        doc_root = REPO_ROOT / "documentation" / "2.2.0"
        for html_path in sorted(doc_root.rglob("*.html")):
            text = html_path.read_text(encoding="utf-8")
            for block in extract_json_ld_blocks(text):
                data = json.loads(block)
                description = data.get("description")
                if not isinstance(description, str):
                    continue
                self.assertNotIn("\n", description, msg=html_path.name)
                self.assertFalse(pattern.search(description), msg=html_path.name)

    def test_cli_entry_validates_cleanly(self):
        result = subprocess.run(
            ["python3", "scripts/validate_json_ld.py"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, msg=result.stderr)


class PrismJsTests(unittest.TestCase):
    def test_prism_js_loads_without_error(self):
        prism_path = REPO_ROOT / "js" / "prism.js"
        script = f"""
        const fs = require('fs');
        const vm = require('vm');
        const code = fs.readFileSync({str(prism_path)!r}, 'utf8');
        const sandbox = {{
          document: {{
            readyState: 'complete',
            addEventListener: () => {{}},
            querySelectorAll: () => [],
            getElementsByTagName: () => [],
          }},
          setTimeout: (fn) => {{ fn(); return 0; }},
          requestAnimationFrame: (fn) => fn(),
          console,
          navigator: {{ clipboard: {{ writeText: async () => {{}} }} }},
        }};
        sandbox.window = sandbox;
        sandbox.self = sandbox;
        vm.runInNewContext(code, sandbox);
        if (typeof sandbox.Prism?.highlightAll !== 'function') {{
          throw new Error('Prism.highlightAll missing');
        }}
        if (!sandbox.Prism.languages.xml) {{
          throw new Error('XML language definition missing');
        }}
        """
        completed = subprocess.run(
            ["node", "-e", script],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(completed.returncode, 0, msg=completed.stderr or completed.stdout)


if __name__ == "__main__":
    unittest.main()