"""Require the model check of the update timer to catch each broken variant, then to pass."""

import os
from pathlib import Path
import re
import subprocess
import tempfile
import time


SKILL = Path(__file__).resolve().parents[1]
STAGER = SKILL.parent / "verify-blood-docs/scripts/verify-blood-docs.sh"
BLOOD = os.environ.get("BLOOD_BIN", "blood")
TESTS = "pkg/cli/src/update_timer_tests.blood"

ENDED = "    t.is_running = false\n"
RUNNING = "    if t.is_running { return .Nothing }\n"
FIRST = "    if t.first.is_none() { t.first = .Some(now) }\n"
DUE = "if now < due {"
SEEN = "    t.first = .None\n"

# Name, the text to replace, its replacement, and the exact first counterexample.
VARIANTS = [
    ("lose a change during an update", ENDED, ENDED + "    t.first = .None\n", "forgotten after +2 Tick, +0 Change, +0 End"),
    ("start the next update while one runs", RUNNING, "    if t.is_running && now < t.last.saturating_add(t.quiet) { return .Nothing }\n",
     "two-at-once after +2 Tick, +0 Change, +2 Tick"),
    ("forget that one runs", RUNNING, "", "alarm after +2 Tick, +0 Change"),
    ("let every change move the limit", FIRST, "    t.first = .Some(now)\n", "alarm after +4 Change"),
    ("keep the running mark after an update", ENDED, "", "forgotten after +2 Tick, +0 Change, +0 End"),
    ("lose a change at the moment of a start", FIRST, "    if t.is_running && now == t.last { return .Nothing }\n" + FIRST, "forgotten after +5 Change, +0 Change, +0 End"),
    ("lose a change at the moment of an end", ENDED, ENDED + "    if t.last == now { t.first = .None }\n", "forgotten after +2 Tick, +0 Change, +0 End"),
    ("treat a late tick as if it were on time", DUE, "if now != due {", "too-late after +3 Tick"),
    ("let a late tick wait once more", DUE,
     "if now > due && now < first.saturating_add(t.limit) { return .WaitUntil(now + 1u64) }\n    " + DUE,
     "too-late after +3 Tick"),
    ("update again for a change already seen", SEEN, "", "no-reason after +2 Tick, +0 End"),
    ("start one moment late", DUE, "if now <= due {", "too-late after +2 Tick"),
    ("always wait for the limit", "std.num.min<u64>(t.last.saturating_add(t.quiet), first.saturating_add(t.limit))",
     "first.saturating_add(t.limit)", "alarm after +0 Change"),
    ("lose a change after a long silence", DUE,
     "if now - t.last > 3u64 * t.limit { t.first = .None; return .Nothing }\n    " + DUE, "forgotten after +250 Tick"),
    ("stop at a certain time of the clock", DUE,
     "if now > 9_000_000_000_000_000_000u64 { return .Nothing }\n    " + DUE, "clock-differs after +0 Change"),
    ("wake up every microsecond", DUE,
     "if due > now && due - now > 1_000u64 { return .WaitUntil(now + 1_000u64) }\n    " + DUE, "scale-differs after +0 Change"),
    ("start without waiting", DUE, "if false {", "too-early after +0 Change"),
]

# An example test with real times must catch these too.
LATE = "    if t.is_running && now - t.last > 3u64 * t.limit { return .Nothing }\n"
APART = "    if t.first is .Some(first) { if first != t.last && now - t.last >= 3u64 * t.limit { t.first = .None } }\n"
EXAMPLES = [
    ("lose a change late in a long update", FIRST, LATE + FIRST, "a change late in a long update",
     "old-times-differ after +5 Tick, +0 Change"),
    ("lose saves far apart in a long update", ENDED, APART + ENDED, "saves far apart in one long update",
     "forgotten after +2 Tick, +0 Change, +1 Change, +15 End"),
]
VARIANTS += [(name, before, after, expected) for name, before, after, _, expected in EXAMPLES]

STEP = r"TimerAction \{ after: (\d+), told: Told\.(\w+) \}"
SUMMARY = re.compile(r"(?:ok )?listed=\d+ picked=(\d+) executed=(\d+) passed=(\d+) failed=(\d+) skipped=(\d+) refused=(\d+)")


class Unclear(Exception):
    """The output does not show what one test did."""


def has_passed(code, output):
    """Whether exactly one test ran and passed (true) or failed (false). Everything else is unclear."""
    summaries = [line for line in output.splitlines() if re.search(r"\b(picked|refused)=", line)]
    counts = [tuple(map(int, found.groups())) if (found := SUMMARY.fullmatch(line)) else line for line in summaries]
    # picked, executed, passed, failed, skipped, refused
    if code == 0 and counts == [(1, 1, 1, 0, 0, 0)]:
        return True
    if code == 1 and counts == [(1, 1, 0, 1, 0, 0)]:
        return False
    raise Unclear(f"exit {code}, {counts}")


