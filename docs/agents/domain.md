# Domain docs

Single-context layout. An agent working in this repo reads, in order:

1. `GLOSSARY.md` at the repo root for vocabulary.
2. `docs/adr/` for decisions — one file per decision, `00NN-<slug>.md`.
3. `knowledge/decision-record/decisions/` for the OKF mirror, where `x-magi-decision-id` is stable.

In other repos, a missing file from this layout is normal: proceed silently rather than reporting an error.

Use the glossary terms in issues, PRs and code comments. When a new decision contradicts an existing ADR, flag it inline in the new ADR with `> _Contradicts D-00N ..._`; corrections are append-only through a superseding ADR, never a rewrite of the old file. `scripts/check_decision_drift.py` keeps the mirror honest.
