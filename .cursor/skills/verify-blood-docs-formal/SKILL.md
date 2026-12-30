---
name: verify-blood-docs-formal
description: Run bounded exhaustive checks when Markdown rendering, output limits, extraction, rollback, compiler reuse, the dependency graph or the saved search index changes in Blood Docs.
---

# Verify Markdown rollback and reuse

Every returned page must fit its byte budget, describe exactly the retained HTML up to the extraction limits, and match a fresh compile even after an earlier failure.

A stale heading or link can send readers to missing content, and an unmarked incomplete dependency list can cause a stale cached page.

## Run from the repository root

```sh
python3 .cursor/skills/verify-blood-docs-formal/scripts/verify.py
```

Use Python 3.8+ and Blood 0.0.23 on PATH, or set `BLOOD_BIN` to the Blood executable. The runner copies every member of `workspace.blood` and the lockfile to a temporary directory through the end-to-end skill's `stage` command. It uses the bench manifest for a standalone Blood entry point. It builds the actual compiler because no general proof tool for Blood is configured here.

Expect `PASS 111360 cases`, ten caught mutations, then the same clean pass. Each variant starts from the original source. A missing or duplicate mutation site, build failure, crash, wrong failure or unexpected pass stops the run. Each variant must exit 1 and report the exact first property, document and four limits in the runner.

## What the bound means

[The fixture](fixtures/rollback.blood) crosses every integer output limit from 0 through 163 bytes, or 239 for Code and RawCode and 359 for Lines and RawLines, with heading limits 0–3, link limits 0–4 and diagnostic limits 0–2 for each row. All documents start with an H2 and an image. The largest unrestricted rendering is 162 bytes without highlighting, 229 for a highlighted block and 353 with wrapped lines.

| Document | Mode and suffix | Required behavior |
| --- | --- | --- |
| Paragraph | Normal paragraph with a linked image and an ampersand | Close open tags, including an empty anchor when only its opening and closing tags fit. |
| Heading | The same content in an H3 | Drop an incomplete heading with all its metadata. |
| Raw | An allowed raw div surrounding the H3 across blocks | Roll back to the last clean block until the div closes. |
| Deferred | An allowed raw div containing an H3, a link, an image and an unresolved reference | With zero deferred bytes, reaching the reference at 142 output bytes restores the prefix before the div. |
| Code | A highlighted `js` fence with a title, a keyword and an escaped operator | From 179 bytes keep the titled block with no code. Keep the code only when all of it fits, at 216 bytes. |
| RawCode | The same fence inside an allowed raw div | Roll back to the prefix until the div closes. |
| Lines | A titled fence with line numbers, a plain line and a highlighted line | From 194 bytes keep the titled block with no lines. Keep the lines only when all of them fit, at 340 bytes. |
| RawLines | The Lines fence inside an allowed raw div | Roll back to the prefix until the div closes. |

The other rows allow 512 deferred bytes. Inputs use GFM at `d/index.md`, default TOC depths and one feed chunk. The UTF-8 label is `é` and the destination `go%2Emd#x` must resolve to `/d/go` with anchor `x`.

- `expected` selects literal HTML and search text by the byte lengths of complete writes including closing tags. `check_page` compares output hash, full headings and nested TOC, ordered link records including labels, spans, routes and where each destination starts in the HTML, and asset records including spans.
- Build expected spans as struct literals from the input bytes. The H2 text `K` occupies `[3, 4)` and the first image occupies `[6, 17)`. The linked inline content spans `LINK.len()` bytes from its document-specific start. Calling `SourceSpan.new` here would let a constructor error change both sides of the comparison.
- Only retained links beyond the cap set `links_truncated`. A discarded write may already have warned. Check warning and error codes, severities and counts separately, including suppressed warnings and the first error at zero diagnostic capacity.
- Compare the entire `CompiledPage` from a fresh compiler with one worker reused throughout the sweep. After every case compile a different page on the worker with the same asset paths in reverse order, and compare it to its own fresh result.

This is exhaustive only for these documents, limits and reuse sequence. It assumes the locked parser, byte lengths and derived equality work. It leaves other Markdown, arbitrary histories, multi-chunk input, cache invalidation and live reload outside the claim.

## Read a failure

The first `FAIL` gives the property, document and four limits. Read `source` and `expected` for that tuple, then compare the printed fresh, reused and probe pages. For example, at 93 bytes the H3 can open its anchor but cannot keep its image. With a link cap of two, leaving that anchor in the returned links after dropping the heading is a rollback bug.

