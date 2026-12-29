# Benchmark CLI

By default, `bdocs-bench` measures YAML frontmatter parsing and stock `md` GFM rendering. Add `--compiler` to compile the same synthetic pages with `MarkdownCompiler` and retain the complete results, and `--highlight` to color their code blocks. Both modes report timings, throughput, peak RSS, byte counts, errors and an index-ordered checksum.

## Sub-features

- Help output (`--help`, `-h`) documenting all flags, valid numeric ranges (`--pages 1..=1000000`, `--workers 1..=256`, `--runs 1..=10000`, `--warmup 0..=1000`), checksum coverage, and zero-warmup semantics.
- Deterministic multi-worker execution (`--workers 1` vs `--workers 4`) producing identical `frontmatter+html` checksums, byte counts, and `errors: 0`.
- Each compiler worker reuses one compiler for its share of the corpus. The timed pass includes assigning distinct source paths, compiling, retaining owned pages and folding all `CompiledPage` fields in page order. Corpus generation is timed separately.
- Compiler output bytes count HTML only. Each error diagnostic counts as one error. Errors, missing pages or inconsistent checksums or counts across passes cause exit status `1`.
- Zero-warmup reporting (`--warmup 0`) distinguishing `cold_ms` and `measured_median_ms`/`measured_p95_ms` while explicitly printing `warm_median_ms: n/a` and `warm_p95_ms: n/a`.
- Strict argument validation rejecting unknown flags, zero values (`--pages 0`, `--workers 0`, `--runs 0`), and extreme upper-bound overflows (`--pages 18446744073709551615`, `--runs 18446744073709551615`) with exit code `2` and zero OOM traps.

## How to get to it (user POV)

Run `bdocs-bench --compiler --workers 4` for the 10,000-page compiler benchmark. Add `--highlight` to that command to include syntax highlighting. Omit `--compiler` for the stock baseline. Use `--help` for numeric ranges and defaults.

## Driving it with verify-blood-docs.sh

