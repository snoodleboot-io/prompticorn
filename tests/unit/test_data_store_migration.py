"""Migration of flat databases/data_access to data_stores (PRO-78, design D7, 5.4)."""

import copy
from pathlib import Path

import pytest

from prompticorn.config_handler import ConfigHandler, create_default_config
from prompticorn.spec_values import data_store_context

migrate = ConfigHandler._migrate_databases_data_access_to_data_stores


def _single(**spec):
    return {"spec": {"language": "python", "coverage": {"line": 80}, **spec}}


def test_legacy_single_spec_becomes_structured():
    config = _single(
        databases=["PostgreSQL", "Redis", "MongoDB"], data_access=["SQLAlchemy", "Raw SQL"]
    )
    migrate(config)
    assert config["spec"] == {
        "language": "python",
        "coverage": {"line": 80},
        "data_stores": [
            {
                "store": "PostgreSQL",
                "category": "relational",
                "access_layers": ["SQLAlchemy", "Raw SQL"],
            },
            {"store": "Redis", "category": "cache", "access_layers": []},
            {"store": "MongoDB", "category": "document", "access_layers": []},
        ],
    }


def test_idempotent_on_rerun():
    config = _single(databases=["PostgreSQL"], data_access=["SQLAlchemy"])
    migrate(config)
    once = copy.deepcopy(config)
    migrate(config)
    assert config == once


def test_already_migrated_config_is_untouched_even_with_stray_legacy_keys():
    stores = [{"store": "Redis", "category": "cache", "access_layers": []}]
    config = _single(data_stores=stores, databases=["MySQL"])
    migrate(config)
    assert config["spec"]["data_stores"] == stores
    assert config["spec"]["databases"] == ["MySQL"]


def test_empty_legacy_lists_become_empty_data_stores():
    config = _single(databases=[], data_access=[])
    migrate(config)
    assert config["spec"]["data_stores"] == []
    assert "databases" not in config["spec"]
    assert "data_access" not in config["spec"]


def test_orphan_data_access_with_no_store_keeps_legacy_key():
    config = _single(databases=[], data_access=["Raw SQL"])
    migrate(config)
    assert config["spec"]["data_stores"] == []
    assert config["spec"]["data_access"] == ["Raw SQL"]
    assert "databases" not in config["spec"]
    again = copy.deepcopy(config)
    migrate(config)
    assert config == again


def test_data_access_without_relational_store_goes_to_first_store():
    config = _single(databases=["Redis", "MongoDB"], data_access=["Motor"])
    migrate(config)
    assert [s["access_layers"] for s in config["spec"]["data_stores"]] == [["Motor"], []]


def test_unknown_store_is_other_and_category_lookup_is_case_insensitive():
    config = _single(databases=["postgresql", "Neo4j"], data_access=[])
    migrate(config)
    stores = config["spec"]["data_stores"]
    assert stores[0] == {"store": "postgresql", "category": "relational", "access_layers": []}
    assert stores[1]["category"] == "other"


def test_scalar_databases_and_non_dict_entries_do_not_raise():
    config = {"spec": [_single(databases="MySQL")["spec"], "junk", None]}
    migrate(config)
    assert config["spec"][0]["data_stores"][0]["store"] == "MySQL"
    assert config["spec"][1:] == ["junk", None]


def test_monorepo_folder_specs():
    config = {
        "spec": [
            {
                "folder": "api",
                "type": "backend",
                "language": "python",
                "databases": ["MySQL"],
                "data_access": ["Django ORM"],
            },
            {
                "folder": "web",
                "type": "frontend",
                "language": "typescript",
                "databases": [],
                "data_access": [],
            },
            {
                "folder": "cli",
                "type": "backend",
                "language": "go",
                "databases": [],
                "data_access": [],
            },
        ]
    }
    migrate(config)
    api, web, cli = config["spec"]
    assert api["data_stores"] == [
        {"store": "MySQL", "category": "relational", "access_layers": ["Django ORM"]}
    ]
    assert "data_stores" not in web and "databases" not in web and "data_access" not in web
    assert cli["data_stores"] == []


def test_no_op_for_empty_or_spec_less_config():
    for config in ({}, {"spec": None}, {"version": "2.0"}):
        before = copy.deepcopy(config)
        migrate(config)
        assert config == before


def test_chain_after_pro3_from_project_scalars(tmp_path: Path):
    path = tmp_path / ".prompticorn.yaml"
    path.write_text(
        "version: '2.0'\nrepository: {type: single-language}\n"
        "spec: {language: python}\nproject: {database: PostgreSQL, orm: SQLAlchemy}\n",
        encoding="utf-8",
    )
    config = ConfigHandler.load_config(path)
    assert config["spec"]["data_stores"] == [
        {"store": "PostgreSQL", "category": "relational", "access_layers": ["SQLAlchemy"]}
    ]
    assert "databases" not in config["spec"]
    assert "database" not in config["project"]


def test_load_save_load_is_stable(tmp_path: Path):
    path = tmp_path / ".prompticorn.yaml"
    path.write_text(
        "version: '2.0'\nrepository: {type: single-language}\n"
        "spec:\n  language: python\n  databases: [PostgreSQL, Redis]\n"
        "  data_access: [SQLAlchemy]\n",
        encoding="utf-8",
    )
    first = ConfigHandler.load_config(path)
    ConfigHandler.save_config(first, path)
    text = path.read_text(encoding="utf-8")
    assert "databases" not in text and "data_stores" in text
    second = ConfigHandler.load_config(path)
    assert second["spec"]["data_stores"] == first["spec"]["data_stores"]


def test_default_config_no_longer_seeds_legacy_keys():
    spec = create_default_config("python")["spec"]
    assert "databases" not in spec and "data_access" not in spec


class TestRenderBackCompat:
    """The comma-joined strings templates read are unchanged by the migration."""

    @pytest.mark.parametrize(
        ("databases", "data_access"),
        [
            (["PostgreSQL", "MySQL"], ["SQLAlchemy", "Raw SQL"]),
            (["Redis", "MongoDB"], ["Motor"]),
            ([], []),
            ([], ["Raw SQL"]),
            (["SQLite"], []),
        ],
    )
    def test_migrated_context_equals_legacy_context(self, databases, data_access):
        legacy = _single(databases=databases, data_access=data_access)["spec"]
        expected = data_store_context(legacy)
        config = {"spec": copy.deepcopy(legacy)}
        migrate(config)
        migrated = data_store_context(config["spec"])
        assert {k: migrated[k] for k in ("databases", "data_access")} == {
            k: expected[k] for k in ("databases", "data_access")
        }
        assert expected == {
            "data_stores": [],
            "databases": ", ".join(databases),
            "data_access": ", ".join(data_access),
        }
