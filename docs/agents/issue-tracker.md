# Issue tracker

This repository uses GitHub Issues (`magitech-ai/magi-artifacts`) via the `gh` CLI. Infer the repo from `git remote -v` when working from a checkout; file issues only into a repository you own or are authorized to write.

```bash
gh issue create --title "..." --body "..."
gh issue view <n>
gh issue list --state open
gh issue comment <n> --body "..."
gh issue edit <n> --add-label "ready-for-agent"
gh issue close <n>
```

Check the target first with `gh repo view --json nameWithOwner`. Use sub-issues and `blocked by` links for multi-step work; do not duplicate a plan in prose when the tracker can carry it.

## Pull requests as a triage surface

**PRs as a request surface: no.** _(Set to `yes` if this repo starts accepting work requests as PRs; `/triage` reads this flag.)_

## Domain-doc handoff

When an issue is ready for an agent, the agent reads `GLOSSARY.md`, `docs/adr/` and the `knowledge/decision-record/` bundle before acting, so issue language stays aligned with the domain model.