def example_result(code, output):
    return "passed" if has_passed(code, output) else "failed"


def model_result(code, output):
    """The model's result in one line, with each step as the time since the last one and what the timer is told."""
    found = [line for line in output.splitlines() if "VIOLATED" in line]
    if has_passed(code, output):
        if found:
            raise Unclear("passed with a counterexample")
        return "PROVED"
    if len(found) != 1:
        raise Unclear(f"{len(found)} counterexamples")
    trace = re.fullmatch(rf"VIOLATED (\S+) AFTER (\[{STEP}(?:, {STEP})*\])", found[0])
    if not trace:
        raise Unclear(f"steps that this script does not know: {found[0]}")
    fault, steps = trace[1], trace[2]
    return f"{fault} after {', '.join(f'+{after} {told}' for after, told in re.findall(STEP, steps))}"


def check_reader():
    """Outputs made up to look like a caught variant must not count as one."""
    def output(failed, refused, extra=""):
        return (f"VIOLATED forgotten AFTER [TimerAction {{ after: 2, told: Told.Tick }}{extra}]\n"
                f"listed=0 picked=1 executed=1 passed=0 failed={failed} skipped=0 refused={refused}\n")

    if model_result(1, output(1, 0)) != "forgotten after +2 Tick":
        raise SystemExit("The reader does not know a caught variant")
    for name, code, text in [
        ("a failed and a refused test", 1, output(1, 1)),
        ("only a refused test", 1, output(0, 1)),
        ("two failed tests", 1, output(2, 0)),
        ("another exit code", 101, output(1, 0)),
        ("a second summary in another shape", 1, output(1, 0) + "listed=0 picked=2 executed=1 passed=0 failed=1 skipped=0 refused=1 cached=1\n"),
        ("no summary", 1, output(1, 0).splitlines()[0]),
        ("an unknown step", 1, output(1, 0, ", TimerAction { after: 1, told: Told.Pause(3) }")),
        ("two counterexamples", 1, output(1, 0).splitlines()[0] + "\n" + output(1, 0)),
    ]:
        try:
            result = model_result(code, text)
        except Unclear as why:
            print(f"refused output with {name}: {why}", flush=True)
        else:
            raise SystemExit(f"Output with {name} counts as {result}")


def run_test(work, name, read):
    run = subprocess.run([BLOOD, "test", TESTS, "-k", name], cwd=work, text=True,
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    try:
        return read(run.returncode, run.stdout)
    except Unclear as why:
        raise SystemExit(f"Test '{name}' gave no clear result: {why}\n{run.stdout}")


def check(work):
    return run_test(work, "formal:", model_result)


def require(label, result, expected):
    if result != expected:
        raise SystemExit(f"{label}: expected {expected}\ngot {result}")
    print(f"{label}: {result}", flush=True)


def main():
    start = time.monotonic()
    check_reader()
    version = subprocess.check_output([BLOOD, "--version"], text=True).strip()
    if version.split()[:2] != ["blood", "0.0.23"]:
        raise SystemExit(f"Expected Blood 0.0.23, got {version}")
    with tempfile.TemporaryDirectory(prefix="bdocs-timer-") as scratch:
        work = Path(scratch)
        subprocess.run(["bash", STAGER, "stage", work], check=True)
        # The staged bench package needs an entry point before the workspace can load.
        (work / "pkg/bench/src/main.blood").write_text("namespace bdocs.bench\n\npub fn main() -> u8 { 0u8 }\n")
        source = work / "pkg/cli/src/update_timer.blood"
        original = source.read_text()
        for name, before, after, expected in VARIANTS:
            if original.count(before) != 1:
                raise SystemExit(f"Expected one place to {name}: {before}")
            source.write_text(original.replace(before, after))
            require(f"caught '{name}'", check(work), expected)
        for name, before, after, test, _ in EXAMPLES:
            source.write_text(original.replace(before, after))
            require(f"caught '{name}' by '{test}'", run_test(work, test, example_result), "failed")
        # Last, so this also shows that the variants left nothing behind.
        source.write_text(original)
        require("clean", check(work), "PROVED")
        for _, _, _, test, _ in EXAMPLES:
            require(f"clean by '{test}'", run_test(work, test, example_result), "passed")
    print(f"Caught {len(VARIANTS)} variants in {time.monotonic() - start:.1f}s")


if __name__ == "__main__":
    main()
