"""The CLAUDE.md persona header must reflect what was actually selected.

`prompt_builder` read `config.get("persona")` — singular — but the CLI only
ever writes `active_personas`, a list. The key never existed, so the default
fired on every build and every generated CLAUDE.md was stamped
"Persona: Software Engineer" regardless of what the user picked.

Reference: PRO-160
"""

import pytest

from prompticorn.builders.claude_md import (
    NO_PERSONA_LABEL,
    UNIVERSAL_ONLY_LABEL,
    generate_claude_md,
)
from prompticorn.personas.registry import DeprecatedPersonaWarning
from prompticorn.prompt_builder import _describe_personas


@pytest.mark.parametrize("config", [None, {}, {"active_personas": []}, {"active_personas": None}])
def test_no_selection_does_not_claim_a_persona(config):
    """With nothing selected the honest header is 'none', not a real persona."""
    label = _describe_personas(config)
    assert label in (NO_PERSONA_LABEL, UNIVERSAL_ONLY_LABEL)
    assert "Software Engineer" not in label


def test_filtering_off_is_labelled_all_agents():
    """`active_personas: null` disables filtering, so every agent is built."""
    assert _describe_personas({"active_personas": None}) == NO_PERSONA_LABEL


@pytest.mark.parametrize("config", [None, {}, {"active_personas": []}])
def test_empty_selection_is_labelled_universal_only(config):
    """An empty selection filters down to the universal agents. The header used
    to say "all agents" here, for a build that emitted five. (PRO-190)
    """
    label = _describe_personas(config)
    assert label == UNIVERSAL_ONLY_LABEL
    assert "all agents" not in label


@pytest.mark.parametrize(
    ("active_personas", "label"),
    [(None, NO_PERSONA_LABEL), ([], UNIVERSAL_ONLY_LABEL)],
)
def test_label_matches_the_agents_a_build_emits(tmp_path, active_personas, label):
    """The header and the build must agree on what "no persona" means."""
    from prompticorn.personas import PersonaRegistry
    from prompticorn.prompt_builder import PromptBuilder

    PromptBuilder("claude").build(
        tmp_path, {"variant": "minimal", "active_personas": active_personas}, dry_run=False
    )
    claude_md = (tmp_path / "CLAUDE.md").read_text(encoding="utf-8")
    emitted = {
        p.stem.removesuffix("-agent") for p in (tmp_path / ".claude" / "agents").glob("*.md")
    }
    universal = set(PersonaRegistry.from_resolver().get_universal_agents())

    assert f"**Persona:** {label}" in claude_md
    if label == UNIVERSAL_ONLY_LABEL:
        assert emitted == universal
    else:
        assert emitted > universal


def test_reads_active_personas_not_the_singular_key():
    """The exact bug: a `persona` key is not what the CLI writes."""
    assert _describe_personas({"persona": "qa_tester"}) == UNIVERSAL_ONLY_LABEL
    assert _describe_personas({"active_personas": ["qa_tester"]}) == "QA / Tester"


def test_multiple_personas_are_all_named():
    label = _describe_personas({"active_personas": ["qa_tester", "devops_engineer"]})
    assert label == "QA / Tester, DevOps Engineer"


def test_display_names_are_not_title_cased():
    """`.title()` turned "QA / Tester" into "Qa / Tester" and "SRE" into "Sre"."""
    assert _describe_personas({"active_personas": ["qa_tester"]}) == "QA / Tester"


def test_unknown_persona_falls_back_to_its_id_rather_than_failing():
    """A cosmetic header must never break a build."""
    assert _describe_personas({"active_personas": ["not_a_persona"]}) == "not_a_persona"


def test_label_reaches_the_rendered_document_verbatim():
    rendered = generate_claude_md(
        [{"name": "test", "description": "Write tests"}],
        "QA / Tester, DevOps Engineer",
    )
    assert "**Persona:** QA / Tester, DevOps Engineer" in rendered


def test_default_rendered_header_claims_nothing():
    rendered = generate_claude_md([{"name": "test", "description": "Write tests"}])
    assert f"**Persona:** {NO_PERSONA_LABEL}" in rendered


def test_a_deprecated_alias_renders_as_the_persona_it_resolves_to():
    """`software_engineer` resolves to `fullstack_software_engineer`, and the
    header must say so — stamping the alias's own "Software Engineer
    (Fullstack)" label would keep advertising an id nobody should copy. (PRO-159)
    """
    with pytest.warns(DeprecatedPersonaWarning):
        label = _describe_personas({"active_personas": ["software_engineer"]})

    assert label == "Fullstack Software Engineer"


@pytest.mark.parametrize(
    "selection",
    [
        ["software_engineer", "fullstack_software_engineer"],
        ["fullstack_software_engineer", "software_engineer"],
        ["software_engineer", "software_engineer"],
    ],
)
def test_an_alias_and_its_target_are_named_once(selection):
    """Both spellings resolve to one persona, so the header names it once. (PRO-191)"""
    with pytest.warns(DeprecatedPersonaWarning):
        label = _describe_personas({"active_personas": selection})

    assert label == "Fullstack Software Engineer"


def test_deduplication_keeps_first_seen_order():
    selection = ["qa_tester", "software_engineer", "fullstack_software_engineer"]
    with pytest.warns(DeprecatedPersonaWarning):
        label = _describe_personas({"active_personas": selection})

    assert label == "QA / Tester, Fullstack Software Engineer"


def test_fallback_ids_are_deduplicated_too():
    """The registry-failure fallback renders raw ids; those collapse as well."""
    assert _describe_personas({"active_personas": ["nope", "nope"]}) == "nope"
