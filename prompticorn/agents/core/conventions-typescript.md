<!-- path: prompticorn/prompts/agents/core/core-conventions-typescript.md -->
{%- import 'macros/testing_sections.jinja2' as testing -%}
# Core Conventions TypeScript

Language:             {{ language or "e.g., TypeScript 7.x" }}{{ (" " + runtime) if runtime else "" }}
{% if engine %}Runtime:              {{ engine }}
{% endif %}Package Manager:      {{ package_manager | join_values or "e.g., npm, pnpm, yarn" }}
Linter:               {{ linter | join_values or "e.g., ESLint" }}
Formatter:           {{ formatter | join_values or "e.g., Prettier" }}
{% if framework %}Framework:            {{ framework | join_values or "e.g., React, Next.js, Express" }}
{% endif %}

### Naming Conventions

Files:               kebab-case
Variables:          camelCase
Constants:          UPPER_SNAKE
Classes/Types:      PascalCase
Functions:          camelCase
Database tables:    snake_case
Environment vars:   UPPER_SNAKE_CASE always

## TypeScript-Specific Rules

### Type System
- strict mode always on in tsconfig.json
- No `any` — use `unknown` + type narrowing
- Prefer `interface` for object shapes, `type` for unions/intersections
- Always type function return values explicitly
- Use `const` assertions (`as const`) for literal types

### Error Handling
- Use typed error unions: `function foo(): Result<T, FooError | BarError>`
- Never use `throw` in library code — return errors instead
- Use `never` for functions that don't return

### Imports & Exports
- Use path aliases (`@/`) configured in tsconfig.json
- Prefer named exports over default exports
- Use barrel files (index.ts) for clean public APIs
- Order imports: external → internal → types (with blank lines between)

{{ testing.render_testing_section(language, test_framework | join_values, coverage_targets) }}
Mocking library: {{ mocking_library | join_values or "e.g., vi.fn, jest.fn, sinon" }}
Coverage tool:  {{ coverage_tool | join_values or "e.g., @vitest/coverage-v8, c8, istanbul" }}

### Code Style
- Use ESNext features (optional chaining, nullish coalescing)
- Prefer immutable patterns — use `readonly` for arrays/objects
- Use `enum` sparingly — prefer const objects or unions
