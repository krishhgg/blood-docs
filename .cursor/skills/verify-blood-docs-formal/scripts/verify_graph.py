"""Model-check pkg/graph, then require the check to catch each broken variant."""

from concurrent.futures import ThreadPoolExecutor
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
SOURCE = "pkg/graph/src/graph.blood"
# Checks that run at the same time. Each needs one core and under 300 MB of memory.
JOBS = 4
PROVED = "PROVED 28196 states 6595920 edges"
TEST = "bdocs.graph.formal: every build of the small site equals a clean build"

CACHEABLE = "is_cacheable: facts.is_cacheable && !facts.has_errors,"
NEW_SHARED_FILE = """    touch(mut g, at)
    g.nodes[at].present = true
    g.nodes[at].source = source
    forget_page(mut g, at)"""
OWNER_CHANGED = """if owners[target] != g.owners[target] {
            g.moved[target] = true"""
MARK_WRITTEN = "                g.built[facts.target] = .Some(Digest.none())\n"
OLD_OUTPUT = "g.built[target].is_some() && g.owners[target] == UNSEEN"

# Name, source edits, and the exact first counterexample.
VARIANTS = [
    ("skip indirect dependents",
     [("changed = node.key != key", "changed = node.stale")],
     "wrong-output a.html after SetT(Missing), Build"),
    ("cache a page with errors",
     [(CACHEABLE, "is_cacheable: facts.is_cacheable || facts.has_errors,")],
     "wrong-navigation after SetS(Broken), Build, SetS(Good), Build"),
    ("cache a truncated page",
     [(CACHEABLE, "is_cacheable: !facts.has_errors,")],
     "bad-page-reused after SetA(Truncated), Build, Build"),
    ("ignore an options change",
     [("    buf.push_bytes(env.options.bytes)\n", "")],
     "wrong-output a.html after SwitchOptions, Build"),
    ("miss an import that appears later",
     [(NEW_SHARED_FILE, NEW_SHARED_FILE.replace("touch(mut g, at)", "if g.nodes[at].present { touch(mut g, at) }"))],
     "wrong-output a.html after SetT(Missing), Build, SetT(Good), Build"),
    ("miss a link target that appears later",
     [(OWNER_CHANGED, OWNER_CHANGED.replace("= true", "= owners[target] == UNSEEN"))],
     "wrong-output b.html after SetA(Absent), Build, SetA(Text), Build"),
    ("miss a heading that changes",
     [("    if !same_anchors {", "    if false {")],
     "wrong-output b.html after SetA(OtherHeading), Build"),
    # Deletes still work here unless the same build writes a new output.
    ("keep the old output after a rename",
     [("    let delete: Vec<str> = []\n", "    let delete: Vec<str> = []\n    let renamed = false\n"),
      (MARK_WRITTEN, "                renamed = renamed || g.built[facts.target].is_none()\n" + MARK_WRITTEN),
      (OLD_OUTPUT, OLD_OUTPUT + " && !renamed")],
     "old-output a.html after SetA(OtherOutput), Build"),
    ("reuse other pages when navigation changes",
     [("        for node in mut g.nodes {\n            node.relink = true\n        }\n", "")],
     "wrong-output b.html after SetA(Shown), Build"),
    ("miss a navigation change",
     [("    if navigation != g.navigation {", "    if false {")],
     "wrong-navigation after SetA(Shown), Build"),
    ("trust navigation that an interrupted build was writing",
     [("        g.built_navigation = .None\n", "")],
     "wrong-navigation after SetA(Shown), Interrupt(1), SetA(Text), Build"),
    ("trust facts that may be incomplete",
     [("node.unsure = node.unsure || (node.tainted && node.compiled.is_some())", "node.unsure = false")],
     "bad-page-reused after SetA(Truncated), Build, Build"),
    ("miss that a page's facts became incomplete",
     [("was_cacheable != next.is_cacheable || g.nodes[at].stale", "g.nodes[at].stale")],
     "digest after SetA(Partial), Build"),
    ("trust outputs that an interrupted build was writing", [(MARK_WRITTEN, "")],
     "wrong-output b.html after SetA(Absent), Interrupt(9), SetA(Text), Build"),
    ("trust outputs that an interrupted build was deleting",
     [("            g.built[target] = .Some(Digest.none())\n", "")],
     "wrong-output a.html after SetA(Absent), Interrupt(1), SetA(Text), Build"),
]


