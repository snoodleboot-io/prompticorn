"""``prompticorn artifact validate``: is this tree publishable? (PRO-126)

Checks, each reported with a stable code:

* ``bad-schema``: ``artifact.yaml`` or a configuration document is malformed;
* ``unknown-unit-kind`` / ``invalid-unit``: a directory or file that is not an
  addressable unit;
* ``unresolved-patch-target``: a patch whose glob matches no unit, or whose
  anchor heading is missing or ambiguous;
* ``incompatible-ir`` / ``incompatible-requires``: the artifact's ``ir_version``
  or ``requires`` cannot be satisfied by this build;
* ``slot-mismatch``: a declared slot is absent from its unit, or a unit uses a
  slot nobody declared;
* ``unsafe-path``: a symlink, which would let a published artifact read files
  outside itself.

Everything is collected rather than stopping at the first failure: an author
fixing six problems should not need six runs.
"""

from __future__ import annotations

import warnings
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import yaml

from prompticorn.artifact.package_version import bundled_version
from prompticorn.artifact.semantic_version import SemanticVersion
from prompticorn.content.builtin_content_source import BuiltinContentSource
from prompticorn.content.content_resolver import ContentResolver
from prompticorn.content.content_source import ContentSource
from prompticorn.content.errors import SkippedContentWarning, UnitNotFoundError
from prompticorn.content.patches.patch_applier import PatchApplier
from prompticorn.content.slots import PLACEHOLDER
from prompticorn.content.unit_id import UnitId
from prompticorn.content.unit_kind import UnitKind
from prompticorn.ir.exceptions import IRCompatibilityError, UnknownIRFieldError
from prompticorn.ir.models.agent import Agent
from prompticorn.ir.parsers import YAMLParser
from prompticorn.ir.versioning.ir_compatibility import IRCompatibility
from prompticorn.ir.versioning.ir_compatibility_warning import IRCompatibilityWarning
from prompticorn.ir.versioning.ir_version import IRVersion
from prompticorn.publish.artifact_manifest import MANIFEST_FILENAME, ArtifactManifest
from prompticorn.publish.errors import ArtifactManifestError
from prompticorn.publish.severity import Severity
from prompticorn.publish.validation_issue import ValidationIssue
from prompticorn.publish.validation_report import ValidationReport
from prompticorn.sources.artifact_content_source import ArtifactContentSource


