"""Anthropic's plugin directory refuses files and fields outside these lists from
organizations it has not verified. `claude plugin validate` does not check that."""

import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLUGIN = ROOT / "plugins/machine-made-fortran"
FIXTURES = ROOT / "tests/fixtures"
SKILL = (PLUGIN / "skills/fortran/SKILL.md").read_text(encoding="utf-8")
FULL_SKILL = (ROOT / "plugins/fortls-lsp/skills/fortran/SKILL.md").read_text(encoding="utf-8")


def section(text, number):
    return re.search(rf"^## {number}\. .*?(?=^## |\Z)", text, re.S | re.M).group(0).strip()


class DirectoryRules(unittest.TestCase):
    def test_only_accepted_files(self):
        for p in PLUGIN.rglob("*"):
            with self.subTest(p.name):
                self.assertFalse(p.is_symlink(), p)
                if p.is_dir():
                    continue
                if p.suffix == ".png":
                    continue
                self.assertTrue(p.suffix in {".md", ".json"} or p.name == "LICENSE", p)
                self.assertFalse(p.read_text(encoding="utf-8").startswith("#!"), p)

    def test_only_accepted_manifest_fields(self):
        manifest = json.loads((PLUGIN / ".claude-plugin/plugin.json").read_text())
        accepted = {"name", "displayName", "version", "description", "author", "homepage",
                    "repository", "license", "keywords"}
        self.assertEqual(manifest.keys() - accepted, set())
        self.assertTrue((PLUGIN / ".claude-plugin/icon.png").is_file())

    def test_no_script_or_install_commands(self):
        for p in PLUGIN.rglob("*.md"):
            text = p.read_text(encoding="utf-8")
            self.assertNotRegex(text, r"check_fortran|python3|CLAUDE_SKILL_DIR", p)
            self.assertNotRegex(text, r"(apt-get|brew|dnf|conda|pip|pipx|uv tool|pacman) (install|-S)", p)

    def test_not_in_own_marketplace(self):
        market = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text())
        self.assertEqual([p["name"] for p in market["plugins"]], ["fortls-lsp"])


class Skill(unittest.TestCase):
    def test_shared_sections_match_full_plugin(self):
        for n in (3, 4):
            self.assertEqual(section(SKILL, n), section(FULL_SKILL, n))

    @unittest.skipUnless(shutil.which("gfortran"), "needs gfortran")
    def test_check_command(self):
        command = re.search(r"```bash\n(\(mods=.*?)\n```", SKILL, re.S).group(1)
        cases = [
            ("module order", "modules/src/consts.f90 modules/src/area.f90 modules/main.f90", 0, ""),
            ("submodules", "submods/shapes.f90 submods/z_parent.f90 submods/a_child.f90", 0, ""),
            ("fixed form", "fixed/legacy.f", 0, ""),
            ("undeclared", "undeclared/solver.f90", 1, "no IMPLICIT type"),
            ("caller", "users/lib.f90 users/app.f90", 1, "Missing actual argument"),
            ("wrong order", "modules/main.f90 modules/src/area.f90", 1, "Cannot open module file"),
            (".fortls pp_defs", "-DNX=16 config/src/grid.F90", 0, ""),
        ]
        before = sorted(ROOT.rglob("*.*mod"))
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        for name, files, status, message in cases:
            with self.subTest(name):
                r = subprocess.run(["bash", "-c", command.replace("<files in module order>", files)],
                                   cwd=FIXTURES, capture_output=True, text=True,
                                   env={**os.environ, "TMPDIR": tmp.name})
                self.assertEqual(r.returncode, status, r.stderr)
                self.assertIn(message, r.stderr)
                self.assertEqual(os.listdir(tmp.name), [], "module folder left behind")
        self.assertEqual(sorted(ROOT.rglob("*.*mod")), before)


if __name__ == "__main__":
    unittest.main()
