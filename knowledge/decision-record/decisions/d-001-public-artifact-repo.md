---
type: Decision
title: "D-001 — One public artifact repository, with template mode"
description: "One public repo, magitech-ai/magi-artifacts, is the canonical store for public artifacts and a GitHub Template Repository; template mode is not a second repo. Use when deciding where a public artifact or a new agents-home checkout comes from."
tags: [decision, d-001, artifact-repo, template]
generated: { by: "open-code/agent", at: "2026-12-04T00:00:00Z" }
sources:
  - id: issue-177
    resource: "https://github.com/magitech-ai/agents-home/issues/177"
    title: "Handoff brief — public artifact release repo + agent-home template"
x-magi-decision-id: "D-001"
x-magi-decision-status: "Accepted (2026-12-04)"
x-magi-date: "2026-12-04"
x-magi-revisit-when: "a consumer needs an incompatible release cadence or access policy, or ownership splits make one repo unmaintainable."
verified: []
---

**Status:** Accepted (2026-12-04).

There is one public repository, `magitech-ai/magi-artifacts`, marked as a GitHub Template Repository. Template mode is a property of that repository, not a second repository. It holds the canonical public artifacts: Agent Plugin packages, a standalone OKF v0.3 catalog, and the agent-home template surface. It is distinct from the live POC (`agents-home`) and from `adr-cli`.

Promotion is one-directional: work proves out in `agents-home`, is classified public, is promoted here, and is installed back into consumers. A generated artifact is never copied back into a hand-maintained source file. The decision was specified in the handoff brief.[^issue-177]

**Why:** three consumers justify a production release layer — `agents-home` installing updated artifacts, the harness treating the agent-home pattern as native (its machine-readable surfaces are an API), and external users. One repo gives all three a single source of truth and one set of gates.

**Revisit when:** a consumer needs a release cadence or access policy fundamentally incompatible with the template surface, or a future ownership split makes one repo unmaintainable.

[^issue-177]: Handoff brief, magitech-ai/agents-home#177
