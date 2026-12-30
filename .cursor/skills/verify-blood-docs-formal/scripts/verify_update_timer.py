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
    ("run two updates at once", RUNNING, "", "two-at-once after +2 Tick, +0 Change, +2 Tick"),
    ("let every change move the limit", FIRST, "    t.first = .Some(now)\n", "alarm after +4 Change"),
    ("keep the running mark after an update", ENDED, "", "forgotten after +2 Tick, +0 Change, +0 End"),
    ("lose a change at the moment of a start", FIRST, "    if t.is_running && now == t.last { return .Nothing }\n" + FIRST, "forgotten after +5 Change, +0 Change, +0 End"),
    ("lose a change at the moment of an end", ENDED, ENDED + "    if t.last == now { t.first = .None }\n", "forgotten after +2 Tick, +0 Change, +0 End"),
    ("treat a late tick as if it were on time", DUE, "if now != due {", "alarm after +3 Tick"),
    ("let a late tick wait once more", DUE,
     "if now > due && now < first.saturating_add(t.limit) { return .WaitUntil(now + 1u64) }\n    " + DUE,
     "too-late after +0 Change, +3 Tick"),
    ("update again for a change already seen", SEEN, "", "no-reason after +2 Tick, +0 End"),
    ("start one moment late", DUE, "if now <= due {", "alarm after +2 Tick"),
    ("start without waiting", DUE, "if false {", "too-early after +0 Change"),
]

STEP = re.compile(r"TimerAction \{ after: (\d+), told: Told\.(\w+) \}")


def check(work):
    """Return the model's one-line result."""
    run = subprocess.run([BLOOD, "test", TESTS, "-k", "formal:"], cwd=work, text=True,
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if run.returncode == 0 and "executed=1 passed=1" in run.stdout and "refused=0" in run.stdout:
        return "PROVED"
    found = re.search(r"^VIOLATED (\S+) AFTER (.*)$", run.stdout, re.MULTILINE)
    if run.returncode != 1 or not found:
        raise SystemExit(f"Model did not run ({run.returncode})\n{run.stdout}")
    # Each step as the time since the last one and what the timer is told.
    return f"{found[1]} after {', '.join(f'+{after} {told}' for after, told in STEP.findall(found[2]))}"


def require(label, result, expected):
    if result != expected:
        raise SystemExit(f"{label}: expected {expected}\ngot {result}")
    print(f"{label}: {result}", flush=True)


def main():
    start = time.monotonic()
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
        # Last, so this also shows that the variants left nothing behind.
        source.write_text(original)
        require("clean", check(work), "PROVED")
    print(f"Caught {len(VARIANTS)} variants in {time.monotonic() - start:.1f}s")


if __name__ == "__main__":
    main()
