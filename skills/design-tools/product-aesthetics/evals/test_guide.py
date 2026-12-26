import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import guide


class DesignBrief(unittest.TestCase):
    def test_all_routes_have_real_material(self):
        self.assertEqual(len(guide.sections("lenses.md")), 12)
        self.assertEqual(len(guide.MODES), 9)
        for mode in guide.MODES:
            for context in guide.CONTEXTS:
                brief = guide.select(mode, context)
                self.assertIn("## " + context + " ", brief)
                for key in set(guide.MODES[mode] + guide.CONTEXTS[context]):
                    self.assertEqual(brief.count("## " + key + " "), 1)
                self.assertLess(len(brief), 2400)
