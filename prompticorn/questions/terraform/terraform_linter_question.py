"""Terraform linting question (PRO-176)."""

from prompticorn.questions.base.tool_choice_question import ToolChoiceQuestion


class TerraformLinterQuestion(ToolChoiceQuestion):
    """Terraform linting - core, multi-select (PRO-176).

    Backs the ``Linting`` row of the Terraform conventions, which used to show a
    value init never asked for.
    """

    question_key = "terraform_linter"
    prompt_text = "Which linter / scanner(s) check the Terraform code?"
    prompt_explanation = (
        "Linters catch bugs and style problems before review. You can select several."
    )
    choices = {
        "tflint": "Provider-aware linter for errors and best practices",
        "checkov": "Policy and security scanner for IaC",
        "trivy": "Security scanner for misconfigurations (successor to tfsec)",
        "terrascan": "Policy-as-code scanner for IaC",
    }
    default_choices = ("tflint",)
    multiple = True
