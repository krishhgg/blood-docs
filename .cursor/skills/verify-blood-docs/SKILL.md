---
name: verify-blood-docs
description: End-to-end verification workflow for Blood Docs (`blood-docs` CLI, `bdocs-bench` benchmark, and compiler APIs). Use before marking PRs ready or whenever adding, changing, or removing user-facing CLI, benchmark, or compiler behavior to build isolated release binaries, run read-only health checks, drive mapped user journeys, capture proof artifacts, and clean up safely.
---

# Verify Blood Docs

This skill verifies real compiled release binaries of Blood Docs (`blood-docs`, `bdocs-bench` and compiler API fixtures) from an isolated per-run temporary directory, captures reproducible proof artifacts outside the scratch directory, and cleans up scratch binaries without touching evidence or repository files.

See [features/README.md](features/README.md) for the complete user-facing feature map.

## Launch

Choose a unique `RUN_ID` (alphanumeric, `.`, `_`, `-`) and build release binaries for both entry points (`bdocs.cli.main` and `bdocs.bench.main`) into `/tmp/blood-docs-verify-scratch-$RUN_ID/bin`:

```sh
export RUN_ID="pr-$(date +%Y%m%d-%H%M%S)"
export BLOOD_BIN="${BLOOD_BIN:-blood}"
.cursor/skills/verify-blood-docs/scripts/verify-blood-docs.sh launch
```

- Uses `BLOOD_BIN` (defaults to `blood`), working portably across native macOS/Linux toolchains and containerized wrapper scripts.
- Stages release binaries transiently and moves them immediately into `/tmp/blood-docs-verify-scratch-$RUN_ID/bin`, leaving the git working tree clean even if a build fails (via top-level `EXIT` trap cleanup).
- Creates the separate evidence directory `/tmp/blood-docs-verify-evidence-$RUN_ID`.

## Doctor

Run a strictly read-only health check before driving user journeys:

```sh
.cursor/skills/verify-blood-docs/scripts/verify-blood-docs.sh doctor
```

Verifies:
1. `/tmp/blood-docs-verify-scratch-$RUN_ID/bin/blood-docs` and `/tmp/blood-docs-verify-scratch-$RUN_ID/bin/bdocs-bench` exist and are executable.
2. `blood-docs --version` exits `0` and matches `^blood-docs [0-9]+\.[0-9]+\.[0-9]+`.
3. `blood-docs --help` exits `0` and prints `Usage: blood-docs`.
4. `bdocs-bench --help` exits `0` and prints `Usage: bdocs-bench`.
5. Both binaries execute cleanly from the isolated scratch directory `/tmp/blood-docs-verify-scratch-$RUN_ID`.

## Drive

Drive mapped journeys from [features/README.md](features/README.md) using the `drive` subcommand:

```sh
.cursor/skills/verify-blood-docs/scripts/verify-blood-docs.sh drive <label> -- <command...>
.cursor/skills/verify-blood-docs/scripts/verify-blood-docs.sh drive --expect-exit <code> <label> -- <command...>
```

- Prepends `/tmp/blood-docs-verify-scratch-$RUN_ID/bin` to `PATH` and exports `BDOCS_BIN` and `BDOCS_BENCH_BIN`, so commands can invoke `blood-docs` and `bdocs-bench` directly.
- Executes inside `/tmp/blood-docs-verify-scratch-$RUN_ID` so the repository working tree is never polluted.
- Fails immediately if the observed exit code does not match the expected exit code (default `0`).

