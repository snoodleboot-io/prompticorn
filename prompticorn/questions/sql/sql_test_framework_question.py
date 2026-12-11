"""SQL framework question (PRO-176)."""

from prompticorn.questions.base.tool_choice_question import ToolChoiceQuestion


class SqlTestFrameworkQuestion(ToolChoiceQuestion):
    """SQL framework - core, single-select (PRO-176).

    Backs the ``Framework`` row of the SQL conventions, which used to show a
    value init never asked for.
    """

    question_key = "sql_test_framework"
    prompt_text = "Which framework tests the SQL code?"
    prompt_explanation = "The test framework shapes how tests are written, organised and run."
    choices = {
        "pgTAP": "Unit tests for PostgreSQL written in SQL, run with pg_prove",
        "tSQLt": "Unit tests for SQL Server (T-SQL)",
        "utPLSQL": "Unit tests for Oracle PL/SQL",
        "dbt tests": "Data and unit tests for dbt models",
    }