class ArtifactValidator:
    """Validates an artifact's authoring tree against this build."""

    # Directories the unit tree may contain: exactly what ArtifactContentSource
    # reads. Anything else at the top level is a unit kind this build does not
    # know, and would be silently unpublished otherwise.
    unit_roots = frozenset({"agents", "skills", "workflows", "configurations", "personas"})

    def __init__(self, supported_ir: IRVersion | None = None) -> None:
        self._compat = IRCompatibility(supported_ir)
        self._supported_ir = supported_ir or IRVersion.current()
        self._yaml = YAMLParser()

    def validate(self, root: Path) -> ValidationReport:
        """Validate the artifact rooted at ``root``."""
        issues: list[ValidationIssue] = []
        root = Path(root)
        if not root.is_dir():
            return ValidationReport(
                (self._error("bad-schema", f"{root} is not a directory", str(root)),)
            )

        manifest = self._check_manifest(root, issues)
        self._check_layout(root, issues)
        source = ArtifactContentSource(root=root, layer="candidate")
        units = self._enumerate_units(source, issues)
        self._check_unit_documents(source, units, manifest, issues)
        if manifest is not None:
            self._check_requires(manifest, issues)
        self._check_patches(source, units, issues)
        self._check_slots(root, source, units, issues)
        return ValidationReport(tuple(issues))

    # -- manifest ----------------------------------------------------------

    def _check_manifest(self, root: Path, issues: list[ValidationIssue]) -> ArtifactManifest | None:
        try:
            manifest = ArtifactManifest.load(root)
        except ArtifactManifestError as error:
            issues.append(self._error("bad-schema", error.reason, error.location))
            return None
        try:
            self._compat.declared(
                {"ir_version": str(manifest.ir_version)}, manifest.artifact_id.render()
            )
        except IRCompatibilityError as error:
            issues.append(self._error("incompatible-ir", str(error), MANIFEST_FILENAME))
        else:
            if manifest.ir_version > self._supported_ir:
                issues.append(
                    self._warning(
                        "incompatible-ir",
                        f"declares ir_version {manifest.ir_version}, newer than the "
                        f"{self._supported_ir} this prompticorn implements; consumers on "
                        "an older minor will load it with a warning",
                        MANIFEST_FILENAME,
                    )
                )
        return manifest

    def _check_requires(self, manifest: ArtifactManifest, issues: list[ValidationIssue]) -> None:
        ir = SemanticVersion(self._supported_ir.major, self._supported_ir.minor, 0)
        if manifest.requires_ir is not None and not manifest.requires_ir.contains(ir):
            issues.append(
                self._error(
                    "incompatible-requires",
                    f"requires.ir is {manifest.requires_ir} but this prompticorn implements "
                    f"ir_version {self._supported_ir}",
                    MANIFEST_FILENAME,
                )
            )
        if manifest.requires_prompticorn is not None:
            core = bundled_version().core
            running = SemanticVersion(*core)
            if not manifest.requires_prompticorn.contains(running):
                issues.append(
                    self._error(
                        "incompatible-requires",
                        f"requires.prompticorn is {manifest.requires_prompticorn} but this is "
                        f"prompticorn {bundled_version().render()}",
                        MANIFEST_FILENAME,
                    )
                )

    # -- layout and units --------------------------------------------------

    def _check_layout(self, root: Path, issues: list[ValidationIssue]) -> None:
        for entry in sorted(root.iterdir(), key=lambda p: p.name):
            if entry.is_symlink():
                issues.append(
                    self._error(
                        "unsafe-path", "symlinks are not allowed in an artifact", entry.name
                    )
                )
            elif (
                entry.is_dir()
                and entry.name not in self.unit_roots
                and not entry.name.startswith(".")
            ):
                issues.append(
                    self._error(
                        "unknown-unit-kind",
                        f"directory {entry.name!r} is not a unit kind this prompticorn knows; "
                        f"unit directories are {sorted(self.unit_roots)}. It would not be "
                        "published.",
                        entry.name,
                    )
                )
        for path in sorted(root.rglob("*")):
            if path.is_symlink() and path.parent != root:
                issues.append(
                    self._error(
                        "unsafe-path",
                        "symlinks are not allowed in an artifact",
                        path.relative_to(root).as_posix(),
                    )
                )

    def _enumerate_units(
        self, source: ArtifactContentSource, issues: list[ValidationIssue]
    ) -> list[UnitId]:
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            units = [unit.id for unit in source.units()]
        for warning in caught:
            if issubclass(warning.category, SkippedContentWarning):
                issues.append(self._error("invalid-unit", str(warning.message), "units"))
        return units

    def _check_unit_documents(
        self,
        source: ArtifactContentSource,
        units: list[UnitId],
        manifest: ArtifactManifest | None,
        issues: list[ValidationIssue],
    ) -> None:
        agent_fields = frozenset(Agent.model_fields) | {"system_prompt"}
        warned = False
        for unit in units:
            if unit.kind not in (
                UnitKind.AGENT,
                UnitKind.SUBAGENT,
                UnitKind.SKILL,
                UnitKind.WORKFLOW,
            ):
                continue
            text = source.read(unit)
            try:
                front = self._yaml.parse(text)
            except Exception as error:
                issues.append(
                    self._error("bad-schema", f"unreadable frontmatter: {error}", unit.render())
                )
                continue
            if not front:
                continue
            try:
                with warnings.catch_warnings(record=True) as caught:
                    warnings.simplefilter("always")
                    if unit.kind in (UnitKind.AGENT, UnitKind.SUBAGENT):
                        self._compat.admit(front, agent_fields, unit.render())
                    else:
                        self._compat.declared(front, unit.render())
            except IRCompatibilityError as error:
                code = "bad-schema" if isinstance(error, UnknownIRFieldError) else "incompatible-ir"
                issues.append(self._error(code, str(error), unit.render()))
                continue
            if not warned and any(issubclass(w.category, IRCompatibilityWarning) for w in caught):
                warned = True
                issues.append(
                    self._warning(
                        "incompatible-ir", "a unit declares a newer ir_version minor", unit.render()
                    )
                )

    # -- patches -----------------------------------------------------------

    def _check_patches(
        self, source: ArtifactContentSource, units: list[UnitId], issues: list[ValidationIssue]
    ) -> None:
        patches_id = UnitId.parse("configuration/patches")
        if not source.has(patches_id):
            return
        # Targets may live in this artifact or in the bundled tree an org patches.
        builtin = BuiltinContentSource()
        resolver = ContentResolver([source, builtin])
        try:
            applier = PatchApplier.collect(resolver)
        except ValueError as error:
            issues.append(self._error("bad-schema", str(error), "configurations/patches.yaml"))
            return
        # Only this artifact's own patches: the bundled tree has none today, but
        # a future one must not be blamed on the author.
        known = {u.render(): u for u in units} | {u.id.render(): u.id for u in builtin.units()}
        for patch in applier.patches:
            if patch.layer != source.name:
                continue
            targets = [uid for key, uid in sorted(known.items()) if patch.matches(uid)]
            if not targets:
                if not patch.allow_empty:
                    issues.append(
                        self._error(
                            "unresolved-patch-target",
                            f"{patch.describe()} targets {patch.units!r}, which matches no unit "
                            "in this artifact or the bundled content; fix the glob or set "
                            "'allow_empty: true'",
                            "configurations/patches.yaml",
                        )
                    )
                continue
            for target in targets:
                if not source.has(target) and not builtin.has(target):
                    continue
                text = (source if source.has(target) else builtin).read(target)
                try:
                    patch.apply(target, text)
                except ValueError as error:
                    issues.append(
                        self._error(
                            "unresolved-patch-target", str(error), "configurations/patches.yaml"
                        )
                    )

    # -- slots -------------------------------------------------------------

    def _check_slots(
        self,
        root: Path,
        source: ArtifactContentSource,
        units: list[UnitId],
        issues: list[ValidationIssue],
    ) -> None:
        location = "configurations/slots.yaml"
        path = root / "configurations" / "slots.yaml"
        declared: dict[str, set[str]] = {}
        if path.is_file():
            try:
                raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
            except (OSError, UnicodeDecodeError, yaml.YAMLError) as error:
                issues.append(self._error("bad-schema", f"unreadable: {error}", location))
                raw = {}
            declared = self._declared_slots(raw, location, issues)

        builtin = BuiltinContentSource()
        for raw_unit, names in sorted(declared.items()):
            try:
                unit = UnitId.parse(raw_unit)
            except Exception as error:
                issues.append(
                    self._error(
                        "slot-mismatch", f"{raw_unit!r} is not a unit id: {error}", location
                    )
                )
                continue
            owner: ContentSource | None = (
                source if source.has(unit) else builtin if builtin.has(unit) else None
            )
            if owner is None:
                issues.append(
                    self._error(
                        "slot-mismatch",
                        f"declares slots for {raw_unit}, which no unit provides",
                        location,
                    )
                )
                continue
            used = set(PLACEHOLDER.findall(self._read(owner, unit)))
            for name in sorted(names - used):
                issues.append(
                    self._error(
                        "slot-mismatch",
                        f"slot {name!r} is declared for {raw_unit} but <<slot:{name}>> is not in its body",
                        location,
                    )
                )
        for unit in units:
            if unit.kind is UnitKind.CONFIGURATION:
                continue
            used = set(PLACEHOLDER.findall(self._read(source, unit)))
            for name in sorted(used - declared.get(unit.render(), set())):
                issues.append(
                    self._error(
                        "slot-mismatch",
                        f"uses <<slot:{name}>> but {location} does not declare it for this unit",
                        unit.render(),
                    )
                )

    def _declared_slots(
        self, raw: Any, location: str, issues: list[ValidationIssue]
    ) -> dict[str, set[str]]:
        if not isinstance(raw, Mapping):
            issues.append(
                self._error("bad-schema", "must be a mapping of unit ids to slots", location)
            )
            return {}
        declared: dict[str, set[str]] = {}
        for unit, slots in raw.items():
            if not isinstance(slots, Mapping):
                issues.append(
                    self._error(
                        "bad-schema", f"{unit!r} must map slot names to definitions", location
                    )
                )
                continue
            for name, body in slots.items():
                unknown = (
                    sorted(set(body) - {"default", "required"})
                    if isinstance(body, Mapping)
                    else None
                )
                if unknown is None or unknown:
                    issues.append(
                        self._error(
                            "bad-schema",
                            f"slot {name!r} of {unit!r} must be a mapping with only "
                            "'default' and 'required'",
                            location,
                        )
                    )
            declared[str(unit)] = {str(n) for n in slots}
        return declared

    @staticmethod
    def _read(source: ContentSource, unit: UnitId) -> str:
        try:
            return source.read(unit)
        except UnitNotFoundError:
            return ""

    # -- helpers -----------------------------------------------------------

    @staticmethod
    def _error(code: str, message: str, location: str) -> ValidationIssue:
        return ValidationIssue(Severity.ERROR, code, message, location)

    @staticmethod
    def _warning(code: str, message: str, location: str) -> ValidationIssue:
        return ValidationIssue(Severity.WARNING, code, message, location)
