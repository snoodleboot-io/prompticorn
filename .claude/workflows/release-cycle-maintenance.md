<!-- prompticorn: unit=agent/devops layer=builtin version=0.0.0-dev.0 digest=12cc0fb1bf0b03719d449ddcf24bf915354a7cd8906292fe0fa6158409ba11c0 -->
# Release Cycle Workflow
name: "release-cycle-maintenance"

**Version:** 1.0  
**Cadence:** Monthly (Last Friday of Month)  
**Owner:** Release Manager / Engineering Lead  
**Status:** Active

---

## Quick Reference

Every step below is phrased in terms of the project's own tooling: its **test
runner**, **linter** and **type checker**, its **version file** (wherever the
release version is declared), and the **package registry** it publishes to, if
any. Run them from the repository root:

```bash
cd "$(git rev-parse --show-toplevel)"
```

| Ecosystem | Version lives in | Bump | Build + publish | Verify published |
|-----------|------------------|------|-----------------|------------------|
| Python | `pyproject.toml` (`[project] version`) or `__version__` | `uv version --bump minor` / `poetry version minor` / `hatch version minor` | `uv build && uv publish` / `python -m build && twine upload dist/*` | `pip install <name>==X.Y.Z` |
| Node (npm) | `package.json` | `npm version minor --no-git-tag-version` | `npm publish` | `npm view <name>@X.Y.Z` |
| Go | the git tag (`vX.Y.Z`; `/vN` module path for v2+) | (tag only) | push the tag | `go list -m <module>@vX.Y.Z` |
| Rust | `Cargo.toml` | `cargo set-version --bump minor` (cargo-edit) | `cargo publish` | `cargo search <name>` |
| Java (Maven) | `pom.xml` `<version>` | `mvn versions:set -DnewVersion=X.Y.Z` | `mvn deploy` | resolve `X.Y.Z` from the repository |
| .NET | `*.csproj` `<Version>` | edit the property | `dotnet pack && dotnet nuget push` | `dotnet add package <name> --version X.Y.Z` |

Applications that deploy rather than publish skip the registry columns and
follow their deployment pipeline after tagging.

### Monthly Release Checklist (3 hours)

**Week Before Release (Thursday)**
```bash
# Prepare release branch
git checkout main
git pull origin main
git checkout -b release/vX.Y.Z
```

**Release Day (Friday)**
1. Verify all tests pass with the full test suite (with coverage if measured).
2. Update the version in the project's version file.
3. Update `CHANGELOG.md` with a new version section.
4. Create the release tag: `git tag -a vX.Y.Z -m "Release vX.Y.Z"`
5. Push the branch and create a PR for review.
6. After approval, merge to main and push the tag.
7. Create the release on the code host and publish the package.

---

## Release Preparation (1 week before)

### 1. Release Planning (1 hour)
**What's included in this release?**

```bash
# Get commits since last release
git log v[LAST-VERSION]..HEAD --oneline

# Categorize by type:
# - feat: New features
# - fix: Bug fixes
# - refactor: Code improvements
# - docs: Documentation
# - test: Test additions
```

**Determine version bump:**
- MAJOR (x.0.0): Breaking changes
- MINOR (0.x.0): New features, backward compatible
- PATCH (0.0.x): Bug fixes only

### 2. Testing (2 hours)
- Run the full test suite with coverage
- Run the integration suite (wherever the project keeps it)
- Time the suite and compare with the last release

**Must pass:**
- All tests: 100% pass
- Coverage: at or above the project's threshold (maintain or improve)
- No new warnings

### 3. Documentation (1 hour)
- [ ] Update CHANGELOG.md
- [ ] Update README.md if needed
- [ ] Update docs if API changed
- [ ] Update RELEASE_NOTES.md

### 4. Code Review (2 hours)
```bash
# What's new since last release?
git log v[LAST-VERSION]..HEAD --stat
```

Then run the project's linter and type checker (or compiler with warnings as
errors) over the whole tree.

---

## Release Day Workflow

### 1. Create Release Branch (10 min)
```bash
git checkout main
git pull origin main
git checkout -b release/vX.Y.Z
```

### 2. Update Version (10 min)
Bump the version with the ecosystem's command (see the Quick Reference table) or
edit the version file directly.

**Commit:**
```bash
git add <version file>
git commit -m "chore(release): bump version to X.Y.Z"
```

### 3. Update CHANGELOG (20 min)
**File:** `CHANGELOG.md`

Format:
```markdown
## [X.Y.Z] - YYYY-MM-DD

### Added
- New feature X
- New feature Y

### Fixed
- Bug fix A
- Bug fix B

### Changed
- Improvement C
- Improvement D

### Removed
- Deprecated feature E

### Security
- Security fix F
```

**Commit:**
```bash
git add CHANGELOG.md
git commit -m "docs(changelog): update for vX.Y.Z release"
```

