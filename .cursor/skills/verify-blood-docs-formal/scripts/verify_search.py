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


def check(work):
    """Return the model's one-line result."""
    run = subprocess.run([BLOOD, "test", "pkg/search", "-k", "formal:", "--release"],
                         cwd=work, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    clean = [re.search(pattern, run.stdout) for pattern in (r"PROVED \d+ runs .*? build", r"PROVED \d+ levels")]
    broken = re.search(r"VIOLATED \S+ (?:(?:in|after) the first query|for [\d/]+)", run.stdout)
    # Both parts of the model have to run, also when one of them finds a mistake.
    if run.returncode != 1 or not (all(clean) or broken and any(clean)):
        raise SystemExit(f"Model did not run ({run.returncode})\n{run.stdout}")
    return broken[0] if broken else " | ".join(found[0] for found in clean)


def require(label, result, expected):
    if result != expected:
        raise SystemExit(f"{label}: expected {expected}\ngot {result}")
    print(f"{label}: {result}", flush=True)


def main():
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
