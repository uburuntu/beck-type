"""Keep repository instructions and copyable examples aligned with the local tree."""
from importlib import import_module
import re
import unittest
from urllib.parse import unquote, urlsplit

from families import collection
from toolkit.cli import COMMANDS
from toolkit.fonts import ROOT


class DocumentationTests(unittest.TestCase):
    def test_local_references_and_commands(self):
        documents = [*ROOT.glob("*.md"), *ROOT.glob("toolkit/*.md"), *ROOT.glob("toolkit/beck_cli/*.md"),
                     *ROOT.glob("qa/projects/*.md"), *ROOT.glob("families/*/*.md"),
                     *ROOT.glob("qa/*.md"), *ROOT.glob("qa/probes/*.md"), *ROOT.glob("qa/instances/*.md")]
        for path in documents:
            text = path.read_text(encoding="utf8")
            prose = re.sub(r"```.*?```|`[^`\n]*`", "", text, flags=re.S)
            for target in re.findall(r"\[[^\]\n]*\]\(([^)\s]+)\)", prose):
                url = urlsplit(target)
                if url.scheme or not url.path:
                    continue
                local = (path.parent / unquote(url.path)).resolve()
                with self.subTest(document=path.name, target=target):
                    self.assertTrue(local.is_relative_to(ROOT) and local.exists(), local)
            for command in re.findall(r"^(?:\./beck|uv run --locked python becktype\.py) ([a-z-]+)", text, re.M):
                self.assertIn(command, COMMANDS, path)

    def test_plan_owners_and_evidence(self):
        self.assertIn("[PLAN.md](PLAN.md)", (ROOT / "AGENTS.md").read_text(encoding="utf8"))
        plan = (ROOT / "PLAN.md").read_text(encoding="utf8")
        milestones = re.findall(r"^\| ([A-Z]+[0-9]+) \| (\w+) \| (.+)$", plan, re.M)
        self.assertTrue(milestones)
        self.assertEqual(len(milestones), len({row[0] for row in milestones}))
        for key, state, detail in milestones:
            self.assertIn(state, ("Next", "Active", "Proven", "Parked"), key)
            if state == "Proven":
                self.assertRegex(detail, r"\]\([^)]+\)", key)

    def test_registered_projects_have_examples_and_proofs(self):
        for family in collection():
            with self.subTest(family=family.id):
                self.assertTrue((ROOT / family.example).is_file())
                folder = ROOT.joinpath(*family.module.split("."))
                project = getattr(import_module(family.module), "project", None)
                template = getattr(project, "template", folder / "lab.html").resolve()
                self.assertTrue(template.is_relative_to(ROOT) and template.is_file(), template)
                for name in ("__init__.py", "catalog.json"):
                    self.assertTrue((folder / name).is_file(), name)
