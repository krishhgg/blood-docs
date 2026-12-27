# Benchmark CLI

The `bdocs-bench` CLI runs the Phase 1A parser baseline benchmark (YAML frontmatter + stock `md` GFM HTML rendering, pre-extensions) across distinct synthetic documentation pages, reporting timings, throughput, peak RSS, and a deterministic index-ordered checksum covering parsed frontmatter metadata and rendered HTML.

## Sub-features

- Help output (`--help`, `-h`) documenting all flags, valid numeric ranges (`--pages 1..=1000000`, `--workers 1..=256`, `--runs 1..=10000`, `--warmup 0..=1000`), checksum coverage, and zero-warmup semantics.
- Deterministic multi-worker execution (`--workers 1` vs `--workers 4`) producing identical `frontmatter+html` checksums, byte counts, and `errors: 0`.
- Zero-warmup reporting (`--warmup 0`) distinguishing `cold_ms` and `measured_median_ms`/`measured_p95_ms` while explicitly printing `warm_median_ms: n/a` and `warm_p95_ms: n/a`.
- Strict argument validation rejecting unknown flags, zero values (`--pages 0`, `--workers 0`, `--runs 0`), and extreme upper-bound overflows (`--pages 18446744073709551615`, `--runs 18446744073709551615`) with exit code `2` and zero OOM traps.

## How to get to it (user POV)

Invoke the compiled `bdocs-bench` binary from a terminal with `--help`, standard benchmark flags (`--pages`, `--workers`, `--runs`, `--warmup`), or invalid/out-of-bounds flags.

## Driving it with verify-blood-docs.sh

```sh
SCRIPT=.cursor/skills/verify-blood-docs/scripts/verify-blood-docs.sh
EV="/tmp/blood-docs-verify-evidence-${RUN_ID}"

"$SCRIPT" drive bench-help -- bdocs-bench --help
grep -Fq 'range: 1..=1000000' "${EV}/bench-help.stdout"
grep -Fq 'frontmatter' "${EV}/bench-help.stdout"

"$SCRIPT" drive bench-w1 -- bdocs-bench --pages 256 --workers 1 --runs 2 --warmup 1
"$SCRIPT" drive bench-w4 -- bdocs-bench --pages 256 --workers 4 --runs 2 --warmup 1
chk1="$(awk '/^  checksum: /{print $2}' "${EV}/bench-w1.stdout")"
chk4="$(awk '/^  checksum: /{print $2}' "${EV}/bench-w4.stdout")"
test -n "${chk1}" && test "${chk1}" = "${chk4}"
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
```

## Gotchas

- `bdocs-bench` measures the Phase 1A parser baseline (frontmatter + stock `md` GFM HTML), not the future Phase 1M integrated compiler gate.
- `checksum` covers both parsed YAML frontmatter metadata and rendered HTML; changing either alters the checksum, while `--workers` must never alter it.
- Extreme arguments like `--pages 18446744073709551615` must exit cleanly with status `2` (never status `101` / OOM).
- Peak RSS is reported via Linux `/proc/self/status` `VmHWM` (or `getrusage` fallback where `/proc` is unavailable).
