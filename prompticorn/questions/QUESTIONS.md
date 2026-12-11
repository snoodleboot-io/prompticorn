# QUESTIONS Package

The QUESTIONS package is what makes PROMPTICORN interactive. Before generating any configuration files, the system needs to understand the project it's working with - what programming language is being used, what frameworks, what testing approaches. The questions system handles this discovery process through an engaging CLI experience.

## Why Questions Matter

Configuration isn't something that should be guessed or assumed. A Python project has different needs than a TypeScript project. A project using pytest has different testing requirements than one using unittest. Rather than hardcoding defaults or requiring users to manually edit configuration files, PROMPTICORN asks interactive questions to understand the project context.

This approach has several advantages. First, it guides users through the setup process rather than leaving them to figure things out on their own. Second, it ensures the generated configuration is appropriate for the specific project. Third, it surfaces important decisions that might otherwise be overlooked.

## Question Architecture

The following diagram shows how questions are loaded and executed:

```mermaid
flowchart TB
    subgraph Config["YAML Configuration"]
        YAML["question_pipelines.yaml"]
    end
    
    subgraph Questions["Question System"]
        Language["language.py"]
        Factory["Question Factory"]
    end
    
    subgraph Questions2["Question Instances"]
        Q1["LanguageQuestion"]
        Q2["FrameworkQuestion"]
        Q3["TestQuestion"]
    end
    
    subgraph UI["User Interface"]
        Render["Renderer"]
        Input["Input Provider"]
    end
    
    YAML --> Factory
    Factory --> Q1
    Factory --> Q2
    Factory --> Q3
    
    Q1 --> Render
    Q2 --> Render
    Q3 --> Render
    
    Render --> Input
    Input --> User["User"]
```

## The Question Abstraction

At the heart of the system is the [`Question`](base/question.py) abstract base class. Every question is a class that implements a small set of properties. The `key` property provides a unique identifier - this is how the answer gets stored in the configuration. The `question_text` is what the user sees when asked the question. The `explanation` provides context about why this question matters.

```mermaid
classDiagram
    class Question {
        +key: str
        +question_text: str
        +explanation: str
        +options: list[str]
        +option_explanations: list[str]
        +default: str | None
        +default_indices: list[int] | None
        +allow_multiple: bool
        +none_index: int | None
    }
    
    class LanguageQuestion {
        +key = "language"
        +options = ["Python", "TypeScript", ...]
    }
    
    class PythonVersionQuestion {
        +key = "python_version"
        +options = ["3.11", "3.12", ...]
    }
    
    Question <|-- LanguageQuestion
    Question <|-- PythonVersionQuestion
```

The most important property is `options`, which defines what choices the user can pick from. But that's not all - there's also `option_explanations` which provides additional context for each option, helping users make informed decisions. A user choosing between linters, for instance, benefits from understanding what each linter emphasizes.

The system supports defaults through the `default` and `default_indices` properties. Rather than requiring users to make every decision, sensible defaults are provided for common cases. Users can simply press Enter to accept defaults or explicitly select different options.

## Language Organization

One of the most powerful features is how questions are organized by programming language. When you select Python as your language, you get Python-specific questions. Select TypeScript, and you get TypeScript-specific questions. This prevents the overwhelm of seeing options that aren't relevant to your project.

```mermaid
flowchart LR
    subgraph YAML["question_pipelines.yaml"]
        Python["python:"]
        TS["typescript:"]
        Go["go:"]
    end
    
    subgraph PythonQ["Python Questions"]
        Lang["LanguageQuestion"]
        Ver["PythonVersionQuestion"]
        Linter["PythonLinterQuestion"]
        Format["PythonFormatterQuestion"]
        Test["TestFrameworkQuestion"]
    end
    
    subgraph TSQ["TypeScript Questions"]
        LangT["LanguageQuestion"]
        VerT["TypeScriptVersionQuestion"]
        Framework["TypeScriptFrameworkQuestion"]
    end
    
    Python --> PythonQ
    TS --> TSQ
```

Under the hood, this works through a YAML configuration file called [`question_pipelines.yaml`](question_pipelines.yaml). This file maps each language to a list of question class names. When the system needs questions for Python, it looks up the Python entry in the YAML and instantiates each listed class.

This architecture means adding support for a new language doesn't require changing code - you just add an entry to the YAML file and create the appropriate question classes. Similarly, you can customize the questions for existing languages by editing the YAML.

## The Question Factory

The [`language`](language.py) module contains the logic for loading and instantiating questions. The `get_language_questions` function is the main entry point - you pass it a language name and it returns a list of Question instances ready to be asked.