```sh
set -eu
SCRIPT=.cursor/skills/verify-blood-docs/scripts/verify-blood-docs.sh
EV="/tmp/blood-docs-verify-evidence-${RUN_ID}"

"$SCRIPT" drive bench-help -- bdocs-bench --help
grep -Fq 'range: 1..=1000000' "${EV}/bench-help.stdout"
grep -Fq -- '--compiler' "${EV}/bench-help.stdout"
grep -Fq 'frontmatter' "${EV}/bench-help.stdout"

"$SCRIPT" drive bench-w1 -- bdocs-bench --pages 256 --workers 1 --runs 2 --warmup 1
"$SCRIPT" drive bench-w4 -- bdocs-bench --pages 256 --workers 4 --runs 2 --warmup 1
chk1="$(awk '/^  checksum: /{print $2}' "${EV}/bench-w1.stdout")"
chk4="$(awk '/^  checksum: /{print $2}' "${EV}/bench-w4.stdout")"
test -n "${chk1}"
test "${chk1}" = "${chk4}"
grep -Fq 'errors: 0' "${EV}/bench-w1.stdout"
grep -Fq 'errors: 0' "${EV}/bench-w4.stdout"

"$SCRIPT" drive bench-warmup0 -- bdocs-bench --pages 64 --workers 2 --runs 2 --warmup 0
grep -Fq 'warm_median_ms: n/a' "${EV}/bench-warmup0.stdout"
grep -Fq 'warm_p95_ms: n/a' "${EV}/bench-warmup0.stdout"
grep -Fq 'measured_median_ms:' "${EV}/bench-warmup0.stdout"

"$SCRIPT" drive --expect-exit 2 bench-zero-pages -- bdocs-bench --pages 0
"$SCRIPT" drive --expect-exit 2 bench-huge-pages -- bdocs-bench --pages 18446744073709551615
"$SCRIPT" drive --expect-exit 2 bench-huge-runs -- bdocs-bench --pages 1 --runs 18446744073709551615
"$SCRIPT" drive --expect-exit 2 bench-unknown -- bdocs-bench --bogus

# Use the same 10,000 documents in both modes. Protect the stock baseline.
"$SCRIPT" drive bench-stock -- bdocs-bench --runs 1 --warmup 0
grep -Fq 'Phase 1A Parser Baseline Benchmark' "${EV}/bench-stock.stdout"
grep -Fxq '  checksum: 9df72b44c0c1fe94 (frontmatter+html, index-ordered)' "${EV}/bench-stock.stdout"
grep -Fxq '  total_input_bytes: 18883965' "${EV}/bench-stock.stdout"
grep -Fxq '  total_output_bytes: 23928602' "${EV}/bench-stock.stdout"

digest=""
for workers in 1 4; do
  for warmup in 0 1; do
    label="compiler-w${workers}-warmup${warmup}"
    "$SCRIPT" drive "$label" -- bdocs-bench --compiler --pages 10000 --workers "$workers" --runs 5 --warmup "$warmup"
    report="${EV}/${label}.stdout"
    grep -Fq 'MarkdownCompiler Benchmark' "$report"
    grep -Eq '^  checksum: [0-9a-f]{16} \(CompiledPage, index-ordered\)$' "$report"
    current="$(awk '/^  checksum: /{print $2}' "$report")"
    digest="${digest:-$current}"
    test "$current" = "$digest"
    test "$digest" != 9df72b44c0c1fe94
    test "$(grep -Ec "^(warmup|run) .* input_bytes=18883965 output_bytes=26720428 errors=0 checksum=${digest}$" "$report")" -eq "$((5 + warmup))"
    grep -Fxq '  total_input_bytes: 18883965' "$report"
    grep -Fxq '  total_output_bytes: 26720428' "$report"
    grep -Fxq '  errors: 0' "$report"
    for metric in cold_ms measured_median_ms measured_p95_ms; do
      grep -Eq "^  ${metric}: [0-9]+[.][0-9]+$" "$report"
    done
    grep -E '^  peak_rss: ([0-9]+[.][0-9]+ MiB \([0-9]+ bytes\)|unavailable)$' "$report"
    if test "$warmup" = 0; then
      grep -Fxq '  warm_median_ms: n/a' "$report"
      grep -Fxq '  warm_p95_ms: n/a' "$report"
    else
      grep -Eq '^  warm_median_ms: [0-9]+\.[0-9]+$' "$report"
      grep -Eq '^  warm_p95_ms: [0-9]+\.[0-9]+$' "$report"
    fi
  done
done
highlighted=""
for workers in 1 4; do
  "$SCRIPT" drive "highlight-w${workers}" -- bdocs-bench --compiler --highlight --pages 10000 --workers "$workers" --runs 2 --warmup 1
  report="${EV}/highlight-w${workers}.stdout"
  grep -Fxq '  errors: 0' "$report"
  current="$(awk '/^  checksum: /{print $2}' "$report")"
  highlighted="${highlighted:-$current}"
  test "$current" = "$highlighted"
  test "$highlighted" != "$digest"
done
"$SCRIPT" drive --expect-exit 2 highlight-stock -- bdocs-bench --highlight
"$SCRIPT" drive --expect-exit 2 compiler-value -- bdocs-bench --compiler=stock
grep -Fq "unknown argument '--compiler=stock'" "${EV}/compiler-value.stderr"
"$SCRIPT" drive --expect-exit 2 compiler-zero -- bdocs-bench --compiler --workers 0
grep -Fq 'workers must be in' "${EV}/compiler-zero.stderr"
```

## Gotchas

- Compare checksums within each mode on the same revision. The compiler digest includes plain text, headings, nested TOC, links, dependencies, script requirements, diagnostics and hashes, even where the current compiler emits empty fields. It can change when extraction changes without affecting HTML bytes.
- The first pass is cold. With zero warmups it contributes to measured statistics. Save the per-pass samples and process peak RSS, and flag unavailable RSS explicitly. These measurements cover an in-memory corpus and exclude site assembly and file output.
- `checksum` covers both parsed YAML frontmatter metadata and rendered HTML; changing either alters the checksum, while `--workers` must never alter it.
- Extreme arguments like `--pages 18446744073709551615` must exit cleanly with status `2` (never status `101` / OOM).
- Peak RSS is reported via Linux `/proc/self/status` `VmHWM` (or `getrusage` fallback where `/proc` is unavailable).
