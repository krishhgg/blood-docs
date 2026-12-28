"""Run the compiler fixture and negative controls in a disposable workspace."""

import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time


SKILL = Path(__file__).resolve().parents[1]
ROOT = SKILL.parents[2]
BLOOD = os.environ.get("BLOOD_BIN", "blood")

# Remove one statement at a time. Require a specific runtime counterexample.
MUTATIONS = {
    "s.links.truncate(mark.links_len)": "links Doc.Heading",
    "s.links_truncated = mark.links_truncated": "links-truncated Doc.Heading",
    "comp.scratch.reset()": "reuse-probe Doc.Paragraph",
    "s.pending_close_bytes += close.closing_len()": "byte-budget Doc.Paragraph",
    "rollback_to_clean_boundary(mut scratch)": "html Doc.Deferred",
}


def stage(work):
    for name in ("workspace.blood", "package.lock"):
        shutil.copyfile(ROOT / name, work / name)
    for pkg in ("core", "compiler", "cli", "bench"):
        path = Path("pkg") / pkg
        (work / path).mkdir(parents=True)
        shutil.copyfile(ROOT / path / "package.blood", work / path / "package.blood")
        if pkg != "bench":
            shutil.copytree(ROOT / path / "src", work / path / "src")
    # The bench manifest already declares the compiler dependency and stdio.
    driver = work / "pkg/bench/src"
    driver.mkdir()
    shutil.copyfile(SKILL / "fixtures/rollback.blood", driver / "main.blood")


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
        if result.returncode != 0 or first != "PASS 39360 cases":
            raise SystemExit(f"Clean check failed ({result.returncode})\n{result.stdout}")
        print(first, flush=True)
    else:
        if result.returncode != 1 or not first.startswith(f"FAIL {expected} "):
            raise SystemExit(f"Expected {expected}, got exit {result.returncode}\n{result.stdout}")
        print(f"Caught mutation: {first}", flush=True)


def main():
    start = time.monotonic()
    version = subprocess.check_output([BLOOD, "--version"], text=True).strip()
    if version.split()[:2] != ["blood", "0.0.23"]:
        raise SystemExit(f"Expected Blood 0.0.23, got {version}")
    print(version, flush=True)
    with tempfile.TemporaryDirectory(prefix="bdocs-rollback-") as scratch:
        work = Path(scratch)
        stage(work)
        source = work / "pkg/compiler/src/markdown.blood"
        original = source.read_text()
        run(work)
        for statement, expected in MUTATIONS.items():
            if original.count(statement) != 1:
                raise SystemExit(f"Expected one mutation site for {statement}")
            source.write_text(original.replace(statement, ""))
            run(work, expected)
        source.write_text(original)
        run(work)
    print(f"Verified in {time.monotonic() - start:.1f}s")


if __name__ == "__main__":
    main()
