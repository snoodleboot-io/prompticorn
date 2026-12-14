<!-- path: prompticorn/prompts/agents/core/core-conventions-swift.md -->
# Core Conventions Swift

Language:             {{ language or "e.g., Swift 5.9" }}
Runtime:              {{ runtime or "e.g., macOS, iOS, Linux" }}
Package Manager:      {{ package_manager | join_values or "e.g., Swift Package Manager, CocoaPods" }}
Linter:               {{ linter | join_values or "e.g., SwiftLint" }}
Formatter:           {{ formatter | join_values or "e.g., SwiftFormat" }}

### Naming Conventions

Files:               PascalCase
Variables:          camelCase
Constants:          camelCase or UPPER_SNAKE
Classes/Types:      PascalCase
Functions:          PascalCase
Database tables:    snake_case
Environment vars:   UPPER_SNAKE_CASE always

## Swift-Specific Rules

### Type System
- Use value types (structs, enums) by default
- Use classes only when needed (reference semantics, inheritance)
- Use optionals (? and !) appropriately
- Use protocols for abstraction

### Error Handling
- Use throws for error handling
- Use Result type where appropriate
- Never use force unwrap (!) unless certain

### Code Style
- Follow Swift API Design Guidelines
- Use {{ linter | join_values or "SwiftLint" }} for linting
- Use {{ formatter | join_values or "SwiftFormat" }} for formatting

### Testing

#### Coverage Targets
Line:           {{ coverage_targets.get('line', '') or "e.g., 80%" }}
Branch:         {{ coverage_targets.get('branch', '') or "e.g., 70%" }}
Function:       {{ coverage_targets.get('function', '') or "e.g., 90%" }}
Statement:      {{ coverage_targets.get('statement', '') or "e.g., 85%" }}

#### Test Types

##### Unit Tests
- Use XCTest for testing
- Test one type/method in isolation
- Use mocks for dependencies

##### UI Tests
- Use XCUITest for UI testing

##### Snapshot Tests
- Use SwiftSnapshotTesting for visual testing

#### Framework & Tools
Framework:       {{ test_framework | join_values or "e.g., XCTest" }}
Mocking:        {{ mocking_library | join_values or "e.g., protocol fakes, Mockingbird" }}
Coverage tool:  {{ coverage_tool | join_values or "e.g., Xcode coverage, Slather" }}

#### Scaffolding

```bash
# Install
swift test                    # Run tests
swift test --enable-code-coverage  # With coverage

# Configuration (Package.swift)
.target(
    name: "MyApp",
    dependencies: [],
    path: "Sources"
)

{%- if "swiftlint" in (linter | join_values | lower) %}

# SwiftLint
swiftlint --config .swiftlint.yml
{%- endif %}
{%- if "swiftformat" in (formatter | join_values | lower) %}

# SwiftFormat
swiftformat .
{%- endif %}
```
