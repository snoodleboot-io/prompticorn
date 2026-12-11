"""Acceptance and unit tests for structured data stores (PRO-78)."""

import pytest

from prompticorn.questions.base.item_question import ItemQuestion
from prompticorn.questions.base.repeat_group_question import RepeatGroupQuestion
from prompticorn.questions.data.data_store_access_layer_question import (
    DataStoreAccessLayerQuestion,
)
from prompticorn.questions.data.data_stores import (
    ACCESS_LAYERS,
    ANY,
    STORE_CATEGORY,
    access_options,
    category_of,
    default_access_layer,
    legacy_to_data_stores,
)
from prompticorn.questions.data.data_stores_question import DataStoresQuestion
from prompticorn.questions.data.database_question import DatabasesQuestion
from prompticorn.questions.handlers.handle_single_language_questions import (
    HandleSingleLanguageQuestions,
    spec_key_for,
)
from prompticorn.questions.language import _load_pipelines

STORES_PROMPT = "Which database(s) does this folder use?"


def _scripted(language: str, answers: dict[str, object]):
    asked: dict[str, list[str]] = {}

    def select(question, options, default_index=0, allow_multiple=False, **_kw):
        if question == "What is your primary language?":
            return language
        asked[question] = list(options)
        if question in answers:
            return answers[question]
        default = options[default_index] if options else ""
        return [default] if allow_multiple else default

    return select, asked


@pytest.fixture(autouse=True)
def _quiet(monkeypatch):
    monkeypatch.setattr("click.echo", lambda *_a, **_k: None)


class TestPostgresAndMongoFlow:
    """AC: Postgres + Mongo asks SQLAlchemy-family options and an ODM, stored per store."""

    def test_options_and_storage_per_store(self):
        select, asked = _scripted(
            "python",
            {
                STORES_PROMPT: ["PostgreSQL", "MongoDB"],
                "Which access layer(s) does PostgreSQL use?": ["SQLAlchemy", "Raw SQL"],
                "Which access layer(s) does MongoDB use?": ["Beanie"],
            },
        )
        spec = HandleSingleLanguageQuestions(select).handle("single-language")["spec"]

        assert asked["Which access layer(s) does PostgreSQL use?"] == [
            "SQLAlchemy",
            "Django ORM",
            "Tortoise ORM",
            "Query builder",
            "Raw SQL",
        ]
        assert asked["Which access layer(s) does MongoDB use?"] == ["Beanie", "Motor", "PyMongo"]
        assert spec["data_stores"] == [
            {
                "store": "PostgreSQL",
                "category": "relational",
                "access_layers": ["SQLAlchemy", "Raw SQL"],
            },
            {"store": "MongoDB", "category": "document", "access_layers": ["Beanie"]},
        ]
        assert "databases" not in spec
        assert "data_access" not in spec

    def test_none_layer_is_stored_empty(self):
        select, _ = _scripted(
            "python",
            {STORES_PROMPT: ["Redis"], "Which access layer(s) does Redis use?": ["None"]},
        )
        spec = HandleSingleLanguageQuestions(select).handle("single-language")["spec"]
        assert spec["data_stores"] == [{"store": "Redis", "category": "cache", "access_layers": []}]

    def test_sql_project_without_store_is_not_asked_an_access_layer(self):
        select, asked = _scripted("sql", {STORES_PROMPT: ["None"]})
        spec = HandleSingleLanguageQuestions(select).handle("single-language")["spec"]
        assert spec["data_stores"] == []
        assert not any("access layer" in q for q in asked)


