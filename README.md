# Blood Docs

Turn a folder of Markdown into a documentation site with a native command written in Blood (`0.0.23`). Pages have a sidebar, an outline, light and dark styles and no JavaScript.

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

## Build a site

New here? [Build a site](docs/site-guide.md) goes from an empty folder to a finished site, and the [reference](docs/reference.md) lists every setting and frontmatter field.

```sh
./blood-docs build
```

This reads `docs/` and writes `dist/`. Give a project folder to build another one, and `--out` to write somewhere else: `./blood-docs build website --out public`. Links in a page to pages, headings and files of the site are checked, web addresses are not. Problems are printed as `file:line:column` with a code, and errors stop the build with exit status `1`.

- **Configuration.** `blood-docs.toml`, `blood-docs.json` or `docs.json` in the project folder, whichever is found first. Without one, every setting has its default. `src_dir` and `out_dir` are relative to the project folder, `--out` to the current one. A key that is unknown or has no effect yet gives a warning with its line.
- **Content.** `.md`, `.mdx` and `.markdown` files become pages, and every other file is copied. Names that start with a dot are skipped, except `.well-known` and `.nojekyll`, and so is `node_modules`. Symbolic links must stay inside the content folder and may not lead to skipped names. A page may have 4 MiB of Markdown and 8 MiB of HTML, and an asset 1 GiB.
- **Versions and languages.** With more than one, each page has a list of them in its header, or in the menu on a small screen. An entry leads to the same page there, which is the one with the same path below the version's and language's folders. Without one it leads to the start page and says so. A version's `banner` is shown on all of its pages, and `deprecated = true` shows a standard text when there is no banner. Either links to the same page in the default version.
- **Output folder.** It must be empty or come from an earlier build. The build lists its files in `.blood-docs-files` and stops if it finds a file that is not on the list or was edited since. It cannot be a symbolic link, hold the content folder, or sit inside it under a name that does not start with a dot. A path with `..` after a symbolic link is refused too.
- **Failed builds.** The new site is written to `.blood-docs-stage` in the output folder and switched in at the end, so an error leaves the old site as it was. A file of yours that appears or changes in the output folder during a build stops it. The message names the file and says where it is. If something cannot be put back, the message says so and the next build repairs it. After a killed build, just build again.
- **What is deleted.** Only files that the list names for exactly that path, after their contents were read again. Anything else in a `.blood-docs-stage` folder stays there with a warning, and the build goes on. That can be a file that a killed build left half written, when its source changed since. Delete it if it is not yours.
- **Limits of that protection.** On Linux, changes go through open folders, so a folder that becomes a link cannot lead them elsewhere. On macOS and Windows, or without `/proc`, a very short time is left between the check of a folder and its use. On disks without hard links, a file that appears at the path of a new page in that moment can be replaced, and so can the file list where the system cannot swap two files. Do not save files inside `.blood-docs-stage`: one that changes in the moment in which it is deleted is lost.
- **Folder names.** Folders whose names differ only in the case of the letters A to Z are refused, because macOS and Windows treat them as one. Names that differ in the case of other letters, or in how an accent is stored, are not noticed yet.
- **Search.** The build writes a search index to `assets/bdocs-search/`, without drafts and hidden pages. The pages have no search box yet. To leave the index out, set `enabled = false` under `[search]`.
- **Power loss.** Files are not synced to disk one by one. After a power loss some can be empty or cut short. Delete the output folder and build again.

Later builds compile and write only what changed. What they need to know is kept in `.blood-docs/cache` inside the project, or in `cache_dir`. The folder can be deleted at any time. The next build then compiles every page and reads every file in the output folder again. It ignores itself in Git. A cache folder that cannot be used, or that is a symbolic link, is never a reason to fail: the build prints a warning and does all the work. Files in it that are not from Blood Docs are never changed or deleted.

To find edits in the output folder without reading all of it, a build skips files whose size, times and file number are what they were when an earlier build read them. On Windows, and on disks that do not record when a file last changed, it reads every file. An edit that changes none of these goes unnoticed. It stays where it is, because a file is always read before it is replaced or removed. To check every file, delete `.blood-docs/cache` and build. The list of the build's own files is in the output folder, so this never changes which files are yours.

OpenAPI pages, feeds and sitemaps are not built yet. A configuration that names them gets a warning.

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
- `pkg/compiler` compiles Markdown, colours code and extracts headings, links and dependencies.
- `pkg/site` plans routes, navigation and links, and renders the pages of a site.
- `pkg/graph` works out what a change affects.
- `pkg/search` builds and queries the search index. `pkg/searchtool` measures it.
- `pkg/openapi` reads OpenAPI descriptions. The command does not use it yet.
- `pkg/js` parses JavaScript and JSX into a syntax tree with exact source ranges.
- `pkg/cli` provides the `blood-docs` command.
- `pkg/bench` provides `bdocs-bench`, which measures the compiler.

## License

MIT. See [LICENSE](LICENSE).

Some parts follow other projects or hold their data. See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
