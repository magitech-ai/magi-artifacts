# Magi Artifacts

Canonical public Magitech artifacts. This repository holds the agents-home template surface, the standalone OKF catalog, deterministic release machinery, and the `magi-artifacts` installer. It is marked as a GitHub Template Repository: creating a new repository from it produces a working agents-home checkout with skills, knowledge bundles, docs and gates already in place.

`magitech-ai/agents-home` remains the live POC. Work proves out there, is classified as public, is promoted here, and is installed back from here. This repo is the source of truth for the public artifact contract; its own code and docs are still governed by the workspace laws below.

For humans, the single entry point is [`README.md`](README.md).

## Agent-facing knowledge

- `skills/` and `knowledge/` are surfaced through the harness catalogs. Consume them through those catalogs.
- `knowledge/catalog/` is the **single source of truth** for released artifacts. Plugin extensions and adapter/index files are generated from it and committed under `generated/`. Never hand-edit a generated file.
- `docs/` is human-facing source records and audit history, not steering. Do not read it in place of a skill or a bundle.

## Laws

- **No dead code.** Do not add a provider, adapter, tool, service, registry, extension point, connector or contributor unless it has a live consumer today or an executable probe that exercises the seam it exists for. "Someone might want it later" is not a consumer. Name the consumer and the probe in one sentence before implementing; if you cannot, do not implement it.
- **`.env` is ALWAYS git ignored, everywhere, all the time.** Every `.env` and `.env.*` file (except `.env.example`) must be covered by an ignore rule and never tracked. A careless `git add .` must never stage credentials. `scripts/check_env_ignored.py` enforces this in every CI run. A tracked `.env` is a defect: untrack it and rotate any credential that was ever pushed.
- **Run the setup skill first.** `setup-agents-home-skills` is the first thing that happens in a new agents-home checkout, before the other engineering skills are used. It scaffolds the issue tracker, triage labels and domain-doc layout those skills assume.
- **Ask Jev, not an LLM, for script-level semantic decisions.** When a script needs a judgment — gating a risky action, classifying, scoring, routing, verifying a claim — prefer the `askjev` CLI and its decision gate over an LLM call. Agents may force this seam through `mth-components`' `jev_service`.
- **No dead branches or worktrees.** When a PR merges, remove its worktree and delete its local and remote branch immediately. A merged branch or worktree is dead weight with the same cost profile as dead code.
- **Converge checkouts fail-closed.** Before resetting a dirty checkout to `origin/main`, prove it is safe: `HEAD` is an ancestor of `origin/main`; every untracked file is byte-identical to an upstream file or is classified as unique work; the diff and untracked files are backed up outside the repo. Only then reset, and verify zero dirty entries.
- **Sibling symlinks are live dependencies.** The `.worktrees/<dep>` symlinks resolve to main checkouts. A stale target produces phantom failures in every consumer that links it. Fix a stale target by converging the target checkout, never by editing the consumer.
- **Agents sign their work (attribution, not authentication).** The shared post-commit hook stamps commits as `agent:<session>` when the host exports a session identifier; human commits keep their identity. Write the host's session id to an untracked `.session` file in a new worktree so WIP ownership is discoverable.
- **Never lower a gate.** Do not weaken a coverage floor, lint selection, type strictness, warning filter or required check to make a red build pass. Fix the code or write the test. `scripts/check_coverage_gate.py` is the deterministic backstop; CI is the authority. If a gate genuinely must change, raise it deliberately with evidence and a superseding decision.
- **Factual claims resolve through the source hierarchy.** Execute code and runnable probes first; then official GitHub repositories, official documentation, other official sources, Magitech sources, self-authored sources, trusted third-party sources, untrusted third-party sources. Never assert a claim sourced below its available better source. A stale "last checked" date on a third-party claim is a staleness flag, not confirmation.
- **Test claims are counterfactually verified.** A test that pins a behavior must be shown to fail when that behavior is deliberately broken. For each new regression suite, run at least one mutation; distinct behaviors get their own mutation where practical. Build test-first (red-green) where practical.

## Agent skills

### Issue tracker

Issues live in this repo's GitHub Issues (`magitech-ai/magi-artifacts`), used via the `gh` CLI. See `docs/agents/issue-tracker.md`.

### Triage labels

The five canonical triage roles use their default label strings (`needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`). See `docs/agents/triage-labels.md`.

### Domain docs

Single-context layout: `GLOSSARY.md` at the repo root; decisions live in `docs/adr/` — one file per decision (`00NN-<slug>.md`), mirrored into the `knowledge/decision-record/` bundle. See `docs/agents/domain.md`.

## Working in this repo

- Start from an isolated git worktree at `../magi-artifacts.worktrees/<slug>` for edits and PRs. Remove it once the PR is pushed or merged; then delete the local and remote feature branch and verify none remain.
- Trace interfaces before changing them: the canonical catalog feeds the planner, the planner feeds the writer, and the writer's output is what the installer consumes. Verify each affected surface with its own check.
- `uv run magi-artifacts validate` is the fail-closed conformance check. `uv run python scripts/check_generated_fresh.py` proves the committed generated files are byte-identical to a fresh plan. Run both before pushing.
- Never bypass branch protection or PR requirements. CI is the authority; leave a merge to a human when any required check, review or head-SHA verification is uncertain.
- Preserve `.env`, `reminders.local.toml`, generated files and unrelated work.

Organization-wide defaults and contributor guidance live in [`../.github`](../.github/).
