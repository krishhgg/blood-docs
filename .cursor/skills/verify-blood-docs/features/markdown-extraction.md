# Markdown Extraction

Use the Blood compiler API to build navigation, index readable text and track local assets. `blood-docs build` uses them for the sidebar, the search index and its link checks, but does not print them. The `bdocs-bench --compiler` mode checksums the full page, while this fixture inspects individual fields.

## Sub-features

- Nested table of contents and normalized search text.
- Document routes and deduplicated asset dependencies for encoded URLs.
- HTTP and HTTPS destinations without `//` stay external. Embedded NULs become U+FFFD in both rendered URLs and asset metadata.
- Ordered MDX candidate locations with physical half-open UTF-8 byte spans for the syntax and its name.
- Exact component matches and misses against a reusable caller registry, with unchanged rendered output.
- Ordered fenced code blocks, raw info strings and sanitized languages in Markdown and MDX.
- Heading ids that keep letters, digits and `_`, so `<remote_write>` becomes `remote_write`.
- One warning for each HTML tag that readers see as text, with the number of uses.
- An `author` as a text, an object with a `name`, or a list of these. Empty names are left out, and the names stop at 64 KiB.
- Link truncation with suppressed warnings and reuse of the compiler.
- Page checks for error diagnostics and cache eligibility.

## How to get to it (user POV)

Call `bdocs.compiler.MarkdownCompiler.new()` and pass a site-relative source path, Markdown and compile options to `compile_page`. Inspect the returned `CompiledPage`. `page.has_errors()` reports any error diagnostic. `page.is_cacheable()` also requires complete links.

A link without a document or asset extension resolves from the folder of the source file, like every other relative link. [Site Builder](site.md) has the whole rule.

A heading id is the text in lower case. Everything but letters, digits and `_` becomes `-`, one for a whole run and none at the ends. A repeated id gets `-1`, `-2` and so on. GitHub differs in that it drops punctuation instead (`v2.0` is `v20` there and `v2-0` here), writes one `-` for every space (`a & b` is `a--b` there and `a-b` here), and keeps combining marks, which Hindi and Thai need.

With `allow_raw_html` off, readers see HTML as text. `BD_MD_RAW_HTML` names the tag at the block that first uses it and counts its uses on the page. A closing tag counts only when no tag of that name came before it. An HTML block goes by its first tag. Tags are told apart by their whole names, and a name over 40 bytes is shown as its first 40 and `…`. All comments share one warning.

The frontmatter fields `author`, `layout`, `date`, `canonical`, `og_image` and `openapi` are read but not shown yet. A value of another shape leaves them empty and never fails the page. A wrong type in any other known field is an error.

For analysis, call `compile_with_candidates` with the same arguments and `dialect: .Mdx`. The result contains the same `page`, a `candidates` vector and a `complete` flag. Use `hit.syntax.slice_of(src)` and `hit.name.slice_of(src)` on the original document including any BOM and frontmatter. A whole paragraph such as `{site.Title2}` or an isolated raw block such as `<Card />` can match. This performs no lookup or evaluation. Even `<DIV />` can match.

Build a `bdocs.compiler.ComponentRegistry` once from `ComponentBinding` entries. Names match `[A-Z][A-Za-z0-9]*`. The [reserved list](../../../../pkg/compiler/src/components.blood) compares names after ASCII lowercasing and covers HTML, SVG 2, MathML Core and selected legacy and presentation elements. For example, `Div`, `PATH` and `Mrow` are reserved. IDs are caller-defined symbols matching `[A-Za-z][A-Za-z0-9_-]{0,63}`. Aliases can share an ID. An invalid entry or duplicate exact name rejects the entire registry and reports the zero-based index.

Call `compile_with_components(path, src, opts, registry)` with `dialect: .Mdx` and `allow_raw_html: false`. When `complete` is true, `sites` contains every self-closing candidate in source order. Each site has `syntax` and `name` spans and an owned `id`. A miss has `.None`, including reserved names. Paths count toward the same candidate limit but never appear in `sites`. Matching neither executes code nor changes the page, its hashes or dependencies.

