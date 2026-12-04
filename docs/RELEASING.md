# Releasing

Releases are promotions of a state already proven in `agents-home` or a consuming home. The planner and writer are deterministic, so the same catalog and plugin sources always produce the same `generated/` tree.

## Cut a release

1. On `main`, confirm `uv run python scripts/check_all.py` is green.
2. Confirm `uv run magi-artifacts release --out /tmp/release-probe` is byte-identical to committed `generated/` (`uv run python scripts/check_generated_fresh.py`).
3. Tag immutably: `git tag -a vX.Y.Z -m 'vX.Y.Z' && git push origin vX.Y.Z`. The tag must match `[project].version` in `pyproject.toml`.
4. Create the GitHub release from the tag and attach `generated/checksums.txt` and the deterministic source archive:
   ```bash
   uv run python scripts/make_release_archive.py vX.Y.Z /tmp/magi-artifacts-X.Y.Z.zip
   gh release create vX.Y.Z --title "vX.Y.Z" --notes "See docs/RELEASING.md" \
     generated/checksums.txt /tmp/magi-artifacts-X.Y.Z.zip
   ```
5. Publishing the GitHub release triggers `.github/workflows/publish.yml`, which builds with `uv build` and uploads to PyPI via trusted publishing.

The checksums cover every file in `generated/`. Consumers verify them with `magi-artifacts install`; external installers use the same tree without verification.

## PyPI trusted publisher setup (one time)

The publish workflow uses OIDC, so no token is stored in the repository. On PyPI, add a trusted publisher for the `magi-artifacts` project with:

- Owner: `magitech-ai`
- Repository: `magi-artifacts`
- Workflow: `publish.yml`
- Environment: `pypi`

Create the `pypi` environment in GitHub with any required reviewers before the first publish. Once configured, publishing a GitHub release is sufficient; do not add a token secret.

## Integrity

SHA-256 checksums only. Signed provenance is deferred until a verifier consumer exists (see D-002); adding it later is a schema version bump, not a silent gate change.
