"""Handler for single-language repository question flow.

This module defines the HandleSingleLanguageQuestions class which
manages the question flow for single-language repositories. It
prompts users to select a primary language and then asks all
language-specific questions from the configured pipeline.

The handler coordinates:
1. Language selection from supported languages
2. Loading of core questions for the selected language, plus the
   single-language-only questions (framework, databases, data access; PRO-177)
3. Presentation of each question to gather user preferences
4. Compilation of responses into a configuration dictionary
"""

from typing import Any

import click

from prompticorn.config_handler import create_default_config
from prompticorn.questions.language import (
    LANGUAGE_KEYS,
    get_language_questions,
    get_single_language_questions,
)
from prompticorn.questions.runner import resolve_answer, run_questions, spec_key_for

__all__ = ["HandleSingleLanguageQuestions", "resolve_answer", "spec_key_for"]


class HandleSingleLanguageQuestions:
    """Handler for single-language repository questions.

    This handler manages the interactive question flow for users setting up
    a single-language project. It guides users through language selection
    and then presents language-specific configuration questions.

    The handler ensures a smooth user experience by:
    - Prompting for language selection first
    - Loading only relevant questions for the selected language
    - Collecting user responses in the proper configuration format
    - Returning a properly formatted configuration dictionary

    Attributes:
        select_option: Function for interactive option selection in the UI
    """

    def __init__(self, ui_selector: Any) -> None:
        """Initialize with a UI selector function.

        Args:
            ui_selector: Function to use for interactive selection.
                        Should accept question, options, explanations,
                        question_explanation, and default_index parameters.
        """
        self.select_option = ui_selector

    def handle(self, repo_type: str) -> dict[str, Any]:
        """Handle single-language repository questions.

        Guides the user through the single-language setup flow:
        1. Selects primary programming language
        2. Loads language-specific questions
        3. Asks each question and collects responses
        4. Returns complete configuration dictionary

        Args:
            repo_type: The repository type (typically "single-language")

        Returns:
            Configuration dictionary with user responses in the format:
            {
                "version": "1.0",
                "repository": {"type": repo_type},
                "spec": {
                    "language": selected_language,
                    ...language-specific settings...
                }
            }

        Raises:
            UserCancelledError: If user cancels the flow at any point
        """
        # Select primary language
        click.echo("\n\nSelect your primary language:")
        language = self.select_option(
            question="What is your primary language?",
            options=LANGUAGE_KEYS,
            explanations={},
            question_explanation="Select the primary language for your project",
            default_index=LANGUAGE_KEYS.index("python") if "python" in LANGUAGE_KEYS else 0,
        )

        # Core questions, then the ones only this flow asks: a single-language
        # project has no folder type, so the framework and data-system questions
        # the monorepo asks per folder are asked once here (PRO-177).
        lang_questions = get_language_questions(language) + get_single_language_questions(language)
        config = create_default_config(language, repo_type=repo_type)
        spec = config["spec"]

        run_questions(lang_questions, spec, language, self.select_option)

        return config
