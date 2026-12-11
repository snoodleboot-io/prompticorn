"""Per-store data access renders in the conventions (PRO-79, design 6.1/6.2)."""

import pytest

from prompticorn.builders.convention_generator import (
    generate_core_convention,
    generate_language_convention,
)
from prompticorn.ir.loaders import CoreFilesLoader
from prompticorn.spec_values import data_store_context

_STORES = [
    {"store": "PostgreSQL", "category": "relational", "access_layers": ["SQLAlchemy", "Raw SQL"]},
    {"store": "Redis", "category": "cache", "access_layers": []},
]
_SPEC = {"language": "python", "data_stores": _STORES}
_LEGACY = {"language": "python", "databases": ["postgresql"], "data_access": ["sqlalchemy"]}


def _generated(spec) -> str:
    return generate_core_convention("single-language", {}, "python", spec)


def _loaded(spec) -> str:
    loader = CoreFilesLoader()
    raw = loader.read_core("conventions")
    assert raw is not None
    return loader._template_content(raw, {"spec": spec, "project": {}})


class TestDataStoreContext:
    def test_normalises_and_joins(self):
        ctx = data_store_context(_SPEC)
        assert ctx["databases"] == "PostgreSQL, Redis"
        assert ctx["data_access"] == "SQLAlchemy, Raw SQL"
        assert ctx["data_stores"][1] == {
            "store": "Redis",
            "category": "cache",
            "access_layers": [],
        }

    def test_missing_category_and_layers_are_filled(self):
        ctx = data_store_context({"data_stores": [{"store": "PostgreSQL"}, "junk", {}]})
        assert ctx["data_stores"] == [
            {"store": "PostgreSQL", "category": "relational", "access_layers": []}
        ]

    def test_missing_data_stores_gives_empty_list(self):
        assert data_store_context({})["data_stores"] == []

    def test_legacy_only_keeps_flat_strings_and_no_stores(self):
        ctx = data_store_context(_LEGACY)
        assert ctx["data_stores"] == []
        assert ctx["databases"] == "postgresql"
        assert ctx["data_access"] == "sqlalchemy"


@pytest.mark.parametrize("render", [_generated, _loaded], ids=["generator", "loader"])
class TestCoreDatabaseRow:
    def test_store_with_layers_and_store_without(self, render):
        out = render(_SPEC)
        assert "Database:            PostgreSQL (SQLAlchemy, Raw SQL), Redis\n" in out
        assert "Data access:" not in out

    def test_cardinality_zero_omits_section(self, render):
        out = render({"language": "python", "data_stores": []})
        assert "## Database" not in out

    def test_legacy_only_renders_flat_rows(self, render):
        out = render(_LEGACY)
        assert "Database:            postgresql\n" in out
        assert "Data access:         sqlalchemy\n" in out
        assert "(sqlalchemy)" not in out


def test_sql_convention_renders_per_store():
    out = generate_language_convention("sql", {"language": "sql", "data_stores": _STORES})
    assert out is not None
    assert "Database:            PostgreSQL (SQLAlchemy, Raw SQL), Redis\n" in out
    assert "{{" not in out


def test_sql_convention_legacy_keeps_flat_rows():
    spec = {"language": "sql", "databases": ["PostgreSQL"], "data_access": ["dbt"]}
    out = generate_language_convention("sql", spec)
    assert out is not None
    assert "Database:            PostgreSQL\n" in out
    assert "Data access:         dbt\n" in out
