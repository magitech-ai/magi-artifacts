# Magi Artifacts

## Language

**Artifact**: A public, versioned unit published from this repository — an Agent Plugin package, a skill, an OKF bundle, or a template skeleton.
_Avoid_: package, deliverable, asset.

**Catalog**: The standalone OKF v0.3 bundle at `knowledge/catalog/` describing every public artifact and the release metadata the planner needs. It is the only hand-maintained source of release truth.
_Avoid_: inventory, registry, manifest (the generated `generated/index.json` is the manifest).

**Release plan**: The immutable, pure result of reading the catalog plus the canonical plugin sources. It contains exact paths and file contents, never timestamps or environment state.
_Avoid_: build script, pipeline run.

**Planner**: The deterministic function `catalog + plugin sources + version -> release plan`. It has no side effects and no LLM.
_Avoid_: generator, builder.

**Writer**: The thin layer that materializes a release plan on disk. It makes no decisions.
_Avoid_: planner, orchestrator.

**Client extension**: A generated directory inside a plugin package named with a reverse-domain namespace (`io.github.magitech-ai/`). It carries generated catalog knowledge; other clients ignore it.
_Avoid_: plugin component, adapter.

**Adapter**: A generated index consumed by an external installer path, such as `npx skills` or `agentplugins`, so the published layout is discoverable without special casing.
_Avoid_: shim, bridge.

**Promotion**: The one-directional path `agents-home -> classified public -> this repo -> installed consumers`. Nothing flows back from a consuming repo into the catalog without a new promotion.
_Avoid_: sync, mirror.

**Template surface**: The files a new agents-home checkout gets from this repository — `AGENTS.md`, `skills/`, `knowledge/`, `docs/`, `docs/adr/` and the gate scripts.
_Avoid_: scaffold, boilerplate.

**Gate**: A deterministic check that fails closed. Gates are named by the law they enforce and are run in CI.
_Avoid_: lint, test (a gate may call tests; it is not one).