class TestCatalogue:
    def test_every_store_option_has_a_category(self):
        stores = [o for o in DatabasesQuestion().options if o != "None"]
        assert len(stores) == 13
        assert set(stores) == set(STORE_CATEGORY)

    @pytest.mark.parametrize(
        ("store", "category"),
        [
            ("Cassandra", "wide_column"),
            ("DynamoDB", "key_value"),
            ("Firestore", "document"),
            ("MongoDB", "document"),
            ("postgresql", "relational"),
            ("Neo4j", "other"),
        ],
    )
    def test_category_of(self, store, category):
        assert category_of(store) == category

    def test_python_table_matches_design(self):
        assert list(access_options("python", "Redis")) == ["Native client", "None"]
        assert list(access_options("python", "Elasticsearch")) == ["Native client"]
        assert list(access_options("python", "BigQuery")) == ["SQL", "Native connector"]
        assert list(access_options("python", "Cassandra")) == ["cassandra-driver", "scylla-driver"]
        assert list(access_options("python", "DynamoDB")) == ["boto3", "PynamoDB"]
        assert list(access_options("python", "Firestore")) == ["Firestore client"]

    @pytest.mark.parametrize("language", sorted(_load_pipelines()))
    def test_every_store_has_options_in_every_data_language(self, language):
        if "DataStoresQuestion" not in str(_load_pipelines()[language]):
            pytest.skip(f"{language} never asks the data-stores group")
        for store in STORE_CATEGORY:
            assert access_options(language, store), (language, store)

    def test_other_store_has_no_options(self):
        assert access_options("python", "Neo4j") == {}

    def test_javascript_reuses_typescript_and_sql_uses_sql_set(self):
        assert access_options("javascript", "PostgreSQL") == access_options(
            "typescript", "PostgreSQL"
        )
        assert "dbt" in access_options("sql", "PostgreSQL")
        assert "dbt" in access_options("sql", "Snowflake")

    def test_any_fallback_for_language_without_table(self):
        assert list(access_options("go", "MongoDB")) == ["Official client"]
        assert set(ACCESS_LAYERS[ANY]) >= {"document", "wide_column", "key_value", "cache"}

    def test_relational_default_is_language_default(self):
        options = access_options("java", "MySQL")
        assert default_access_layer("java", options, "relational") == "Spring Data JPA"
        assert default_access_layer("java", ["a", "b"], "cache") == "a"
        assert default_access_layer("java", [], "cache") is None


class TestGroupDeclaration:
    def test_group_shape(self):
        group = DataStoresQuestion()
        assert isinstance(group, RepeatGroupQuestion)
        assert spec_key_for(group, "python") == "data_stores"
        assert group.derived_fields == ("category",)
        assert group.new_item("Redis", {}) == {"store": "Redis", "category": "cache"}

    def test_spec_key_for_rejects_item_questions(self):
        question = DataStoreAccessLayerQuestion()
        assert isinstance(question, ItemQuestion)
        with pytest.raises(TypeError):
            spec_key_for(question, "python")

    def test_access_layer_question_names_store_and_skips_unknown(self):
        question = DataStoreAccessLayerQuestion()
        shown = question.present({"store": "Redis", "category": "cache", "language": "python"})
        assert shown.question_text == "Which access layer(s) does Redis use?"
        assert shown.none_index == shown.options.index("None")
        other = question.present({"store": "X", "category": "other", "language": "python"})
        assert other.options == []

    def test_unknown_class_name_in_fungible_tier_raises(self, monkeypatch):
        from prompticorn.questions import language as language_module

        monkeypatch.setattr(
            language_module,
            "_load_pipelines",
            lambda: {"python": {"fungible": {"backend/api": ["NoSuchQuestion"]}}},
        )
        with pytest.raises(language_module.QuestionPipelineError):
            language_module.get_fungible_questions("python", "backend/api")


class TestLegacyConversion:
    def test_distributes_to_relational_stores(self):
        converted = legacy_to_data_stores(
            ["PostgreSQL", "Redis", "MongoDB"], ["SQLAlchemy", "Raw SQL"]
        )
        assert [(i["store"], i["access_layers"]) for i in converted] == [
            ("PostgreSQL", ["SQLAlchemy", "Raw SQL"]),
            ("Redis", []),
            ("MongoDB", []),
        ]

    def test_orphan_layers_go_to_first_store_or_nowhere(self):
        assert legacy_to_data_stores(["Redis"], ["X"])[0]["access_layers"] == ["X"]
        assert legacy_to_data_stores([], ["X"]) == []

    def test_scalar_and_duplicates(self):
        assert [i["store"] for i in legacy_to_data_stores("MySQL", None)] == ["MySQL"]
        assert len(legacy_to_data_stores(["MySQL", "MySQL"], [])) == 1
