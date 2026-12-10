<!-- path: prompticorn/prompts/agents/core/core-conventions-csharp.md -->
# Core Conventions C#

Language:             {{ language or "e.g., C# 14" }}{{ (" " + runtime) if runtime else "" }}
{% if engine %}Runtime:              {{ engine }}
{% endif %}Package Manager:      {{ package_manager | join_values or "e.g., NuGet, dotnet" }}
Linter:               {{ linter | join_values or "e.g., StyleCop, SonarLint" }}
Formatter:           {{ formatter | join_values or "e.g., dotnet format, ReSharper" }}
{% if framework %}Framework:            {{ framework | join_values or "e.g., ASP.NET Core, Blazor" }}
{% endif %}

### Naming Conventions

Files:               PascalCase
Variables:          camelCase
Constants:          UPPER_SNAKE
Classes/Types:      PascalCase
Functions:          PascalCase
Database tables:    PascalCase
Environment vars:   UPPER_SNAKE_CASE always

## C#-Specific Rules

### Type System
- Use strong typing - avoid dynamic
- Prefer records for immutable data
- Use nullable reference types (`#nullable enable`)
- Implement IEquatable, IComparable where appropriate

### Error Handling
- Use exceptions for exceptional conditions
- Never catch Exception without rethrowing
- Use try/catch/finally or using statements for resources
- Use Result pattern for fallible operations

### Naming & Style
- Follow .NET naming conventions (PascalCase, camelCase)
- Use expression-bodied members where appropriate
- Use pattern matching and switch expressions

### Testing

#### Coverage Targets
Line:           {{ coverage_targets.get('line', '') or "e.g., 80%" }}
Branch:         {{ coverage_targets.get('branch', '') or "e.g., 70%" }}
Function:       {{ coverage_targets.get('function', '') or "e.g., 90%" }}
Statement:      {{ coverage_targets.get('statement', '') or "e.g., 85%" }}
Mutation:       {{ coverage_targets.get('mutation', '') or "e.g., 80%" }}
Path:           {{ coverage_targets.get('path', '') or "e.g., 60%" }}

#### Test Types

##### Unit Tests
- Use xUnit, NUnit, or MSTest
- One class or method in isolation
- Mock dependencies with Moq or NSubstitute

##### Integration Tests
- Test at service or API boundary
- Use TestContainers for databases
- Use WebApplicationFactory for ASP.NET testing

##### E2E Tests
- Use Playwright or Selenium for browser testing

##### Performance Tests
- Use BenchmarkDotNet for micro-benchmarks

#### Framework & Tools
Framework:       {{ test_framework | join_values or "e.g., xUnit, NUnit, MSTest" }}
Mocking library: {{ mocking_library | join_values or "e.g., Moq, NSubstitute" }}
Coverage tool:  {{ coverage_tool | join_values or "e.g., Coverlet, dotnet-coverage" }}

#### Scaffolding

```bash
# Install
dotnet add package xunit
dotnet add package Moq
dotnet add package coverlet.collector

# Run tests
dotnet test                     # Run tests
dotnet test --collect:"XPlat Code Coverage"  # With coverage
dotnet test --logger "console;verbosity=detailed"

# Configuration (.csproj)
<PropertyGroup>
  <CollectCoverage>true</CollectCoverage>
  <CoverletOutputFormat>opencover</CoverletOutputFormat>
</PropertyGroup>
```
