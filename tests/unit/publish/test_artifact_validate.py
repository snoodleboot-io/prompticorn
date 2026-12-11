"""AC: validate catches bad schema, unknown unit kind, unresolvable patch target,
incompatible requires (PRO-126)."""

from __future__ import annotations

import yaml
from click.testing import CliRunner

from prompticorn.cli import cli
from prompticorn.publish.artifact_validator import ArtifactValidator
from tests.unit.publish.conftest import put, rewrite_manifest


def validate(path):
    return ArtifactValidator().validate(path)


class TestValidArtifact:
    def test_scaffold_is_valid(self, artifact_dir):
        report = validate(artifact_dir)
        assert report.ok, report.render()

    def test_cli_exits_zero(self, artifact_dir):
        result = CliRunner().invoke(cli, ["artifact", "validate", str(artifact_dir)])
        assert result.exit_code == 0, result.output


class TestBadSchema:
    def test_missing_manifest(self, tmp_path):
        (tmp_path / "empty").mkdir()
        assert "bad-schema" in validate(tmp_path / "empty").codes()

    def test_unknown_manifest_key_is_rejected_not_ignored(self, artifact_dir):
        rewrite_manifest(artifact_dir, colour="red")
        report = validate(artifact_dir)
        assert "bad-schema" in report.codes()
        assert "colour" in report.render()

    def test_bad_version(self, artifact_dir):
        rewrite_manifest(artifact_dir, version="one")
        assert "bad-schema" in validate(artifact_dir).codes()

    def test_uppercase_name(self, artifact_dir):
        rewrite_manifest(artifact_dir, name="Acme/House")
        assert "bad-schema" in validate(artifact_dir).codes()

    def test_malformed_patches_document(self, artifact_dir):
        put(artifact_dir / "configurations" / "patches.yaml", "patches: nope\n")
        assert "bad-schema" in validate(artifact_dir).codes()

    def test_unknown_agent_field(self, artifact_dir):
        path = artifact_dir / "agents" / "house" / "prompt.md"
        put(path, "---\nname: house\ndescription: d\ncolour: red\n---\nbody\n")
        report = validate(artifact_dir)
        assert "bad-schema" in report.codes()

    def test_cli_exits_nonzero(self, artifact_dir):
        rewrite_manifest(artifact_dir, version="one")
        result = CliRunner().invoke(cli, ["artifact", "validate", str(artifact_dir)])
        assert result.exit_code == 1
        assert "bad-schema" in result.output


class TestUnknownUnitKind:
    def test_unknown_directory(self, artifact_dir):
        (artifact_dir / "widgets" / "x").mkdir(parents=True)
        report = validate(artifact_dir)
        assert "unknown-unit-kind" in report.codes()
        assert "widgets" in report.render()

    def test_unaddressable_unit_name(self, artifact_dir):
        put(artifact_dir / "skills" / "Bad Name" / "minimal" / "SKILL.md", "x")
        assert "invalid-unit" in validate(artifact_dir).codes()


class TestPatchTargets:
    def patches(self, artifact_dir, entries):
        put(
            artifact_dir / "configurations" / "patches.yaml",
            yaml.safe_dump({"patches": entries}),
        )

    def test_glob_matching_nothing(self, artifact_dir):
        self.patches(
            artifact_dir, [{"op": "append", "units": "skill/nonexistent-*/minimal", "content": "x"}]
        )
        assert "unresolved-patch-target" in validate(artifact_dir).codes()

    def test_allow_empty_is_accepted(self, artifact_dir):
        self.patches(
            artifact_dir,
            [
                {
                    "op": "append",
                    "units": "skill/nonexistent-*/minimal",
                    "content": "x",
                    "allow_empty": True,
                }
            ],
        )
        assert validate(artifact_dir).ok

    def test_missing_anchor_heading(self, artifact_dir):
        self.patches(
            artifact_dir,
            [
                {
                    "op": "replace_section",
                    "units": "skill/house/minimal",
                    "heading": "## Nope",
                    "content": "x",
                }
            ],
        )
        assert "unresolved-patch-target" in validate(artifact_dir).codes()

    def test_resolving_patch_is_valid(self, artifact_dir):
        self.patches(
            artifact_dir, [{"op": "append", "units": "skill/house/*", "content": "Extra."}]
        )
        assert validate(artifact_dir).ok

    def test_patch_may_target_bundled_content(self, artifact_dir):
        self.patches(artifact_dir, [{"op": "append", "units": "agent/code", "content": "Extra."}])
        assert validate(artifact_dir).ok


