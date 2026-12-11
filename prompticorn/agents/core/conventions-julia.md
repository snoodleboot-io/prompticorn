<!-- path: prompticorn/prompts/agents/core/core-conventions-julia.md -->
# Core Conventions Julia

Language:             {{ language or "e.g., Julia" }}
Version:              {{ runtime or "e.g., 1.12, 1.10" }}
Package Manager:      {{ package_manager | join_values or "e.g., Pkg" }}
{% if linter %}Linter:               {{ linter | join_values }}
{% endif %}{% if formatter %}Formatter:           {{ formatter | join_values }}
{% endif +%}
### Naming Conventions

Files:              snake_case
Variables:          snake_case
Constants:          UPPER_SNAKE
Classes/Types:      PascalCase
Functions:          snake_case
Database tables:    snake_case
Environment vars:   UPPER_SNAKE_CASE always

## Julia-Specific Rules

### Type System
- Use multiple dispatch effectively
- Type annotations where performance matters
- Use abstract types for interfaces

### Error Handling
- Use exceptions for error handling
- Use try/catch for exception handling

### Code Style
- Follow Julia style guide
- Use descriptive function names

### Testing
{% if test_framework %}Framework:       {{ test_framework | join_values }}
{% endif %}{% if coverage_tool %}Coverage tool:  {{ coverage_tool | join_values }}
{% endif %}
