"""The capability reference doc and CLI surfaces are generated from the matrix (PRO-114)."""

import pytest
from click.testing import CliRunner

from prompticorn.builders.capabilities import FEATURE_LABELS, capability
from prompticorn.builders.capability_docs import DOC_PATH, is_current, main
from prompticorn.builders.capability_renderer import render_markdown, render_text
from prompticorn.builders.feature import Feature
from prompticorn.cli import cli
from prompticorn.tools import MENU_ORDER, TOOLS


@pytest.mark.unit
def test_reference_doc_is_not_stale() -> None:
    """Fails when the matrix changes without regenerating the doc.

    Fix with: uv run python -m prompticorn.builders.capability_docs
    """
    assert DOC_PATH.is_file(), "docs/reference/CAPABILITY_MATRIX.reference.md is missing"
    assert is_current(), (
        "CAPABILITY_MATRIX.reference.md is stale; run "
        "`uv run python -m prompticorn.builders.capability_docs`"
    )


@pytest.mark.unit
def test_check_flag_detects_a_stale_doc(tmp_path, monkeypatch, capsys) -> None:
    stale = tmp_path / "doc.md"
    stale.write_text("old", encoding="utf-8")
    monkeypatch.setattr("prompticorn.builders.capability_docs.DOC_PATH", stale)
    monkeypatch.setattr(
        "prompticorn.builders.capability_docs.is_current",
        lambda path=stale: path.is_file() and path.read_text(encoding="utf-8") == render_markdown(),
    )
    assert main(["--check"]) == 1
    assert "stale" in capsys.readouterr().out
    assert main([]) == 0
    assert stale.read_text(encoding="utf-8") == render_markdown()
    assert main(["--check"]) == 0


@pytest.mark.unit
def test_markdown_lists_every_tool_and_feature() -> None:
    text = render_markdown()
    for tool_id in MENU_ORDER:
        assert f"`{tool_id}`" in text
    for label in FEATURE_LABELS.values():
        assert label in text


@pytest.mark.unit
def test_text_table_has_one_row_per_tool() -> None:
    lines = render_text().splitlines()
    for tool_id in MENU_ORDER:
        assert any(line.split()[:1] == [tool_id] for line in lines)


@pytest.mark.unit
def test_text_table_reflects_declared_levels() -> None:
    row = next(line for line in render_text().splitlines() if line.split()[:1] == ["kilo-ide"])
    builder = TOOLS["kilo-ide"].builder_name
    assert capability(builder, Feature.PERMISSIONS).emitted
    assert row.split().count("yes") == len(Feature) - 1  # all but glob-scoped rules


@pytest.mark.unit
class TestListCapabilitiesCommand:
    def test_prints_matrix_without_loading_the_registry(self) -> None:
        result = CliRunner().invoke(cli, ["list", "--capabilities"])
        assert result.exit_code == 0, result.output
        assert "TOOL CAPABILITIES" in result.output
        assert "Permissions" in result.output
        assert "AGENT REGISTRY" not in result.output

    def test_plain_list_is_unchanged(self) -> None:
        result = CliRunner().invoke(cli, ["list"])
        assert result.exit_code == 0, result.output
        assert "AGENT REGISTRY" in result.output
        assert "TOOL CAPABILITIES" not in result.output
