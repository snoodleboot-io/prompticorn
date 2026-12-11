# Dependent-question model (PRO-74)

**Status:** design only; no production code changes. Implementation tickets: PRO-75
(conditionals), PRO-76 (repeat groups), PRO-77 (option providers), PRO-78
(data-store remodel), PRO-79 (rendering + harness).

All `file:line` references are against `origin/main` at the time of writing (after #169).

## 1. Problem

Init asks every question as an independent, flat prompt. Three things the data-system
questions need do not fit that:

1. `data_access` only makes sense after `databases` has an answer.
2. A store-specific follow-up ("how do you access *this* store?") has no home. Today one
   `data_access` list is shared by every store, so "SQLAlchemy" can be attached to Redis.
3. The access-layer options depend on the store, but a question's `options` is a
   constant (`Question.options`, `question.py:64-71`).

The only dependency mechanism that exists is a hardcoded dict in the single-language
handler, `ASKED_ONLY_WHEN_SET = {"data_access": "databases"}`
(`handle_single_language_questions.py:30`, consumed at `:142-145`). The monorepo runner
does not have it at all, so a monorepo backend folder is asked `data_access` even when it
chose no database (see 2.3).

## 2. What exists today

### 2.1 Question interface

- `Question` (`questions/base/question.py:12-134`) is a duck-typed interface of
  properties: `key` (`:35`), `question_text` (`:44`), `explanation` (`:55`), `options`
  (`:65`), `option_explanations` (`:74`), `default` (`:84`), `default_indices` (`:94`),
  `allow_multiple` (`:104`), `none_index` (`:124`). Everything is static; no property takes
  an argument, and nothing sees prior answers.
- Two optional hooks are discovered with `getattr`, not declared on the base class:
  `get_value(answer)` (`handle_single_language_questions.py:40-45`, `resolve_answer`) and
  `config_key` (`:63`, `spec_key_for`). `DatabasesQuestion.get_value`
  (`questions/data/database_question.py:97-107`) is the precedent: it drops the `None`
  marker and returns `[]`.
- `ToolChoiceQuestion` (`questions/base/tool_choice_question.py:12-86`) is a declarative
  subclass: class attributes `question_key`, `prompt_text`, `prompt_explanation`,
  `choices` (option to explanation), `default_choices`, `multiple`. Still static.
- `spec_handler.py` (`SingleLanguageSpecHandler.create_spec`, `:77-112`) and
  `folder_spec.py` (`FolderSpec`, `:84-178`) seed the spec with defaults from
  `language_defaults.yaml`. Neither seeds `databases` / `data_access`;
  `get_default_single_language_template` does (`config_handler.py:326-327`).
  `FolderSpec.to_dict` (`:159-178`) emits a fixed field set; monorepo answers are added to
  that dict afterwards by key.
- `repository_type_question.py` and `folder_mapping_question.py` are flow questions asked
  outside the language pipelines (the wiring test skips `base`, `project`, `handlers`:
  `test_question_template_wiring.py:281`). Out of scope here.

### 2.2 Pipelines and tiers

`questions/question_pipelines.yaml` maps language to tiers (header `:1-15`):

- `core`: asked once per language. Both flows.
- `single`: asked only in single-language init, after core (PRO-177). E.g. python
  `:32-35`.
- `fungible`: keyed by `<type>/<subtype>` (`backend/api`, `backend/worker`, `backend/cli`,
  `backend/data`, `frontend/ui`, `frontend/e2e`), asked per monorepo folder. E.g. python
  `:36-52`.
- Every tier is a flat list of class names. `sql` puts `DatabasesQuestion` and
  `SqlDataAccessQuestion` in `core` (`:507-516`) because SQL is the data layer.

Loading: `_load_pipelines` (`questions/language.py:120-141`) reads the YAML from the package
dir (deliberately not an overridable content unit, `:134-138`).
`get_core_questions` (`:144`), `get_fungible_questions` (`:194`),
`get_single_language_questions` (`:241`) and `get_language_questions` (`:280`, core only)
instantiate class names with `AbstractFactory[Question]`. Core and single raise
`QuestionPipelineError` on an unknown class; fungible silently skips it (`:234-236`).

Runners (the only code that decides what gets asked):

| Flow | Runner | What it does |
|---|---|---|
| single-language | `HandleSingleLanguageQuestions.handle` (`handle_single_language_questions.py:96-148`) | `core + single` (`:135`), `create_default_config` seeds the spec (`:136`), loop `:140-146`; `_ask_question` (`:150-187`) passes `default_index` from `question.default`, plus `default_indices`, `allow_multiple`, `none_index` |
| monorepo, per folder | `_ask_language_questions_for_folder` (`cli.py:307-385`) | core loop `:349-359`, then `get_fungible_questions(language, "<type>/<subtype>")` loop `:371-382`. Called from `:205` and `:283` |
| monorepo (dead) | `_ask_folder_questions` (`cli.py:387-443`) | no callers (`grep` finds only the definition). Duplicate of the core loop |

### 2.3 Behavioural gaps between the runners (found while reading)

These matter because the design routes both flows through one runner:

1. The monorepo loops call the selector with `default_index=0` and no `default_indices` or
   `none_index` (`cli.py:349-358`, `:371-381`), so `question.default`, preselected
   indices and the exclusive `None` option are ignored in monorepo init. The single-language
   runner honours all three (`:169-186`).
2. The monorepo loops do not apply `ASKED_ONLY_WHEN_SET`.
3. `_ask_language_questions_for_folder` swallows `QuestionPipelineError` for core
   (`:342-346`) and fungible (`:366-370`).
4. `custom/custom` folders (`cli.py:195-200`) have no fungible entry, so they are never
   asked the data-system questions. PRO-3 nonetheless seeds `databases`/`data_access` on
   `custom` folders from legacy scalars (`config_handler.py:249-255`).

Fixing 1 and 2 changes monorepo prompt behaviour (defaults and the `None` option start
working). It cannot change generated output for existing configs. The tests that stub
`select_option_with_explain` for monorepo init must be checked for asserted kwargs when
PRO-75 lands.

### 2.4 Answers to spec keys

`spec_key_for(question, language)` (`handle_single_language_questions.py:48-66`): an
explicit `config_key` wins (`:63-65`), else `question.key.replace(f"{language}_", "")`.
Both flows call it (`:141`, `cli.py:359`, `:382`). Its docstring states the invariant
that matters: both flows normalise through this one function, so an answer cannot be
stored under a key no template reads.

### 2.5 UI

`select_option_with_explain` (`ui/_selector.py:21-63`) is a stateless single-question call
taking `question, options, explanations, question_explanation, default_index,
default_indices, allow_multiple, none_index`. It builds a `QuestionContext` and runs the
render pipeline. It has no knowledge of pipelines, tiers, or other questions. So a skipped
question must be filtered **before** the call, in the runner; the UI needs no change.
Tests drive the flow with fake selectors that have exactly that signature and no `**kwargs`
(`test_value_coverage_matrix.py:141-150`, `:166-175`), which rules out adding new kwargs to
the selector call.

### 2.6 Data stores today

- `DatabasesQuestion` (`questions/data/database_question.py:16-107`), key `databases`,
  multi-select, default PostgreSQL, 13 stores plus the exclusive `None` marker (`:13`,
  `:92-95`). The 13: PostgreSQL, MySQL, MariaDB, SQLite, MongoDB, Cassandra, DynamoDB,
  Firestore, Redis, Memcached, Elasticsearch, BigQuery, Snowflake (`:41-57`).
- Fourteen per-language `*DataAccessQuestion` classes, key `data_access`, all multi-select,
  all relational-flavoured. Python's (`questions/python/python_data_access_question.py:6-61`):
  SQLAlchemy, Django ORM, Tortoise ORM, Raw SQL. `SqlDataAccessQuestion` is a
  `ToolChoiceQuestion` (`questions/sql/sql_data_access_question.py`): Raw SQL, Stored
  procedures, dbt, Application ORM.
- Which pipelines ask them: python, typescript, javascript, go, rust, java, csharp, ruby,
  php, swift, kotlin, scala, elixir, fsharp in `single` plus all four `backend/*` fungible
  keys; `sql` in `core`. No other language asks them.
- Templates read three scalar names, all comma-joined strings built in **three** places:
  `builders/convention_generator.py:118-122` (language convention context),
  `:191-201` (core sections), and `ir/loaders/core_files_loader.py:166-175` (kilo / cline /
  cursor / copilot path). Consumers: `agents/core/conventions.md:122-126` (guarded by
  `{% if databases or data_access %}`) and `agents/core/conventions-sql.md:5`
  (`{{ databases or "e.g., ..." }}`). The repo's own `.prompticorn/.prompticorn.yaml` has
  neither key, so the tracked `.claude/` tree is unaffected by any of this.

### 2.7 PRO-3 migration pattern

`ConfigHandler._migrate_old_orm_database_to_fungible` (`config_handler.py:180-262`), called
from `load_config` (`:139`) next to `_migrate_v1_to_v2` (`:140`):

- one-shot and idempotent by **gating on the legacy shape**: it returns unless
  `project` has one of `database|orm|layout_style|error_handling` (`:219-225`), and pops
  those keys at the end (`:259-261`), so a second run is a no-op;
- works on both spec shapes (dict and list, `:246-257`), with a per-folder-type rule
  (frontend gets empty lists, `:253-256`);
- mutates in memory only; the file is rewritten the next time something calls
  `save_config` (`:264`);
- uses `setdefault`, so an explicit value always wins.

The new migration copies exactly this contract.

### 2.8 Value-coverage harness and accounting guard (PRO-64)

`tests/integration/test_value_coverage_matrix.py`:

- `_non_default_selector` (`:161-185`) drives the real single-language flow choosing the
  first non-default option; multi-select returns a one-item list.
- `select_from_answers` (`:130-158`) answers by question **display text**.
- `_SENTINELS` (`:81-94`): literal spec values injected into a default config and asserted
  to reach every tool's output (`test_chosen_values_reach_output`, `:285-292`).
- `_KNOWN_NOT_RENDERED` (`:111-127`) classifies `databases` and `data_access` as lists
  "covered by `test_core_conventions_project_settings`".
- `test_every_collected_key_is_accounted_for` (`:370-382`) is the accounting guard: every
  key in the flow's spec must be in `_SENTINELS` or `_KNOWN_NOT_RENDERED`.

`tests/unit/test_question_template_wiring.py`:

- `_spec_keys` (`:165-170`) maps each asked question's `spec_key_for` to its class over
  `core + single` (`:160-162`); `test_every_core_answer_is_rendered` (`:176-191`) requires
  each key to be referenced by a template or listed in `CONSUMED_ELSEWHERE` (`:40-48`).
- `test_every_question_class_is_in_a_pipeline` (`:294-304`) walks
  `config["core"|"single"|"fungible"]` as flat name lists (`:261-270`) and fails on any
  `Question` subclass that no pipeline names.
- `_unguarded_names` (`:109-153`) checks rows render only inside `{% if %}` for values not
  asked everywhere.

## 3. Decisions

### D1. Extend `Question`; keep the pipeline YAML a flat list of class names

Options considered:

- **A. Richer pipeline schema** (inline `when:`, `options_from:`, `repeat:` mappings in
  YAML).
- **B. Hooks on `Question`**, YAML unchanged. **Chosen.**

Why B, against the code:

1. Predicates and option providers are code regardless. The store-to-category map and the
   category-to-options table are Python data; a YAML `when:` would need its own expression
   language, or an escape hatch naming a Python function, which is B with extra steps.
2. Everything that varies per question already lives on the question class: options,
   explanations, default, `none_index`, `get_value`, `config_key`. The new behaviour is the
   same kind of thing, and `ToolChoiceQuestion` shows declarative class attributes already
   work for authors.
3. Three loaders, the wiring test (`:261-270`) and `QUESTIONS.md` all assume each tier entry
   is a string class name. Option A changes `get_core_questions`, `get_fungible_questions`,
   `get_single_language_questions`, `_pipeline_question_classes`, and adds a schema to
   validate. Option B changes none of them.
4. Tiering is orthogonal. Because YAML is untouched, `core`/`single`/`fungible` compose
   exactly as today and every tier gets conditionals, providers and groups for free.
5. The pipeline already has the right granularity for static analysis: one flat ordered
   list per run. A dependency is "an earlier entry in the same run produced this key",
   which is checkable (D8).

Cost accepted: dependency structure is visible in the question class, not the YAML. We
mitigate with a declarative `depends_on` attribute (D2) so a test can read dependencies
without running anything.

One new shared module, `prompticorn/questions/runner.py`, is the single place that
evaluates the hooks. Both flows call it (this removes the duplicate loops and fixes the
2.3 gaps). It is a seam in the runner, not a fork of the tiers: the tiers still only decide
*which questions are in the list*.

### D2. Conditionals: `depends_on` + `applies`

```python
class Question:
    depends_on: tuple[str, ...] = ()            # spec keys that must be truthy

    def applies(self, answers: Mapping[str, Any]) -> bool:
        return all(answers.get(key) for key in self.depends_on)
```

`answers` is the spec accumulated so far, keyed by spec key (what `spec_key_for` produced,
plus the seeded keys `language`, `type`, `subtype` in a monorepo folder). Pure function, no
I/O, deterministic.

Rules:
- A predicate may only read keys produced by questions **earlier in the same run**
  (`core` then `single`, or `core` then `fungible[type/subtype]`) or seeded keys. Enforced by
  a test (D8).
- Skipped means: not presented, not stored, and any pre-existing key for it is removed
  (D6).
- No back-navigation exists (`UserCancelledError` aborts the whole flow), so an answer
  cannot change after a dependent was asked. No invalidation logic is needed.

Example, the access-layer rule at top level (the interim form before the remodel, and the
direct replacement for `ASKED_ONLY_WHEN_SET`):

```python
class PythonDataAccessQuestion(Question):
    depends_on = ("databases",)
```

### D3. Option providers: one `present(answers)` hook

Rather than five `*_for(answers)` methods, one hook returns a value object:

```python
@dataclass(frozen=True)
class Presentation:
    question_text: str
    explanation: str
    options: list[str]
    option_explanations: dict[str, str]
    default_index: int
    default_indices: set[int]
    allow_multiple: bool
    none_index: int | None

class Question:
    def present(self, answers: Mapping[str, Any]) -> Presentation:
        # default: build from the existing static properties
```

The default implementation moves the logic now in `_ask_question`
(`handle_single_language_questions.py:169-186`: default index from `question.default`,
falling back to 0) into the base class, so **every existing question works unchanged**. A
dependent question overrides `present`. Options, default, explanations and `none_index`
are computed together, which avoids the inconsistency of independently overridden pieces
(a default that is not in the computed options).

If `present(...).options` is empty the runner treats the question as skipped (D6). It never
calls the UI with no options.

### D4. Repeat groups are a `Question` subclass, not YAML

```python
class RepeatGroupQuestion(Question):
    config_key: str                       # spec key, e.g. "data_stores"
    selector: Question                    # 0..N multi-select; its answers are the items
    item_key: str                         # field the selected option is stored in, "store"
    item_questions: tuple[type[ItemQuestion], ...]
    def new_item(self, selected: str, answers) -> dict[str, Any]: ...  # seeds derived fields
```

A group is listed in the pipeline by class name like any question
(`- DataStoresQuestion`), so tiers, loaders and the wiring walk are untouched. The runner
recognises it with `isinstance`. Item questions declare `item_field` (where in the item the
answer goes) and may themselves use `depends_on`, `applies` and `present`. The `answers`
mapping they see is `ChainMap(item_so_far, spec_so_far)`, so a provider can read both the
store being asked about and `language`.

### D5. Structured answer `data_stores`

```yaml
data_stores:
  - store: PostgreSQL          # one of the 13 options; the item identity
    category: relational       # derived from the store; see STORE_CATEGORY
    access_layers: [SQLAlchemy, Raw SQL]   # always a list; [] or absent means none
```

Schema:

| Field | Type | Source | Notes |
|---|---|---|---|
| `store` | str | selector answer | required, unique within the list |
| `category` | `relational \| document \| wide_column \| key_value \| cache \| search \| warehouse \| other` | derived (`STORE_CATEGORY[store]`, `other` if unknown) | stored for readability and so templates need no lookup; the loader re-derives it if missing |
| `access_layers` | list[str] | item question | plural list because the existing questions are multi-select and migration must be lossless. Ticket text said `access_layer`; the plural is deliberate |

It lives at `spec.data_stores` (a list of dicts, in the single spec dict or in each
backend folder spec). It **replaces** `databases` and `data_access` in what the flow
writes. Cardinality: see 5.3.

### D6. Skipped questions store nothing: enforced in exactly one place

The runner (`run_questions`, PRO-75) is the only writer of pipeline answers into the spec.
For each question:

```
if not question.applies(answers) or not presentation.options:
    answers.pop(spec_key_for(question, language), None)   # remove a stale/seeded key
    continue
```

Why `pop` and not "just don't assign": `create_default_config` seeds
`databases: []` and `data_access: []` (`config_handler.py:326-327`), and today's skip path
actively writes `spec[spec_key] = []` (`handle_single_language_questions.py:144`). Both are
the "stale or default key" this requirement forbids.

Consequences, stated precisely:
- **Skipped** (predicate false, or no options) -> key absent.
- **Asked, user chose nothing** -> key present with the empty value (`data_stores: []`).
  That is an answer, not a default; it is distinguishable from "never asked".
- Frontend folders and languages with no data pipeline -> key absent (never asked).
- Item field skipped inside an item -> field absent from that item dict.
- PRO-78 removes the two seeds at `config_handler.py:326-327` so nothing seeds what the
  runner would pop.
- Templates already guard on truthiness (`conventions.md:122`), so absent and `[]` render
  identically; the strictness is for the accounting guard and for not carrying dead keys in
  saved configs.

Backstops: `test_every_collected_key_is_accounted_for` (`:370-382`) fails on any unexpected
key; PRO-79 adds a skip test (8.3).

### D7. Migration: new, chained after PRO-3, same contract

`ConfigHandler._migrate_databases_data_access_to_data_stores(config)` called in
`load_config` immediately **after** `_migrate_old_orm_database_to_fungible` (`:139`) and
before `_migrate_v1_to_v2` (`:140`). PRO-3 first because it can seed `databases`/
`data_access` from `project.database`/`project.orm`; ours then converts whatever it left.
Full rules in 5.4.

### D8. Static dependency check

Because the dependency graph is declarative (`depends_on`) and the run order is a flat
list, a unit test walks each language and each tier combination (`core + single`, and
`core + fungible[k]` for every key `k`) and asserts each `depends_on` key is produced by an
earlier question's `spec_key_for` (or is a seeded key). This also catches the reorder
mistake of moving `data_access` above `databases` in the YAML.

## 4. Behaviour by flow

| Mechanism | Single-language init | Monorepo per-folder |
|---|---|---|
| Question list | `get_language_questions(lang) + get_single_language_questions(lang)` | `get_language_questions(lang) + get_fungible_questions(lang, "<type>/<subtype>")` |
| `answers` seen by hooks | `config["spec"]` | the folder's spec dict (already has `folder`, `type`, `subtype`, `language`) |
| Runner | `run_questions(questions, spec, language, select)` | the same function, called from `_ask_language_questions_for_folder` |
| Conditionals | evaluated per question, in order | same, per folder, so each folder decides independently |
| Option providers | read the spec | same; `language` is in the folder spec |
| Repeat group | `spec["data_stores"]` | `folder_spec["data_stores"]`, one list per backend folder |
| Skipped key | popped from `spec` | popped from the folder dict |
| Frontend / `custom` folders | n/a | have no group in their fungible list, so no `data_stores` key |

Notes:
- A group in `core` is allowed (SQL does this today) and works identically in both flows.
- The `single` tier exists precisely because a monorepo keys `fungible` on folder type. Groups
  and conditionals do not change that: the YAML decides membership, the runner decides
  presentation.
- Templates read only the primary spec (first folder) for the core conventions
  (`core_files_loader.py:151-158`, `convention_generator.py:190-192`). Unchanged. Per-folder
  `data_stores` of non-primary folders is stored and available to language conventions via
  the folder's own context, but not rendered in the core Database section. That limitation
  exists today.

## 5. Worked example: data stores

### 5.1 Store to category map (PRO-78)

```python
STORE_CATEGORY = {
    "PostgreSQL": "relational", "MySQL": "relational",
    "MariaDB": "relational",    "SQLite": "relational",
    "MongoDB": "document",      "Firestore": "document",
    "Cassandra": "wide_column", "DynamoDB": "key_value",
    "Redis": "cache",           "Memcached": "cache",
    "Elasticsearch": "search",
    "BigQuery": "warehouse",    "Snowflake": "warehouse",
}
```

### 5.2 Category to access-layer options

Seven categories: relational, document, wide_column, key_value, cache, search, warehouse
(plus `other` for an unknown store). Keyed `ACCESS_LAYERS[language][category]`, with a
`STORE_ACCESS_OVERRIDES[(language, store)]` used only where a category's default list is
wrong for one store (Python: Firestore within `document`). Resolution order: store override, then
language+category, then the language-independent `ANY` fallback. Python:

| Category | Python options (default first) |
|---|---|
| relational | SQLAlchemy, Django ORM, Tortoise ORM, Query builder, Raw SQL |
| document | Beanie, Motor, PyMongo (MongoDB's ODM and drivers) |
| document, override | Firestore: Firestore client (google-cloud-firestore) |
| wide_column | cassandra-driver, scylla-driver (ScyllaDB-compatible fork of the same API) |
| key_value | boto3, PynamoDB |
| cache | Native client, None |
| search | Native client |
| warehouse | SQL, Native connector |

Rules:
- Relational options for every other language are the existing per-language class tables,
  moved verbatim (all current `data_access` values are relational), so migration is
  lossless. SQL language: relational and warehouse use the `SqlDataAccessQuestion` set.
- `ANY` fallback for categories a language has no table for: `cache` -> Native client,
  None; `search` -> Native client; `warehouse` -> SQL, Native connector; `document`,
  `wide_column`, `key_value` -> Official client.
- `None` here means "no access layer" and is stored as `access_layers: []`, via `get_value`
  like `DatabasesQuestion` does. It is exclusive (`none_index`).
- Languages with no data pipeline (dart, lua, r, ...) never ask the group.

### 5.3 Pipeline and answer shape

Pipeline (single-language and every backend fungible key; same pattern for the other 13
languages, and `sql` core):

```yaml
python:
  single:
    - PythonFrameworkQuestion
    - DataStoresQuestion            # replaces DatabasesQuestion + PythonDataAccessQuestion
  fungible:
    backend/api:
      - PythonAPIFrameworkQuestion
      - DataStoresQuestion
```

`DataStoresQuestion.selector` is `DatabasesQuestion`'s option set (13 + exclusive `None`);
`item_questions = (DataStoreAccessLayerQuestion,)`.

| Selection | Prompts shown | Stored |
|---|---|---|
| 0 (`None`) | selector only | `data_stores: []` |
| 1 (PostgreSQL) | selector, access layer for PostgreSQL | `data_stores: [{store: PostgreSQL, category: relational, access_layers: [SQLAlchemy]}]` |
| N (PostgreSQL, Redis, MongoDB) | selector, then one access-layer prompt per store, in selection order | three dicts |
| Not asked (frontend) | none | no `data_stores` key |

`DataStoreAccessLayerQuestion.present(answers)` computes options from
`answers["category"]`, `answers["store"]` and `answers["language"]`, and its question text
names the store ("Which access layer(s) does Redis use?"). `applies` returns false when the
provider yields no options, which is how "ask access layer only if a relational store was
chosen" is expressed without a separate predicate: for categories with no options, no prompt.

### 5.4 Before and after migration

Before (single-language, current output of init for a Python project):

```yaml
version: '2.0'
repository: {type: single-language}
spec:
  language: python
  runtime: '3.13'
  databases: [PostgreSQL, Redis, MongoDB]
  data_access: [SQLAlchemy, Raw SQL]
  coverage: {line: 80}
project: {commit_style: Conventional Commits}
```

After (`load_config` in memory; written on next `save_config`):

```yaml
spec:
  language: python
  runtime: '3.13'
  data_stores:
    - {store: PostgreSQL, category: relational, access_layers: [SQLAlchemy, Raw SQL]}
    - {store: Redis,      category: cache,      access_layers: []}
    - {store: MongoDB,    category: document,   access_layers: []}
  coverage: {line: 80}
```

Migration function contract:

```python
@classmethod
def _migrate_databases_data_access_to_data_stores(cls, config: dict[str, Any]) -> None:
```

1. Act on `config["spec"]` as a dict, or on each dict in it when a list (as
   `config_handler.py:246-257`). Skip non-dict entries.
2. **Gate (this is the idempotency):** act on a spec only if it has `databases` or
   `data_access` **and** has no `data_stores`. After conversion the legacy keys are popped,
   so a second run finds nothing to do. A config that already has `data_stores` is never
   touched, even if stray legacy keys exist (they are then ignored by readers).
3. Build one item per entry of `as_list(databases)`, in order, de-duplicated by store name:
   `{store, category: STORE_CATEGORY.get(store, "other"), access_layers: [...]}`. Store
   matching is exact; the category lookup is case-insensitive so a hand-written
   `postgresql` still gets `relational` while the stored `store` string is preserved.
4. Distribute `data_access`: every legacy value was a relational-flavoured layer, so attach
   the full legacy list, in order, to each `relational` store. Non-relational stores get
   `[]`.
5. Orphans: if `data_access` is non-empty and no store is `relational`, attach it to the
   first store; if there are no stores at all, keep the legacy `data_access` key on the
   spec (do not pop it) and set `data_stores: []`. This is reachable: SQL asks
   `data_access` unconditionally today. The context builder (6.1) folds a retained
   `data_access` back into `data_access` text, so nothing is dropped.
6. Frontend folders (`type == "frontend"`): pop the legacy keys (PRO-3 seeded them as
   `[]`, `config_handler.py:253-256`) and write nothing. Every other spec that had the keys:
   write `data_stores` (possibly `[]`, since the legacy key's presence means it was
   asked or seeded as "none").
7. Mutate in place, in memory only, using `spec["data_stores"] = [...]` and `spec.pop`.
   Same ruamel caveat as `_migrate_v1_to_v2` (`:144-178`): comments attached to the popped
   keys are lost on the next save; nothing else is touched.
8. Never raises on odd shapes (non-list `databases` such as a scalar string goes through
   `as_list`).

Tests (PRO-78): single and list specs, frontend, multi-store distribution, orphan
`data_access` (with and without stores), unknown store, idempotent double-run, already
migrated config unchanged, PRO-3 + this chain from a project-scalar config.

## 6. Rendering

### 6.1 Context shape

One helper, `data_store_context(spec) -> dict[str, Any]` in `prompticorn/spec_values.py`
(already shared by both render paths and import-cycle safe, per its docstring), replacing the
three duplicated blocks (`convention_generator.py:118-122`, `:191-201`,
`core_files_loader.py:166-175`):

```python
{
  "data_stores": [{"store": "PostgreSQL", "category": "relational",
                   "access_layers": ["SQLAlchemy", "Raw SQL"]}, ...],   # normalised
  "databases":   "PostgreSQL, Redis, MongoDB",   # ", ".join(store names), in order
  "data_access": "SQLAlchemy, Raw SQL",          # unique layers, first-seen order, + orphan legacy
}
```

Normalisation: tolerate a missing `data_stores`, a missing `category` (re-derive) and a
missing `access_layers` (`[]`); if the spec still carries legacy `databases`/`data_access`
and no `data_stores` (a context built from a config that never went through `load_config`,
e.g. tests), derive `data_stores` from them with the same function the migration uses, so
there is one conversion implementation. `config` (the full spec exposed to templates,
`convention_generator.py:106`) also gets `databases`/`data_access` so `config.databases`
does not start failing.

### 6.2 Back-compat for templates

`databases` and `data_access` stay as comma-joined strings, still provided for any template
or custom layer that reads them. For a migrated legacy config they are byte-identical to
today's: stores keep their order, and because the full legacy `data_access` list is attached
to every relational store, first-seen de-duplication gives the same order.

**Per-store rendering is in scope for PRO-79** (its acceptance criterion is that a per-store
access layer renders in the conventions). `agents/core/conventions.md:122-126` changes from
the two flat rows to a store-aware row, for example:

```
Database:            PostgreSQL (SQLAlchemy, Raw SQL), Redis, MongoDB (Beanie)
```

Rendered by a Jinja loop over `data_stores`, guarded by `{% if data_stores %}`, falling back
to the flat `databases`/`data_access` rows when only those are set (a spec built without
migration). A store with no layers renders as its bare name. This changes generated output,
so PRO-79 regenerates the tracked `.claude/` tree and the golden corpus and must say so in
its PR; `conventions-sql.md:5` keeps `databases` until its own row is decided there. The
byte-identical guarantee above therefore holds for the context variables, not for the core
Database row.

### 6.3 `spec_key_for`

No change to its resolution logic. The group declares `config_key = "data_stores"`, which
`:63-65` already treats as authoritative. One addition: a guard that raises `TypeError` if
called on an item question (anything with `item_field`), because those answers belong in
an item dict, never at spec level. Item questions are therefore invisible to
`spec_key_for` callers (the wiring test's `_spec_keys`, `:165-170`).

## 7. Implementation contract

Shared vocabulary. `answers`: `Mapping[str, Any]`, the spec so far. All hooks are pure.

### 7.1 PRO-75 (conditionals) and PRO-77 (option providers)

**New module `prompticorn/questions/runner.py`** (PRO-75 creates it):

```python
def ask_question(question: Question, answers: Mapping[str, Any],
                 select_option: Callable[..., Any]) -> Any:
    """present() -> select_option(...) -> get_value (resolve_answer). Returns resolved answer."""

def run_questions(questions: Sequence[Question], spec: dict[str, Any], language: str,
                  select_option: Callable[..., Any]) -> None:
    """For each question: skip decision (D6), ask, store at spec_key_for(question, language)."""
```

`select_option` is called with exactly the existing kwargs (`question, options,
explanations, question_explanation, default_index, default_indices, allow_multiple,
none_index`), preserving fake-selector compatibility (2.5).

**`Question` additions (`questions/base/question.py`):**

| Name | Signature | Default | Evaluated |
|---|---|---|---|
| `depends_on` | `tuple[str, ...]` class attr | `()` | read by `applies` and by the D8 test |
| `applies` | `(self, answers: Mapping[str, Any]) -> bool` | all `depends_on` keys truthy | `run_questions`, immediately before `present` |
| `present` | `(self, answers: Mapping[str, Any]) -> Presentation` | built from the static properties | `ask_question`, after `applies` is true |

`Presentation` is a frozen dataclass defined next to `Question` (fields in D3). PRO-77
owns `present` and `Presentation`; PRO-75 owns `depends_on`, `applies`, the runner and the
skip rule. To keep the two PRs independent, PRO-75 lands `ask_question` with the default
`present` already in place (a faithful move of `_ask_question` `:169-186`), and PRO-77 only
adds overrides and tests.

**Behaviour change PRO-75 must call out explicitly in its PR description:** monorepo init
now honours `question.default`, `default_indices` and `none_index` and applies the
dependency skip (2.3). Prompt behaviour changes; generated output for existing configs does
not.

**Files PRO-75 touches:**
- `questions/base/question.py` (`depends_on`, `applies`)
- `questions/runner.py` (new)
- `questions/handlers/handle_single_language_questions.py`: delete `ASKED_ONLY_WHEN_SET`
  (`:28-30`) and `_ask_question` (`:150-187`); the loop `:140-146` becomes
  `run_questions(...)`
- `cli.py`: replace both loops in `_ask_language_questions_for_folder` (`:349-359`,
  `:371-382`) with `run_questions`; delete dead `_ask_folder_questions` (`:387-443`)
- `questions/python/python_data_access_question.py` and the 13 other `*DataAccessQuestion`
  / `SqlDataAccessQuestion`: set `depends_on = ("databases",)`, as the interim
  replacement for the removed dict
- `questions/QUESTIONS.md`
- tests: new `tests/unit/questions/test_runner.py`; grep tests for assertions that
  `spec["data_access"] == []` (the skip path now pops) and for monorepo selector kwargs

**Files PRO-77 touches:** `question.py` (`present`, `Presentation`),
`questions/data/` (access-layer provider is built in PRO-78; PRO-77 supplies only a
generic test question that overrides `present`), `runner.py` only inside `ask_question`.

### 7.2 PRO-76 (repeat groups)

- **YAML shape:** none new. A group is one class name in any tier
  (`- DataStoresQuestion`). Document this in the header of `question_pipelines.yaml`.
- **New** `questions/base/repeat_group_question.py`: `RepeatGroupQuestion`,
  `ItemQuestion(Question)` with `item_field: str`, `item_key`, `new_item`.
- **Runner change** (`runner.py`): in `run_questions`, branch on
  `isinstance(question, RepeatGroupQuestion)` to a new `run_group(group, spec, language,
  select_option)`:

```python
selected = ask_question(group.selector, spec, select_option)          # list[str]
items = []
for value in selected:
    item = group.new_item(value, spec)                                 # {item_key: value, ...derived}
    scope = ChainMap(item, spec)
    for iq in group.item_questions:
        if not iq.applies(scope) or not iq.present(scope).options:
            continue                                                   # stores nothing in item
        item[iq.item_field] = resolve_answer(iq, ask_question(iq, scope, select_option))
    items.append(item)
spec[group.config_key] = items                                         # [] when nothing selected
```

- **Answer shape:** `list[dict]`; cardinality 0 -> `[]`, 1 -> one dict, N -> N dicts in
  selection order; absent when the group was skipped (`applies` false). Duplicate store
  selections are impossible from a multi-select; `new_item` still de-duplicates.
- **Also:** `language.py` `get_fungible_questions` should raise `QuestionPipelineError`
  instead of swallowing `SweetTeaError` (`:234-236`), so a mistyped group name in a fungible
  tier cannot silently drop the question; `spec_key_for` guard (6.3).
- **Files:** `questions/base/repeat_group_question.py` (new), `questions/runner.py`,
  `questions/language.py`, `handle_single_language_questions.py` (guard in `spec_key_for`),
  `question_pipelines.yaml` (header comment only), `QUESTIONS.md`, tests
  `tests/unit/questions/test_repeat_group.py` (0/1/N, monorepo folder, item skip).
  The wiring test change for item-question reachability is PRO-79's.

### 7.3 PRO-78 (data-store remodel)

- **New** `questions/data/data_stores.py`: `STORE_CATEGORY` (5.1, seven categories), `category_of(store)`,
  `ACCESS_LAYERS`, `STORE_ACCESS_OVERRIDES`, `access_options(language, store)` (5.2),
  `ANY` fallback (including `wide_column` and `key_value`). Overrides only where a category
  default is wrong for one store. Relational tables are the existing per-language `choices`/option lists,
  moved here verbatim with their explanations.
- **New** `questions/data/data_stores_question.py`: `DataStoresQuestion(RepeatGroupQuestion)`
  with `config_key = "data_stores"`, `selector = DatabasesQuestion()`;
  `DataStoreAccessLayerQuestion(ItemQuestion)`, `item_field = "access_layers"`,
  `allow_multiple = True`, `present` per 5.3, `get_value` dropping the `None` marker.
- **Pipelines:** in every tier of the 14 languages, replace the pair
  `DatabasesQuestion` + `<Lang>DataAccessQuestion` with `DataStoresQuestion`; same for `sql`
  core. Delete the 14 `*DataAccessQuestion` classes once their tables are moved (the
  reachability test, `:294-304`, forces this: an unreferenced `Question` subclass fails).
  `DatabasesQuestion` stays as the selector (it must remain reachable, so the wiring walk
  must include group selectors, 7.4).
- **Migration:** `ConfigHandler._migrate_databases_data_access_to_data_stores` (5.4) and its
  call in `load_config` after `config_handler.py:139`. Shared conversion function
  `legacy_to_data_stores(databases, data_access) -> list[dict]` in `data_stores.py`, used by
  both the migration and the 6.1 context fallback.
- **Remove seeds:** `databases: []`, `data_access: []` from
  `get_default_single_language_template` (`config_handler.py:326-327`) and the multi-language
  equivalent if present.
- **Language-specific decisions made here:** SQL: access layers are asked per store with the
  SQL set; a SQL project with no store is no longer asked `data_access` (behaviour change,
  intended: the access layer without a store is meaningless).
- **Files:** the two new modules, `question_pipelines.yaml`, `config_handler.py`, the 14
  deleted question classes plus their `__init__` exports, `QUESTIONS.md` (replace the
  "Data-system questions" and "Migration" sections), tests
  `tests/unit/test_data_store_migration.py`, `tests/unit/questions/test_data_stores.py`
  (every one of the 13 stores has a category; every `(language, category)` option list is
  non-empty or intentionally skipped; Python table matches 5.2).

### 7.4 PRO-79 (rendering + harness)

- **Per-store rendering (6.2):** edit `agents/core/conventions.md` Database row; regenerate
  the tracked tree (`tools/harness.py regen`) and the golden corpus; add a test that a store
  with two layers and a store with none render as `PostgreSQL (SQLAlchemy, Raw SQL), Redis`.
  Files add `prompticorn/agents/core/conventions.md`, the regenerated `.claude/` tree and
  `tests/golden/`.
- **Context:** `data_store_context(spec)` in `spec_values.py` (6.1); the three call sites
  `convention_generator.py:118-122`, `:191-201`, `core_files_loader.py:166-175` use it.
  `databases`/`data_access` strings remain (6.2). Update the docstrings that say "databases /
  data_access lists are comma-joined" (`convention_generator.py:175`, `:241`;
  `agents_md.py:38`).
- **Harness (`test_value_coverage_matrix.py`):**
  1. `_KNOWN_NOT_RENDERED` (`:111-127`): drop `databases`/`data_access`, add `data_stores`
     ("structured list; asserted by `test_data_stores_reach_output`"). Add a
     `_FORBIDDEN_KEYS = {"databases", "data_access"}` assertion to the accounting guard
     (`:370-382`): the flow must never write the legacy keys.
  2. Structured sentinel test, parametrised over every tool: a config with
     `data_stores=[{store: "SENTINEL_STORE_X", category: "relational", access_layers:
     ["SENTINEL_LAYER_X"]}]` must show both strings in the output (the same shape as
     `test_chosen_values_reach_output`, `:285-292`).
  3. Parity test: a legacy-shape config run through the migration produces the same tool
     output as its hand-written `data_stores` equivalent, and the context strings
     `databases`/`data_access` equal the pre-change values.
  4. `select_from_answers` (`:130-158`) matches on exact question text; item prompts embed
     the store name, so extend it to accept a `callable | prefix` matcher and answer per
     item. `_non_default_selector` (`:161-185`) needs no change: it already handles
     multi-select and, for each item, picks the first non-default layer. Add
     `test_flow_maps_chosen_answer_to_data_stores` for cardinality 0, 1 and N.
  5. Skip test: a flow where the selector answers `None` leaves no `data_access`,
     no `databases`, and `data_stores == []`; a frontend folder run leaves no key at all.
- **Wiring test (`test_question_template_wiring.py`):**
  - `_pipeline_question_classes` (`:261-270`) and `_pipeline_questions` (`:160-162`) must
    expand a `RepeatGroupQuestion` into `selector` plus `item_questions`, so
    `test_every_question_class_is_in_a_pipeline` still sees `DatabasesQuestion` and the item
    question as reachable.
  - `data_stores` must satisfy `test_every_core_answer_is_rendered` (`:176-191`): either a
    template references `data_stores` or it goes in `CONSUMED_ELSEWHERE` (`:40-48`) with
    "rendered as databases/data_access by the convention context". Prefer the latter until
    per-store rendering exists. `CORE_NOT_ASKED_BUT_SET` is unaffected because the core
    templates keep reading `databases`/`data_access` inside their `{% if %}` guard.
  - New `test_dependencies_are_satisfied_in_order` (D8), per language and tier combination.
- **What changes for the two downstream consumers, summarised:** `spec_key_for`: no logic
  change, item-question guard only. Value-coverage harness: one new structured sentinel, one
  forbidden-key assertion, one reclassified key, an extended answer matcher, and group
  expansion in the reachability walk.
- **Files:** `spec_values.py`, `convention_generator.py`, `ir/loaders/core_files_loader.py`,
  `builders/agents_md.py` (docstring), `tests/integration/test_value_coverage_matrix.py`,
  `tests/unit/test_question_template_wiring.py`,
  `tests/unit/test_core_conventions_project_settings.py` (its `_SPEC` uses lowercase legacy
  values at `:17`; keep it as a legacy-shape back-compat case), `tests/README.md`.
  `tools/harness.py verify` must stay "in sync".

### 7.5 File-overlap analysis

Hot spots, by function:

| Function / file | 75 | 77 | 76 | 78 | 79 |
|---|---|---|---|---|---|
| `runner.run_questions` | creates, skip rule | no | adds group branch | no | no |
| `runner.ask_question` | creates | edits (only for `present` wiring) | calls it | no | no |
| `Question` base class | `depends_on`, `applies` | `present`, `Presentation` | no | no | no |
| `cli._ask_language_questions_for_folder` | rewrites both loops | no | no | no | no |
| `question_pipelines.yaml` | no | no | header comment | rewrites 14 languages | no |
| `config_handler.py` | no | no | no | migration, seeds | no |
| wiring/harness tests | no | no | no | minor | main edit |

Verdict:
- **PRO-75 and PRO-76 cannot be built in parallel**: both edit `run_questions` (the
  skip-or-ask loop and the `isinstance` branch sit in the same function), and PRO-76's
  `run_group` calls `ask_question`, which PRO-75 creates. **PRO-75 goes first.**
- **PRO-77 and PRO-76 can run in parallel after PRO-75 merges**: PRO-77 edits
  `question.py` and the body of `ask_question`; PRO-76 edits `run_questions` plus new files.
  They share no function. PRO-77 only needs the default `present` that PRO-75 ships.
- **PRO-75 and PRO-77 should not be parallel** unless PRO-77 targets the extracted
  `ask_question`; both touch `question.py` (different members, trivial merge) and PRO-77
  needs the runner to call `present`. Treat 75 then 77 as a short chain, or put the
  default `present` in PRO-75 as specified above and let PRO-77 start from that.
- PRO-78 depends on 75, 76 and 77. PRO-79 depends on 78 for real data but its
  `data_store_context`, the parity test and the harness extension can be written against the
  schema in 5.3 in parallel with 78 using hand-built configs.
- Suggested order: **75 -> (76 || 77) -> 78 -> 79**, with 79's context helper and tests
  started alongside 78.

## 8. Test strategy (what each ticket must prove)

1. PRO-75: a conditional question is not presented when its predicate is false, and
   `spec` has no key for it even if the key was seeded; monorepo and single-language call
   the same function; monorepo now honours `default`, `default_indices`, `none_index`.
2. PRO-77: a provider's options differ for two different `answers`; an empty option list
   skips; a default not in the options falls back to index 0.
3. PRO-76: cardinality 0/1/N shapes; item prompt text names its item; item field skipped
   leaves the field absent; selection order preserved; monorepo folder gets its own list.
4. PRO-78: migration table in 5.4; every store has a category; resulting prompts for Python
   match 5.2.
5. PRO-79: 7.4.

## 9. Decisions log

Open questions from the first draft, resolved by the coordinator:

1. **Categories:** seven, as PRO-78's scope lists: relational, document, wide_column,
   key_value, cache, search, warehouse. Cassandra -> wide_column, DynamoDB -> key_value,
   Firestore and MongoDB -> document; unknown -> `other`. `STORE_ACCESS_OVERRIDES` is kept
   only for a store whose category default is wrong (Python: Firestore). (5.1, 5.2, D5, 7.3)
2. **`access_layers`** (plural list) approved.
3. **Monorepo behaviour change** inside PRO-75 approved; the PRO-75 PR must call it out
   explicitly (7.1).
4. **Per-store rendering** is part of PRO-79, which regenerates the tree and goldens
   (6.2, 7.4).
5. **Orphan `data_access`:** keep the legacy key when no store exists (5.4 step 5).
6. Also approved: a SQL project with no store is no longer asked an access layer; an unknown
   store maps to category `other`.
