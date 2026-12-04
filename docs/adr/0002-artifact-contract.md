# D-002 — Namespace, integrity, CLI and determinism contract

**Status:** Accepted (2026-12-04); resolves the remaining three open decisions in `magitech-ai/agents-home#177`.

Client-extension namespaces use `io.github.magitech-ai.*`. Public WHOIS for `magitech.ai` is privacy-redacted with no A record and `magitech.com` has a third-party 1995 registrant, so neither domain is verifiably controlled by us; the GitHub org is. If control of `magitech.ai` is later demonstrated, a superseding ADR may move the namespace to `ai.magitech.*`.

Release integrity is SHA-256 checksums over immutable tags. Signed provenance is deferred: there is no verifier consumer today, so adding signing infrastructure now would be dead weight. A future verifier (for example the harness native-citizen work) can introduce attestation as a schema version bump.

`uvx magi-artifacts` is the primary installer for Magitech agents (`validate`, `release`, `install`). The published layout remains standard Agent Plugins and Agent Skills, so conformant clients such as `npx skills` work without adaptation. The `npx skills` path was executed end-to-end; `agentplugins` compatibility follows from the canonical layout but no such CLI was available to verify.

Releases are produced by a pure planner plus a thin writer. That means no LLM, no clock, no environment state and no network in the release path; the same catalog and plugin sources must produce byte-identical output, verified by regenerating and diffing committed files in CI.

**Why:** these are the four decisions the handoff brief required to be settled before implementation. Fail-closed choices (verifiable namespace, checksums, deterministic output) keep the release path auditable while external compatibility stays intact.

**Revisit when:** domain control is proven, a verifier consumer requires signed provenance, or an external installer changes the canonical plugin layout.