| Mutation in the scratch copy | First failure on the synced code |
| --- | --- |
| Skip restoring link count | Heading, 93 bytes, stale link |
| Skip restoring the truncation flag | Heading, 93 bytes, stale flag with warnings off |
| Skip resetting scratch before compilation | Paragraph, zero bytes and zero headings, recovery probe differs |
| Skip reserving closing bytes in `open_tag` | Paragraph, 46 bytes, final HTML exceeds the budget |
| Skip rollback after deferred overflow | Deferred, 142 bytes, unclosed div retained |
| Record the end of a link's tag instead of the start of its destination | Paragraph, 51 bytes, heading cap 1, link cap 1. The first image's `html_start` is 46 instead of 31. |
| Skip the local rollback in `write_highlighted` | Code, 210 bytes, only the first token kept |
| Let highlighted code use the bytes reserved for closing tags | Code, 193 bytes, final HTML exceeds the budget |
| Skip the size check after a line wrapper closes in `write_highlighted_code` | Lines, 333 bytes, final HTML exceeds the budget |
| Shorten every nonempty `SourceSpan.new` result by one byte | Paragraph, 18 bytes, heading cap 1, link and diagnostic caps 0. `heading-span` fails because `K` has range `[3, 3)` instead of `[3, 4)`. |

## Keep in sync

Last verified compiler commit `113c409ebd12fdae46f08cfc85ac57b1bffef327`. Both sweeps and all ten controls ran on this commit.

Inspect changes since that commit in `pkg/compiler/src/` and the dependency lock.

- `markdown.blood` owns `MarkdownCompiler.compile_page`, `compile_document`, `RenderScratch.reset`, `render_batch`, `open_tag`, `remaining_budget`, `unwind_open_tags`, `render_mark`, `restore_render_mark`, `trigger_output_limit`, `open_highlighted_code`, `write_highlighted`, `render_highlighted_block`, `rollback_to_clean_boundary`, `append_page_text`, `record_link` and `finish_link_label`.
- `compile_document` also serves `compile_with_candidates` and `compile_with_fences`. The collector in `scan.blood` lives for one call. Both use `CompiledPage.is_cacheable` after script checks. Component matching consumes the candidate result. The sweep exercises ordinary compilation only.
- Check `scan_tests.blood`, `components_tests.blood` and `fences_tests.blood` separately for analysis completeness and reuse. For a fence offset control in a disposable copy, change `info: physical` to `info: physical.shift(1u64)` in the record in `fences.blood`. Run `blood test -k 'fences map raw info'`. The literal span comparison must fail, then pass again on clean sources.
- `highlight.blood` writes the token spans and stops at `max_len`. `fence_meta.blood` reads fence settings. Their tests sweep every limit for a second document and compare code text across languages.
- `ir.blood` defines the limits, page equality, `has_errors` and `is_cacheable`. `extract.blood` supplies `build_toc` and `classify_and_resolve_link`. Check `ids.blood` and `span.blood` when heading IDs or physical offsets change.

Trace a failure through the real writes and checkpoints. Report a reachable violation with the tuple and page difference. Change the fixture only for a mistaken assumption or a documented contract change. Update moved mutation sites in [the runner](scripts/verify.py). Advance the sync commit only after reviewing the covered code, catching each compiled variant and passing clean again. Use `/maintain-formal-verification-skill` for changes that skipped this check.

# Verify incremental builds

After any edits, an incremental build must leave exactly the outputs and digests of a clean build. Run this when `pkg/graph/src/` changes:

```sh
python3 .cursor/skills/verify-blood-docs-formal/scripts/verify_graph.py
```

It needs the same tools as the check above. [The model](fixtures/graph_model.blood) uses Blood's `verify` package to visit every reachable state of a small site, and every step runs the real graph. Expect 16 caught variants, then `PROVED 33583 states 8037760 edges` for the unchanged code. The run takes four to eight minutes. The model itself needs about 200 MB of memory. Any other counterexample, a build failure or a changed state count stops it.

## What the graph bound means

| Part | Values |
| --- | --- |
| Page A | absent, two texts, another heading, shown in navigation, truncated, truncated but still reporting S, another output, renamed, renamed with another output |
| Shared file S, imported by both pages | missing, good, or broken so that its users have errors |
| Shared file T, imported by S | missing, good, or importing S back |
| Settings | two values of the compile options, or another site title, which the graph only gets from `set_site` |

Page B never changes and links to a heading on page A. A separate file, like a sitemap, holds the navigation and is written only when the plan says it changed. The other title only appears while S and T are good, because all combinations take more than ten minutes. That makes 190 sites. Every step switches to one of them and builds it, so any number of files can change between two builds. A build can also stop after zero, one or all file operations and restart from its snapshot. The next build must then finish.

