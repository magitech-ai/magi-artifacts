---
type: Artifact
title: "magi-core"
description: "Core Agent Plugin published from plugins/magi-core at version 0.1.0; installers and the release planner read this concept as the source of truth."
tags: [artifact, plugin, agents-home]
generated: { by: "open-code/agent", at: "2026-12-04T00:00:00Z" }
sources:
  - id: issue-177
    resource: "https://github.com/magitech-ai/agents-home/issues/177"
    title: "Handoff brief — public artifact release repo + agent-home template"
x-magi-artifact-id: "magi-core"
x-magi-kind: "plugin"
x-magi-version: "0.1.0"
x-magi-source: "plugins/magi-core"
x-magi-generate-extension: "true"
x-magi-extension-namespace: "io.github.magitech-ai"
x-magi-install-target: "plugins"
verified: []
---

`magi-core` is the first public Agent Plugin. It is hand-maintained in `plugins/magi-core/` with a canonical `plugin.json` and `skills/`; the release planner copies it into a release tree and generates the client-extension directory and adapter index from this concept.[^issue-177] The version is declared here, not in the plugin manifest, so promotion is a single edit to this catalog.

[^issue-177]: Handoff brief, magitech-ai/agents-home#177
