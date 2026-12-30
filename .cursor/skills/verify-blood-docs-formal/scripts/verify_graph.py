"""Require the model check of pkg/graph to catch each broken variant, then to pass."""

from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
from queue import Queue
import re
import shutil
import subprocess
import tempfile
import time


SKILL = Path(__file__).resolve().parents[1]
STAGER = SKILL.parent / "verify-blood-docs/scripts/verify-blood-docs.sh"
BLOOD = os.environ.get("BLOOD_BIN", "blood")
GRAPH = "pkg/graph/src/graph.blood"
PASSED = "ok listed=0 picked=1 executed=1 passed=1 failed=0 skipped=0 refused=0"
FAILED = "listed=0 picked=1 executed=1 passed=0 failed=1 skipped=0 refused=0"
PROVED = "PROVED 33583 states 8037760 edges"
# Exploring a model takes one core and up to 0.8 GB, so variants run side by side, each in its own copy.
COPIES = min(4, os.cpu_count() or 1)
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
     "wrong-output a.html after SetSettings(OtherOptions), Build"),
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
    ("miss what pages show about the site",
     [("    buf.push_bytes(g.site.bytes)\n", "")],
     "wrong-navigation after SetSettings(OtherTitle), Build"),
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
    # One job each, or the copies would compile with all cores at the same time.
    env = {**os.environ, "BLOOD_JOBS": "1", "BLOOD_THREADS": "1"}
    run = subprocess.run([BLOOD, "test", "pkg/graph", "-k", "formal:", "--release", f"--timeout={TEST}=600"],
                         cwd=work, env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    return read_result(run.returncode, run.stdout)


def read_result(code, output):
    """Accept only a run of exactly one test, with none refused or skipped, that passed or found a problem."""
    # Blood writes `ok` before the counts of a run without a failure.
    counts = re.findall(r"^(?:ok )?listed=.*$", output, re.MULTILINE)
    found = re.findall(r"^(?:PROVED|VIOLATED) .*$", output, re.MULTILINE)
    if code == 0 and counts == [PASSED]:
        return PROVED
    if code != 1 or counts != [FAILED] or len(found) != 1:
        raise SystemExit(f"Model did not run ({code})\n{output}")
    if found[0].startswith("PROVED"):
        return f"another bound: {found[0]}"
    return "VIOLATED " + shorten(found[0])


# One step of a counterexample: a build of the site with these files.
STEP = re.compile(r"Action\.(Build|Interrupt) \{ 0: World \{ a: PageA\.(\w+), s: FileS\.(\w+), t: FileT\.(\w+), "
                  r"settings: Settings\.(\w+) \}(?:, 1: (\d+))? \}")


def shorten(result):
    """Write each step as what changed since the last one, such as `SetT(Missing), Build`."""
    problem, trace = result[len("VIOLATED "):].split(" AFTER ")
    if trace != f"[{', '.join(step[0] for step in STEP.finditer(trace))}]":
        raise SystemExit(f"Steps are not understood: {trace}")
    before = ("Text", "Good", "Good", "Plain")
    steps = []
    for step in STEP.finditer(trace):
        after = step.group(2, 3, 4, 5)
        for name, old, new in zip(("SetA", "SetS", "SetT", "SetSettings"), before, after):
            if old != new:
                steps.append(f"{name}({new})")
        steps.append(step[1] if step[1] == "Build" else f"Interrupt({step[6]})")
        before = after
    return f"{problem} after {', '.join(steps)}"


def require(label, result, expected):
    if result != expected:
        raise SystemExit(f"{label}: expected {expected}\ngot {result}")
    return f"{label}: {result}"


def check_reader():
    """Try `read_result` with made-up outputs. A run that proves nothing must not count as caught or passed."""
    step = "Action.Build { 0: World { a: PageA.Shown, s: FileS.Good, t: FileT.Good, settings: Settings.Plain } }"
    violated = f"VIOLATED digest AFTER [{step}]"
    require("reader", read_result(0, PASSED), PROVED)
    require("reader", read_result(1, f"{violated}\n{FAILED}"), "VIOLATED digest after SetA(Shown), Build")
    for code, output in [
        (0, PASSED.replace("refused=0", "refused=1")),
        (0, PASSED.replace("skipped=0", "skipped=1")),
        (0, ""),
        (1, f"{violated}\n{PASSED}"),
        (1, f"{violated}\n{FAILED.replace('refused=0', 'refused=1')}"),
        (1, f"{violated}\n{FAILED.replace('failed=1', 'failed=2')}"),
        (1, f"{violated}\n{violated}\n{FAILED}"),
        (1, violated),
        (1, FAILED),
        (2, f"{violated}\n{FAILED}"),
        (1, f"{violated.replace('PageA.Shown', 'PageA.Shown, b: PageB.Text')}\n{FAILED}"),
        (1, f"VIOLATED digest AFTER [{step}, Action.Undo]\n{FAILED}"),
    ]:
        try:
            result = read_result(code, output)
        except SystemExit:
            continue
        raise SystemExit(f"This output must not count ({code}): {result}\n{output}")
    if read_result(1, f"{PROVED}\n{FAILED}") == PROVED:
        raise SystemExit("A failed test must not count as proved")


def break_source(original, name, edits):
    broken = original
    for before, after in edits:
        if original.count(before) != 1:
            raise SystemExit(f"Expected one place to {name}: {before}")
        broken = broken.replace(before, after)
    return broken


def main():
    start = time.monotonic()
    check_reader()
    version = subprocess.check_output([BLOOD, "--version"], text=True).strip()
    if version.split()[:2] != ["blood", "0.0.23"]:
        raise SystemExit(f"Expected Blood 0.0.23, got {version}")
    with tempfile.TemporaryDirectory(prefix="bdocs-graph-") as scratch:
        first = Path(scratch) / "0"
        first.mkdir()
        subprocess.run(["bash", STAGER, "stage", first], check=True)
        # The staged bench package needs an entry point before the workspace can load.
        (first / "pkg/bench/src/main.blood").write_text("namespace bdocs.bench\n\npub fn main() -> u8 { 0u8 }\n")
        source = first / GRAPH
        for tests in source.parent.glob("*_tests.blood"):
            tests.unlink()
        shutil.copyfile(SKILL / "fixtures/graph_model.blood", source.parent / "model_tests.blood")
        original = source.read_text()

        free = Queue()
        free.put(first)
        for number in range(1, COPIES):
            free.put(shutil.copytree(first, Path(scratch) / str(number)))

        def catch(variant):
            name, edits, expected = variant
            work = free.get()
            try:
                (work / GRAPH).write_text(break_source(original, name, edits))
                return require(f"caught '{name}'", check(work), f"VIOLATED {expected}")
            finally:
                free.put(work)

        # Results come in the order of the list. After a failure, variants that have not started are dropped.
        with ThreadPoolExecutor(COPIES) as pool:
            for line in pool.map(catch, VARIANTS):
                print(line, flush=True)
        # Last, in a copy that variants used, so this also shows that they left nothing behind.
        source.write_text(original)
        print(require("clean", check(first), PROVED), flush=True)
    print(f"Caught {len(VARIANTS)} variants in {time.monotonic() - start:.1f}s")


if __name__ == "__main__":
    main()
