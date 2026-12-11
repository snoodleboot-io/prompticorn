<!-- path: prompticorn/prompts/agents/core/core-conventions.md -->
# Core Conventions

Project coding standards - base conventions for all projects. 

For language-specific rules, see the per-language files under `.claude/conventions/languages/` (e.g. `python.md`, `typescript.md`).

All mode-specific rules inherit from this file.

## Repository Structure

Repository type: {{ repository_type or "_(set in .prompticorn.yaml)_" }}

{# Tags use `-%}` and the section ends in `{{ "" }}` so it renders the same with
    and without trim_blocks (convention_generator vs CoreFilesLoader). -#}
{% if repository_type == "multi-language-monorepo" -%}
Each configured folder follows its own language's conventions:
{% for area in language_areas -%}
- `{{ area.folder or "(folder not set)" }}`{% if area.kind %} — {{ area.kind }}{% endif %} → include: `.claude/conventions/languages/{{ area.language }}.md`
{% else -%}
- _(no folders configured — add them to `spec` in .prompticorn.yaml)_
{% endfor -%}
{% elif repository_type == "mixed-collocation" -%}
Languages share directories; a file's language (its extension) determines which rules apply:
{% for language in languages -%}
- {{ language }} files → include: `.claude/conventions/languages/{{ language }}.md`
{% else -%}
- _(no languages configured — add them to `spec` in .prompticorn.yaml)_
{% endfor -%}
{% elif languages | length == 1 -%}
Include `.claude/conventions/languages/{{ languages[0] }}.md` for your primary language.
{% elif languages -%}
Include the conventions for each configured language:
{% for language in languages -%}
- `.claude/conventions/languages/{{ language }}.md`
{% endfor -%}
{% else -%}
Include `.claude/conventions/languages/<language>.md` for your primary language.
{% endif -%}
{{ "" }}
## File & Folder Structure

{{ source_layout }}

Rule: One export per file unless it is a barrel (index.ts).
Rule: Co-locate tests with source (auth.ts → auth.test.ts).

### Class Organization Rules

Rule: One class per file. Each class must be in its own dedicated file. This must be STRICTLY enforced.
Rule: Filename must be the snake_case version of the class name.
  - Example: `class ConfigHandler` → `config_handler.py`
  - Example: `class SelectionState` → `selection_state.py`
  - Example: `class SingleSelectState` → `single_select_state.py`
  - Example: `class RenderStage` → `render_stage.py`
  - Example: `class CommandFactory` → `command_factory.py`

This rule ensures:
- Clear file-to-class mapping for maintainability
- Easier navigation in IDEs
- Consistent naming across the codebase
- Simplified imports and dependency tracking

### SOLID Principles for OOP Components

All OOP components must follow SOLID principles:

**S - Single Responsibility Principle (SRP)**
- Each class has one reason to change
- A class should do one thing and do it well
- Split large classes into smaller, focused ones

**O - Open/Closed Principle (OCP)**
- Open for extension, closed for modification
- Use inheritance, composition, or interfaces to extend behavior
- Avoid modifying existing working code to add features

**L - Liskov Substitution Principle (LSP)**
- Subtypes must be substitutable for their base types
- Derived classes should extend behavior without changing contracts
- Breaking parent behavior in subclasses violates LSP

**I - Interface Segregation Principle (ISP)**
- Clients should not depend on interfaces they don't use
- Split large interfaces into smaller, focused ones
- Prefer multiple small interfaces over one large interface

**D - Dependency Inversion Principle (DIP)**
- Depend on abstractions, not concrete implementations
- High-level modules should not depend on low-level modules
- Both should depend on abstractions (interfaces/abstract classes)

## Error Handling

{# Only the languages with an error-handling question can set this, so the line
   is omitted when unset rather than rendering a placeholder (PRO-176). -#}
{% if error_handling and error_handling != "Not specified" %}Pattern: {{ error_handling }}

{% endif %}- Never swallow errors silently
- Always include context: Error("failed to fetch user: " + userId)
- Log at the boundary where the error is handled, not where it is thrown
- Use typed errors, not generic Error or Exception

## Imports & Dependencies

- Prefer standard library over third-party where equivalent
- No circular imports
- Group imports: stdlib → third-party → internal (blank line between groups)
- Flag any new dependency before adding it

## Testing

Testing conventions are language-specific. See your language's conventions file for:
- Test framework recommendations
- Coverage targets
- Test style patterns
- Mocking approaches

{# Asked per backend folder, and once in single-language init for the languages
   with a data-access question (PRO-177). Languages without one cannot set it, and
   a project may use no database, so the section renders only what is set. Per-store
   access layers render from ``data_stores`` (PRO-79); the flat rows are the
   fallback for a spec that only carries databases / data_access. -#}
{% if data_stores or databases or data_access %}## Database

{% if data_stores %}Database:            {% for store in data_stores %}{{ store.store }}{% if store.access_layers %} ({{ store.access_layers | join(", ") }}){% endif %}{% if not loop.last %}, {% endif %}{% endfor %}{{ "\n" }}{% else %}{% if databases %}Database:            {{ databases }}
{% endif %}{% if data_access %}Data access:         {{ data_access }}
{% endif %}{% endif +%}
{% endif %}## Git & PR Conventions

Branch naming:       feat|fix|chore|docs / ticket-id - short-description
MANDATORY WITHOUT EXCEPTION: Ticket IDs MUST be real and obtained from user-provided files, actual project tickets, or the feature request. 
DO NOT hallucinate, invent, or use fake ticket IDs like "PROJ-123" or "#456" unless they are explicitly provided in the user's request or associated project documentation.
Commit style:        {{ commit_style if commit_style else "_(not specified)_  e.g., Conventional Commits, free-form" }}
PR size:             {{ (pr_size ~ " lines changed (soft limit)") if pr_size else "_(not specified)_  e.g., 400 lines changed (soft limit)" }}

## Deployment

Target:              {{ deploy_target if deploy_target else "_(not specified)_  e.g., AWS Lambda, Vercel, GKE" }}

---

# Language-Specific Conventions

For language-specific rules, include the appropriate context from:
- `Core Conventions Typescript` - TypeScript/JavaScript
- `Core Conventions Python` - Python
- `Core Conventions Golang` - Go
- `Core Conventions Java` - Java
- `Core Conventions Rust` - Rust
- `Core Conventions SQL` - SQL

These files contain language-specific patterns for:
- Error handling patterns
- Type system usage
- Testing frameworks and patterns
- Module/dependency management

## Session Context Management

All modes must follow the session management protocol defined in `core-session.md`:

1. **Check for session on startup** - Look for existing session for current branch
2. **Create session if needed** - New session if none exists for current branch
3. **Update on mode switch** - Record exit from current mode, entry to new mode
4. **Record actions** - Log significant actions with timestamps
5. **Maintain context** - Keep Context Summary current

Session files provide continuity across mode switches and persist workflow state.
See `Core Session` for complete protocol and file format specifications.
