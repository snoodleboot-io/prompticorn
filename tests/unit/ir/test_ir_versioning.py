"""Acceptance and unit tests for IR versioning (PRO-113)."""

import warnings

import pytest

from prompticorn.ir.exceptions import (
    IncompatibleIRVersionError,
    InvalidIRVersionError,
    UnknownIRFieldError,
)
from prompticorn.ir.loaders import ComponentLoader, SkillLoader, WorkflowLoader
from prompticorn.ir.models import Agent, Project, Rules, Skill, Tool, Workflow
from prompticorn.ir.versioning.ir_compatibility import IRCompatibility
from prompticorn.ir.versioning.ir_compatibility_warning import IRCompatibilityWarning
from prompticorn.ir.versioning.ir_version import IRVersion


def skill_text(front: str = "") -> str:
    return f"---\nname: s\ndescription: d\n{front}---\n\n## Instructions\nDo it.\n"


def workflow_text(front: str = "") -> str:
    return f"---\nname: w\ndescription: d\nsteps:\n  - one\n{front}---\n"


ARTIFACT = "acme/pack@2.0.0:skills/s"


class TestSerialisedVersion:
    """AC: ir_version is present on serialised IR; absent means v1."""

    @pytest.mark.parametrize(
        "model",
        [
            Agent(name="a", description="d", system_prompt="p"),
            Skill(name="s", description="d", instructions="i"),
            Workflow(name="w", description="d", steps=["x"]),
            Tool(name="t", description="d"),
            Rules(),
            Project(),
        ],
    )
    def test_every_model_dumps_ir_version(self, model):
        assert model.model_dump()["ir_version"] == "1.0"

    def test_absent_means_v1_on_load(self):
        assert SkillLoader().parse(skill_text()).ir_version == "1.0"

    def test_explicit_version_round_trips(self):
        skill = SkillLoader().parse(skill_text("ir_version: '1.0'\n"))
        assert skill.model_dump()["ir_version"] == "1.0"

    def test_yaml_number_is_accepted(self):
        assert SkillLoader().parse(skill_text("ir_version: 1.0\n")).ir_version == "1.0"
        assert SkillLoader().parse(skill_text("ir_version: 1\n")).ir_version == "1.0"


class TestIncompatibleMajor:
    """AC: incompatible major fails with a typed error naming artifact and versions."""

    @pytest.mark.parametrize(
        "loader,text", [(SkillLoader(), skill_text), (WorkflowLoader(), workflow_text)]
    )
    def test_loader_rejects(self, loader, text):
        with pytest.raises(IncompatibleIRVersionError) as exc:
            loader.parse(text("ir_version: '2.0'\n"), source=ARTIFACT)
        assert exc.value.artifact == ARTIFACT
        assert exc.value.declared == "2.0"
        assert exc.value.supported == "1.0"
        message = str(exc.value)
        assert ARTIFACT in message and "2.0" in message and "1.0" in message

    def test_component_loader_rejects_agent_document(self):
        with pytest.raises(IncompatibleIRVersionError, match="acme/pack"):
            ComponentLoader().parse(
                "---\nname: a\nir_version: '3.1'\n---\nbody", source="acme/pack@1.0.0"
            )

    def test_component_loader_rejects_skills_document(self):
        with pytest.raises(IncompatibleIRVersionError):
            ComponentLoader().parse(
                "---\nname: a\n---\nbody",
                skills_text="---\nir_version: '2.0'\nx: y\n---\n",
                source="acme/pack@1.0.0",
            )

    def test_older_major_also_rejected(self):
        with pytest.raises(IncompatibleIRVersionError):
            SkillLoader().parse(skill_text("ir_version: '0.9'\n"), source=ARTIFACT)

    @pytest.mark.parametrize("bad", ["one", "1.2.3", "-1", "true", "[1]"])
    def test_malformed_version(self, bad):
        with pytest.raises(InvalidIRVersionError):
            SkillLoader().parse(skill_text(f"ir_version: {bad}\n"), source=ARTIFACT)


class TestCompatibleMinor:
    """AC: compatible minor loads and warns once, not per field."""

    def test_warns_exactly_once_for_many_unknown_fields(self):
        text = skill_text("ir_version: '1.4'\nalpha: 1\nbeta: 2\ngamma: 3\n")
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            skill = SkillLoader().parse(text, source=ARTIFACT)
        relevant = [w for w in caught if issubclass(w.category, IRCompatibilityWarning)]
        assert len(relevant) == 1
        assert ARTIFACT in str(relevant[0].message)
        assert skill.ir_version == "1.4"

    def test_warns_once_even_without_unknown_fields(self):
        with pytest.warns(IRCompatibilityWarning) as record:
            SkillLoader().parse(skill_text("ir_version: '1.1'\n"), source=ARTIFACT)
        assert len(record) == 1

    def test_current_version_does_not_warn(self):
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            SkillLoader().parse(skill_text("ir_version: '1.0'\n"))


class TestUnknownFields:
    """AC: unknown fields are never silently discarded."""

    def test_unknown_field_rejected_at_current_minor(self):
        with pytest.raises(UnknownIRFieldError) as exc:
            SkillLoader().parse(skill_text("colour: red\n"), source=ARTIFACT)
        assert exc.value.fields == ["colour"]
        assert ARTIFACT in str(exc.value)

    def test_unknown_field_carried_through_under_newer_minor(self):
        text = skill_text("ir_version: '1.2'\nfuture_flag: yes\n")
        with pytest.warns(IRCompatibilityWarning):
            skill = SkillLoader().parse(text, source=ARTIFACT)
        assert skill.model_dump()["future_flag"] is True

    def test_workflow_unknown_field_carried_through(self):
        with pytest.warns(IRCompatibilityWarning):
            wf = WorkflowLoader().parse(workflow_text("ir_version: '1.1'\nretries: 3\n"))
        assert wf.model_dump()["retries"] == 3

    def test_agent_document_unknown_field_rejected(self):
        with pytest.raises(UnknownIRFieldError, match="colour"):
            ComponentLoader().parse("---\nname: a\ncolour: red\n---\nbody", source=ARTIFACT)

    def test_authoring_metadata_is_accepted(self):
        skill = SkillLoader().parse(skill_text("category: x\ntags: [a]\nversion: 2.0\n"))
        assert skill.name == "s"


class TestIRVersion:
    def test_ordering_and_str(self):
        assert IRVersion(1, 2) > IRVersion(1, 0)
        assert str(IRVersion.parse("2")) == "2.0"

    def test_none_is_v1(self):
        assert IRVersion.parse(None) == IRVersion(1, 0)

    def test_bool_rejected(self):
        with pytest.raises(InvalidIRVersionError):
            IRVersion.parse(True)

    def test_custom_supported_version(self):
        compat = IRCompatibility(IRVersion(2, 0))
        assert compat.declared({"ir_version": "2.0"}, "x") == IRVersion(2, 0)
        with pytest.raises(IncompatibleIRVersionError):
            compat.declared({"ir_version": "1.0"}, "x")
