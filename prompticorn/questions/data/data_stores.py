"""Data stores: their categories and the access layers each category offers (PRO-78).

A project's persistence is a list of stores, each with its own access layers
(``data_stores: [{store, category, access_layers}]``). This module is the one
place that knows which category a store belongs to, which access layers a
language offers for that category, and how a legacy flat ``databases`` /
``data_access`` pair converts to the structured shape (shared by the config
migration and the render-context fallback). Design: DEPENDENT_QUESTIONS 5.1,
5.2, 5.4.

The module holds plain data and pure functions only, so it can be imported from
the config handler and the render path without pulling in the question classes.
"""

from collections.abc import Iterable
from typing import Any

from prompticorn.spec_values import as_list

#: The exclusive "no access layer" option; stored as ``access_layers: []``.
NO_ACCESS_LAYER = "None"

#: Category of a store the catalogue does not know (a hand-written config).
OTHER_CATEGORY = "other"

#: Language-independent fallback key in the option tables.
ANY = "ANY"

STORE_CATEGORY: dict[str, str] = {
    "PostgreSQL": "relational",
    "MySQL": "relational",
    "MariaDB": "relational",
    "SQLite": "relational",
    "MongoDB": "document",
    "Firestore": "document",
    "Cassandra": "wide_column",
    "DynamoDB": "key_value",
    "Redis": "cache",
    "Memcached": "cache",
    "Elasticsearch": "search",
    "BigQuery": "warehouse",
    "Snowflake": "warehouse",
}

_STORE_BY_LOWER = {store.lower(): category for store, category in STORE_CATEGORY.items()}

_NATIVE_CLIENT = "Native client"
_OFFICIAL_CLIENT = "Official client"

_NONE_EXPLANATION = "No access layer - the conventions omit it"

