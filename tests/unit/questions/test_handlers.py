"""Tests for prompticorn.questions.handlers module."""

from unittest.mock import Mock

import pytest

from prompticorn.questions.handlers.handle_single_language_questions import (
    HandleSingleLanguageQuestions,
)
from prompticorn.questions.handlers.language_question_handler import LanguageQuestionHandler


class TestLanguageQuestionHandler:
    """Tests for LanguageQuestionHandler base class."""

    def test_handle_method_raises_not_implemented(self):
        """Base handle() method should raise NotImplementedError."""
        handler = LanguageQuestionHandler()

        with pytest.raises(NotImplementedError):
            handler.handle("single-language")


class TestHandleSingleLanguageQuestions:
    """Tests for HandleSingleLanguageQuestions handler."""

    def test_handler_initializes_with_selector(self):
        """Handler should initialize with a selector function."""
        mock_selector = Mock(return_value="python")
        handler = HandleSingleLanguageQuestions(mock_selector)

        assert handler.select_option == mock_selector

    def test_handle_returns_config_dict(self, monkeypatch):
        """Handle should return a configuration dictionary."""
        mock_selector = Mock(return_value="python")
        handler = HandleSingleLanguageQuestions(mock_selector)

        # Mock click.echo to avoid output during test
        monkeypatch.setattr("click.echo", lambda x: None)

        config = handler.handle("single-language")

        assert isinstance(config, dict)
        assert "spec" in config

    def test_python_questions_in_config(self, monkeypatch):
        """Python questions should populate config defaults."""
        mock_selector = Mock(return_value="python")
        handler = HandleSingleLanguageQuestions(mock_selector)

        # Mock click.echo to avoid output during test
        monkeypatch.setattr("click.echo", lambda x: None)

        config = handler.handle("single-language")

        assert "spec" in config
        # Config should have some spec populated
        assert isinstance(config["spec"], dict)

    def test_handler_with_mock_selector_returning_ruff(self, monkeypatch):
        """Handler should work with selector returning python for linter."""
        # First call returns "python" for language selection
        # Subsequent calls return answers for each question
        mock_selector = Mock(return_value="python")
        handler = HandleSingleLanguageQuestions(mock_selector)

        # Mock click.echo to avoid output during test
        monkeypatch.setattr("click.echo", lambda x: None)

        config = handler.handle("single-language")

        # Verify the config was created
        assert config is not None
        assert "spec" in config


def _scripted_selector(language: str, answers: dict[str, object]):
    """Select ``language``, then answer by question text, else the default option."""
    asked: list[str] = []

    def select(question, options, default_index=0, allow_multiple=False, **_kwargs):
        if question == "What is your primary language?":
            return language
        asked.append(question)
        if question in answers:
            return answers[question]
        default = options[default_index] if options else ""
        return [default] if allow_multiple else default

    return select, asked


class TestSingleLanguageOnlyQuestions:
    """PRO-177: single-language init asks framework and data-system questions."""

    @pytest.fixture(autouse=True)
    def _quiet(self, monkeypatch):
        monkeypatch.setattr("click.echo", lambda *_args, **_kwargs: None)

    def test_csharp_framework_and_data_questions_are_asked(self):
        select, asked = _scripted_selector(
            "csharp",
            {
                "Which application framework does the C# code use?": "Blazor",
                "Which database(s) does this folder use?": ["PostgreSQL", "Redis"],
            },
        )
        spec = HandleSingleLanguageQuestions(select).handle("single-language")["spec"]

        assert spec["framework"] == "Blazor"
        assert [item["store"] for item in spec["data_stores"]] == ["PostgreSQL", "Redis"]
        assert spec["data_stores"][0]["access_layers"]
        assert "databases" not in spec
        assert "Which access layer(s) does PostgreSQL use?" in asked

    def test_no_database_skips_data_access(self):
        select, asked = _scripted_selector(
            "go", {"Which database(s) does this folder use?": ["None"]}
        )
        spec = HandleSingleLanguageQuestions(select).handle("single-language")["spec"]

        assert spec["data_stores"] == []
        assert "data_access" not in spec
        assert not any("access layer" in question for question in asked)

    def test_new_tooling_answers_land_under_template_keys(self):
        select, _asked = _scripted_selector(
            "cpp",
            {
                "Which static analysis tool(s) does the C++ code use?": ["cppcheck"],
                "Which mocking library(ies) do the C++ tests use?": ["Trompeloeil"],
                "What code coverage targets do you want to enforce?": "strict",
            },
        )
        spec = HandleSingleLanguageQuestions(select).handle("single-language")["spec"]

        assert spec["linter"] == ["cppcheck"]
        assert spec["mocking_library"] == ["Trompeloeil"]
        assert spec["coverage"]["line"] == 90
        assert spec["compiler"] == "GCC"