```python
from prompticorn.questions.language import get_language_questions

# Get questions for a specific language
questions = get_language_questions("python")

# questions is now a list of Question instances:
# [LanguageQuestion, PythonVersionQuestion, PythonLinterQuestion, ...]
```

The function uses the AbstractFactory pattern to instantiate classes dynamically. This means question classes can be registered once and then created by name without explicit imports. It's a decoupled approach that makes the system flexible.

Error handling is important here. If a question class is referenced in the YAML but can't be instantiated - maybe the class was renamed or removed - the system raises a `QuestionPipelineError` with clear information about what went wrong. This makes debugging configuration issues much easier.

## Question Types

The base Question class provides a foundation, but different situations call for different behaviors. The `allow_multiple` property enables multi-select questions where users can pick several options. The `none_index` property enables mutual exclusion, where selecting "none of the above" automatically deselects everything else.

```mermaid
flowchart TB
    subgraph Single["Single Selection"]
        Q1["Choose one: A, B, or C"]
        S1["User selects: B"]
        S2["Result: {B}"]
    end["Multi
    
    subgraph Multi Selection"]
        Q2["Choose all that apply: A, B, C"]
        S3["User selects: A, C"]
        S4["Result: {A, C}"]
    end
    
    subgraph Mutual["Mutual Exclusion"]
        Q3["Select (A, B, C, or None)"]
        S5["User selects: None"]
        S6["Result: {} (all deselected)"]
    end
```

These aren't just boolean flags - they trigger different UI behaviors. A multi-select question allows toggling individual options and requires different Enter key handling. A mutual exclusion question ensures consistent state no matter what order users make their selections in.

## Creating Custom Questions

If the built-in questions don't cover your needs, you can create custom questions. The process is straightforward: create a class that inherits from Question, implement the required properties, and add your class to the question pipeline YAML.

```python
from prompticorn.questions.base.question import Question

class CustomLintingRulesQuestion(Question):
    """Question about additional linting rules to enable."""
    
    @property
    def key(self) -> str:
        return "custom_linting_rules"
    
    @property
    def question_text(self) -> str:
        return "Which additional linting rules should be enabled?"
    
    @property
    def explanation(self) -> str:
        return "These rules enforce team-specific coding standards."
    
    @property
    def options(self) -> list[str]:
        return [
            "Strict null checks",
            "Immutability requirements",
            "Naming conventions",
            "All of the above"
        ]
    
    @property
    def option_explanations(self) -> list[str]:
        return [
            "Enable strict null/undefined checking",
            "Require readonly props and const",
            "Enforce naming style consistency",
            "Enable all custom rules"
        ]
```

For example, if your team has specific coding standards you want to enforce, you might create a question that asks which custom rules to enable. The question would list your team's custom rules as options, with explanations describing what each rule does. When users run the init process, they'll see your custom question alongside the standard ones.

## Integration with the UI

The questions system doesn't exist in isolation - it works closely with the UI package to present questions to users and collect answers. Each question is rendered using one of the UI's renderers, and user input is collected through the UI's input providers.

```mermaid
sequenceDiagram
    participant CLI
    participant Questions
    participant UI
    participant User
    
    CLI->>Questions: get_language_questions("python")
    Questions->>CLI: [LanguageQuestion, ...]
    
    loop For each question
        CLI->>UI: select_option_with_explain(question)
        UI->>User: Render options
        User->>UI: Press 1 for pytest
        UI->>CLI: Return "pytest"
    end
    
    CLI->>User: Configuration complete
```

This integration is seamless from the user's perspective. They run `prompt init`, select their language, and then work through a series of questions. Each question appears with its options, explanations, and clear instructions. The answers are collected and used to configure the subsequent file generation.

## Question Scoping: Four Tiers

Questions are organized into scopes that determine where their answers are
stored and which folders they apply to:

1. **Core (per-language)** — Asked for every language/folder. Stored on the
   spec. Driven by the `core:` list of each language in `question_pipelines.yaml`.
   Includes language, runtime, package manager, test framework, linter,
   formatter, mocking library, coverage tool, coverage targets, and
   `layout_style` / `error_handling` where the language offers a choice. Every
   value a language's conventions template renders is either asked here or
   rendered only when set (PRO-176); `tests/unit/test_question_template_wiring.py`
   walks each template against its pipeline. Tooling questions with a fixed
   option table subclass `ToolChoiceQuestion` (`base/tool_choice_question.py`),
   and every language that renders coverage targets asks the shared
   `CoverageTargetsQuestion` (`testing/coverage_targets_question.py`).

