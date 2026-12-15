<!-- path: prompticorn/prompts/agents/core/core-conventions-fsharp.md -->
# Core Conventions F#

Language:             F#{{ (" " + runtime) if runtime else "" }}
Package Manager:      {{ package_manager | join_values or "e.g., NuGet, Paket" }}
{% if linter %}Linter:               {{ linter | join_values }}
{% endif %}{% if formatter %}Formatter:           {{ formatter | join_values }}
{% endif %}{% if framework %}Framework:            {{ framework | join_values }}
{% endif +%}
### Naming Conventions

Files:              PascalCase
Variables:          camelCase
Constants:          PascalCase
Classes/Types:      PascalCase
Functions:          PascalCase
Database tables:    snake_case
Environment vars:   UPPER_SNAKE_CASE always

## F#-Specific Rules

### Type System
- Use discriminated unions
- Use record types for data
- Use Option for optional values

### Error Handling
- Use Result for error handling
- Use Option for optional values

### Code Style
- Follow F# style guide
- Use pipe operator

### Testing
Framework:       {{ test_framework | join_values or "e.g., Expecto, xUnit, NUnit" }}
Coverage tool:  {{ coverage_tool | join_values or "e.g., Coverlet, AltCover" }}
