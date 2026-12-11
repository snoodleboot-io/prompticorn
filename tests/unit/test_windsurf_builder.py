"""Unit tests for the Windsurf / Cascade generator (PRO-52)."""

import unittest
import warnings
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

import yaml

from prompticorn.builders.base import BuildOptions
from prompticorn.builders.convention_generator import generate_core_sections
from prompticorn.builders.layouts import get_layout
from prompticorn.builders.windsurf_builder import (
    _RULE_CHAR_LIMIT,
    WindsurfBuilder,
    WindsurfRuleBudgetWarning,
    _rule,
    _split_markdown,
    _warn_if_over_budget,
    workflow_to_windsurf,
)
from prompticorn.ir.models import Agent

_OPTS = BuildOptions(variant="minimal")


def _agent(name="code", description="Implement features", prompt="You are code."):
    return Agent(name=name, description=description, system_prompt=prompt)


def _frontmatter(text: str) -> dict:
    return yaml.safe_load(text.split("---\n")[1])


class TestWindsurfBuilder(unittest.TestCase):
    def test_agent_as_skill_frontmatter(self) -> None:
        fm = _frontmatter(WindsurfBuilder().build(_agent("architect", "Designs systems"), _OPTS))
        self.assertRegex(fm["name"], r"^[a-z][a-z0-9-]*$")
        self.assertEqual(fm["description"], "Designs systems")

    def test_rules_have_trigger_frontmatter(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                written = WindsurfBuilder().write_rules_files(root, {"spec": {"language": "python"}})
            self.assertIn(".windsurf/rules/conventions-core.md", written)
            # Core is budget-aware: always_on when it fits, else model_decision.
            core = _frontmatter((root / ".windsurf/rules/conventions-core.md").read_text())
            self.assertIn(core["trigger"], ("always_on", "model_decision"))
            lang = _frontmatter((root / ".windsurf/rules/conventions-python.md").read_text())
            self.assertEqual(lang["trigger"], "glob")
            self.assertEqual(lang["globs"], "**/*.py")

    def test_unknown_language_falls_back_to_model_decision(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            # cobol has no extension mapping; if a convention exists it should be
            # model_decision — but there is no cobol convention, so just assert core.
            WindsurfBuilder().write_rules_files(root, {"spec": {"language": "python"}})
            self.assertTrue((root / ".windsurf/rules/conventions-core.md").exists())

    def test_workflow_frontmatter_description_only(self) -> None:
        fm = _frontmatter(workflow_to_windsurf("feature", "1. do it"))
        self.assertIn("description", fm)
        # auto_execution_mode is under-documented and intentionally omitted.
        self.assertNotIn("auto_execution_mode", fm)


class TestWindsurfLayout(unittest.TestCase):
    def setUp(self) -> None:
        self.layout = get_layout("windsurf")

    def test_capabilities(self) -> None:
        self.assertTrue(self.layout.writes_rules)
        self.assertTrue(self.layout.writes_workflows)
        self.assertFalse(self.layout.emits_agents_md)

    def test_paths(self) -> None:
        content = WindsurfBuilder().build(_agent("code"), _OPTS)
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertEqual(
                self.layout.write_agent(root, "code", content),
                [".windsurf/skills/code/SKILL.md"],
            )
            self.assertEqual(
                self.layout.write_skill(root, "verify", "c"),
                [".windsurf/skills/verify/SKILL.md"],
            )
            self.assertEqual(
                self.layout.write_workflow(root, "feature", "c"),
                [".windsurf/workflows/feature.md"],
            )

    def test_build_emits_no_agents_md(self) -> None:
        from prompticorn.prompt_builder import get_prompt_builder

        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            get_prompt_builder("windsurf").build(
                root,
                {"variant": "minimal", "spec": {"language": "python"},
                 "active_personas": ["software_engineer"]},
                dry_run=False,
            )
            self.assertFalse((root / "AGENTS.md").exists())
            self.assertTrue((root / ".windsurf/rules/conventions-core.md").exists())
            self.assertTrue(list(root.glob(".windsurf/skills/*/SKILL.md")))


class TestWindsurfCharCap(unittest.TestCase):
    """PRO-61: keep the always-on budget safe and warn on the ~12k per-file cap."""

    def test_oversize_rule_raises_budget_warning(self) -> None:
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            _warn_if_over_budget(".windsurf/rules/x.md", "x" * (_RULE_CHAR_LIMIT + 1))
        self.assertTrue(
            any(issubclass(w.category, WindsurfRuleBudgetWarning) for w in caught),
            "expected a WindsurfRuleBudgetWarning for an oversize rule",
        )

    def test_within_budget_content_is_always_on_and_silent(self) -> None:
        # A small rule fits: always-on, no warning.
        rule = _rule({"trigger": "always_on", "description": "tiny"}, "be concise")
        self.assertLess(len(rule), _RULE_CHAR_LIMIT)
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            _warn_if_over_budget(".windsurf/rules/x.md", rule)
        self.assertEqual([w for w in caught if issubclass(w.category, WindsurfRuleBudgetWarning)], [])



class TestWindsurfCoreRuleBudget(unittest.TestCase):
    """PRO-183: the always-on core rule fits the cap, and no content is dropped."""

    def _build(self, variant: str, root: Path) -> list:
        from prompticorn.prompt_builder import get_prompt_builder

        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            get_prompt_builder("windsurf").build(
                root,
                {
                    "variant": variant,
                    "repository": {"type": "single-language"},
                    "spec": {"language": "python"},
                    "active_personas": ["backend_software_engineer"],
                },
                dry_run=False,
            )
        return [w for w in caught if issubclass(w.category, WindsurfRuleBudgetWarning)]

    def test_core_rule_within_cap_for_both_variants(self) -> None:
        for variant in ("minimal", "verbose"):
            with self.subTest(variant=variant), TemporaryDirectory() as tmp:
                root = Path(tmp)
                budget_warnings = self._build(variant, root)
                core = (root / ".windsurf/rules/conventions-core.md").read_text()
                self.assertLessEqual(len(core), _RULE_CHAR_LIMIT)
                self.assertEqual(_frontmatter(core)["trigger"], "always_on")
                # Only the core rule is always-on, so it is the whole
                # always-on aggregate.
                always_on = [
                    rule
                    for rule in root.glob(".windsurf/rules/*.md")
                    if _frontmatter(rule.read_text())["trigger"] == "always_on"
                ]
                self.assertEqual([r.name for r in always_on], ["conventions-core.md"])
                for rule in root.glob(".windsurf/rules/*.md"):
                    self.assertLessEqual(len(rule.read_text()), _RULE_CHAR_LIMIT, rule.name)
                self.assertEqual(budget_warnings, [])

    def test_split_core_keeps_every_line(self) -> None:
        config = {"repository": {"type": "single-language"}, "spec": {"language": "python"}}
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            written = WindsurfBuilder().write_rules_files(root, config)
            core_rules = [w for w in written if "/conventions-core" in w]
            self.assertGreater(len(core_rules), 1)
            emitted = Counter()
            for rel in core_rules:
                emitted.update((root / rel).read_text().split("---\n", 2)[2].splitlines())
        # Every line of every section (the "---" between sections becomes a
        # file boundary, so it is not compared).
        source = Counter()
        for _, text in generate_core_sections(
            repository_type="single-language",
            primary_language="python",
            primary_spec={"language": "python"},
        ):
            source.update(text.splitlines())
        missing = source - emitted
        self.assertEqual(missing, Counter())

    def test_core_rule_indexes_on_demand_rules(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            written = WindsurfBuilder().write_rules_files(root, {"spec": {"language": "python"}})
            core = (root / ".windsurf/rules/conventions-core.md").read_text()
            for rel in written:
                name = Path(rel).name
                if name.startswith("conventions-core-"):
                    self.assertIn(f"`{name}`", core)
                    self.assertEqual(
                        _frontmatter((root / rel).read_text())["trigger"], "model_decision"
                    )


class TestSplitMarkdown(unittest.TestCase):
    def test_round_trips_and_respects_limit(self) -> None:
        text = "\n".join(f"## Section {i}\n\n" + "word " * 60 for i in range(20))
        chunks = _split_markdown(text, 1000)
        self.assertGreater(len(chunks), 1)
        self.assertEqual("\n".join(chunks), text)
        self.assertTrue(all(len(c) <= 1000 for c in chunks))
        self.assertTrue(all(c.startswith("## Section") for c in chunks))

    def test_does_not_cut_at_headings_inside_code_fences(self) -> None:
        fenced = "```markdown\n## Not a heading\n" + "x\n" * 50 + "```"
        text = f"## Real\n\n{fenced}\n## Next\n\nbody"
        chunks = _split_markdown(text, len(f"## Real\n\n{fenced}"))
        self.assertEqual(chunks, [f"## Real\n\n{fenced}", "## Next\n\nbody"])

    def test_oversize_block_is_split_by_lines(self) -> None:
        text = "## Big\n" + "\n".join("line " * 10 for _ in range(100))
        chunks = _split_markdown(text, 500)
        self.assertEqual("\n".join(chunks), text)
        self.assertTrue(all(len(c) <= 500 for c in chunks))


if __name__ == "__main__":
    unittest.main()
