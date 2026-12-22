import re
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
WORKFLOW_PATH = REPO_ROOT / ".github/workflows/pages-publish.yml"

RUN_BLOCK_START = re.compile(r"^\s+run:\s*\|\s*$")


def iter_run_block_bodies(text: str) -> list[str]:
    """Return shell script bodies for each ``run: |`` step in the workflow file."""
    lines = text.splitlines()
    blocks: list[str] = []
    index = 0
    while index < len(lines):
        if RUN_BLOCK_START.match(lines[index]):
            index += 1
            body: list[str] = []
            while index < len(lines) and (
                lines[index].startswith("          ") or lines[index].strip() == ""
            ):
                body.append(lines[index])
                index += 1
            blocks.append("\n".join(body))
            continue
        index += 1
    return blocks


class PagesPublishWorkflowTests(unittest.TestCase):
    def setUp(self) -> None:
        self.workflow_text = WORKFLOW_PATH.read_text(encoding="utf-8")

    def test_production_guard_uses_repository_variable_before_build_and_deploy(self):
        text = self.workflow_text
        variable = text.find("WEBHARVEST_PRODUCTION_ENABLED")
        block_step = text.find("Block production publish until enabled")
        build_step = text.find("Build website package")
        configure_step = text.find("Configure GitHub Pages")
        deploy_step = text.find("Deploy to GitHub Pages")

        self.assertNotEqual(variable, -1)
        self.assertNotEqual(block_step, -1)
        self.assertLess(block_step, build_step)
        self.assertLess(build_step, configure_step)
        self.assertLess(configure_step, deploy_step)
        self.assertIn("inputs.mode == 'production'", text)

    def test_run_blocks_do_not_interpolate_inputs_mode(self):
        for block in iter_run_block_bodies(self.workflow_text):
            self.assertNotIn(
                "${{ inputs.mode }}",
                block,
                msg="run script must use $MODE from env, not ${{ inputs.mode }}",
            )

        for line in self.workflow_text.splitlines():
            if re.match(r"^\s+run:\s+", line) and "|" not in line:
                self.assertNotIn("${{ inputs.mode }}", line)


if __name__ == "__main__":
    unittest.main()