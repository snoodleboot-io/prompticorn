<!-- path: prompticorn/prompts/agents/core/core-conventions-sql.md -->
# Core Conventions SQL

Dialect:             {{ sql_dialect or "e.g., PostgreSQL, T-SQL, PL/SQL, MySQL" }}
Database:            {{ databases or "e.g., PostgreSQL, MySQL, SQLite" }}
Data access:         {{ data_access or "e.g., Prisma, SQLAlchemy, GORM, Drizzle, raw SQL" }}

### Naming Conventions

Files:              snake_case
Variables:          snake_case
Constants:          UPPER_SNAKE
Classes/Types:      PascalCase (for views/procedures)
Functions:          snake_case
Database tables:    snake_case
Environment vars:   UPPER_SNAKE_CASE always

### Testing

#### Coverage Targets
Line:           {{ coverage_targets.get('line', '') or "e.g., 80%" }}
Branch:         {{ coverage_targets.get('branch', '') or "e.g., 70%" }}
Function:       {{ coverage_targets.get('function', '') or "e.g., 90%" }}
Statement:      {{ coverage_targets.get('statement', '') or "e.g., 85%" }}
Mutation:       {{ coverage_targets.get('mutation', '') or "e.g., 80%" }}
Path:           {{ coverage_targets.get('path', '') or "e.g., 60%" }}

#### Test Types

##### Unit Tests (Query Tests)
- Test individual queries, stored procedures, functions
- Use assertions on query results
- Test edge cases: empty results, nulls, boundaries

##### Integration Tests
- Test at service or module boundary
- Use transactions with rollback for isolation
- Test migrations, triggers, constraints

##### Schema Tests
- Verify constraints are enforced
- Test foreign key relationships
- Test indexes are used correctly (EXPLAIN ANALYZE)

##### Data Migration Tests
- Test migration up/down
- Verify data integrity after migration
- Test rollback procedures

##### Performance Tests
- Test query performance with EXPLAIN ANALYZE
- Verify indexes are used
- Test under load with realistic data volumes

#### Framework & Tools
Framework:       {{ test_framework | join_values or "e.g., pytest, Go test, Jest" }}
Mocking library: {{ mocking_library | join_values or "e.g., factory_boy, testfixtures" }}
Coverage tool:  {{ coverage_tool | join_values or "e.g., coverage.py, istanbul" }}
Factory tool:             e.g., factory_boy, testdata

#### Scaffolding

```python
# Python example with pytest
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

@pytest.fixture
def db_session():
    engine = create_engine("postgresql://test:test@localhost/testdb")
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.rollback()
    session.close()

def test_user_query(db_session):
    result = db_session.execute("SELECT * FROM users WHERE id = 1")
    assert result.fetchone() is not None
```

```bash
# Run with coverage
pytest --cov --cov-report=html
```

##### CI Integration
```yaml
# GitHub Actions example
- name: Run SQL tests
  run: |
    docker-compose up -d test-db
    pytest tests/sql/ --cov
    docker-compose down
```

## SQL-Specific Rules

### Query Safety
- Parameterized queries always — never interpolate strings into SQL
- Use prepared statements for repeated queries
- Never use `SELECT *` — specify columns explicitly

### Migrations
- Always include both `up` and `down` migrations
- Use descriptive migration names: `add_users_table.sql`
- Never modify existing migrations — create new ones to fix
- Add indexes in migrations, not after

### Schema Design
- Use explicit primary keys (UUID or auto-increment)
- Add `created_at` and `updated_at` timestamps to all tables
- Use constraints: NOT NULL, UNIQUE, CHECK, FOREIGN KEY
- Avoid nullable columns where possible

### Naming Conventions
- Tables: `snake_case`, plural (`users`, `order_items`)
- Columns: `snake_case` (`user_id`, `created_at`)
- Indexes: `idx_<table>_<columns>`
- Foreign keys: `fk_<table>_<referenced_table>`

### Performance
- Index any column used in WHERE or JOIN
- Use EXPLAIN ANALYZE to verify query plans
- Avoid functions on indexed columns in WHERE clauses
- Use connection pooling (PgBouncer, etc.)

### Testing
- Use transactions with rollback for test isolation
- Seed test data consistently
- Use factory patterns for test data creation