# Relational options per language: the former ``*DataAccessQuestion`` tables,
# moved verbatim (Python gains "Query builder"). ``javascript`` reuses
# ``typescript``; SQL's set also serves its warehouse stores.
_RELATIONAL: dict[str, dict[str, str]] = {
    "python": {
        "SQLAlchemy": "Mature ORM and Core query builder with sync and async support",
        "Django ORM": "Batteries-included ORM bundled with the Django framework",
        "Tortoise ORM": "Async-native ORM inspired by the Django ORM",
        "Query builder": "Composable SQL builder such as SQLAlchemy Core, PyPika, or Peewee",
        "Raw SQL": "Hand-written SQL via DB-API drivers or a thin helper",
    },
    "typescript": {
        "Prisma": "Schema-first ORM with generated, type-safe client and migrations",
        "TypeORM": "Decorator-based ORM supporting Active Record and Data Mapper patterns",
        "Drizzle": "Lightweight, type-safe SQL query builder and ORM",
        "Sequelize": "Mature promise-based ORM for SQL databases",
        "Kysely": "Type-safe SQL query builder with no runtime ORM overhead",
        "Raw SQL": "Hand-written SQL via a database driver or thin helper",
    },
    "go": {
        "GORM": "Full-featured ORM with associations, hooks, and migrations",
        "sqlc": "Generates type-safe Go from hand-written SQL queries",
        "Ent": "Entity framework with a typed, code-generated graph API",
        "Raw SQL": "Hand-written SQL via database/sql or a thin helper",
    },
    "rust": {
        "SQLx": "Async, compile-time checked SQL toolkit without an ORM",
        "Diesel": "Type-safe ORM and query builder with a strong macro DSL",
        "SeaORM": "Async, dynamic ORM built on top of SQLx",
        "Raw SQL": "Hand-written SQL via a database driver or thin helper",
    },
    "java": {
        "JPA / Hibernate": "Standard JPA persistence backed by the Hibernate ORM",
        "Spring Data JPA": "Repository abstraction over JPA for Spring applications",
        "jOOQ": "Type-safe SQL query builder generated from the schema",
        "MyBatis": "SQL mapper coupling Java methods to hand-written SQL",
        "JDBC (raw SQL)": "Hand-written SQL via the JDBC API",
    },
    "csharp": {
        "Entity Framework Core": "Microsoft's full-featured ORM with LINQ and migrations",
        "Dapper": "High-performance micro-ORM mapping SQL results to objects",
        "NHibernate": "Mature, configurable ORM ported from Hibernate",
        "ADO.NET (raw SQL)": "Hand-written SQL via the ADO.NET data provider APIs",
    },
    "ruby": {
        "Active Record": "Rails' convention-over-configuration ORM",
        "Sequel": "Flexible ORM and SQL query builder toolkit",
        "ROM": "Ruby Object Mapper with an explicit, functional data layer",
        "Raw SQL": "Hand-written SQL via a database adapter",
    },
    "php": {
        "Eloquent": "Laravel's Active Record ORM",
        "Doctrine ORM": "Data Mapper ORM with a powerful DQL query language",
        "Laravel Query Builder": "Fluent SQL query builder without full ORM mapping",
        "PDO (raw SQL)": "Hand-written SQL via the PDO database abstraction",
    },
    "swift": {
        "Fluent (Vapor)": "Vapor's async ORM with multiple database drivers",
        "GRDB": "SQLite toolkit with records, migrations, and query interface",
        "Core Data": "Apple's object graph and persistence framework",
        "Raw SQL": "Hand-written SQL via a database driver",
    },
    "kotlin": {
        "Exposed": "JetBrains' Kotlin SQL framework with DSL and DAO APIs",
        "Spring Data JPA": "Repository abstraction over JPA for Spring applications",
        "Ktorm": "Lightweight Kotlin ORM with a fluent query DSL",
        "JDBC (raw SQL)": "Hand-written SQL via the JDBC API",
    },
    "scala": {
        "Slick": "Functional-relational mapping with a collection-like query API",
        "Doobie": "Pure functional JDBC layer for the Cats ecosystem",
        "Quill": "Compile-time quoted DSL generating SQL from Scala code",
        "Raw SQL": "Hand-written SQL via JDBC or a thin helper",
    },
    "elixir": {
        "Ecto": "Elixir's database wrapper and composable query DSL",
        "Raw SQL": "Hand-written SQL via Ecto.Adapters.SQL or a driver",
    },
    "fsharp": {
        "SQLProvider": "Type provider giving compile-time access to the database schema",
        "Dapper.FSharp": "Idiomatic F# wrapper over the Dapper micro-ORM",
        "Entity Framework Core": "Microsoft's full-featured ORM usable from F#",
        "ADO.NET (raw SQL)": "Hand-written SQL via the ADO.NET data provider APIs",
    },
    "sql": {
        "Raw SQL": "Hand-written queries and scripts",
        "Stored procedures": "Logic in stored procedures and functions",
        "dbt": "SQL models built and tested with dbt",
        "Application ORM": "Queries generated by an application-side ORM",
    },
}

_RELATIONAL_DEFAULTS: dict[str, str] = {
    "python": "SQLAlchemy",
    "typescript": "Prisma",
    "go": "sqlc",
    "rust": "SQLx",
    "java": "Spring Data JPA",
    "csharp": "Entity Framework Core",
    "ruby": "Active Record",
    "php": "Eloquent",
    "swift": "Fluent (Vapor)",
    "kotlin": "Exposed",
    "scala": "Doobie",
    "elixir": "Ecto",
    "fsharp": "Dapper.FSharp",
    "sql": "Raw SQL",
}

_LANGUAGE_ALIASES: dict[str, str] = {"javascript": "typescript"}

# Non-relational tables. ``ANY`` is the fallback for a category a language has
# no table for; a language table overrides it for that category.
ACCESS_LAYERS: dict[str, dict[str, dict[str, str]]] = {
    ANY: {
        "document": {_OFFICIAL_CLIENT: "The vendor's official client library"},
        "wide_column": {_OFFICIAL_CLIENT: "The vendor's official client library"},
        "key_value": {_OFFICIAL_CLIENT: "The vendor's official client library"},
        "cache": {
            _NATIVE_CLIENT: "The store's own client library",
            NO_ACCESS_LAYER: _NONE_EXPLANATION,
        },
        "search": {_NATIVE_CLIENT: "The store's own client library"},
        "warehouse": {
            "SQL": "Queries written in the warehouse's SQL dialect",
            "Native connector": "The warehouse vendor's own connector library",
        },
    },
    "python": {
        "document": {
            "Beanie": "Async ODM for MongoDB built on Pydantic and Motor",
            "Motor": "Async MongoDB driver",
            "PyMongo": "The official synchronous MongoDB driver",
        },
        "wide_column": {
            "cassandra-driver": "DataStax's Python driver for Apache Cassandra",
            "scylla-driver": "ScyllaDB-compatible fork of the cassandra-driver API",
        },
        "key_value": {
            "boto3": "AWS SDK, including the DynamoDB client and resource APIs",
            "PynamoDB": "Pythonic ORM-style interface for DynamoDB",
        },
        "cache": {
            _NATIVE_CLIENT: "The store's own client library (redis-py, pymemcache)",
            NO_ACCESS_LAYER: _NONE_EXPLANATION,
        },
        "search": {_NATIVE_CLIENT: "The official elasticsearch-py client"},
        "warehouse": {
            "SQL": "Queries written in the warehouse's SQL dialect",
            "Native connector": "The warehouse vendor's Python connector",
        },
    },
}

