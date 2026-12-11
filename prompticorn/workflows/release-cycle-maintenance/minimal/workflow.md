# Release Cycle Workflow
name: "release-cycle-maintenance"

**Version:** 1.0

### Monthly Release Checklist (3 hours)

Run from the repository root (`cd "$(git rev-parse --show-toplevel)"`) with the
project's own test runner, version file and package registry:

| Ecosystem | Version lives in | Bump | Publish |
|-----------|------------------|------|---------|
| Python | `pyproject.toml` (`[project] version`) | `uv version --bump minor` / `poetry version minor` / `hatch version minor` | `uv build && uv publish` / `twine upload dist/*` |
| Node | `package.json` | `npm version minor --no-git-tag-version` | `npm publish` |
| Go | the git tag (`vX.Y.Z`) | (tag only) | push the tag |
| Rust | `Cargo.toml` | `cargo set-version --bump minor` (cargo-edit) | `cargo publish` |
| Java (Maven) | `pom.xml` | `mvn versions:set -DnewVersion=X.Y.Z` | `mvn deploy` |

**Week Before Release (Thursday)**
```bash
git checkout main
git pull origin main
git checkout -b release/vX.Y.Z
```

**Release Day (Friday)**
1. Run the full test suite (with coverage if measured); all must pass.
2. Bump the version in the project's version file and commit it.
3. Add a `## [X.Y.Z] - YYYY-MM-DD` section to `CHANGELOG.md`.
4. Tag: `git tag -a vX.Y.Z -m "Release vX.Y.Z"`
5. Push the branch and open a PR to `main`.
6. After approval, merge, then push the tag: `git push origin vX.Y.Z`
7. Create the release (`gh release create vX.Y.Z --generate-notes`) and publish
   the package if the project ships to a registry.