- `clean_site` derives the expected files from the site alone. It never calls the graph. Each output contains its compiled text, navigation and link problems, so a page that was wrongly reused differs.
- Digests are compared with a second graph built from nothing.
- Pages with errors report no dependencies, as an incomplete compile can. A truncated page does so in one of its two forms. Reusing one hides a later change.
- States merge when the compiled text, the files on disk and every graph field that a later build reads are equal. `push_graph` in the fixture lists the few fields it leaves out and why. A new field in `Graph` or `Node` must be added there, or the check can miss a bug that depends on it.

This proves nothing outside that site. Not covered: pages that import pages, a path that switches between page and shared file, changes to page titles, order or `nav_extra`, output collisions, drafts, pages with more than 32 headings, the other `BuildEnv` fields, files that change during a build, a crash before `plan_render`, two interrupted builds in a row, `plan.cycles`, and calling `plan_render` again right after `commit`. The sequences in `pkg/graph/src/sequence_tests.blood` cover most of these at random. `graph_tests.blood` has an example with many headings. No test covers a crash before `plan_render`, where the next build starts again from the last saved snapshot.

## Read a graph failure

The result names the first problem and the shortest steps to it. `wrong-output` is a missing or stale file, `wrong-navigation` a stale sitemap, `old-output` one that a clean build lacks, `digest` a key that depends on history, `bad-page-reused` a page that was not compiled again, and `unplannable` a build that could not finish. `SetA(Shown), Build` changed page A and built the site. `Interrupt(1)` stopped that build after one file operation.

Every variant in [the runner](scripts/verify_graph.py) must produce its exact counterexample. If a source edit moves, update the text it replaces. If the model changes, explain the new state count in the pull request.

Last verified graph commit `fdb6cd041b01bc5a401a386ac7e4f91ee446ab4a`.

# Verify the saved search index

A search answers from one build, also while the site is being replaced, and it stops after one retry. Every word gets the level that [FORMAT.md](../../../pkg/search/FORMAT.md) defines. Run this when `saved.blood`, `client.blood`, `level.blood` or `index.blood` in `pkg/search/src/` changes:

```sh
python3 .cursor/skills/verify-blood-docs-formal/scripts/verify_search.py
```

It needs the same tools as the checks above. [The model](fixtures/search_model.blood) calls the real writer, reader and client. Expect eight caught variants, then the `PROVED` line of both parts for the unchanged code. Every run must execute both tests of the model with `refused=0`. The runner first checks on made-up outputs that it accepts nothing else.

## What the search bound means

**The client.** Three builds have the same three pages and the same words, but on other pages. A mix of two builds therefore loads without an error and gives a wrong answer. For each file that the client asks for, the host sends what any of the builds has there, another file, a page with status 200, or an error. It chooses again for every request, so files appear and vanish in any order. After `search.bin` is loaded again, it may be from any build, damaged or missing. The model tries every combination of choices. Then the host holds one build, and two more queries must get answers.

- An answer equals the answer of the build whose `search.bin` the client holds.
- One query loads `search.bin` again at most once and ends within seven steps.
- Search is unavailable only after that retry, and never on a host that holds one build.

**The levels.** Every rounded average up to 31,744, every length step, every number of heading words from 0 to 15 and every combination of counts must give the level of the formula, which the model works out as an exact fraction. A value within 0.02 of a half may round either way. Then each level is saved and read again, in and outside a heading, in every section of a page with 41 sections, for headings of 0 to 39 words. A heading of 16 or more words counts as 15. A reader must refuse level 0 and a heading of 16 words.

This proves nothing for more than one retry at a time, two queries at once, files that two words share, split pages, several scopes, or two contents with one checksum. The tests in `saved_tests.blood` and `client_tests.blood` cover the last four.

## Read a search failure

`wrong-answer` mixes two builds. `second-reload` and `endless` don't stop. `gave-up-early` and `unavailable` give up on a host that could answer. `incomplete` lost a result to the download limit, which these small files never reach. `wrong-level for 992/18/256` names the average, the byte with heading words and length step, and the posting with its counts. `heading-words`, `changed-by-saving` and `accepted-nonsense` name the heading words, the section and the level.

Every variant in [the runner](scripts/verify_search.py) must produce its exact counterexample. If a source edit moves, update the text it replaces. Last verified search commit `4b69c09deb3fd16523c4702e4c67ef32142a831f`.
