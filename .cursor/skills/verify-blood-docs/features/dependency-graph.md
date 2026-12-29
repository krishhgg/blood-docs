# Dependency Graph

`bdocs.graph` tells a build which pages to compile, which outputs to write, reuse or delete after files change. A build that reuses outputs must leave the same files as a clean build. The `blood-docs` CLI uses it for every build of a folder.

## Sub-features

- 256-bit BLAKE3 `Digest` from bytes or text, with ordered combining and hex output.
- Keys that cover a page's source, compile options, configuration, compiler version, plugins and every direct and indirect dependency.
- Recompiles for a changed shared file at any depth, and for a missing import that appears later.
- Renders again for link targets or headings that appear, change or vanish on another page, and a list of every broken link in each build.
- One rendered page for a text edit. Every page for a change to a title, output path, order, draft or hidden flag that alters navigation.
- Deletion of the old output after a delete, rename or slug change. If two pages claim one output, the first path wins and the other is reported.
- Import cycles that finish and are reported.
- Pages with errors or incomplete facts are compiled every time. Pages with errors have no output.
- A saved state that a later process can continue from, including after a build that stopped partway.

## How to get to it (user POV)

Add `bdocs.graph` as a dependency. It has `caps: []` and never opens a file. One build is:

1. Create a `Graph` with a `BuildEnv`, or load one with `Graph.restore`.
2. Report changed files with `set_page`, `set_shared` and `remove`. Reporting an unchanged file does nothing, so a full scan is fine.
3. Compile the pages from `plan_compile`, and pass each result to `record` with the plan's `revision`.
4. If you plan the site yourself, pass a digest of what pages show about each other to `set_site`. A change to it renders every page and compiles none. Call `plan_render`. If it fails with `NeedsCompile`, go back to step 3. That happens when a file changed during the build, and can happen after `Graph.restore`.
5. Save a snapshot. Then apply `delete` and write `render`. If `navigation_changed` is set, write any file that shows the whole navigation, such as a sitemap.
6. Call `commit` with that latest plan once everything is on disk, and save a snapshot again.

From a `CompiledPage`, fill `PageFacts` like this:

| `PageFacts` | Source |
| --- | --- |
| `output` | `route.to_output_rel_path(clean_urls)` |
| `links` | links whose `kind` is `InternalPage`, with their `resolved_route` through the same function and their `anchor`. A link such as `#setup` uses the page's own `output`. |
| `anchors` | `headings[].id` |
| `deps` | `dependencies[].path`, which includes images and other assets |
| `has_errors`, `is_cacheable` | the methods with those names |
| `nav_extra` | a digest of other fields that navigation shows, such as `sidebar_label` and `badge` |

`Graph.snapshot` returns plain data. Its documentation describes how to encode it. With the two saves above, a crash cannot leave a stale file: until `commit`, every output being written or deleted counts as unknown. The CLI saves once, after `commit`, because it also keeps a digest of each output and only reuses a file that still has it.

## Driving it with verify-blood-docs.sh

After launch and doctor, run this from the repository root. It builds a release benchmark in a disposable workspace copy.

```sh
(
set -eu
SCRIPT=.cursor/skills/verify-blood-docs/scripts/verify-blood-docs.sh
BIN="/tmp/blood-docs-verify-scratch-${RUN_ID}/bin"
EV="/tmp/blood-docs-verify-evidence-${RUN_ID}"
stage=$(mktemp -d "$PWD/.verify-stage.XXXXXX")
trap 'rm -rf -- "$stage"' EXIT
"$SCRIPT" stage "$stage"
cp .cursor/skills/verify-blood-docs/fixtures/graph_bench.blood "$stage/pkg/bench/src/"
python3 - "$stage/pkg/bench/package.blood" <<'PY'
import pathlib, sys
manifest = pathlib.Path(sys.argv[1])
text = manifest.read_text()
dep = '        Dep { name: "bdocs.graph", source: .Path { path: "../graph" }, caps: [] }\n'
assert text.count("    deps: [\n") == 1
manifest.write_text(text.replace("    deps: [\n", "    deps: [\n" + dep))
PY
(cd "$stage" && "${BLOOD_BIN:-blood}" build bdocs.bench.main --release -o ./graph-bench)
mv "$stage/graph-bench" "$BIN/"
"$SCRIPT" drive dependency-graph -- graph-bench
grep -Fxq 'plans_correct: true' "$EV/dependency-graph.stdout"
cat "$EV/dependency-graph.stdout"
)
```

The site has 10,000 pages, 501 shared files with imports 10 levels deep, and 80,000 links between pages. The limits are 30 ms median for a full build, 5 ms p95 for one page and 10 ms p95 for a shared file with 100 users. Each prints as `met` or `MISSED`.

Run `blood test pkg/graph` for the other sub-features. The property test builds 1,500 random edit sequences and compares each build with a clean one. To check every state of a small site, run the [formal check](../../verify-blood-docs-formal/SKILL.md).

## Gotchas

- A `RenderJob.key` is `Digest.none()` when the page's facts may be incomplete. Such a page is written in every build. Never treat two of these keys as equal content.
- `plans_correct` compares the exact number of pages compiled, rendered and reused. A missed time limit does not fail the run, because a busy machine can cause it. Record the load and run it again.
- The times cover graph calls only. Reading and hashing files, compiling, rendering and writing are extra.
- `shared_file_100_users` includes recording all 100 pages again.
- A page's output path is its identity as a link target. Compute both sides of a link with the same function.
- Drafts and pages with errors have no output, so links to them are reported as broken.
- The configuration digest must cover themes and templates. The graph cannot see a change that is not in a digest.
- The graph finds two pages with the same output, but not a file where another page needs a directory. Use `bdocs.core.detect_output_path_collisions` for that.
