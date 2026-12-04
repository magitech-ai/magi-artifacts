# Architecture decisions

Decisions are append-only: one file per decision, named `00NN-<slug>.md`, titled `# D-0NN — Title`. A superseding ADR names the one it replaces; the old file is never rewritten. Each decision is mirrored as a concept in `knowledge/decision-record/decisions/`, checked by `scripts/check_decision_drift.py`.

## Index

- [0001-public-artifact-repo.md](0001-public-artifact-repo.md) — One public artifact repository, with template mode
- [0002-artifact-contract.md](0002-artifact-contract.md) — Namespace, integrity, CLI and determinism contract
