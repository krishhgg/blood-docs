---
name: verify-blood-docs-formal
description: Run bounded exhaustive checks when Markdown rendering, output limits, extraction, rollback or compiler reuse changes in Blood Docs.
---

# Verify Markdown rollback and reuse

Every returned page must fit its byte budget, describe exactly the retained HTML up to the extraction limits, and match a fresh compile even after an earlier failure.

A stale heading or link can send readers to missing content, and an unmarked incomplete dependency list can cause a stale cached page.

## Run from the repository root

```sh
python3 .cursor/skills/verify-blood-docs-formal/scripts/verify.py
```

Use Python 3.8+ and Blood 0.0.23 on PATH, or set `BLOOD_BIN` to the Blood executable. The runner copies the current workspace sources and lockfile to a temporary directory and uses the bench manifest for a standalone Blood entry point. It builds the actual compiler because no general proof tool for Blood is configured here. The full check took 32 seconds on the synced revision.

Expect `PASS 39360 cases`, five caught mutations, then the same clean pass. Each variant starts from the original source. A missing mutation site, build failure, crash, wrong failure or unexpected pass stops the run.

## What the bound means

[The fixture](fixtures/rollback.blood) crosses every integer output limit from 0 through 163 bytes with heading limits 0–3, link limits 0–4 and diagnostic limits 0–2 for each row. All documents start with an H2 and an image. The largest unrestricted rendering is 162 bytes.

| Document | Mode and suffix | Required behavior |
| --- | --- | --- |
| Paragraph | Normal paragraph with a linked image and an ampersand | Close open tags, including an empty anchor when only its opening and closing tags fit. |
| Heading | The same content in an H3 | Drop an incomplete heading with all its metadata. |
| Raw | An allowed raw div surrounding the H3 across blocks | Roll back to the last clean block until the div closes. |
| Deferred | An allowed raw div containing an H3, a link, an image and an unresolved reference | With zero deferred bytes, reaching the reference at 142 output bytes restores the prefix before the div. |

The other rows allow 512 deferred bytes. Inputs use GFM at `d/index.md`, default TOC depths and one feed chunk. The UTF-8 label is `é` and the destination `go%2Emd#x` must resolve to `/d/go` with anchor `x`.

- `expected` selects literal HTML and search text by the byte lengths of complete writes including closing tags. `check_page` compares output hash, full headings and nested TOC, ordered link records including labels, spans and routes, and asset records including spans.
- Only retained links beyond the cap set `links_truncated`. A discarded write may already have warned. Check warning and error codes, severities and counts separately, including suppressed warnings and the first error at zero diagnostic capacity.
- Compare the entire `CompiledPage` from a fresh compiler with one worker reused throughout the sweep. After every case compile a different page on the worker with the same asset paths in reverse order, and compare it to its own fresh result.

This is exhaustive only for these documents, limits and reuse sequence. It assumes the locked parser, byte lengths and derived equality work. It leaves other Markdown, arbitrary histories, multi-chunk input, cache invalidation and live reload outside the claim.

## Read a failure

The first `FAIL` gives the property, document and four limits. Read `source` and `expected` for that tuple, then compare the printed fresh, reused and probe pages. For example, at 93 bytes the H3 can open its anchor but cannot keep its image. With a link cap of two, leaving that anchor in the returned links after dropping the heading is a rollback bug.

| Removed operation in the scratch copy | First failure on the synced code |
| --- | --- |
| Restore link count | Heading, 93 bytes, stale link |
| Restore truncation flag | Heading, 93 bytes, stale flag with warnings off |
| Reset scratch before compilation | Paragraph, zero bytes and zero headings, recovery probe differs |
| Reserve closing bytes in `open_tag` | Paragraph, 46 bytes, final HTML exceeds the budget |
| Roll back after deferred overflow | Deferred, 142 bytes, unclosed div retained |

## Keep in sync

Last verified compiler commit `d10301fc1010fdbdeb89313ee79df6b11ec0037e`.

Inspect changes since that commit in `pkg/compiler/src/` and the dependency lock.

- `markdown.blood` owns `MarkdownCompiler.compile_page`, `compile_document`, `RenderScratch.reset`, `render_batch`, `open_tag`, `remaining_budget`, `unwind_open_tags`, `render_mark`, `restore_render_mark`, `trigger_output_limit`, `rollback_to_clean_boundary`, `append_page_text`, `record_link` and `finish_link_label`.
- `compile_document` also serves `MarkdownCompiler.compile_with_candidates`. Its collector in `scan.blood` lives for one call. The sweep exercises ordinary compilation. See `scan_tests.blood` for candidate completeness and reuse after failure.
- `ir.blood` defines the limits and page equality. `extract.blood` supplies `build_toc` and `classify_and_resolve_link`. Check `ids.blood` and `span.blood` when heading IDs or physical offsets change.

Trace a failure through the real writes and checkpoints. Report a reachable violation with the tuple and page difference. Change the fixture only for a mistaken assumption or a documented contract change. Update moved mutation sites in [the runner](scripts/verify.py). Advance the sync commit only after reviewing the covered code, catching each compiled variant and passing clean again. Use `/maintain-formal-verification-skill` for changes that skipped this check.
