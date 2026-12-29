# Full-Text Search

Find the section of a documentation site that answers a query, despite typos, accents, partial words or a different version or language.

## Sub-features

- Results point to a section, name its page and rank in the same order every time.
- Queries match exact words, inflections, prefixes, one or two typos, compounds, accented text and Chinese, Japanese and Korean.
- A page about the query's words, by its title, comes before a short heading elsewhere. A long query drops its most common words rather than cost more.
- A version or locale limits results and spelling corrections to that scope. Hidden and draft pages never appear.
- `Index.save` gives files to publish. `SearchReader` opens the first one, names the others a query needs, answers by its third call and refuses changed files.
- One query downloads at most 256,000 bytes, compressed and with the first file. `complete` tells whether the answer equals that of the index. If not, words or results are missing, and `Index.search_as_saved` gives the same shorter answer from memory.

## How to get to it (user POV)

Site tooling calls `SearchDocument.from_compiled_page`, `Index.build`, `Index.put`, `Index.remove` and `Index.search` from `bdocs.search`, then `Index.save` and `SearchReader` from the published files. [FORMAT.md](../../../../pkg/search/FORMAT.md) describes those files. `blood-docs` has no search command yet, so a small driver stands in for it here.

## Driving it with verify-blood-docs.sh

Run this after launch and doctor, from the repository root. It builds the driver in a disposable copy of the workspace.

```sh
(
set -eu
SCRIPT=.cursor/skills/verify-blood-docs/scripts/verify-blood-docs.sh
BIN="/tmp/blood-docs-verify-scratch-${RUN_ID}/bin"
EV="/tmp/blood-docs-verify-evidence-${RUN_ID}"
stage=$(mktemp -d "$PWD/.verify-stage.XXXXXX")
trap 'rm -rf -- "$stage"' EXIT
"$SCRIPT" stage "$stage"
sed 's|    deps: \[|&\n        Dep { name: "bdocs.search", source: .Path { path: "../search" }, caps: [] }|' \
  pkg/bench/package.blood > "$stage/pkg/bench/package.blood"
cat > "$stage/pkg/bench/src/verify_search.blood" <<'BLOOD'
namespace bdocs.bench

fn page(id: str, version: str, src: str) -> bdocs.search.SearchDocument {
    let compiled = bdocs.compiler.compile_markdown(id, src, bdocs.compiler.CompileOptions.default())
    bdocs.search.SearchDocument.from_compiled_page(compiled, bdocs.search.PageOptions { page_id: id.clone(), route: "/$id", version: version.clone() })
}

fn saved_answer(files: [bdocs.search.SavedFile], query: bdocs.search.SearchQuery) -> str fails { bdocs.search.DamagedIndex } {
    let reader = bdocs.search.SearchReader.open(files[0].bytes.view_of())?
    for _ in 0u64..bdocs.search.SEARCH_ROUNDS {
        match reader.search(query) {
            .Ready { results, complete } => return if complete { std.text.show(results) } else { "incomplete" },
            .Missing { files: wanted } => {
                for name in wanted { for file in files { if file.name == name { reader.supply(name, file.bytes.view_of())? } } }
            },
        }
    }
    "never answered"
}

pub fn main() -> u8 {
    let built = try bdocs.search.Index.build([
        page("guide", "", "# Webhooks\n\n## Verify signatures\n\nCheck the signing secret.\n\n## Retry délivery\n\nEvents repeat for a day."),
        page("old", "1", "# Settings\n\n## Legacy timeout\n\nOne minute."),
        page("new", "2", "# Settings\n\n## Timeout\n\nFive minutes."),
        page("ja", "", "# 設定\n\n## 環境変数の設定方法\n\n値を保存します。"),
        page("secret", "", "---\nhidden: true\n---\n# Unreleased zeppelin"),
    ])
    let .Ok(index) = built else { return 1u8 }
    let files = index.save().files
    let broken = files[1].bytes.clone()
    broken[0] = broken[0] ^ 1u8
    let .Ok(reader) = try bdocs.search.SearchReader.open(files[0].bytes.view_of()) else { return 4u8 }
    if (try reader.supply(files[1].name, broken.view_of())) is .Ok(_) { return 5u8 }
    let out = std.text.Builder.new()
    for (text, version) in [("verify signatures", ""), ("signatuer", ""), ("retr", ""), ("DELIVERY", ""), ("環境変数", ""),
        ("timeout", "2"), ("legacy", "2"), ("zeppelin", "")]
    {
        let query = bdocs.search.SearchQuery {
            text: text.clone(), version: if version.is_empty() { .None } else { .Some(version.clone()) }, limit: 1u64,
        }
        let results = index.search(query)
        out.push_str("$text:")
        for r in results { out.push_str(" ${r.route}#${r.heading_id}") }
        out.push_str("\n")
        let same = (try saved_answer(files.view_of(), query)) is .Ok(text) && text == std.text.show(results)
        if !same { return 3u8 }
    }
    provide { std.sys.Host } {
        if (try std.sys.Stdio.write_out(out.finish())) is .Err(_) { return 2u8 }
    }
    0u8
}
BLOOD
(cd "$stage" && "${BLOOD_BIN:-blood}" build bdocs.bench.main --release -o ./verify-search)
mv "$stage/verify-search" "$BIN/"
"$SCRIPT" drive search -- verify-search
diff - "$EV/search.stdout" <<'TEXT'
verify signatures: /guide#verify-signatures
signatuer: /guide#verify-signatures
retr: /guide#retry-délivery
DELIVERY: /guide#retry-délivery
環境変数: /ja#環境変数の設定方法
timeout: /new#timeout
legacy:
zeppelin:
TEXT
)
```

`legacy` occurs only in version 1 and `zeppelin` only on a hidden page, so both stay empty. The driver exits 3 if the saved files answer differently or need more than `SEARCH_ROUNDS` calls, and 5 if a changed file is accepted.

## Gotchas

- `page_id` must be unique across versions and locales. When a build holds two pages with one id, the last wins.
- A single letter counts as a minor word, so `C API` finds the pages about `API` first and `C` only adds to their score. This keeps the `d` of `d'accès` harmless.
- The driver checks behavior, not ranking quality or speed.
