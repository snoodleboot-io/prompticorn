<!-- path: prompticorn/prompts/agents/core/core-conventions-shell.md -->
# Core Conventions Shell

Language:             {{ language or "e.g., Bash 5.2, Zsh" }}
Shell:              {{ shell_type or "e.g., Bash, Zsh" }}
{% if package_manager %}Package Manager:      {{ package_manager | join_values }}
{% endif +%}
### Naming Conventions

Files:              snake_case
Variables:          snake_case (or SCREAMING_SNAKE for env vars)
Constants:          UPPER_SNAKE
Classes/Types:      PascalCase
Functions:          snake_case
Database tables:    snake_case
Environment vars:   UPPER_SNAKE_CASE always

## Shell-Specific Rules

### Error Handling
- Use `set -e` to exit on error
- Use `set -u` to exit on undefined variable
- Check return values of commands

### Code Style
- Use {{ linter | join_values or "shellcheck" }} for linting
- Use meaningful variable names
- Quote variables

### Testing

#### Coverage Targets
Line:           {{ coverage_targets.get('line', '') or "e.g., 80%" }}

#### Test Types
- Use {{ test_framework | join_values or "bats-core" }} for testing
- Test scripts as black box

#### Framework & Tools
Framework:       {{ test_framework | join_values or "e.g., bats-core, ShellSpec" }}
Linting:       {{ linter | join_values or "e.g., shellcheck" }}
Coverage tool:  {{ coverage_tool | join_values or "e.g., kcov, bashcov" }}
