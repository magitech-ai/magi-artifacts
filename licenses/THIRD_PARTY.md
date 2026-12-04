# Third-party components

Vendored so CI can validate artifacts offline and fail-closed. Do not edit these files; update them by re-copying from the upstream source and recording the new revision.

| File | Upstream | License | Retrieved |
|---|---|---|---|
| `scripts/vendor/okf_validate.py` | `open-knowledge-format/okf-generate` validator (`scripts/validate.py`), distributed with the `okf-generate` skill | Apache-2.0 | 2026-12-04 |
| `scripts/vendor/validate_skill.py` | `agent-skills-spec` skill (`scripts/validate_skill.py`), implementing agentskills.io and `.agents` rules | See upstream skill | 2026-12-04 |
| `schemas/plugin.schema.json` | [Agent Plugins 1.0.0 canonical manifest schema](https://agent-plugins.org/schemas/1.0.0/plugin.schema.json) | Specification artifact (canonical contract) | 2026-12-04 |

The canonical plugin schema is authoritative for `plugin.json`; the specification text governs where it conflicts with the schema.
