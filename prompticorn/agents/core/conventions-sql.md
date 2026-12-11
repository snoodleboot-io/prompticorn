<!-- path: prompticorn/prompts/agents/core/core-conventions-sql.md -->
# Core Conventions SQL

Dialect:             {{ sql_dialect or "e.g., PostgreSQL, T-SQL, PL/SQL, MySQL" }}
{% if data_stores %}Database:            {% for store in data_stores %}{{ store.store }}{% if store.access_layers %} ({{ store.access_layers | join(", ") }}){% endif %}{% if not loop.last %}, {% endif %}{% endfor %}{{ "\n" }}{% else %}Database:            {{ databases or "e.g., PostgreSQL, MySQL, SQLite" }}
Data access:         {{ data_access or "e.g., raw SQL, stored procedures, dbt" }}
{% endif +%}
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
Framework:       {{ test_framework | join_values or "e.g., pgTAP, tSQLt, utPLSQL" }}
{% if mocking_library %}Mocking library: {{ mocking_library | join_values }}
{% endif %}{% if coverage_tool %}Coverage tool:  {{ coverage_tool | join_values }}
{% endif +%}
#### Scaffolding

{# The example follows the configured test framework, and is always SQL: it used
   to be a Python/pytest project regardless of the configuration (PRO-196). -#}
{% set sql_test_framework = test_framework | join_values -%}
{% if "tSQLt" in sql_test_framework -%}
```sql
-- tSQLt (SQL Server): a test class is a schema, a test is a procedure
EXEC tSQLt.NewTestClass 'UserTests';
GO
CREATE PROCEDURE UserTests.[test active users exclude deleted rows]
AS
BEGIN
    EXEC tSQLt.FakeTable 'dbo.Users';
    INSERT INTO dbo.Users (Id, DeletedAt) VALUES (1, NULL), (2, GETDATE());

    DECLARE @count INT = (SELECT COUNT(*) FROM dbo.ActiveUsers);

    EXEC tSQLt.AssertEquals 1, @count;
END;
GO
```

```bash
# Run all test classes
sqlcmd -Q "EXEC tSQLt.RunAll"
```

##### CI Integration
```yaml
# GitHub Actions example
- name: Run SQL tests
  run: sqlcmd -S localhost -U sa -P "$SA_PASSWORD" -Q "EXEC tSQLt.RunAll"
```
{% elif "utPLSQL" in sql_test_framework -%}
```sql
-- utPLSQL (Oracle): annotated package specification and body
CREATE OR REPLACE PACKAGE test_users AS
  --%suite(Users)

  --%test(Active users exclude deleted rows)
  PROCEDURE active_users_exclude_deleted;
END;
/
CREATE OR REPLACE PACKAGE BODY test_users AS
  PROCEDURE active_users_exclude_deleted IS
    l_count INTEGER;
  BEGIN
    SELECT COUNT(*) INTO l_count FROM active_users;
    ut.expect(l_count).to_equal(1);
  END;
END;
/
```

```bash
# Run all suites with coverage
utplsql run user/password@db -f=ut_documentation_reporter -f=ut_coverage_html_reporter -o=coverage.html
```

##### CI Integration
```yaml
# GitHub Actions example
- name: Run SQL tests
  run: utplsql run "$DB_USER/$DB_PASSWORD@$DB_URL" -f=ut_junit_reporter -o=junit.xml
```
{% else -%}
```sql
-- pgTAP (PostgreSQL): each test file runs in a transaction that is rolled back
BEGIN;
SELECT plan(2);

SELECT has_table('users');
SELECT results_eq(
    'SELECT count(*)::int FROM active_users',
    ARRAY[1],
    'active_users excludes deleted rows'
);

SELECT * FROM finish();
ROLLBACK;
```

```bash
# Run all test files
pg_prove -d testdb tests/sql/*.sql
```

##### CI Integration
```yaml
# GitHub Actions example
- name: Run SQL tests
  run: |
    docker compose up -d test-db
    pg_prove -h localhost -U test -d testdb tests/sql/*.sql
    docker compose down
```
{% endif +%}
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