def check(work):
    """Return the model's one-line result."""
    run = subprocess.run([BLOOD, "test", "pkg/graph", "-k", "formal:", "--release", f"--timeout={TEST}=600"],
                         cwd=work, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if run.returncode == 0 and "executed=1 passed=1" in run.stdout:
        return PROVED
    found = re.search(r"^(PROVED|VIOLATED) .*$", run.stdout, re.MULTILINE)
    if run.returncode != 1 or not found:
        raise SystemExit(f"Model did not run ({run.returncode})\n{run.stdout}")
    if found[1] == "PROVED":
        return found[0]
    return "VIOLATED " + shorten(found[0])


# One step of a counterexample: a build of the site with these files.
STEP = re.compile(r"Action\.(Build|Interrupt) \{ 0: World \{ a: PageA\.(\w+), s: FileS\.(\w+), t: FileT\.(\w+), "
                  r"other_options: (\w+) \}(?:, 1: (\d+))? \}")


def shorten(result):
    """Write each step as what changed since the last one, such as `SetT(Missing), Build`."""
    problem, trace = result.removeprefix("VIOLATED ").split(" AFTER ")
    before = ("Text", "Good", "Good", "false")
    steps = []
    for step in STEP.finditer(trace):
        after = step.group(2, 3, 4, 5)
        for name, old, new in zip(("SetA", "SetS", "SetT", "SwitchOptions"), before, after):
            if old != new:
                steps.append(name if name == "SwitchOptions" else f"{name}({new})")
        steps.append(step[1] if step[1] == "Build" else f"Interrupt({step[6]})")
        before = after
    return f"{problem} after {', '.join(steps)}"


def stage(work):
    """Copy the workspace, with the model in place of the graph's own tests."""
    subprocess.run(["bash", STAGER, "stage", work], check=True, stdout=subprocess.DEVNULL)
    # The staged bench package needs an entry point before the workspace can load.
    (work / "pkg/bench/src/main.blood").write_text("namespace bdocs.bench\n\npub fn main() -> u8 { 0u8 }\n")
    source = work / SOURCE
    for tests in source.parent.glob("*_tests.blood"):
        tests.unlink()
    shutil.copyfile(SKILL / "fixtures/graph_model.blood", source.parent / "model_tests.blood")


def break_source(original, name, edits):
    broken = original
    for before, after in edits:
        if original.count(before) != 1:
            raise SystemExit(f"Expected one place to {name}: {before}")
        broken = broken.replace(before, after)
    return broken


def main():
    start = time.monotonic()
    version = subprocess.check_output([BLOOD, "--version"], text=True).strip()
    if version.split()[:2] != ["blood", "0.0.23"]:
        raise SystemExit(f"Expected Blood 0.0.23, got {version}")
    with tempfile.TemporaryDirectory(prefix="bdocs-graph-") as scratch:
        clean = Path(scratch) / "clean"
        clean.mkdir()
        stage(clean)
        original = (clean / SOURCE).read_text()
        copy = Path(scratch) / "copy"
        shutil.copytree(clean, copy, symlinks=True)

        # Every variant gets its own copy, so none can affect another or the clean run.
        def run(at):
            if at < 0:
                return check(clean)
            name, edits, _ = VARIANTS[at]
            work = Path(scratch) / f"variant-{at}"
            shutil.copytree(copy, work, symlinks=True)
            (work / SOURCE).write_text(break_source(original, name, edits))
            result = check(work)
            shutil.rmtree(work)
            return result

        with ThreadPoolExecutor(JOBS) as pool:
            results = list(pool.map(run, range(-1, len(VARIANTS))))

        expected = [("clean", PROVED)] + [(f"caught '{name}'", f"VIOLATED {want}") for name, _, want in VARIANTS]
        for (label, want), result in zip(expected, results):
            if result != want:
                raise SystemExit(f"{label}: expected {want}\ngot {result}")
            print(f"{label}: {result}", flush=True)
    print(f"Caught {len(VARIANTS)} variants in {time.monotonic() - start:.1f}s")


if __name__ == "__main__":
    main()
