<!-- path: prompticorn/prompts/agents/core/core-conventions-lua.md -->
# Core Conventions Lua

Language:             {{ runtime if (runtime and runtime.startswith("LuaJIT")) else ("Lua" + ((" " + runtime) if runtime else "")) }}
{% if package_manager %}Package Manager:      {{ package_manager | join_values }}
{% endif %}Linter:               {{ linter | join_values or "e.g., luacheck, selene" }}
Formatter:           {{ formatter | join_values or "e.g., StyLua" }}

### Naming Conventions

Files:              snake_case
Variables:          snake_case
Constants:          UPPER_SNAKE
Classes/Types:      PascalCase
Functions:          snake_case
Database tables:    snake_case
Environment vars:   UPPER_SNAKE_CASE always

## Lua-Specific Rules

### Type System
- Use tables for all data structures
- Use metamethods for operator overloading

### Error Handling
- Use pcall for error handling
- Use assert sparingly

### Code Style
- Follow Lua style guide
- Use meaningful variable names

### Testing
Framework:       {{ test_framework | join_values or "e.g., busted" }}
{% if coverage_tool %}Coverage tool:  {{ coverage_tool | join_values }}
{% endif %}
