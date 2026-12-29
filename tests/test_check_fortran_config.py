import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPT = HERE.parent / "plugins/fortls-lsp/skills/fortran/scripts/check_fortran.py"


def load_config(root):
    """Run check_fortran.load_config in a child process, without a __pycache__ in the tree."""
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
    args = [sys.executable, "-c",
            "import importlib.util, json, sys\n"
            "spec = importlib.util.spec_from_file_location('check_fortran', sys.argv[1])\n"
            "mod = importlib.util.module_from_spec(spec)\n"
            "spec.loader.exec_module(mod)\n"
            "print(json.dumps(mod.load_config(__import__('pathlib').Path(sys.argv[2]))))",
            str(SCRIPT), str(root)]
    return subprocess.run(args, capture_output=True, text=True, env=env)


class LoadConfig(unittest.TestCase):
    def test_full_line_comments_are_ignored(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".fortls").write_text(
                '// a comment\n{\n  // another\n  "pp_defs": {"FAST": 1},\n  "include_dirs": ["inc"]\n}\n',
                encoding="utf-8",
            )
            r = load_config(root)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(json.loads(r.stdout), {"pp_defs": {"FAST": 1}, "include_dirs": ["inc"]})

    def test_invalid_json_notes_stderr_and_returns_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".fortls").write_text('{"pp_defs": ', encoding="utf-8")
            r = load_config(root)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(json.loads(r.stdout), {})
            self.assertIn("is not valid JSON", r.stderr)

    def test_no_config_returns_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = load_config(Path(tmp))
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(json.loads(r.stdout), {})


class NoFortranFiles(unittest.TestCase):
    def test_no_fortran_files_exits_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "notes.txt").write_text("hello\n", encoding="utf-8")
            r = subprocess.run(
                [sys.executable, str(SCRIPT), str(root), "--root", str(root)],
                cwd=root, capture_output=True, text=True,
            )
            self.assertEqual(r.returncode, 2, r.stderr)
            self.assertIn("no Fortran files found", r.stderr)


if __name__ == "__main__":
    unittest.main()
