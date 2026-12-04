# D-001 — One public artifact repository, with template mode

**Status:** Accepted (2026-12-04); resolves the repo-name decision in `magitech-ai/agents-home#177`.

There is one public repository, `magitech-ai/magi-artifacts`, marked as a GitHub Template Repository. Template mode is a property of that repository, not a second repository. It holds the canonical public artifacts: Agent Plugin packages, a standalone OKF v0.3 catalog, and the agent-home template surface (`AGENTS.md`, `skills/`, `knowledge/`, `docs/`, gate scripts). It is distinct from the live POC (`agents-home`) and from `adr-cli`.

Promotion is one-directional. Work proves out in `agents-home`, is classified public, is promoted here, and is installed back into `agents-home`, `magitech-harness` and external users. Nothing is promoted by copying a generated artifact back into a hand-maintained source file.

**Why:** three consumers justify a production release layer — `agents-home` installing updated artifacts, the harness treating the agent-home pattern as a first-class native citizen (its machine-readable surfaces are an API), and external users. One repo gives all three a single source of truth and one set of gates; a separate template repo would duplicate the catalog and drift.

**Revisit when:** a consumer needs a release cadence or access policy fundamentally incompatible with the template surface, or the org splits public artifacts by ownership with a naming scheme that makes one repo unmaintainable.
