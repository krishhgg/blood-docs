# Contributor and agent instructions

Blood Docs is a Blood `0.0.23` workspace.

## Core commands

```sh
blood test
blood check
blood lint
blood build bdocs.cli.main -o ./blood-docs --release
```

## Pull request rules

- Keep `main` clean. Land all CI, feature, verification, benchmark, and documentation work in small, independently verifiable pull requests.
- Run `blood check`, `blood lint`, and `blood test` on every PR before marking it ready.
- Prove user-visible changes with real commands, binaries, and fixtures. Do not weaken tests, assertions, or formal properties to make a check pass.
- Do not commit secrets, credentials, `.env` files, build caches, or local paths.

## Verification skills

Project-local verification skills live under `.cursor/skills/` once added:

- End-to-end verification skill: `.cursor/skills/verify-blood-docs/SKILL.md` and its feature map under `.cursor/skills/verify-blood-docs/features/`.
- Formal verification skill: `.cursor/skills/verify-blood-docs-formal/SKILL.md` covering Markdown compiler rollback and reuse, with future checks for incremental build cache coherence, dependency invalidation, and live-reload coalescing invariants.

Upkeep rules:

- When a PR adds, changes, or removes a user-facing feature, update `.cursor/skills/verify-blood-docs/` and its feature map in the same PR.
- When a PR touches formally verified modules, rerun the formal verification skill, confirm it still catches broken variants, and advance its sync commit only after re-verifying against the updated code.
- When a verification step fails, determine whether the app or the skill drifted, and fix the root cause.
