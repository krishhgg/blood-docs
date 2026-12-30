"""Require the model check of the search client to catch each broken variant, then to pass."""

import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import time


SKILL = Path(__file__).resolve().parents[1]
STAGER = SKILL.parent / "verify-blood-docs/scripts/verify-blood-docs.sh"
BLOOD = os.environ.get("BLOOD_BIN", "blood")
PROVED = "PROVED 390 runs 378 on the host's build | PROVED 50069808 levels"

NAME_CHECK = 'if name != file_name(if is_postings { "p" } else { "d" }, sum) {'
SAME_SUM = "[i for i in 0u64..sums.len() if sums[i] == sum]"

# Name, edits as (file, before, after), and the exact result.
VARIANTS = [
    ("name files by their position",
     [("saved.blood", "let sum = std.hash.crc32(parts[i].bytes.view_of())", "let sum = i.to_u32()"),
      ("saved.blood", NAME_CHECK, "if false {"),
      ("saved.blood", SAME_SUM, "[i for i in 0u64..sums.len() if file_name(if is_postings { \"p\" } else { \"d\" }, sums[i]) == name]")],
     "VIOLATED wrong-answer after the first query"),
    ("take a file without comparing it with its name",
     [("saved.blood", NAME_CHECK, "if false {"),
      ("saved.blood", SAME_SUM, "[i for i in 0u64..sums.len() if file_name(if is_postings { \"p\" } else { \"d\" }, sums[i]) == name]")],
     "VIOLATED wrong-answer in the first query"),
    ("keep loaded files without looking at the new search.bin",
     [("client.blood", "    client.reader = move next\n", "    next.core = client.reader.core.clone()\n    next.pages = client.reader.pages.clone()\n    client.reader = move next\n")],
     "VIOLATED wrong-answer after the first query"),
    ("load search.bin again without end",
     [("client.blood", "    client.has_reloaded = true\n", "")],
     "VIOLATED second-reload in the first query"),
    ("count every level one too high",
     [("level.blood", "(2u64 * LEVELS * sum + sum + K1)", "(2u64 * LEVELS * sum + 3u64 * (sum + K1))")],
     "VIOLATED wrong-level for 1/0/1"),
    ("round the levels down",
     [("level.blood", "(2u64 * LEVELS * sum + sum + K1)", "(2u64 * LEVELS * sum)")],
     "VIOLATED wrong-level for 1/0/1"),
    ("stop counting the words of a heading at 14",
     [("index.blood", "std.num.min<u64>(heading_terms, 15u64)", "std.num.min<u64>(heading_terms, 14u64)")],
     "VIOLATED heading-words for 15"),
    ("accept any number of words in a heading",
     [("saved.blood", "if words > 15u8 { return false }", "if words > 254u8 { return false }")],
     "VIOLATED accepted-nonsense for 0/16"),
]


# Both tests of the model end by failing, also on correct code, because Blood shows only the messages of
# tests that fail. A test that was refused never ran, so it says nothing about the code.
RAN = {"picked": 2, "executed": 2, "passed": 0, "failed": 2, "skipped": 0, "refused": 0}


def read_result(code, output):
    """Return the one-line result in the output of the model, or None when not all of it ran."""
    counts = dict(re.findall(r"\b(\w+)=(\d+)", (output.strip().splitlines() or [""])[-1]))
    clean = [re.search(pattern, output) for pattern in (r"PROVED \d+ runs .*? build", r"PROVED \d+ levels")]
    broken = re.search(r"VIOLATED \S+ (?:(?:in|after) the first query|for [\d/]+)", output)
    if code != 1 or any(counts.get(name) != str(n) for name, n in RAN.items()):
        return None
    # Both parts of the model have to say something, also when one of them finds a mistake.
    if not (all(clean) or broken and any(clean)):
        return None
    return broken[0] if broken else " | ".join(found[0] for found in clean)


def check_reader():
    """Require made-up outputs to be read as they should be, before any real one counts."""
    ran = "listed=0 picked=2 executed=2 passed=0 failed=2 skipped=0 refused=0"
    client, levels = PROVED.split(" | ")
    found = "VIOLATED wrong-level for 1/0/1"
    for label, code, lines, expected in [
        ("clean", 1, [client, levels, ran], PROVED),
        ("caught", 1, [client, found, ran], found),
        ("clean with a refused test", 1, [client, levels, ran.replace("refused=0", "refused=1")], None),
        ("caught with a refused test", 1, [client, found, ran.replace("refused=0", "refused=1")], None),
        ("one test failed, the other was refused", 1, [found, "listed=0 picked=2 executed=1 passed=0 failed=1 skipped=0 refused=1"], None),
        ("one failed test only", 1, [client, found, "listed=0 picked=1 executed=1 passed=0 failed=1 skipped=0 refused=0"], None),
        ("one test passed", 1, [client, found, ran.replace("passed=0 failed=2", "passed=1 failed=1")], None),
        ("one more test failed", 1, [client, found, ran.replace("=2", "=3")], None),
        ("one part says nothing", 1, [found, ran], None),
        ("no line with counts", 1, [client, levels], None),
        ("no output", 1, [], None),
        ("another exit code", 101, [client, levels, ran], None),
    ]:
        got = read_result(code, "\n".join(lines) + "\n")
        if got != expected:
            raise SystemExit(f"Made-up output '{label}': expected {expected}\ngot {got}")
    print("made-up outputs: read as expected", flush=True)


def check(work):
    """Return the model's one-line result."""
    run = subprocess.run([BLOOD, "test", "pkg/search", "-k", "formal:", "--release"],
                         cwd=work, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    result = read_result(run.returncode, run.stdout)
    if result is None:
        raise SystemExit(f"Model did not run as a whole ({run.returncode})\n{run.stdout}")
    return result


def require(label, result, expected):
    if result != expected:
        raise SystemExit(f"{label}: expected {expected}\ngot {result}")
    print(f"{label}: {result}", flush=True)


def main():
    check_reader()
    start = time.monotonic()
    version = subprocess.check_output([BLOOD, "--version"], text=True).strip()
    if version.split()[:2] != ["blood", "0.0.23"]:
        raise SystemExit(f"Expected Blood 0.0.23, got {version}")
    with tempfile.TemporaryDirectory(prefix="bdocs-search-") as scratch:
        work = Path(scratch)
        subprocess.run(["bash", STAGER, "stage", work], check=True)
        # The staged bench package needs an entry point before the workspace can load.
        (work / "pkg/bench/src/main.blood").write_text("namespace bdocs.bench\n\npub fn main() -> u8 { 0u8 }\n")
        source = work / "pkg/search/src"
        shutil.copyfile(SKILL / "fixtures/search_model.blood", source / "model_tests.blood")
        original = {name: (source / name).read_text() for name in ("saved.blood", "client.blood", "level.blood", "index.blood")}
        for name, edits, expected in VARIANTS:
            broken = dict(original)
            for file, before, after in edits:
                if broken[file].count(before) != 1:
                    raise SystemExit(f"Expected one place to {name}: {before}")
                broken[file] = broken[file].replace(before, after)
            for file, text in broken.items():
                (source / file).write_text(text)
            require(f"caught '{name}'", check(work), expected)
        # Last, so this also shows that the variants left nothing behind.
        for file, text in original.items():
            (source / file).write_text(text)
        require("clean", check(work), PROVED)
    print(f"Caught {len(VARIANTS)} variants in {time.monotonic() - start:.1f}s")


if __name__ == "__main__":
    main()
