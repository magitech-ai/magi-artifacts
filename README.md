# Magi Artifacts

Canonical public Magitech artifacts, published from one repository. This repo is a **GitHub Template Repository**: creating a new repository from it gives you a working agents-home checkout with skills, OKF knowledge bundles, docs, ADRs and fail-closed gates already in place. It is also the release source for public Agent Plugin packages, the standalone OKF catalog, and the `magi-artifacts` CLI.

There is no separate template repo. Template mode is a property of this repository.

## What lives here

| Path | Role |
|---|---|
| `AGENTS.md` | Agent-facing steering and workspace laws for a new agents-home |
| `skills/` | Canonical Agent Skills (discovered by `npx skills` and harness catalogs) |
| `knowledge/catalog/` | Standalone OKF v0.3 catalog — the single source of truth for releases |
| `knowledge/decision-record/` | OKF mirror of `docs/adr/` decisions |
| `plugins/` | Hand-maintained Agent Plugin packages (`plugin.json` + `skills/`) |
| `generated/` | Generated plugin extension, adapters and release index — never hand-edit |
| `src/magi_artifacts/` | Pure planner, thin writer, validators, installer, CLI |
| `scripts/` | Fail-closed gates and their probes |
| `docs/` | Human-facing source records and ADRs |

Promotion is one-directional: work proves out in `magitech-ai/agents-home`, is classified public, is promoted here, and is installed back into agents-home, the harness and external users.

## Use as a template

1. Click **Use this template** on GitHub (or `gh repo create <new> --template magitech-ai/magi-artifacts`).
2. Run the `setup-agents-home-skills` skill once; it adapts the issue tracker, triage labels and domain docs.
3. Replace the `## Other Repos` section and the sample artifact concepts with your own; keep the law names and the `docs/adr/` + OKF mirror convention.
4. Run `uv run magi-artifacts validate` and `uv run python scripts/check_all.py`.

## Install artifacts

For Magitech agents the primary installer is our CLI:

```bash
uvx magi-artifacts install --from dist/ --target /path/to/agents-home
```

It verifies the SHA-256 of every release file and rejects any file that has no checksum entry before copying anything. The published layout is also consumable by external installers unchanged:

```bash
npx skills add magitech-ai/magi-artifacts --skill magi-artifacts   # verified end-to-end
agentplugins install magitech-ai/magi-artifacts                    # expected by layout, not verified
```

`npx skills` was executed successfully against this repository. No `agentplugins` CLI was available locally, so that path is claimed only as canonical-layout compatibility, not as a verified install. Our CLI adds checksum verification and deterministic promotion on top of the same layout.

Install refuses to overwrite destination files whose contents differ from the release — including symlinks or directories where a file is expected — and checks every copy target before writing anything. It also rejects symlinked parent directories inside the target, so no file can be written outside it. Reinstalls of identical files remain idempotent. If the target also owns canonical sources, for example an agents-home that hosts `plugins/magi-core/plugin.json` for its own release planner, install into a dedicated subdirectory instead of the home root.

## CLI

```bash
uvx magi-artifacts validate                 # schemas, OKF, generated-file freshness
uvx magi-artifacts release --out dist/      # plan + write deterministic artifacts
uvx magi-artifacts install --from dist/ --target DIR
```

`validate` and the gate scripts fail closed. `release` is a pure planner plus a thin writer: the same catalog and plugin sources always produce byte-identical output. Integrity is SHA-256 checksums over immutable tags; signed provenance is deferred until there is a verifier consumer.

## Common commands

```bash
uv sync --frozen
uv run pytest -q
uv run ruff check . && uv run ruff format --check .
uv run python scripts/check_all.py
uv run magi-artifacts validate
uv run python scripts/check_generated_fresh.py
```

## Read next

- `AGENTS.md` — laws and repository conventions
- `GLOSSARY.md` — vocabulary
- `docs/adr/README.md` — decisions and their rationale
- `knowledge/catalog/index.md` — the artifact catalog
- `docs/RELEASING.md` — tagging, checksums and PyPI publishing