Feature journeys currently mapped:
- [features/jsx.md](features/jsx.md) — release JSX transformation and execution with Node and React.
- [features/cli-basics.md](features/cli-basics.md)
- [features/benchmark-cli.md](features/benchmark-cli.md)
- [features/markdown-extraction.md](features/markdown-extraction.md) — release fixture for Markdown extraction, page error and cache checks, MDX candidate locations, opt-in component registry matching and fenced code inventories.
- [features/dependency-graph.md](features/dependency-graph.md) — release benchmark that checks build plans for a 10,000-page site.
- [features/javascript-parser.md](features/javascript-parser.md) — release driver compared with Acorn, TypeScript and Test262, random programs and hostile input.
- [features/build-page.md](features/build-page.md) — publish the Quickstart, inspect the standalone page and recover from failed builds.
- [features/build-site.md](features/build-site.md) — build a project folder with the release binary, compare every byte, and kill builds at random moments.
- [features/watch.md](features/watch.md) — release driver for the loop that notices changes and starts updates, on a real file system.
- [features/search.md](features/search.md) — judge search ranking with `bdocs-search`, check saved files and measure speed and first-query downloads.
- [features/syntax-highlighting.md](features/syntax-highlighting.md) — release fixture for highlighted code blocks across languages, fence styles and HTML payloads.
- [features/site.md](features/site.md) — release driver that builds a fixture site and checks its routes, collisions, navigation and links, then a browser check with JavaScript off and a 10,000-page benchmark that checks its own output.
- [features/openapi.md](features/openapi.md) — release driver for the OpenAPI model over fixtures, split files, links and two public API descriptions.

## Evidence

Every `drive` call writes self-contained proof files to `/tmp/blood-docs-verify-evidence-$RUN_ID`:

- `<label>.cmd` — exact command executed
- `<label>.stdout` — captured standard output
- `<label>.stderr` — captured standard error
- `<label>.exit` — observed numeric exit status
- `<label>.summary.txt` — combined timestamped record of command, expected vs observed exit code, stdout, and stderr

Proof standards:
- Always run real compiled release binaries built from the current tree — never mock CLI dispatch or substitute unit tests for end-to-end binary evidence.
- Capture both the action (`<label>.cmd`) and the resulting state (`<label>.exit`, `<label>.stdout`, `<label>.stderr`).
- Verify real side effects and invariants (e.g., identical checksums across `--workers 1` and `--workers 4`, clean exit status `2` on invalid/out-of-bounds arguments, zero errors).
- For `bdocs-bench`, verify the default parser checksum separately from `--compiler`. Compare every compiler pass across worker counts and warmup settings, and retain individual elapsed times, byte counts, errors, checksum, and process peak RSS with the command.
- Never weaken assertions, bounds, or journey steps to make verification pass. If a step fails, determine whether the application or the skill drifted and fix the root cause.

## Cleanup

Remove the isolated scratch directory and compiled binaries while strictly preserving the evidence directory:

```sh
.cursor/skills/verify-blood-docs/scripts/verify-blood-docs.sh cleanup
```

- Deletes `/tmp/blood-docs-verify-scratch-$RUN_ID` only (strictly disjoint prefix from `/tmp/blood-docs-verify-evidence-$RUN_ID` for all valid `RUN_ID` values).
- Preserves `/tmp/blood-docs-verify-evidence-$RUN_ID` intact for inspection and reporting.
- Never kills unrelated processes by name.

## Helpers

All lifecycle operations go through the single portable helper script:

- [scripts/verify-blood-docs.sh](scripts/verify-blood-docs.sh)
  - `verify-blood-docs.sh launch` — build release binaries into `/tmp/blood-docs-verify-scratch-$RUN_ID/bin`
  - `verify-blood-docs.sh doctor` — read-only binary & banner health check
  - `verify-blood-docs.sh drive [--expect-exit N] <label> -- <cmd...>` — run isolated command and persist evidence in `/tmp/blood-docs-verify-evidence-$RUN_ID`
  - `verify-blood-docs.sh stage <dir>` — copy every member of `workspace.blood` into an existing directory, with only the manifest for `pkg/bench` so a journey can add its own entry point
  - `verify-blood-docs.sh cleanup` — delete `/tmp/blood-docs-verify-scratch-$RUN_ID` while keeping `/tmp/blood-docs-verify-evidence-$RUN_ID`

Environment variables:
- `RUN_ID` — per-run isolation suffix (default: `default`, restricted to `[A-Za-z0-9._-]`)
- `BLOOD_BIN` — Blood toolchain executable or wrapper script (default: `blood`)
