"""Check roadmap structure independently of the font build or a specific milestone."""

from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]


class PlanTests(unittest.TestCase):
    def test_plan_owners_and_evidence(self):
        self.assertIn("[PLAN.md](PLAN.md)", (ROOT / "AGENTS.md").read_text(encoding="utf8"))
        plan = (ROOT / "PLAN.md").read_text(encoding="utf8")
        seen = set()
        active = []
        in_milestones = False
        for line in plan.splitlines():
            cells = [field.strip() for field in line.strip("|").split("|")]
            if cells[:2] == ["ID", "State"]:
                in_milestones = True
            elif not line.startswith("|"):
                in_milestones = False
            elif in_milestones and not cells[0].startswith("---"):
                key, state, *detail = cells
                self.assertRegex(key, r"^[A-Z]+[0-9]+$")
                self.assertNotIn(key, seen)
                seen.add(key)
                self.assertIn(state, ("Next", "Active", "Proven", "Parked"), key)
                self.assertTrue(detail and all(detail), key)
                if state == "Active":
                    active.append(key)
                if state == "Proven":
                    self.assertRegex(line, r"\]\([^)]+\)", key)
        self.assertEqual(len(active), 1, f"Expected one active outcome, found {active}")


if __name__ == "__main__":
    unittest.main()
