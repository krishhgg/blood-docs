# Blood Docs

A native documentation framework written in Blood (`0.0.23`). Keep your Markdown, MDX, React components, and OpenAPI specifications, and compile static documentation sites without a JavaScript build chain.

## Goals

- Compile 10,000 representative documentation pages in under 500 ms with incremental rebuilds under 50 ms.
- Emit static HTML with zero client-side JavaScript on ordinary reading pages, while loading interactive React islands and an OpenAPI playground only on pages that use them.
- Ship built-in compile-time syntax highlighting, LaTeX math, Mermaid diagrams, typo-tolerant full-text search, local semantic search, broken-link checking, versioning, i18n, SEO/RSS/changelog output, `llms.txt`, an MCP documentation server, and framework migrators in a single binary.

## Prerequisites

Install Blood `0.0.23` (requires Clang 16+ on Linux or Xcode Command Line Tools on macOS):

```sh
curl -fsSLO https://github.com/anomalyco/blood/raw/v0.0.23/tools/install/install.sh && sh install.sh --version 0.0.23
export PATH="$HOME/.blood/bin:$PATH"
blood --version
```

## Build and test

```sh
blood pkg fetch
blood check
blood lint
blood test
blood build bdocs.cli.main -o ./blood-docs --release
./blood-docs --help
```

## Workspace layout

- `pkg/core`: Shared metadata, configuration, and domain types.
- `pkg/cli`: Command-line entry point (`blood-docs`).

## License

MIT. See [LICENSE](LICENSE).
