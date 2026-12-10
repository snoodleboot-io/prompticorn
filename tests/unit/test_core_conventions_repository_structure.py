"""The core conventions' Repository Structure lists the configured folders (PRO-180).

It used to print a fixed illustration (``/frontend`` → TypeScript, ``/backend`` →
Python, ``/shared`` → Golang) whatever the config said, so a monorepo's real
folders appeared in no output at all. Both render paths — ``convention_generator``
(Claude, AGENTS.md, single-file tools) and ``CoreFilesLoader`` (kilo, cline,
cursor, copilot) — must list the configured folders, and identically.
"""

import pytest

from prompticorn.builders.agents_md import generate_agents_md
from prompticorn.builders.convention_generator import (
    generate_all_conventions,
    generate_core_convention,
)
from prompticorn.ir.loaders import CoreFilesLoader
from prompticorn.language_areas import area_languages, language_areas

_MONOREPO_SPECS = [
    {
        "folder": "backend/api",
        "type": "backend",
        "subtype": "api",
        "language": "python",
        "runtime": "3.14",
    },
    {
        "folder": "frontend/ui",
        "type": "frontend",
        "subtype": "ui",
        "language": "typescript",
        "runtime": "node-22",
    },
]

_FIXED_ILLUSTRATION = (
    "Core Conventions TypeScript",
    "Core Conventions Golang",
    "/shared",
)


def _repository_structure(text: str) -> str:
    start = text.index("## Repository Structure")
    return text[start : text.index("## File & Folder Structure", start)]


def _loader_section(spec, repository_type: str) -> str:
    loader = CoreFilesLoader()
    raw = loader.read_core("conventions")
    assert raw is not None
    config = {"spec": spec, "repository": {"type": repository_type}}
    return _repository_structure(loader._template_content(raw, config))


class TestLanguageAreas:
    def test_monorepo_specs_become_one_area_per_folder(self):
        # Act
        areas = language_areas(_MONOREPO_SPECS)

        # Assert
        assert [(a["folder"], a["language"], a["kind"]) for a in areas] == [
            ("backend/api", "python", "backend (api)"),
            ("frontend/ui", "typescript", "frontend (ui)"),
        ]

    def test_single_spec_dict_is_one_area(self):
        assert language_areas({"language": "go"}) == [
            {"folder": "", "language": "go", "type": "", "subtype": "", "kind": ""}
        ]

    def test_specs_without_a_language_and_bad_shapes_are_skipped(self):
        assert language_areas([{"folder": "docs"}, "python", None]) == []
        assert language_areas(None) == []

    def test_kind_falls_back_to_whichever_of_type_and_subtype_is_set(self):
        areas = language_areas(
            [
                {"language": "go", "type": "backend"},
                {"language": "go", "subtype": "cli"},
            ]
        )
        assert [a["kind"] for a in areas] == ["backend", "cli"]

    def test_area_languages_are_distinct_in_config_order(self):
        areas = language_areas(
            [{"language": "typescript"}, {"language": "python"}, {"language": "typescript"}]
        )
        assert area_languages(areas) == ["typescript", "python"]


class TestMonorepoRendering:
    def test_generate_all_conventions_lists_configured_folders(self):
        # Act
        output = generate_all_conventions(_MONOREPO_SPECS, "multi-language-monorepo", {})
        section = _repository_structure(output[".claude/conventions/core/general.md"])

        # Assert
        assert (
            "- `backend/api` — backend (api) → include: "
            "`.claude/conventions/languages/python.md`" in section
        )
        assert (
            "- `frontend/ui` — frontend (ui) → include: "
            "`.claude/conventions/languages/typescript.md`" in section
        )
        for fixed in _FIXED_ILLUSTRATION:
            assert fixed not in section

    def test_agents_md_lists_every_configured_folder(self):
        output = generate_agents_md(
            [],
            repository_type="multi-language-monorepo",
            primary_language="python",
            primary_spec=_MONOREPO_SPECS[0],
            language_specs=_MONOREPO_SPECS,
        )
        section = _repository_structure(output)
        assert "`backend/api`" in section
        assert "`frontend/ui`" in section

    def test_core_files_loader_lists_every_configured_folder(self):
        # The loader narrows to the primary spec for everything else; the
        # folder list must come from the full spec list, not spec[0].
        section = _loader_section(_MONOREPO_SPECS, "multi-language-monorepo")
        assert "`backend/api`" in section
        assert "`frontend/ui`" in section

    def test_monorepo_without_folders_says_so(self):
        section = _repository_structure(
            generate_core_convention("multi-language-monorepo", specs=[])
        )
        assert "no folders configured" in section


class TestOtherRepositoryTypes:
    def test_single_language_names_its_convention_file(self):
        section = _repository_structure(
            generate_core_convention("single-language", primary_spec={"language": "go"})
        )
        assert "Include `.claude/conventions/languages/go.md` for your primary language." in (
            section
        )
        assert "Each configured folder" not in section

    def test_mixed_collocation_lists_configured_languages(self):
        section = _repository_structure(
            generate_core_convention(
                "mixed-collocation", specs=[{"language": "python"}, {"language": "go"}]
            )
        )
        assert "- python files → include: `.claude/conventions/languages/python.md`" in section
        assert "- go files → include: `.claude/conventions/languages/go.md`" in section
        assert "*.ts" not in section

    def test_unconfigured_repository_keeps_a_generic_pointer(self):
        section = _repository_structure(generate_core_convention())
        assert "`.claude/conventions/languages/<language>.md`" in section


@pytest.mark.parametrize(
    ("repository_type", "specs"),
    [
        ("multi-language-monorepo", _MONOREPO_SPECS),
        ("multi-language-monorepo", []),
        ("single-language", [{"language": "go"}]),
        ("mixed-collocation", [{"language": "python"}, {"language": "rust"}]),
        ("", []),
        ("", [{"language": "python"}, {"language": "go"}]),
    ],
)
def test_both_render_paths_agree(repository_type, specs):
    # The generator renders with trim_blocks; CoreFilesLoader does not. The
    # section is written to come out the same either way.
    primary = specs[0] if specs else {}
    generated = _repository_structure(
        generate_core_convention(repository_type, primary_spec=primary, specs=specs)
    )
    loaded = _loader_section(specs, repository_type)
    assert generated == loaded
    assert "\n\n\n" not in generated
