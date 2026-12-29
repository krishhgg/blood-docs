# Full-Text Search

Find the section of a documentation site that answers a query, despite typos, accents, partial words or a different version or language, from files a static site can publish.

## Sub-features

- Search results point to a section, name its page and rank in the same order every time.
- Queries match exact words, inflections, prefixes, one or two typos, compounds, accented text and Chinese, Japanese and Korean.
- A version or locale limits results and spelling corrections to that scope. Hidden and draft pages never appear.
- `bdocs-search` indexes a folder of Markdown, runs a query file, prints ranked sections and judges them against Recall@5 of 0.95, MRR@5 of 0.85 and no hidden page.
- Every query also runs through the saved files, which must answer exactly as the index in memory does.
- `bdocs-search bench` times builds, one-page updates and queries, checks that an updated index saves the same bytes as a rebuild, and with `--save` records what a first query downloads.

## How to get to it (user POV)

- Site tooling calls `SearchDocument.from_compiled_page`, `Index.build`, `Index.put`, `Index.remove`, `Index.search` and `Index.save` from `bdocs.search`. [FORMAT.md](../../../../pkg/search/FORMAT.md) describes the saved files.
- `bdocs-search --docs DIR --queries FILE` judges ranking over any folder of `.md` and `.mdx` files.
- `blood-docs` has no search command yet.

## Driving it with verify-blood-docs.sh

`launch` doesn't build this tool, so build it into the same scratch folder. Run from the repository root:

```sh
VERIFY="$PWD/.cursor/skills/verify-blood-docs/scripts/verify-blood-docs.sh"
SCRATCH="/tmp/blood-docs-verify-scratch-$RUN_ID"
EVIDENCE="/tmp/blood-docs-verify-evidence-$RUN_ID"
FIXTURES="$PWD/pkg/searchtool/fixtures"
"${BLOOD_BIN:-blood}" build bdocs.searchtool.main -o ./bdocs-search --release
mv ./bdocs-search "$SCRATCH/bin/"
```

Judge the development queries, then look at one ranking:

```sh
"$VERIFY" drive search-dev -- bdocs-search --docs "$FIXTURES/docs" --queries "$FIXTURES/queries.jsonl" --quiet
printf 'environmnt varibles\nincident runbook\n' > "$SCRATCH/plain.txt"
"$VERIFY" drive search-plain -- bdocs-search --docs "$FIXTURES/docs" --queries "$SCRATCH/plain.txt"
"$VERIFY" drive --expect-exit 2 search-bad-args -- bdocs-search --docs "$FIXTURES/docs"
printf '{"query": "webhooks", "expect": ["/nowhere"]}\n' > "$SCRATCH/wrong.jsonl"
"$VERIFY" drive --expect-exit 1 search-miss -- bdocs-search --docs "$FIXTURES/docs" --queries "$SCRATCH/wrong.jsonl"
```

- `search-dev` ends with `hidden=0`, `disagreed=0` and `limits: pass`.
- `search-plain` puts `/guides/environment-variables` first for the misspelled query. The second query names the hidden page `internal/incident-runbook.md`, which must not appear.
- `search-miss` prints `MISS want /nowhere` and `limits: FAIL`.

Measure 10,000 generated pages, then the gzipped size of each first query:

```sh
"$VERIFY" drive search-bench -- bdocs-search bench --save saved
"$VERIFY" drive search-bench-versions -- bdocs-search bench --runs 1 --versions 4 --save saved-versions
"$VERIFY" drive search-download -- python3 -c '
import gzip, pathlib
for d in map(pathlib.Path, ("saved", "saved-versions")):
    size = {f.name: len(gzip.compress(f.read_bytes(), 9)) for f in d.glob("*.bin")}
    print(d, "root KiB", round(size["search.bin"] / 1024, 1), "all MiB", round(sum(size.values()) / 2**20, 2))
    queries = {}
    for line in (d / "first-queries.txt").read_text().splitlines():
        kind, *files = line.split()
        queries.setdefault(kind, []).append(sum(size[f] for f in files) / 1024)
    for kind, kib in queries.items():
        kib.sort()
        print(d, kind, "KiB median", round(kib[len(kib) // 2], 1), "p95", round(kib[len(kib) * 95 // 100], 1), "max", round(kib[-1], 1))
'
```

Compare with the limits: 150 ms to build with four workers, 5 ms p95 to update one page, 2 ms p95 for exact and prefix queries, 10 ms p95 for typos, and 250 KiB for a first query. The bench reports numbers and doesn't enforce these, because they depend on the machine. Record the load beside them.

`blood test pkg/search pkg/searchtool` covers the rest: random edits against rebuilds, saved files against memory, scope isolation, changed or truncated files, and forged data behind valid checksums.

## Gotchas

- `--quiet` prints only misses. Drop it to see every ranking.
- The frontmatter keys `version`, `locale`, `hidden` and `draft` set a fixture page's scope and visibility. The folder name doesn't.
- `page_id` must be unique across versions and locales. When a build holds two pages with one id, the last wins.
- Generated pages measure speed and size. They can't show ranking quality, so judge that with real text.
- `bench --save` adds to the folder it is given. Use a new folder, or old files count toward the total size.
