---
name: artifact-promotion
description: "Promote an artifact from the agents-home POC into the public magi-artifacts catalog. Use when asked to publish a skill, plugin or knowledge bundle for external users or for the harness native-citizen surface."
license: Apache-2.0
---

# Artifact promotion

Promotion is one-directional: `agents-home` → classified public → `magi-artifacts` → installed consumers. Never copy a generated artifact back into a hand-maintained source.

## Steps

1. Prove the artifact out in `agents-home`; record the evidence in the issue that requested it.
2. Classify it as public. Artifacts that reference private systems, credentials or unreleased APIs stay in the POC.
3. Add or update exactly one concept in `knowledge/catalog/artifacts/`. Set `x-magi-artifact-id`, `x-magi-kind`, `x-magi-version` and `x-magi-source`; add a `log.md` entry.
4. Run `uvx magi-artifacts release --out dist/` and review the generated plugin extension and adapter diff.
5. Run `uvx magi-artifacts validate` and `uv run python scripts/check_generated_fresh.py`. Both must pass with no gate changes.
6. Tag immutably and attach `checksums.txt`.

## Failure modes

- A catalog change with no generated diff means the source path is wrong.
- A generated diff with no catalog change means the planner is nondeterministic; stop and fix it.
- Validation never passes by weakening a gate.