### 4. Tag Release (5 min)
```bash
git tag -a vX.Y.Z -m "Release vX.Y.Z

See CHANGELOG.md for details."

# Verify tag
git tag -l vX.Y.Z -n
```

### 5. Create PR (5 min)
```bash
git push origin release/vX.Y.Z

# Create PR: release/vX.Y.Z → main
gh pr create --title "Release vX.Y.Z" \
  --body "$(cat <<EOF
## Release vX.Y.Z

See CHANGELOG.md for complete details.

- Test results: ✅ All passing
- Coverage: X%
- Breaking changes: None/List

### Checklist
- [ ] All tests passing
- [ ] Coverage maintained
- [ ] CHANGELOG updated
- [ ] Documentation updated
- [ ] Version bumped
EOF
)"
```

### 6. Code Review (30 min)
- Verify all changes are release-related
- Confirm tests still passing in CI
- Review changelog for accuracy

### 7. Merge to Main (10 min)
**After PR approved:**
```bash
git checkout main
git pull origin main
git merge --no-ff release/vX.Y.Z
git push origin main
git push origin vX.Y.Z

# Delete release branch
git branch -d release/vX.Y.Z
git push origin --delete release/vX.Y.Z
```

### 8. Create the Release and Publish (5 min)
```bash
# Create release with auto-generated notes
gh release create vX.Y.Z --generate-notes

# Or with custom notes
gh release create vX.Y.Z \
  --title "Version X.Y.Z" \
  --notes "See CHANGELOG.md for details"
```

If the project ships to a package registry, build and publish with the
ecosystem's command (see the Quick Reference table), ideally from a CI job
triggered by the tag rather than a laptop.

---

## Post-Release (Next Monday)

### Verify Release
```bash
# Confirm tag exists
git tag -l | grep vX.Y.Z

# Confirm it's published
gh release view vX.Y.Z
```

If the project publishes a package, confirm the new version resolves from the
registry (see "Verify published" in the Quick Reference table), ideally by
installing it into a clean environment.

### Start the Next Development Cycle
Ecosystems that mark unreleased work in the version (Python `X.Y.Z.dev0`, Maven
`X.Y.Z-SNAPSHOT`) bump to the next development version now:

```bash
git checkout main
git pull origin main
git checkout -b chore/start-next-cycle

# Update the version file to the next development version
git add <version file>
git commit -m "chore(dev): start development cycle for the next version"
git push origin chore/start-next-cycle
```

Ecosystems that only set the version at release time (npm, Go, Cargo) skip this
step.

---

## Release Notes Template

**File:** `RELEASE_NOTES_vX.Y.Z.md`

```markdown
# Release Notes vX.Y.Z

**Release Date:** YYYY-MM-DD

## Summary
[1-2 sentence description of this release]

## What's New

### Features
- [Feature 1]: Description
- [Feature 2]: Description

### Improvements
- [Improvement 1]: Description
- [Improvement 2]: Description

### Bug Fixes
- [Bug 1]: Description
- [Bug 2]: Description

## Upgrade Guide

### From the previous minor version

No breaking changes. Upgrade with your package manager as usual.

[If breaking changes, detailed upgrade guide here]

## Known Issues
- [Known issue 1]
- [Known issue 2]

## Deprecations
[Any deprecated features]

## Contributors
- [contributor 1]
- [contributor 2]

## Links
- [Full Changelog](CHANGELOG.md)
- [Issues/PRs](<repository URL>)
```

---

## Decision Tree

**Any test failures found?**
- YES: Fix issues, create new commit, update CHANGELOG
- NO: Proceed to version bump

**Is this a breaking change?**
- YES: Bump MAJOR version, document migration
- NO: Bump MINOR (features) or PATCH (fixes)

**Coverage decreased since last release?**
- YES: Decision: block release or accept decline
- NO: Proceed to tag and release

**Multiple blockers found?**
- YES: Defer release to next cycle
- NO: Proceed to release

---

## Versioning Scheme

**Semantic Versioning:** MAJOR.MINOR.PATCH

- **MAJOR:** Breaking changes, major refactors
- **MINOR:** New features, backward compatible
- **PATCH:** Bug fixes, documentation, no feature changes

**Example progression:**
- v1.0.0 → v1.1.0 (new feature)
- v1.1.0 → v1.1.1 (bug fix)
- v1.1.1 → v2.0.0 (breaking change)

---

## Release Checklist

```markdown
# Release v[X.Y.Z] Checklist

- [ ] All tests passing
- [ ] Coverage at or above the project threshold (maintain or improve)
- [ ] CHANGELOG.md updated
- [ ] Version number updated in the version file
- [ ] Release notes created
- [ ] No new deprecation warnings
- [ ] Documentation reviewed
- [ ] PR reviewed and approved
- [ ] Merged to main
- [ ] Tag created and pushed
- [ ] Code-host release created
- [ ] Published to the package registry (if applicable)
```