# Only where a category's default list is wrong for one store.
STORE_ACCESS_OVERRIDES: dict[tuple[str, str], dict[str, str]] = {
    ("python", "Firestore"): {
        "Firestore client": "The official google-cloud-firestore client library",
    },
}


def _table_language(language: str) -> str:
    lowered = language.lower()
    return _LANGUAGE_ALIASES.get(lowered, lowered)


def category_of(store: str) -> str:
    """Category of a store; the match is case-insensitive.

    Args:
        store: A store name such as ``PostgreSQL``.

    Returns:
        One of the seven categories, or ``other`` for an unknown store.
    """
    return _STORE_BY_LOWER.get(store.lower(), OTHER_CATEGORY)


def access_options(language: str, store: str, category: str | None = None) -> dict[str, str]:
    """Access-layer options for a store, mapped to their explanations.

    Resolution order: the store override, the language's table for the
    category, then the language-independent ``ANY`` fallback.

    Args:
        language: The project language (``javascript`` shares TypeScript's table).
        store: The store being asked about.
        category: The store's category; derived from ``store`` when omitted.

    Returns:
        Option to explanation, in display order (default first); empty when
        nothing is offered (an ``other`` store), which skips the question.
    """
    table_language = _table_language(language)
    override = STORE_ACCESS_OVERRIDES.get((table_language, store))
    if override is not None:
        return dict(override)
    resolved = category or category_of(store)
    if resolved == "relational" or (resolved == "warehouse" and table_language == "sql"):
        return dict(_RELATIONAL.get(table_language, {}))
    own = ACCESS_LAYERS.get(table_language, {}).get(resolved)
    if own is not None:
        return dict(own)
    return dict(ACCESS_LAYERS[ANY].get(resolved, {}))


def default_access_layer(language: str, options: Iterable[str], category: str) -> str | None:
    """The preselected access layer among ``options``.

    Relational stores use the language's established default; every other
    category preselects its first option.

    Args:
        language: The project language.
        options: The options being offered.
        category: The store's category.

    Returns:
        The default option, or None when there are no options.
    """
    offered = list(options)
    if category == "relational":
        preferred = _RELATIONAL_DEFAULTS.get(_table_language(language))
        if preferred in offered:
            return preferred
    return offered[0] if offered else None


def legacy_to_data_stores(databases: Any, data_access: Any) -> list[dict[str, Any]]:
    """Convert a legacy flat ``databases`` / ``data_access`` pair to data stores.

    Every legacy ``data_access`` value was a relational-flavoured layer, so the
    full list is attached, in order, to each relational store. With no
    relational store it goes to the first store. With no store at all there is
    nothing to attach to and the result is empty; the caller keeps the legacy
    ``data_access`` (an orphan).

    Args:
        databases: Legacy store names (list, scalar or None).
        data_access: Legacy access layers (list, scalar or None).

    Returns:
        ``[{store, category, access_layers}]`` in store order, de-duplicated by
        store name.
    """
    layers = as_list(data_access)
    stores = list(dict.fromkeys(as_list(databases)))
    items: list[dict[str, Any]] = [
        {"store": store, "category": category_of(store), "access_layers": []} for store in stores
    ]
    relational = [item for item in items if item["category"] == "relational"]
    for item in relational or items[:1]:
        item["access_layers"] = list(layers)
    return items