2. **Single (single-language only)** — Asked once, after the core questions,
   only when the repository is single-language. Driven by the `single:` list.
   A single-language project has no folder type to key the fungible questions
   on, so the application framework and **data-system** questions are asked
   here instead (PRO-177). The data-access question is skipped when no database
   was chosen.

3. **Fungible (per-folder)** — Asked only for monorepo folders, keyed by
   `{type}/{subtype}` (e.g. `backend/api`, `frontend/ui`) under each language's
   `fungible:` block. This tier carries the application framework question and the
   **data-system** questions.

4. **Project (language-agnostic)** — Asked once for the whole repository and
   stored under `project`. Now limited to `commit_style`, `pr_size`, and
   `deploy_target`.

### Data-system questions (`data_stores`)

The data system is one **repeat group**, `DataStoresQuestion` (PRO-78), asked per
backend folder (fungible) and once in single-language init (`single`). SQL asks
it in `core`, since an SQL project *is* the data layer. Frontend folders never
see it.

- **Selector:** `DatabasesQuestion`, multi-select over 13 stores (PostgreSQL,
  MySQL, MariaDB, SQLite, MongoDB, Cassandra, DynamoDB, Firestore, Redis,
  Memcached, Elasticsearch, BigQuery, Snowflake) plus an exclusive `None`.
- **Per store:** `DataStoreAccessLayerQuestion` asks "Which access layer(s) does
  X use?" with options that depend on the store's category and the language.
- **Stored as** `data_stores: [{store, category, access_layers}]` on the spec.
  `[]` means the question was asked and nothing chosen; the key is absent when
  never asked.
- **Catalogue:** `questions/data/data_stores.py` holds `STORE_CATEGORY` (seven
  categories: relational, document, wide_column, key_value, cache, search,
  warehouse; unknown stores are `other`), the per-language option tables
  (`ACCESS_LAYERS`, relational tables moved from the former `*DataAccessQuestion`
  classes), `STORE_ACCESS_OVERRIDES` (only Python Firestore) and the language
  independent `ANY` fallback. Resolution: override, language+category, `ANY`.
- A store with no options is not asked. A SQL project with no store is no longer
  asked an access layer.

### Conditional questions and the shared runner

`Question.depends_on` (tuple of spec keys) and `Question.applies(answers)` decide
whether a question is asked; `Question.present(answers)` builds the
`Presentation` (text, options, default index/indices, `none_index`) shown to the
user. `prompticorn/questions/runner.py` (`run_questions`, `ask_question`) is the
one place that skips and stores answers; single-language init and the monorepo
per-folder flow both call it. A `depends_on` key must be seeded or produced by an
earlier question in the same list (enforced by `tests/unit/questions/test_runner.py`).

These appear under the `fungible.backend/api`, `fungible.backend/worker`,
`fungible.backend/cli`, and `fungible.backend/data` keys of each backend-capable
language.

### The `backend/data` subtype

A new backend subtype, **`data`**, represents a folder that *is* a data system
(e.g. a warehouse, ETL, or analytics package). It belongs to the data-system
group and is asked **only** the `data_stores` group — no
application framework question.

### Migration of legacy configs

Older configs stored a single scalar `project.database` / `project.orm` (plus
`project.layout_style` / `project.error_handling`). On load, two one-shot,
idempotent migrations run in order:

1. `ConfigHandler._migrate_old_orm_database_to_fungible` (PRO-3) seeds
   `databases` / `data_access` lists on each spec and moves `layout_style` /
   `error_handling` onto the spec.
2. `ConfigHandler._migrate_databases_data_access_to_data_stores` (PRO-78)
   converts those flat lists to `data_stores`. Each store gets its category
   (unknown stores are `other`); the legacy `data_access` list is attached to
   every relational store (or to the first store when none is relational).
   An orphan `data_access` with no store keeps its legacy key. Frontend folders
   just lose the legacy keys. A spec that already has `data_stores` is never
   touched.

Both mutate the config in memory; the file is rewritten on the next save.
The core and SQL conventions render `data_stores` per store (`PostgreSQL
(SQLAlchemy, Raw SQL), Redis`) from the render context built by
`data_store_context` in `spec_values.py`. That context also keeps the
comma-joined `databases` / `data_access` strings; a spec that only carries those
legacy keys renders the flat rows.

## See Also

For the main PROMPTICORN package overview, see the parent [PROMPTICORN](../PROMPTICORN.md) documentation. For details on the interactive UI system that presents these questions, see the [UI](ui/UI.md) package documentation.
