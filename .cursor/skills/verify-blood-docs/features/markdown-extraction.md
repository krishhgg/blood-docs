# Markdown Extraction

Use the Blood compiler API to build navigation, index readable text and track local assets. The `blood-docs` CLI does not expose these outputs. The `bdocs-bench --compiler` mode checksums the full page, while this fixture inspects individual fields.

## Sub-features

- Nested table of contents and normalized search text.
- Document routes and deduplicated asset dependencies for encoded URLs.
- Link truncation with suppressed warnings and reuse of the compiler.

## How to get to it (user POV)

Call `bdocs.compiler.MarkdownCompiler.new()` and pass a site-relative source path, Markdown and compile options to `compile_page`. Inspect the returned `CompiledPage`.

## Driving it with verify-blood-docs.sh

After launch and doctor, run this block from the repository root. It builds a separate entry point in a disposable workspace copy. The benchmark package already declares the compiler dependency.

```sh
(
set -eu
SCRIPT=.cursor/skills/verify-blood-docs/scripts/verify-blood-docs.sh
BIN="/tmp/blood-docs-verify-scratch-${RUN_ID}/bin"
EV="/tmp/blood-docs-verify-evidence-${RUN_ID}"
stage=$(mktemp -d "$PWD/.verify-stage.XXXXXX")
trap 'rm -rf -- "$stage"' EXIT
mkdir -p "$stage/pkg/bench/src"
cp workspace.blood package.lock "$stage/"
cp -R pkg/core pkg/compiler pkg/cli "$stage/pkg/"
cp pkg/bench/package.blood "$stage/pkg/bench/"
cat > "$stage/pkg/bench/src/verify_markdown.blood" <<'BLOOD'
namespace bdocs.bench

pub fn main() -> u8 {
    let worker = bdocs.compiler.MarkdownCompiler.new()
    let path = "docs/sub/index.md"
    let doc = "## Guide\n\n### Setup\n\n[Next](next%2Emd#top)  [PDF](book.p%64f) ![cover](book.pdf)"
    let limited = worker.compile_page(path, doc, bdocs.compiler.CompileOptions {
        limits: bdocs.compiler.CompileLimits { max_links: 1u64, max_diagnostics: 0u64 },
    })
    if !limited.links_truncated || !limited.diagnostics.is_empty() || !limited.dependencies.is_empty()
        || limited.links.len() != 1u64 || !limited.html.contains("<img ") { return 1u8 }
    let page = worker.compile_page(path, doc, bdocs.compiler.CompileOptions.default())
    if page.links_truncated || !page.diagnostics.is_empty() || page.links.len() != 3u64 { return 2u8 }
    if page.toc.len() != 1u64 || page.toc[0u64].id != "guide"
        || page.toc[0u64].children.len() != 1u64 || page.toc[0u64].children[0u64].id != "setup"
        || page.plain_text != "Guide Setup Next PDF cover" { return 3u8 }
    let .Some(route) = page.links[0u64].resolved_route else { return 4u8 }
    if route.path != "/docs/sub/next" || page.links[0u64].anchor != .Some("top")
        || page.links[1u64].kind != .Asset || page.dependencies.len() != 1u64
        || page.dependencies[0u64].path != "docs/sub/book.pdf" { return 5u8 }
    provide { std.sys.SystemStdio } {
        let proof = "${page.plain_text} | ${route.path} | ${page.dependencies[0u64].path}\n"
        let result = try std.sys.Stdio.write_out(proof)
        if result is .Err(_) { return 6u8 }
    }
    0u8
}
BLOOD
(cd "$stage" && "${BLOOD_BIN:-blood}" build bdocs.bench.main --release -o ./verify-markdown)
mv "$stage/verify-markdown" "$BIN/"
"$SCRIPT" drive markdown-extraction -- verify-markdown
grep -Fxq 'Guide Setup Next PDF cover | /docs/sub/next | docs/sub/book.pdf' "$EV/markdown-extraction.stdout"
)
```

## Gotchas

- The fixture must exit zero. Its exit codes distinguish truncation (1), reuse (2), navigation or text (3), routes or assets (4–5) and output failure (6).
- Skip caching a page with `links_truncated` even when diagnostics are empty. Never publish or cache a page with an error diagnostic.
