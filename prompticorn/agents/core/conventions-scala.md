<!-- path: prompticorn/prompts/agents/core/core-conventions-scala.md -->
# Core Conventions Scala

Language:             {{ language or "e.g., Scala 3.4" }}
Runtime:              {{ runtime or "e.g., JVM 21" }}
Build tool:           {{ build_tool | join_values or "e.g., sbt, mill" }}
Linter:               {{ linter | join_values or "e.g., Scalafmt, Scalafix" }}
Formatter:           {{ formatter | join_values or "e.g., Scalafmt" }}

### Naming Conventions

Files:               PascalCase
Variables:          camelCase
Constants:          UPPER_SNAKE
Classes/Types:      PascalCase
Functions:          camelCase
Database tables:    snake_case
Environment vars:   UPPER_SNAKE_CASE always

## Scala-Specific Rules

### Type System
- Use Scala 3 features (enums, given/using, union types)
- Prefer immutability (val over var)
- Use case classes for immutable data
- Use Option, Either, Try for absence/errors

### Error Handling
- Use Try for exceptions
- Use Either for custom error types
- Use cats-effect for async error handling

### Code Style
- Follow Scala style guide (run scalafmt)
- Use extension methods
- Use pattern matching extensively

### Testing

#### Coverage Targets
Line:           {{ coverage_targets.get('line', '') or "e.g., 80%" }}
Branch:         {{ coverage_targets.get('branch', '') or "e.g., 70%" }}
Function:       {{ coverage_targets.get('function', '') or "e.g., 90%" }}
Statement:      {{ coverage_targets.get('statement', '') or "e.g., 85%" }}
Path:           {{ coverage_targets.get('path', '') or "e.g., 60%" }}

#### Test Types

##### Unit Tests
- Use ScalaTest or MUnit
- Test one function/method in isolation
- Use ScalaMock for mocking

##### Integration Tests
- Test at service/component boundary
- Use testcontainers for databases

##### Property Tests
- Use ScalaCheck for property-based testing

#### Framework & Tools
Framework:       {{ test_framework | join_values or "e.g., ScalaTest, MUnit, specs2" }}
Mocking:        {{ mocking_library | join_values or "e.g., ScalaMock, Mockito" }}
Property tool:           e.g., ScalaCheck
Coverage tool:  {{ coverage_tool | join_values or "e.g., scoverage" }}

#### Scaffolding

```scala
// build.sbt
libraryDependencies ++= Seq(
  "org.scalatest" %% "scalatest" % "3.2.17" % Test,
  "org.scalacheck" %% "scalacheck" % "1.17.0" % Test
)

// Run tests
sbt test
sbt coverage test
sbt coverageReport
```

##### CI Integration
```yaml
# GitHub Actions
- name: Run tests
  run: |
    sbt test
    sbt coverageReport
```
