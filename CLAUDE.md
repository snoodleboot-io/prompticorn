<!-- prompticorn: unit=generated/claude-md layer=builtin version=0.0.0-dev.0 digest=80c78b01d0cb5d89a0947ce9a31bcaffc3285960d3b3d65dfd85efa51c74e54d -->
# Claude Configuration

**Agent Count:** 27 primary agents  
**Persona:** None (no persona filtering — all agents)

## Core Conventions

**ALWAYS load first, before any agent:**

```
.claude/conventions/core/general.md
```

This file contains:
- System startup checklist (branch check, session management)
- Feature branch naming conventions
- General development rules
- Session management protocol
- Core conventions (repository structure, error handling, imports)

## Agent Registry

Match the user's request to **ONE** agent and load **ONLY** that file.

| Agent | Purpose | File Path |
|-------|---------|-----------|
| ai-agent | Build LLM applications, RAG systems, agents, and evaluation harnesses | .claude/agents/ai-agent.md |
| architect-agent | System design, architecture planning, and technical decision making | .claude/agents/architect-agent.md |
| ask-agent | Answer questions and provide explanations | .claude/agents/ask-agent.md |
| atdd-agent | Turn requirements into executable acceptance criteria before any implementation begins | .claude/agents/atdd-agent.md |
| backend-agent | Design scalable backend systems, APIs, microservices, and distributed architectures | .claude/agents/backend-agent.md |
| code-agent | Implement features and make direct code changes | .claude/agents/code-agent.md |
| compliance-agent | SOC 2, ISO 27001, GDPR, HIPAA, PCI-DSS compliance | .claude/agents/compliance-agent.md |
| data-agent | Design data pipelines, warehouses, and data quality systems | .claude/agents/data-agent.md |
| debug-agent | Diagnose and fix bugs, issues, and errors | .claude/agents/debug-agent.md |
| devops-agent | Automate deployment, infrastructure, CI/CD pipelines, and cloud operations | .claude/agents/devops-agent.md |
| document-agent | Generate documentation, READMEs, and changelogs | .claude/agents/document-agent.md |
| enforcement-agent | Reviews code against established coding standards and creates change requests | .claude/agents/enforcement-agent.md |
| explain-agent | Code walkthroughs and onboarding assistance | .claude/agents/explain-agent.md |
| frontend-agent | Build accessible, performant user interfaces for web and mobile platforms | .claude/agents/frontend-agent.md |
| incident-agent | Manage incident response, triage, postmortems, and on-call processes | .claude/agents/incident-agent.md |
| migration-agent | Handle dependency upgrades and framework migrations | .claude/agents/migration-agent.md |
| mlai-agent | Design machine learning pipelines, model training, deployment, and inference systems with specialized expertise | .claude/agents/mlai-agent.md |
| observability-agent | Design monitoring, logging, tracing, and alerting systems | .claude/agents/observability-agent.md |
| orchestrator-agent | Coordinate multi-step workflows and manage complex tasks | .claude/agents/orchestrator-agent.md |
| performance-agent | Optimize application performance, identify bottlenecks, and implement benchmarking | .claude/agents/performance-agent.md |
| plan-agent | Develops PRDs and works with architects to create ARDs | .claude/agents/plan-agent.md |
| product-agent | Drive product strategy, requirements, roadmap planning, and metrics | .claude/agents/product-agent.md |
| qa-tester-agent | Design testing strategies, quality assurance processes, and automated test suites | .claude/agents/qa-tester-agent.md |
| refactor-agent | Improve code structure while preserving behavior | .claude/agents/refactor-agent.md |
| review-agent | Code, performance, and accessibility reviews | .claude/agents/review-agent.md |
| security-agent | Design secure systems, threat modeling, vulnerability assessment, and compliance | .claude/agents/security-agent.md |
| test-agent | Write comprehensive tests with coverage-first approach | .claude/agents/test-agent.md |

## Routing Rules

Match the user's request to the appropriate agent:

### Code Implementation
- **Keywords:** "write", "implement", "create", "build", "add feature"
- **Agent:** code-agent

### System Design
- **Keywords:** "design", "architect", "plan system", "design database"
- **Agent:** architect-agent

### Bug Fixing
- **Keywords:** "debug", "fix bug", "not working", "error", "failing"
- **Agent:** debug-agent

### Code Review
- **Keywords:** "review", "check code", "audit", "assess quality"
- **Agent:** review-agent

### Testing
- **Keywords:** "test", "write tests", "coverage", "test suite"
- **Agent:** test-agent

### Refactoring
- **Keywords:** "refactor", "improve code", "clean up", "restructure"
- **Agent:** refactor-agent

### Performance
- **Keywords:** "optimize", "performance", "slow", "speed up", "benchmark"
- **Agent:** performance-agent

### Frontend Development
- **Keywords:** "UI", "interface", "frontend", "component", "accessibility"
- **Agent:** frontend-agent

### Backend Development
- **Keywords:** "API", "backend", "microservice", "database", "server"
- **Agent:** backend-agent

### Documentation
- **Keywords:** "document", "explain", "write docs", "README"
- **Agent:** explain-agent

### Questions
- **Keywords:** "how does", "what is", "explain", "why"
- **Agent:** ask-agent

### Multi-step Workflows
- **Keywords:** "coordinate", "manage", "orchestrate", "complex task"
- **Agent:** orchestrator-agent

### Parallel / Multiagent Execution
- **Keywords:** "parallel", "multiagent", "concurrently", "spawn agents", "fan out", "run lanes"
- **Agent:** orchestrator-agent

### Acceptance Criteria
- **Keywords:** "acceptance criteria", "ATDD", "acceptance test", "given/when/then", "definition of done"
- **Agent:** atdd-agent

### Planning
- **Keywords:** "plan", "PRD", "requirements", "design document"
- **Agent:** plan-agent

### Code Standards
- **Keywords:** "enforce", "standards", "coding style", "check compliance"
- **Agent:** enforcement-agent

### Migrations
- **Keywords:** "migrate", "upgrade", "update dependencies", "framework migration"
- **Agent:** migration-agent

### AI / LLM Engineering
- **Keywords:** "LLM", "prompt", "RAG", "retrieval", "agent", "eval", "embedding"
- **Agent:** ai-agent


## Instructions

1. **Load core conventions:**
   ```
   Read: .claude/conventions/core/general.md
   ```

2. **Analyze the user's request** and match to ONE agent using the routing rules above

3. **Load that agent's file:**
   ```
   Read: .claude/agents/{selected-agent}.md
   ```

4. **Follow the agent's instructions** - The agent file will tell you:
   - What workflow to load
   - What language conventions to load
   - What subagents to load
   - What skills to load
   
5. **Do NOT load anything else** until the agent file explicitly instructs you to

## Notes

- Each agent file is self-contained with all necessary references
- Language conventions are loaded by workflows, not upfront
- Skills are loaded on-demand when workflows require them
- Subagents are loaded only when the primary agent delegates to them