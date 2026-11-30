"""
The registry package: what ``.comfyignore`` leaves out.

comfy-cli applies ``.comfyignore`` with gitignore rules, where a pattern
without a leading ``/`` matches at any depth.  0.3.1 shipped without the
node help pages because ``docs/`` also matched ``web/docs/``.
"""

import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _patterns():
    with open(os.path.join(ROOT, ".comfyignore"), encoding="utf-8") as fh:
        return [line.strip() for line in fh if line.strip() and not line.lstrip().startswith("#")]


class ComfyIgnoreTests(unittest.TestCase):
    def test_patterns_are_anchored(self):
        for pattern in _patterns():
            self.assertTrue(pattern.startswith("/"), f"{pattern!r} matches at any depth; anchor it with '/'")

    def test_with_pathspec_when_available(self):
        try:
            from pathspec import PathSpec  # type: ignore[import-not-found]
        except ImportError:
            self.skipTest("pathspec not installed (comfy-cli's matcher)")
        spec = PathSpec.from_lines("gitwildmatch", _patterns())
        self.assertFalse(spec.match_file("web/docs/PDSave.md"))
        self.assertFalse(spec.match_file("web/docs/media/PDLoad.png"))
        self.assertTrue(spec.match_file("docs/pipeline.md"))
        self.assertTrue(spec.match_file("tests/test_package.py"))
        self.assertFalse(spec.match_file("nodes/save.py"))


if __name__ == "__main__":
    unittest.main()
