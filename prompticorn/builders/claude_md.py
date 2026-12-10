"""Generator for CLAUDE.md routing file."""

from pathlib import Path

from jinja2 import Environment, FileSystemLoader

from prompticorn.builders.naming_utils import agent_to_file_name

#: Header text when persona filtering is off (``active_personas: null``) and
#: every agent is built. Saying "Software Engineer" here — the old default —
#: claimed a persona the user never chose. (PRO-160)
NO_PERSONA_LABEL = "None (no persona filtering — all agents)"

#: Header text when filtering is on but no persona is selected
#: (``active_personas: []``, or the key absent). The build then emits only the
#: universal agents, so claiming "all agents" — as this case used to — described
#: a build twenty agents larger than the one produced. (PRO-190)
UNIVERSAL_ONLY_LABEL = "None selected (universal agents only)"


def generate_claude_md(primary_agents: list[dict], persona_label: str = NO_PERSONA_LABEL) -> str:
    """Generate CLAUDE.md content with agent routing table.

    Args:
        primary_agents: List of dicts with 'name' and 'description' for each agent
        persona_label: Display-ready persona text, rendered verbatim. Callers
            pass display names (possibly several, comma-joined), not persona
            ids — title-casing here would render "QA / Tester" as "Qa / Tester".

    Returns:
        Content for root CLAUDE.md file
    """
    # Load template. A package path, and correctly so (PRO-166): the CLAUDE.md
    # template is this builder's output format, not authored content — it has no
    # UnitKind and a layer has nowhere to hold an override of it.
    template_dir = Path(__file__).parent.parent / "templates" / "claude"
    jinja_env = Environment(
        loader=FileSystemLoader(str(template_dir)),
        trim_blocks=True,
        lstrip_blocks=True,
    )
    template = jinja_env.get_template("CLAUDE.md.j2")

    # Prepare agent data
    agents_data = []
    for agent_info in primary_agents:
        name = agent_info.get("name", "unknown")
        description = agent_info.get("description", f"Agent: {name}")

        # Clean up description
        if description.startswith("Agent: "):
            description = description[7:].strip()
        if description and description[0].islower():
            description = description[0].upper() + description[1:]

        agents_data.append(
            {
                "name": name,
                "description": description,
                "file_name": agent_to_file_name(name),
            }
        )

    # Generate routing categories
    routing_categories = _generate_routing_categories()

    # Render template
    return template.render(
        agent_count=len(primary_agents),
        persona_name=persona_label,
        agents=agents_data,
        routing_categories=routing_categories,
    )


def _generate_routing_categories() -> list[dict]:
    """Generate routing rules by category.

    Returns:
        List of routing category dictionaries
    """
    return [
        {
            "name": "Code Implementation",
            "keywords": '"write", "implement", "create", "build", "add feature"',
            "agent": "code-agent",
        },
        {
            "name": "System Design",
            "keywords": '"design", "architect", "plan system", "design database"',
            "agent": "architect-agent",
        },
        {
            "name": "Bug Fixing",
            "keywords": '"debug", "fix bug", "not working", "error", "failing"',
            "agent": "debug-agent",
        },
        {
            "name": "Code Review",
            "keywords": '"review", "check code", "audit", "assess quality"',
            "agent": "review-agent",
        },
        {
            "name": "Testing",
            "keywords": '"test", "write tests", "coverage", "test suite"',
            "agent": "test-agent",
        },
        {
            "name": "Refactoring",
            "keywords": '"refactor", "improve code", "clean up", "restructure"',
            "agent": "refactor-agent",
        },
        {
            "name": "Performance",
            "keywords": '"optimize", "performance", "slow", "speed up", "benchmark"',
            "agent": "performance-agent",
        },
        {
            "name": "Frontend Development",
            "keywords": '"UI", "interface", "frontend", "component", "accessibility"',
            "agent": "frontend-agent",
        },
        {
            "name": "Backend Development",
            "keywords": '"API", "backend", "microservice", "database", "server"',
            "agent": "backend-agent",
        },
        {
            "name": "Documentation",
            "keywords": '"document", "explain", "write docs", "README"',
            "agent": "explain-agent",
        },
        {
            "name": "Questions",
            "keywords": '"how does", "what is", "explain", "why"',
            "agent": "ask-agent",
        },
        {
            "name": "Multi-step Workflows",
            "keywords": '"coordinate", "manage", "orchestrate", "complex task"',
            "agent": "orchestrator-agent",
        },
        {
            "name": "Parallel / Multiagent Execution",
            "keywords": '"parallel", "multiagent", "concurrently", "spawn agents", '
            '"fan out", "run lanes"',
            "agent": "orchestrator-agent",
        },
        {
            "name": "Acceptance Criteria",
            "keywords": '"acceptance criteria", "ATDD", "acceptance test", '
            '"given/when/then", "definition of done"',
            "agent": "atdd-agent",
        },
        {
            "name": "Planning",
            "keywords": '"plan", "PRD", "requirements", "design document"',
            "agent": "plan-agent",
        },
        {
            "name": "Code Standards",
            "keywords": '"enforce", "standards", "coding style", "check compliance"',
            "agent": "enforcement-agent",
        },
        {
            "name": "Migrations",
            "keywords": '"migrate", "upgrade", "update dependencies", "framework migration"',
            "agent": "migration-agent",
        },
        {
            "name": "AI / LLM Engineering",
            "keywords": '"LLM", "prompt", "RAG", "retrieval", "agent", "eval", "embedding"',
            "agent": "ai-agent",
        },
    ]
