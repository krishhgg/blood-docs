# Blood Docs Verification Feature Map

This directory maps every user-facing feature in Blood Docs to concrete, repeatable end-to-end verification journeys driven through real compiled release binaries.

## Baseline preconditions

- Blood `0.0.23` toolchain available via `BLOOD_BIN` (defaults to `blood`; can point to a wrapper script when running in a container).
- Locked dependencies fetched (`${BLOOD_BIN} pkg fetch`).
- Isolated release binaries built with `RUN_ID=<id> .cursor/skills/verify-blood-docs/scripts/verify-blood-docs.sh launch`.
- Read-only health check passing (`RUN_ID=<id> .cursor/skills/verify-blood-docs/scripts/verify-blood-docs.sh doctor`).

## Driving conventions

- Run every journey through `.cursor/skills/verify-blood-docs/scripts/verify-blood-docs.sh drive [--expect-exit N] <label> -- <cmd...>`.
- Use distinct, descriptive `<label>` values per assertion so each step writes its own `.cmd`, `.stdout`, `.stderr`, `.exit`, and `.summary.txt` files under `/tmp/blood-docs-verify-evidence-$RUN_ID`.
- Execute all binaries inside `/tmp/blood-docs-verify-scratch-$RUN_ID` (handled automatically by `drive`) so the git worktree remains clean.
- Always run `cleanup` after verification and verify that `/tmp/blood-docs-verify-scratch-$RUN_ID` is removed while `/tmp/blood-docs-verify-evidence-$RUN_ID` survives intact.

## Proof and skip reporting

- Every verified feature must cite concrete evidence files in `/tmp/blood-docs-verify-evidence-$RUN_ID`, observed exit statuses, and key verified outputs (such as version banners, matching multi-worker checksums, and zero errors).
- If any feature or environment constraint cannot be executed (for example, platform-specific behavior), report it explicitly as skipped with the exact reason — never report an unrun journey as passed.

## Feature entry contract

Every feature file under `.cursor/skills/verify-blood-docs/features/` must follow this exact layout:

1. H1 title (`# <Feature Name>`) followed by a single concise paragraph describing the feature from a user's point of view.
2. Exactly these four H2 sections in order:
   - `## Sub-features`
   - `## How to get to it (user POV)`
   - `## Driving it with verify-blood-docs.sh`
   - `## Gotchas`

When a PR adds, changes, or removes a user-facing feature, update this index and the affected feature file in the same PR.

## Features

- [JSX Transformation](jsx.md) — JavaScript preservation, located errors, key and child evaluation order, wide sibling lists, React element props and server rendering.
- [CLI Basics](cli-basics.md) — `blood-docs` version banner, help output, and unknown command handling.
- [Benchmark CLI](benchmark-cli.md) — `bdocs-bench` default parser baseline and opt-in retained `MarkdownCompiler` benchmark, multi-worker checksum determinism, zero-warmup summary clarity, and strict argument bounds.
- [Markdown Extraction](markdown-extraction.md) — compiler API output, rendered link targets, route resolution, dependency completeness, page error and cache checks, compiler reuse, MDX candidate locations, opt-in component registry matching and fenced code inventories.
- [OpenAPI Model](openapi.md) — OpenAPI 3.0 and 3.1 in JSON and YAML, references across files, dependency lists, links that lead outside the folder, located diagnostics, two public descriptions and a load-time limit.
- [Standalone Markdown Page](build-page.md) — render the Quickstart, check offline navigation and verify safe file replacement and recovery.
- [Build A Site](build-site.md) — `blood-docs build` from a project folder to a finished site, exact output, refused folders and files, builds of only what changed, and repair after killed builds.
- [Preview A Site](preview.md) — `blood-docs preview` over real sockets: addresses, redirects, the 404 page, attempts to leave the folder, foreign host names, broken and slow requests, ports and Ctrl-C.
- [Syntax Highlighting](syntax-highlighting.md) — build-time token classes, titles, highlighted lines and line numbers, exact code text and zero JavaScript.
- [Site Builder](site.md) — page routes, prefixes, drafts, hidden pages, output collisions, sidebars, breadcrumbs, outlines, link checking, finished pages that work without JavaScript, and a checked 10,000-page benchmark.
- [Dependency Graph](dependency-graph.md) — which pages to compile, render, reuse and delete after a change, broken links, import cycles, output collisions, saved state and a 10,000-page planning benchmark.
- [JavaScript Parser](javascript-parser.md) — syntax trees with exact ranges for JavaScript and JSX, located errors, limits, and comparisons with Acorn, TypeScript and Test262.
- [Full-Text Search](search.md) — ranked sections for exact, partial, misspelled and scoped queries, saved files, and build, update, query and download measurements.
