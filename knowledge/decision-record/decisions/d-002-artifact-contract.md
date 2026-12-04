---
type: Decision
title: "D-002 — Namespace, integrity, CLI and determinism contract"
description: "Client extensions use io.github.magitech-ai.*, releases use SHA-256 checksums, uvx magi-artifacts is the primary installer, and releases are byte-identical. Use when choosing a namespace, integrity mechanism, installer or release implementation."
tags: [decision, d-002, namespace, integrity, installer, determinism]
generated: { by: "open-code/agent", at: "2026-12-04T00:00:00Z" }
sources:
  - id: issue-177
    resource: "https://github.com/magitech-ai/agents-home/issues/177"
    title: "Handoff brief — public artifact release repo + agent-home template"
x-magi-decision-id: "D-002"
x-magi-decision-status: "Accepted (2026-12-04)"
x-magi-date: "2026-12-04"
x-magi-revisit-when: "domain control is proven, a verifier consumer requires signed provenance, or an external installer changes the canonical plugin layout."
verified: []
---

**Status:** Accepted (2026-12-04).

Client-extension namespaces use `io.github.magitech-ai.*`. Public WHOIS for `magitech.ai` is privacy-redacted with no A record and `magitech.com` has a third-party 1995 registrant, so the GitHub org is the only domain we can demonstrate control over.

Release integrity is SHA-256 checksums over immutable tags. Signed provenance is deferred until a verifier consumer exists. `uvx magi-artifacts` (`validate`, `release`, `install`) is the primary installer for Magitech agents, while the standard plugin and skill layout keeps conformant clients such as `npx skills` compatible. The `npx skills` path was executed end-to-end; `agentplugins` compatibility follows from the canonical layout but no such CLI was available to verify. Releases are a pure planner plus a thin writer: no LLM, clock, environment state or network, so the same input produces byte-identical output. These four choices settle the open decisions in the handoff brief.[^issue-177]

**Why:** fail-closed choices keep the release path auditable without adding infrastructure that has no consumer today; external compatibility is preserved by using the canonical layouts.

**Revisit when:** domain control is proven, a verifier consumer requires signed provenance, or an external installer changes the canonical plugin layout.

[^issue-177]: Handoff brief, magitech-ai/agents-home#177
