# Full-Text Search

Find the section of a documentation site that answers a query, despite typos, accents, partial words or a different version or language, from files a static site can publish.

## Sub-features

- Search results point to a section, name its page and rank in the same order every time.
- Queries match exact words, inflections, prefixes, one or two typos, compounds, accented text and Chinese, Japanese and Korean.
- A page about the query's words, by its title, comes before a short heading elsewhere. A long query drops its most common words rather than cost more.
- A version or locale limits results and spelling corrections to that scope. Hidden and draft pages never appear.
- `bdocs-search` indexes a folder of Markdown, runs a query file, prints ranked sections and judges them against Recall@5 of 0.95, MRR@5 of 0.85, nothing for every query without an answer, and no hidden page.
- Pages that don't compile are skipped. The report names each one with its reason and counts them, so an unmodified public docs folder works.
- Every query also runs through the saved files with a new reader, which must answer exactly as the index in memory does within three calls.
- One query downloads at most 256,000 bytes with the first file, counted in real file bytes. Every file is a gzip file already, so the limit holds on hosts that don't compress. An answer that lost words or results to this limit says that it is incomplete, and `Index.search_as_saved` gives the same one from memory.
- A file is named after its contents. An edit of a sentence, a title or a heading changes the few files that hold it. If the edit takes a section to another length step, the files with the other words of that section can change too. A page that is added, removed or renamed changes most files with words and a few with pages.
- `SearchClient` answers while the site is being replaced: it loads `search.bin` again once for each query, keeps the files that the new one still names, and otherwise says that search is unavailable.
- No file unpacks to more than 16 MiB. Readers stop there, and a build refuses to write more.
- An index holds up to 4,194,303 sections. `Index.build` and `Index.build_parallel` count a page once when it is given several times, because only the last one stays. `Index.from_parts` counts it in every part that holds it.
- `bdocs-search bench` times builds, one-page updates and queries, checks that an updated index saves the same bytes as a rebuild, and with `--save` records what first queries download, among them the worst ones it can build.

## How to get to it (user POV)

- Site tooling calls `SearchDocument.from_compiled_page`, `Index.build`, `Index.put`, `Index.remove`, `Index.search` and `Index.save` from `bdocs.search`. [FORMAT.md](../../../../pkg/search/FORMAT.md) describes the saved files.
- `bdocs-search --docs DIR --queries FILE` judges ranking over any folder of `.md` and `.mdx` files.
- `blood-docs build` writes the saved files to `assets/bdocs-search/` in the finished site. The page part of a result's route is the address of the page, with the base path. There is no search box in the pages yet. See [build-site.md](build-site.md).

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
mkdir -p "$SCRATCH/mixed"
cp "$FIXTURES"/docs/guides/webhooks.md "$SCRATCH/mixed/"
printf -- '---\nauthor:\n  name: Ann\n---\n# Post\n' > "$SCRATCH/mixed/blog.md"
"$VERIFY" drive search-skip -- bdocs-search --docs "$SCRATCH/mixed" --queries "$SCRATCH/plain.txt" --quiet
"$VERIFY" drive --expect-exit 1 search-miss -- bdocs-search --docs "$FIXTURES/docs" --queries "$SCRATCH/wrong.jsonl"
```

- `search-dev` ends with `hidden=0`, `disagreed=0` and `limits: pass`.
- `search-plain` puts `/guides/environment-variables` first for the misspelled query. The second query names the hidden page `internal/incident-runbook.md`, which must not appear.
- `search-skip` names `blog.md` with its error, prints `skipped: pages=1` and still exits 0.
- `search-miss` prints `MISS want /nowhere` and `limits: FAIL`.

Measure 10,000 generated pages, then the size of each first query. This also checks every name with Python:

```sh
"$VERIFY" drive search-bench -- bdocs-search bench --save saved
"$VERIFY" drive search-bench-versions -- bdocs-search bench --runs 1 --versions 4 --save saved-versions
"$VERIFY" drive search-download -- python3 -c '
import gzip, pathlib, sys, zlib
LIMIT = 256000
worst = 0
for d in map(pathlib.Path, ("saved", "saved-versions")):
    size = {f.name: f.stat().st_size for f in d.glob("*.bin")}
    for f in d.glob("*.bin"):
        content = gzip.decompress(f.read_bytes())
        assert f.name == "search.bin" or f.name[1:] == f"{zlib.crc32(content):08x}.bin", f
    print(d, "root KiB", round(size["search.bin"] / 1024, 1), "all MiB", round(sum(size.values()) / 2**20, 2))
    queries = {}
    for line in (d / "first-queries.txt").read_text().splitlines():
        kind, *files = line.split()
        queries.setdefault(kind, []).append(sum(size[f] for f in files) / 1024)
    for kind, kib in queries.items():
        kib.sort()
        print(d, kind, "KiB median", round(kib[len(kib) // 2], 1), "p95", round(kib[len(kib) * 95 // 100], 1), "max", round(kib[-1], 1))
        worst = max(worst, kib[-1])
sys.exit(worst * 1024 > LIMIT)
'
```

Compare with the limits: 150 ms to build with four workers, 5 ms p95 to update one page, 2 ms p95 for exact and prefix queries, 10 ms p95 for typos, and 256,000 bytes (250 KiB) for any first query, which `search-download` enforces with the sizes of the files. The `long` queries have 4 to 24 words and no time limit of their own. The bench reports numbers and doesn't enforce the times, because they depend on the machine. Record the load beside them. Each kind has 1,000 queries, with words that one section shows together, and `--save` records 250 first queries of each kind. The `worst` ones have up to 24 words in different large files, or one very common word, with limits of 5, 10 and 100. Some of them are incomplete, and the line `first queries` counts these.

`blood test pkg/search -k "section limit"` checks how repeated pages count: once in one build and across workers, and once in every part for `from_parts`. `blood test pkg/search -k 'an edit changes only'` counts the files that an edit replaces, `-k 'same sum'` forces two files with one CRC-32, and `-k 'thousands of headings'` has a page file so large that it could leave no room for words. The formal skill tries every way a host can answer while the site is replaced.

`blood test pkg/search pkg/searchtool` covers the rest: random edits against rebuilds, saved files against memory, scope isolation, changed or truncated files, and forged data behind valid checksums.

## Gotchas

- `--quiet` prints only misses. Drop it to see every ranking.
- The frontmatter keys `version`, `locale`, `hidden` and `draft` set a fixture page's scope and visibility. The folder name doesn't.
- `page_id` must be unique across versions and locales. When a build holds two pages with one id, the last wins.
- A single letter counts as a minor word, so `C API` finds the pages about `API` first and `C` only adds to their score. This keeps the `d` of `d'accès` harmless.
- Generated pages measure speed and size. They can't show ranking quality, so judge that with real text.
- `bench --save` adds to the folder it is given. Use a new folder, or old files count toward the total size.