Call `compile_with_fences(path, src, opts)` to inventory languages or read the original metadata. Each `CodeFence` in `fences` has half-open UTF-8 spans into `src`. The `block` starts on the first backtick or tilde and stops before the line break of the last line in the parser event. It can include container prefixes on subsequent lines. An unclosed fence can extend to EOF. The compiler makes no claim about a closing marker or a contiguous code body.

Use `info.slice_of(src)` for the exact bytes after the opening run, including leading and trailing spaces and tabs. Empty info has a zero-length span immediately after the run. Whitespace alone has a nonempty span. The separate `language` matches the HTML renderer. It decodes escapes and entities, skips leading bytes through ASCII space, takes the first token and keeps ASCII letters, digits, `_`, `+` and `-`. For example, `js{2}` yields `js2`. No metadata or aliases are interpreted. With `syntax_highlight` on, the language is read as [Syntax Highlighting](syntax-highlighting.md) describes, so `js{2}` yields `js`.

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
"$SCRIPT" stage "$stage"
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
        || limited.links.len() != 1u64 || !limited.html.contains("<img ")
        || limited.has_errors() || limited.is_cacheable() { return 1u8 }
    let failed = worker.compile_page(path, doc, bdocs.compiler.CompileOptions {
        limits: bdocs.compiler.CompileLimits { max_input_bytes: 1u64, max_diagnostics: 0u64 },
    })
    if failed.links_truncated || !failed.has_errors() || failed.is_cacheable() { return 23u8 }
    let page = worker.compile_page(path, doc, bdocs.compiler.CompileOptions.default())
    if page.links_truncated || !page.diagnostics.is_empty() || page.links.len() != 3u64
        || page.has_errors() || !page.is_cacheable() { return 2u8 }
    if page.toc.len() != 1u64 || page.toc[0u64].id != "guide"
        || page.toc[0u64].children.len() != 1u64 || page.toc[0u64].children[0u64].id != "setup"
        || page.plain_text != "Guide Setup Next PDF cover" { return 3u8 }
    let .Some(route) = page.links[0u64].resolved_route else { return 4u8 }
    if route.path != "/docs/sub/next" || page.links[0u64].anchor != .Some("top")
        || page.links[1u64].kind != .Asset || page.dependencies.len() != 1u64
        || page.dependencies[0u64].path != "docs/sub/book.pdf" { return 5u8 }
    let real = worker.compile_page(path, "---\nauthor: [{ name: Ann }, Bo]\n---\n## `<remote_write>`\n\n[x](next)<br>\n<br>",
        bdocs.compiler.CompileOptions.default())
    if real.frontmatter.author != .Some("Ann, Bo") || real.headings[0u64].id != "remote_write"
        || real.links[0u64].resolved_route != .Some(route.clone()) || real.diagnostics.len() != 1u64
        || !real.diagnostics[0u64].message.contains("'<br>' as text")
        || !real.diagnostics[0u64].message.contains("(2 times on this page)") { return 24u8 }
    let urls = "[a](http:example.test/report.pdf) ![y](p\x00ic.png) [z](p%2500ic.png)"
    let dest = worker.compile_page(path, urls, bdocs.compiler.CompileOptions.default())
    if dest.links.len() != 3u64 || !dest.diagnostics.is_empty()
        || !dest.html.contains("href=\"http:example.test/report.pdf\"")
        || dest.links[0u64].target != "http:example.test/report.pdf"
        || dest.links[0u64].kind != .External || !dest.links[0u64].resolved_route.is_none() { return 7u8 }
    if !dest.html.contains("src=\"p\u{FFFD}ic.png\"") || dest.links[1u64].target != "p\u{FFFD}ic.png"
        || dest.links[1u64].kind != .Asset || dest.dependencies.len() != 2u64
        || dest.dependencies[0u64].path != "docs/sub/p\u{FFFD}ic.png" { return 8u8 }
    if !dest.html.contains("href=\"p%2500ic.png\"") || dest.links[2u64].target != "p%2500ic.png"
        || dest.links[2u64].kind != .Asset || dest.dependencies[1u64].path != "docs/sub/p%00ic.png" { return 9u8 }
    let src = "\u{FEFF}---\r\ntitle: Guide\r\n---\r\n> - {site.Title2}\r\n\r\n<Card />"
    let off = worker.compile_with_candidates("x.mdx", src, bdocs.compiler.CompileOptions.default())
    if off.complete || !off.candidates.is_empty() { return 10u8 }
    let capped = worker.compile_with_candidates(path, src, bdocs.compiler.CompileOptions {
        dialect: .Mdx, limits: bdocs.compiler.CompileLimits { max_expanded_nodes: 1u64 },
    })
    if capped.complete || !capped.candidates.is_empty() { return 11u8 }
    let opts = bdocs.compiler.CompileOptions {
        dialect: .Mdx, limits: bdocs.compiler.CompileLimits { max_expanded_nodes: 2u64 },
    }
    let scan = worker.compile_with_candidates(path, src, opts)
    if !scan.complete || scan.candidates.len() != 2u64 || scan.page != worker.compile_page(path, src, opts)
        || !scan.page.html.contains("&lt;Card /&gt;") || scan.page.requires_js { return 12u8 }
    let a = scan.candidates[0]
    let b = scan.candidates[1]
    if a.kind != .Path || a.syntax.slice_of(src) != .Some("{site.Title2}") || a.name.slice_of(src) != .Some("site.Title2")
        || b.kind != .SelfClosing || b.syntax.slice_of(src) != .Some("<Card />") || b.name.slice_of(src) != .Some("Card") { return 13u8 }
    let card = bdocs.compiler.ComponentBinding { name: "Card", id: "docs_card" }
    let invalid = try bdocs.compiler.ComponentRegistry.new([
        card.clone(), bdocs.compiler.ComponentBinding { name: "Div", id: "native" },
    ])
    if !(invalid is .Err(.ReservedName(1u64))) { return 14u8 }
    let .Ok(reg) = (try bdocs.compiler.ComponentRegistry.new([card])) else { return 15u8 }
    let analysis = worker.compile_with_components(path, src, opts, reg)
    if !analysis.complete || analysis.page != scan.page || analysis.sites.len() != 1u64
        || analysis.page.script_policy != .NoScripts || analysis.page.diagnostics[0].code != "BD_MD_RAW_HTML"
        || analysis.sites[0].syntax != b.syntax || analysis.sites[0].name != b.name { return 16u8 }
    let .Some(id) = analysis.sites[0].id else { return 17u8 }
    let raw = bdocs.compiler.CompileOptions { dialect: .Mdx, allow_raw_html: true }
    let skipped = worker.compile_with_components(path, src, raw, reg)
    if skipped.complete || !skipped.sites.is_empty() || skipped.page != worker.compile_page(path, src, raw) { return 18u8 }
    let again = worker.compile_with_components(path, "<CARD/>\n\n<Card/>", opts, reg)
    if !again.complete || again.sites.len() != 2u64 || !again.sites[0].id.is_none()
        || again.sites[1].id != .Some("docs_card") { return 19u8 }
    let code = "\u{FEFF}---\r\ntitle: Guide\r\n---\r\n> ~~~~  js{2} \t\r\n> <Card />\r\n> ~~~~\r\n\r\n```\n{x}"
    let lost = worker.compile_with_fences(path, code, bdocs.compiler.CompileOptions {
        limits: bdocs.compiler.CompileLimits { max_expanded_nodes: 1u64 },
    })
    if lost.complete || !lost.fences.is_empty() { return 20u8 }
    let md = worker.compile_with_fences(path, code, bdocs.compiler.CompileOptions.default())
    let inventory = worker.compile_with_fences(path, code, opts)
    let opaque = worker.compile_with_candidates(path, code, opts)
    if !md.complete || !inventory.complete || inventory.fences.len() != 2u64 || md.fences != inventory.fences
        || md.page != worker.compile_page(path, code, bdocs.compiler.CompileOptions.default())
        || inventory.page != opaque.page || !opaque.complete || !opaque.candidates.is_empty()
        || !inventory.page.html.contains("class=\"language-js2\"") { return 21u8 }
    let first = inventory.fences[0]
    let last = inventory.fences[1]
    if first.info.slice_of(code) != .Some("  js{2} \t") || first.language != "js2"
        || last.block.slice_of(code) != .Some("```\n{x}") || !last.language.is_empty() { return 22u8 }
    provide { std.sys.SystemStdio } {
        let proof = "${page.plain_text} | ${route.path} | ${page.dependencies[0u64].path}\n"
        let targets = "${dest.links[0u64].kind} | ${dest.dependencies[0u64].path} | ${dest.dependencies[1u64].path}\n"
        let spans = "MDX [${a.syntax.start},${a.syntax.end}) [${b.syntax.start},${b.syntax.end})\n"
        let component = "Component [${analysis.sites[0].name.start},${analysis.sites[0].name.end}) $id\n"
        let fences = "Fences [${first.block.start},${first.block.end}) [${last.block.start},${last.block.end})\n"
        let info = "Info [${first.info.start},${first.info.end}) [${last.info.start},${last.info.end})\n"
        let result = try std.sys.Stdio.write_out("$proof$targets$spans$component$fences$info")
        if result is .Err(_) { return 6u8 }
    }
    0u8
}
BLOOD
(cd "$stage" && "${BLOOD_BIN:-blood}" build bdocs.bench.main --release -o ./verify-markdown)
mv "$stage/verify-markdown" "$BIN/"
"$SCRIPT" drive markdown-extraction -- verify-markdown
grep -Fxq 'Guide Setup Next PDF cover | /docs/sub/next | docs/sub/book.pdf' "$EV/markdown-extraction.stdout"
grep -Fxq 'LinkKind.External | docs/sub/p�ic.png | docs/sub/p%00ic.png' "$EV/markdown-extraction.stdout"
grep -Fxq 'MDX [31,44) [48,56)' "$EV/markdown-extraction.stdout"
grep -Fxq 'Component [49,53) docs_card' "$EV/markdown-extraction.stdout"
grep -Fxq 'Fences [29,62) [66,73)' "$EV/markdown-extraction.stdout"
grep -Fxq 'Info [33,42) [69,69)' "$EV/markdown-extraction.stdout"
)
```

## Gotchas

- The fixture must exit zero. Its exit codes distinguish truncation (1), reuse (2), navigation or text (3), routes or assets (4–5), output failure (6), external links (7), embedded NULs (8) and percent escapes (9). Codes 10–13 cover the dialect gate, overflow, page parity at exact capacity and candidate ranges.
- Codes 14–19 check registry validation, page and range equality, ID lookup, raw HTML exclusion and case-sensitive reuse. With raw HTML enabled, component analysis always returns `complete=false` and no sites, even when candidate scanning finds tags.
- Codes 20–22 check fence overflow, recovery at exact capacity, page equality, MDX opacity and physical spelling. Inline code, indented code and fence-like text inside raw blocks do not count. A page with no fences can be complete even at zero capacity.
- Either dialect can produce a complete fence inventory. A lost record beyond `max_expanded_nodes`, an invalid mapping, truncated links or a page error returns `complete=false` and no fences.
- Cache a page only when `is_cacheable()` is true. It is false for truncated links even when diagnostics are empty. Never publish a page when `has_errors()` is true. Code 23 checks an oversized input at zero diagnostic capacity.
- Code 24 checks an author list, an id with `_`, a relative link from an index page and the count of an HTML warning.
- For MDX candidate and component analysis, Markdown, a lost hit beyond `max_expanded_nodes`, link truncation and page errors all return `complete=false` and an empty vector. Never use incomplete results for expansion or caching.
