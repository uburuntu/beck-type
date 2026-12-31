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
        columns = 0
        for line in plan.splitlines():
            cells = [field.strip() for field in line.strip("|").split("|")]
            if cells[:2] == ["ID", "State"]:
                columns = len(cells)
            elif not line.startswith("|"):
                columns = 0
            elif columns and not cells[0].lstrip(":").startswith("---"):
                self.assertEqual(len(cells), columns, line)
                key, state, *detail = cells
                self.assertRegex(key, r"^[A-Z]+[0-9]+$")
                self.assertNotIn(key, seen)
                seen.add(key)
                self.assertIn(state, ("Next", "Active", "Proven", "Parked"), key)
                self.assertTrue(detail and all(detail), key)
                if state == "Active":
                    active.append(key)
                if state == "Proven":
                    self.assertRegex(detail[-1], r"\]\([^)]+\)", key)
        self.assertEqual(len(active), 1, f"Expected one active outcome, found {active}")


if __name__ == "__main__":
    unittest.main()
