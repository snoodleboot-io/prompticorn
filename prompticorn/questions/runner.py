"""Shared question runner for single-language and monorepo init (PRO-75).

Both flows ask a list of questions against a spec dict. This module is the one
place that decides whether a question is skipped and the one place that writes
answers into the spec, so a skipped question can never leave a key behind.
"""

from collections import ChainMap
from collections.abc import Callable, Mapping, Sequence
from typing import Any

from prompticorn.questions.base.item_question import ItemQuestion
from prompticorn.questions.base.question import Question
from prompticorn.questions.base.repeat_group_question import RepeatGroupQuestion


def resolve_answer(question: Question, answer: Any) -> Any:
    """Resolve a selected option to its stored value.

    Some questions (e.g. coverage targets) present preset names but store a
    structured value (a dict). If the question defines ``get_value`` and it
    resolves the answer, use that; otherwise keep the raw answer.
    """
    get_value = getattr(question, "get_value", None)
    if callable(get_value):
        resolved = get_value(answer)
        if resolved is not None:
            return resolved
    return answer


def spec_key_for(question: Question, language: str) -> str:
    """Resolve the config-``spec`` key under which a question's answer is stored.

    A question may declare an explicit ``config_key`` naming the spec field its
    answer maps to (e.g. every ``*VersionQuestion`` declares ``config_key =
    "runtime"``, and ``shell_type`` declares its own key so it does not collide
    with the folder ``type``). When present it is authoritative. Otherwise the
    ``<language>_`` prefix is stripped from the question key
    (``python_linter`` -> ``linter``), matching the seeded spec field names.

    Both the single-language and monorepo flows normalize through this one
    function, so an answer can never be stored under a key no template reads
    (the historical bugs: ``go_version`` -> ``version`` and monorepo storing the
    raw ``python_linter`` key, both of which templates ignored).

    Raises:
        TypeError: If ``question`` is an item question; its answer belongs in an
            item dict of a repeat group, never at spec level.
    """
    if isinstance(question, ItemQuestion):
        raise TypeError(
            f"{type(question).__name__} is an item question; its answer is stored in "
            "its group's item dict, not under a spec key"
        )
    config_key = getattr(question, "config_key", None)
    if config_key:
        return config_key
    return question.key.replace(f"{language}_", "")


def ask_question(
    question: Question,
    answers: Mapping[str, Any],
    select_option: Callable[..., Any],
) -> Any:
    """Present one question, ask it, and return the resolved answer.

    ``select_option`` is called with the keyword arguments the interactive
    selector takes, so fake selectors keep working.

    Raises:
        UserCancelledError: If the user cancels the question.
    """
    presentation = question.present(answers).normalized()
    answer = select_option(
        question=presentation.question_text,
        options=presentation.options,
        explanations=presentation.option_explanations,
        question_explanation=presentation.explanation,
        default_index=presentation.default_index,
        default_indices=presentation.default_indices,
        allow_multiple=presentation.allow_multiple,
        none_index=presentation.none_index,
    )
    return resolve_answer(question, answer)


def _selected_items(group: RepeatGroupQuestion, answer: Any, spec: Mapping[str, Any]) -> list[str]:
    """Normalise the selector answer to unique selected options, in order.

    The exclusive "none" option (``none_index``) is not an item.
    """
    chosen = [answer] if isinstance(answer, str) else list(answer or [])
    options = group.selector.present(spec).options
    none_index = group.selector.none_index
    none_option = (
        options[none_index] if none_index is not None and none_index < len(options) else None
    )
    return [v for v in dict.fromkeys(chosen) if v != none_option]


def run_group(
    group: RepeatGroupQuestion,
    spec: dict[str, Any],
    language: str,
    select_option: Callable[..., Any],
) -> None:
    """Ask a repeat group and store its list of items in ``spec``.

    The group is skipped (its key removed) when it does not apply or its
    selector has no options. Otherwise the key holds one dict per selected
    option, in selection order, or ``[]`` when nothing was selected. Item
    questions see ``ChainMap(item_so_far, spec)`` and store nothing in the item
    when skipped.
    """
    spec_key = spec_key_for(group, language)
    if not group.applies(spec) or not group.selector.present(spec).options:
        spec.pop(spec_key, None)
        return
    selected = _selected_items(group, ask_question(group.selector, spec, select_option), spec)
    items: list[dict[str, Any]] = []
    for value in selected:
        item = group.new_item(value, spec)
        scope = ChainMap(item, spec)
        for question_cls in group.item_questions:
            item_question = question_cls()
            if not item_question.applies(scope) or not item_question.present(scope).options:
                continue
            item[item_question.item_field] = ask_question(item_question, scope, select_option)
        items.append(item)
    spec[spec_key] = items


def run_questions(
    questions: Sequence[Question],
    spec: dict[str, Any],
    language: str,
    select_option: Callable[..., Any],
) -> None:
    """Ask each question in order and store the answers in ``spec``.

    A question whose ``applies`` is false, or that presents no options, is not
    asked and its spec key is removed (even if it was seeded). Later questions
    see the answers of earlier ones through ``spec``.
    """
    for question in questions:
        spec_key = spec_key_for(question, language)
        if isinstance(question, RepeatGroupQuestion):
            run_group(question, spec, language, select_option)
            continue
        if not question.applies(spec) or not question.present(spec).options:
            spec.pop(spec_key, None)
            continue
        spec[spec_key] = ask_question(question, spec, select_option)
