# Blood Docs

Build a standalone HTML reading page from Markdown with a native command written in Blood (`0.0.23`). The page includes a heading index, light and dark styles and no JavaScript.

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

## Build a page

From the checkout root, render the [Quickstart](docs/quickstart.md) with the release binary you just built.

```sh
mkdir -p dist
./blood-docs build --page docs/quickstart.md --out dist/quickstart.html
```

Open `dist/quickstart.html` directly. This guide works offline and walks through editing a second page and recovering from a failed build.

- Give `build` one UTF-8 `.md` file and one `.html` destination. Both paths may be relative or absolute. Paths must be valid UTF-8. Prefix names beginning with a dash with `./`. The output directory must already exist.
- Raw HTML is escaped. Warnings go to stderr. Links and images keep their compiled URLs, so relative references resolve from the output location. Supply your own assets. External resources may require a network connection.
- The default limits include 4 MiB of input, 8 MiB for the complete HTML document, 2,048 headings and 8,192 links. Drafts, compilation errors and incomplete link inventories prevent publication. Exit status is `0` on success, `1` on a build failure and `2` for invalid arguments.
- Use stable directories you control. The OS follows symlinked parent directories. Final symlinks, non-regular files and output aliases of the input are rejected. The CLI stages a sibling and renames it over the destination after validation. New files request mode `0600`. Replacements keep only the previous owner read/write bits. The umask can restrict both further. Check permissions before sharing.
- On ordinary local filesystems readers see either the old file or the complete replacement. This assumes no concurrent path changes. Rename does not guarantee power-loss durability. A second filesystem error during cleanup may leave a temporary file.

## Workspace layout

- `pkg/core`: Shared metadata, configuration, and domain types.
- `pkg/compiler` compiles Markdown and extracts headings, links and dependencies.
- `pkg/js` parses JavaScript, JSX and TypeScript types into a syntax tree with exact source ranges.
- `pkg/cli` provides the pure page renderer and the `blood-docs` command.

## License

MIT. See [LICENSE](LICENSE).
