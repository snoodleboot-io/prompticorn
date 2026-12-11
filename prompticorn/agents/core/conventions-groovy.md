<!-- path: prompticorn/prompts/agents/core/core-conventions-groovy.md -->
# Core Conventions Groovy

Language:             {{ language or "e.g., Groovy 4.0" }}
Runtime:              {{ runtime or "e.g., JVM" }}
Build tool:           {{ build_tool | join_values or "e.g., Gradle, Maven" }}
{% if linter %}Linter:               {{ linter | join_values }}
{% endif %}{% if formatter %}Formatter:           {{ formatter | join_values }}
{% endif +%}
### Naming Conventions

Files:              snake_case
Variables:          camelCase
Constants:          UPPER_SNAKE
Classes/Types:      PascalCase
Functions:          camelCase
Database tables:    snake_case
Environment vars:   UPPER_SNAKE_CASE always

## Groovy-Specific Rules

### Type System
- Use static typing with @TypeChecked when needed
- Use dynamic typing for scripting

### Error Handling
- Use exceptions for error handling

### Code Style
- Follow Groovy style guide

### Testing
Framework:       {{ test_framework | join_values or "e.g., Spock" }}
{% if coverage_tool %}Coverage tool:  {{ coverage_tool | join_values }}
{% endif %}
