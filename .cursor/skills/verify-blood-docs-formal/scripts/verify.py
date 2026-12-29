"""Run the compiler fixture and negative controls in a disposable workspace."""

import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time


SKILL = Path(__file__).resolve().parents[1]
ROOT = SKILL.parents[2]
STAGER = SKILL.parent / "verify-blood-docs/scripts/verify-blood-docs.sh"
BLOOD = os.environ.get("BLOOD_BIN", "blood")

# Require the first counterexample, including all four limits.
MARKDOWN_DELETIONS = {
    "s.links.truncate(mark.links_len)":
        "links Doc.Heading bytes=93 headings=2 links=2 diagnostics=0",
    "s.links_truncated = mark.links_truncated":
        "links-truncated Doc.Heading bytes=93 headings=2 links=1 diagnostics=0",
    "comp.scratch.reset()":
        "reuse-probe Doc.Paragraph bytes=0 headings=0 links=0 diagnostics=0",
    "s.pending_close_bytes += close.closing_len()":
        "byte-budget Doc.Paragraph bytes=46 headings=1 links=0 diagnostics=0",
    "rollback_to_clean_boundary(mut scratch)":
        "html Doc.Deferred bytes=142 headings=2 links=0 diagnostics=0",
}

# Record the end of the tag instead of the start of its destination.
LINK_START = ("html_start: s.link_html_start,", "html_start: s.html_buf.len(),",
              "links Doc.Paragraph bytes=51 headings=1 links=1 diagnostics=0")

# A highlighted block is one write. Keep the first error but skip its local
# rollback, then let the block use the bytes reserved for its closing tags. Last, stop
# counting the end of a line wrapper.
HIGHLIGHT_CHANGES = (
    ("markdown.blood", "numbered, max_len) {\n        rollback_on_overflow(mut s, mark)",
     "numbered, max_len) {\n        trigger_output_limit(mut s)",
     "html Doc.Code bytes=210 headings=1 links=0 diagnostics=0"),
    ("markdown.blood", "let max_len = max_out - s.pending_close_bytes", "let max_len = max_out",
     "byte-budget Doc.Code bytes=193 headings=1 links=0 diagnostics=0"),
    ("highlight.blood", "            if buf.len() > max_len { return false }\n", "",
     "byte-budget Doc.Lines bytes=333 headings=1 links=0 diagnostics=0"),
)

# SourceSpan.merge has the same struct literal. Match the whole constructor.
SPAN_NEW = """pub fn SourceSpan.new(start: u64, end: u64) -> SourceSpan {
    if end < start {
        SourceSpan { start, end: start }
    } else {
        SourceSpan { start, end }
    }
}"""
SHORT_SPAN = SPAN_NEW.replace(
    "SourceSpan { start, end }",
    "SourceSpan { start, end: if end > start { end - 1u64 } else { end } }",
)


def stage(work):
    subprocess.run(["bash", STAGER, "stage", work], check=True)
    # The bench manifest already declares the compiler dependency and stdio.
    shutil.copyfile(SKILL / "fixtures/rollback.blood", work / "pkg/bench/src/main.blood")


def run(work, expected=None):
    exe = work / "rollback"
    exe.unlink(missing_ok=True)
    subprocess.run([BLOOD, "build", "bdocs.bench.main", "-o", "./rollback"],
                   cwd=work, check=True)
    if (work / "package.lock").read_bytes() != (ROOT / "package.lock").read_bytes():
        raise SystemExit("Dependency lock changed during build")
    result = subprocess.run([exe], cwd=work, text=True, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT)
    first = result.stdout.partition("\n")[0]
    if expected is None:
        if result.returncode != 0 or first != "PASS 111360 cases":
            raise SystemExit(f"Clean check failed ({result.returncode})\n{result.stdout}")
        print(first, flush=True)
    else:
        if result.returncode != 1 or first != f"FAIL {expected}":
            raise SystemExit(f"Expected {expected}, got exit {result.returncode}\n{result.stdout}")
        print(f"Caught mutation: {first}", flush=True)


def check_mutation(work, filename, before, after, expected):
    source = work / "pkg/compiler/src" / filename
    original = source.read_text()
    if original.count(before) != 1:
        raise SystemExit(f"Expected one mutation site in {filename} for {before}")
    try:
        source.write_text(original.replace(before, after))
        run(work, expected)
    finally:
        source.write_text(original)


def main():
    start = time.monotonic()
    version = subprocess.check_output([BLOOD, "--version"], text=True).strip()
    if version.split()[:2] != ["blood", "0.0.23"]:
        raise SystemExit(f"Expected Blood 0.0.23, got {version}")
    print(version, flush=True)
    with tempfile.TemporaryDirectory(prefix="bdocs-rollback-") as scratch:
        work = Path(scratch)
        stage(work)
        run(work)
        for statement, expected in MARKDOWN_DELETIONS.items():
            check_mutation(work, "markdown.blood", statement, "", expected)
        check_mutation(work, "markdown.blood", *LINK_START)
        for filename, before, after, expected in HIGHLIGHT_CHANGES:
            check_mutation(work, filename, before, after, expected)
        check_mutation(work, "span.blood", SPAN_NEW, SHORT_SPAN,
                       "heading-span Doc.Paragraph bytes=18 headings=1 links=0 diagnostics=0")
        run(work)
    print(f"Verified in {time.monotonic() - start:.1f}s")


if __name__ == "__main__":
    main()
