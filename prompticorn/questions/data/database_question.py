"""Database selection question for backend folders and single-language projects.

Asked per backend folder in a monorepo and, since PRO-177, once in the
single-language flow. A project may persist data in several datastores, so it
is multi-select. Frontend folders never see it.
"""

from prompticorn.questions.base.question import Question

# A project may use no datastore at all (a CLI, a library). Selecting this
# clears the others and is stored as an empty list, so the core conventions
# omit their Database rows rather than rendering "None" (PRO-177).
NO_DATABASE = "None"


class DatabasesQuestion(Question):
    """Databases a backend folder uses - multi-select, backend-only.

    This is a FUNGIBLE question - asked for each backend folder. A single
    folder may talk to several datastores (e.g. PostgreSQL for relational data
    plus Redis for caching), so multiple selections are allowed.
    """

    @property
    def key(self) -> str:
        return "databases"

    @property
    def question_text(self) -> str:
        return "Which database(s) does this folder use?"

    @property
    def explanation(self) -> str:
        return (
            "The datastore(s) this folder reads from and writes to. Documented in the "
            "core conventions so agents target the right persistence layer. Select all "
            "that apply."
        )

    @property
    def options(self) -> list[str]:
        return [
            "PostgreSQL",
            "MySQL",
            "MariaDB",
            "SQLite",
            "MongoDB",
            "Cassandra",
            "DynamoDB",
            "Firestore",
            "Redis",
            "Memcached",
            "Elasticsearch",
            "BigQuery",
            "Snowflake",
            NO_DATABASE,
        ]

    @property
    def option_explanations(self) -> dict[str, str]:
        return {
            "PostgreSQL": "Feature-rich relational database with strong JSON and extension support",
            "MySQL": "Widely deployed relational database, simple and fast for common workloads",
            "MariaDB": "Community-driven MySQL fork with additional storage engines",
            "SQLite": "Embedded, zero-config relational database for local or single-node use",
            "MongoDB": "Document database for flexible, schema-less JSON-like data",
            "Cassandra": "Wide-column store for high write throughput and horizontal scale",
            "DynamoDB": "Managed AWS key-value / document store with predictable performance",
            "Firestore": "Managed GCP document database with realtime sync",
            "Redis": "In-memory key-value store for caching, queues, and ephemeral data",
            "Memcached": "Simple high-performance in-memory cache",
            "Elasticsearch": "Distributed search and analytics engine over JSON documents",
            "BigQuery": "Serverless GCP data warehouse for large-scale analytics",
            "Snowflake": "Cloud data warehouse with separated storage and compute",
            NO_DATABASE: "No datastore - the conventions omit the Database section",
        }

    @property
    def default(self) -> str:
        return "PostgreSQL"

    @property
    def default_indices(self) -> set[int]:
        """Default selection for multi-select: PostgreSQL (0)."""
        return {0}

    @property
    def allow_multiple(self) -> bool:
        """A folder may use several datastores."""
        return True

    @property
    def none_index(self) -> int:
        """``None`` is mutually exclusive with every datastore."""
        return self.options.index(NO_DATABASE)

    def get_value(self, answer: object) -> list[str]:
        """Store the selection without the ``None`` marker.

        Args:
            answer: The selected option(s).

        Returns:
            The selected datastores; empty when ``None`` was chosen.
        """
        selected = answer if isinstance(answer, list) else [answer]
        return [str(item) for item in selected if item and item != NO_DATABASE]
