<!-- path: prompticorn/prompts/agents/core/core-conventions-fsharp.md -->
# Core Conventions F

Language:             {{ language or "e.g., F# 7.0" }}
Runtime:              {{ runtime or "e.g., .NET 10" }}
Package Manager:      {{ package_manager | join_values or "e.g., NuGet, dotnet" }}
Linter:               {{ linter | join_values or "e.g., Fantomas" }}
Formatter:           {{ formatter | join_values or "e.g., Fantomas" }}
{% if framework %}Framework:            {{ framework | join_values or "e.g., Giraffe, Saturn, Fable" }}
{% endif %}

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
Framework:       {{ test_framework | join_values or "e.g., NUnit, xUnit, Expecto" }}
Coverage tool:  {{ coverage_tool | join_values or "e.g., Coverlet" }}
