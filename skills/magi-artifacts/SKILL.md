---
name: magi-artifacts
description: "Validate, release, or install public Magitech artifacts from the magi-artifacts repository. Use when asked to promote an agents-home artifact to public, check that a release is deterministic and fail-closed, regenerate the OKF catalog extension, or install published plugins and skills into a target agents-home."
license: Apache-2.0
metadata:
  version: "0.1.0"
  publisher: magitech
---

# Magi Artifacts

The public artifact contract lives in `magitech-ai/magi-artifacts`. `magitech-ai/agents-home` is the POC where work proves out first. Promotion is one-directional.

## Rules

1. Treat `knowledge/catalog/` as the only hand-maintained source of release truth. Never edit `generated/` or a release tree.
2. Never promote a skill or plugin that has not been validated in agents-home. Record the promotion in `docs/adr/` only when the contract changes; ordinary promotions are catalog edits plus `log.md`.
3. Release output must be byte-identical for the same input. If a plan changes without a catalog or source change, stop and fix the planner.
4. Never lower a gate to make validation pass. Fix the cause.
5. `.env` files are never staged; the env gate fails closed.

## Commands

```bash
uvx magi-artifacts validate                       # schemas, OKF, generated freshness, gates
uvx magi-artifacts release --out dist/            # deterministic plan + write
uvx magi-artifacts install --from dist/ --target DIR
uv run python scripts/check_generated_fresh.py
```

## Promotion checklist

1. Prove the artifact out in `agents-home`.
2. Add or update one concept in `knowledge/catalog/artifacts/`, including `x-magi-artifact-id`, `x-magi-kind`, `x-magi-version`, `x-magi-source`.
3. Run `release`; review the generated extension and adapter diff.
4. Run `validate` and the full gate; confirm byte-identical regeneration.
5. Tag immutably and publish `checksums.txt`.