class TestRequiresAndIR:
    def test_incompatible_ir_requires(self, artifact_dir):
        rewrite_manifest(artifact_dir, requires={"ir": ">=2.0.0"})
        report = validate(artifact_dir)
        assert "incompatible-requires" in report.codes()

    def test_incompatible_prompticorn_requires(self, artifact_dir):
        rewrite_manifest(artifact_dir, requires={"prompticorn": ">=99.0.0"})
        assert "incompatible-requires" in validate(artifact_dir).codes()

    def test_malformed_requires_range(self, artifact_dir):
        rewrite_manifest(artifact_dir, requires={"ir": "lots"})
        assert "bad-schema" in validate(artifact_dir).codes()

    def test_incompatible_ir_major_in_manifest(self, artifact_dir):
        rewrite_manifest(artifact_dir, ir_version="2.0", requires={})
        report = validate(artifact_dir)
        assert "incompatible-ir" in report.codes()

    def test_incompatible_ir_major_in_unit(self, artifact_dir):
        path = artifact_dir / "agents" / "house" / "prompt.md"
        put(path, "---\nname: house\ndescription: d\nir_version: '3.0'\n---\nbody\n")
        assert "incompatible-ir" in validate(artifact_dir).codes()

    def test_newer_minor_is_a_warning_not_an_error(self, artifact_dir):
        rewrite_manifest(artifact_dir, ir_version="1.7", requires={})
        report = validate(artifact_dir)
        assert report.ok
        assert report.warnings


class TestSlots:
    def declare(self, artifact_dir, mapping):
        put(artifact_dir / "configurations" / "slots.yaml", yaml.safe_dump(mapping))

    def test_declared_slot_present_in_body(self, artifact_dir):
        put(
            artifact_dir / "skills" / "house" / "minimal" / "SKILL.md",
            "# house\n\nRun <<slot:lint>> before commit.\n",
        )
        self.declare(artifact_dir, {"skill/house/minimal": {"lint": {"default": "ruff check"}}})
        assert validate(artifact_dir).ok

    def test_declared_slot_missing_from_body(self, artifact_dir):
        self.declare(artifact_dir, {"skill/house/minimal": {"lint": {"default": "ruff"}}})
        report = validate(artifact_dir)
        assert "slot-mismatch" in report.codes()
        assert "lint" in report.render()

    def test_undeclared_slot_in_body(self, artifact_dir):
        put(
            artifact_dir / "skills" / "house" / "minimal" / "SKILL.md",
            "Use <<slot:mystery>> here.\n",
        )
        assert "slot-mismatch" in validate(artifact_dir).codes()

    def test_slots_for_unknown_unit(self, artifact_dir):
        self.declare(artifact_dir, {"skill/ghost/minimal": {"x": {}}})
        assert "slot-mismatch" in validate(artifact_dir).codes()


class TestUnsafeTrees:
    def test_symlink_is_rejected(self, artifact_dir, tmp_path):
        outside = tmp_path / "secret.md"
        outside.write_text("secret", encoding="utf-8")
        (artifact_dir / "skills" / "house" / "minimal" / "link.md").symlink_to(outside)
        assert "unsafe-path" in validate(artifact_dir).codes()
