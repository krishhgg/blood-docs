"""Edit real files while the update loop runs, and check when updates start and what they see.

Usage: check-watch.py WATCH-DRIVER. Each case has a folder and a process of its own.
"""

import mmap
import os
import random
import re
import resource
import shutil
import signal
import statistics
import subprocess
import sys
import tempfile
import threading
import time

# With so few open files a listing still works, but a watcher cannot be made.
FEW = 6

LINE = re.compile(r"(\d+) (\d+) (\d+) (\d+) (\d+) \[(.*)\]")


def check(good, what):
    if not good:
        raise AssertionError(what)
    print(f"ok {what}", flush=True)


def write(path, text, mode="w"):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, mode) as f:
        f.write(text)


def fill(content, count, per=100):
    for i in range(count):
        write(f"{content}/d{i // per}/p{i}.md", "x")


class Loop:
    """The driver, with every update it reports as (start, end, files, bytes, problems, probes)."""

    def __init__(self, root, content="docs", busy=0, cache="", files=1000, per=100, limit=None):
        self.root, self.content = root, f"{root}/{content}"
        fill(self.content, files, per)
        write(self.content + "/probe.md", "0")
        before = (lambda: resource.setrlimit(resource.RLIMIT_NOFILE, (limit, limit))) if limit else None
        self.process = subprocess.Popen([DRIVER, root, self.content, str(busy), cache], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, preexec_fn=before)
        self.updates = []
        self.reader = threading.Thread(target=self.read, daemon=True)
        self.reader.start()
        self.settle(1)

    def read(self):
        for line in self.process.stdout:
            self.updates.append((*map(int, (m := LINE.match(line)).groups()[:5]), m[6]))

    def settle(self, least=0, quiet=0.4, limit=20):
        """Wait until there are at least so many updates and no new one for a while."""
        end = time.monotonic() + limit
        seen, since = -1, time.monotonic()
        while time.monotonic() < end:
            if len(self.updates) != seen:
                seen, since = len(self.updates), time.monotonic()
            if seen >= least and time.monotonic() - since > quiet:
                return
            time.sleep(0.002)
        raise AssertionError(f"no update within {limit} s, {seen} of {least}")

    def expect(self, probes, changed_at, what, wait=0.4):
        """An update that began after the last change must have seen the final state.

        The short time is on purpose: after about a second, looking at all files finds what a watcher missed."""
        size = files = 0
        for folder, _, names in os.walk(self.content, followlinks=True):
            for name in names:
                files, size = files + 1, size + os.path.getsize(f"{folder}/{name}")
        end = time.monotonic() + wait
        while time.monotonic() < end:
            for start, _, count, total, _, seen in self.updates:
                if start >= changed_at and (count, total, seen) == (files, size, probes):
                    print(f"ok {what} ({(start - changed_at) / 1e6:.0f} ms)", flush=True)
                    return (start - changed_at) / 1e6
            time.sleep(0.002)
        raise AssertionError(f"{what}: nobody saw {files} files, {size} bytes, [{probes}]. Last: {self.updates[-3:]}")

    def cpu(self):
        with open(f"/proc/{self.process.pid}/stat") as f:
            fields = f.read().rsplit(") ", 1)[1].split()
        return (int(fields[11]) + int(fields[12])) / os.sysconf("SC_CLK_TCK")

    def stop(self, how=signal.SIGINT):
        began = time.monotonic()
        self.process.send_signal(how)
        code = self.process.wait(timeout=10)
        took = time.monotonic() - began
        self.reader.join(5)
        assert code == 0, f"exit {code}"
        self.stderr = self.process.stderr.read()
        return took

    def __enter__(self):
        return self

    def __exit__(self, *_):
        if self.process.poll() is None:
            self.process.kill()
            self.process.wait()


def now():
    return time.monotonic_ns()


def saves(root, files=1000):
    """How long an ordinary save takes to start an update, for three ways to save."""
    with Loop(root, files=files) as loop:
        probe = loop.content + "/probe.md"

        def in_place(text):
            write(probe, text)

        def rename(text):
            write(probe + ".tmp", text)
            os.rename(probe + ".tmp", probe)

        def backup(text):
            os.rename(probe, probe + "~")
            write(probe, text)
            os.remove(probe + "~")

        for name, save in (("in place", in_place), ("by rename", rename), ("with a backup", backup)):
            delays, before = [], len(loop.updates)
            for i in range(60):
                text = f"{name}{i}"
                save(text)
                at = now()
                while not (loop.updates and loop.updates[-1][5] == text):
                    assert now() - at < 5e9, f"{name}: the save was not seen"
                    time.sleep(0.001)
                delays.append((loop.updates[-1][0] - at) / 1e6)
                time.sleep(random.uniform(0.02, 0.06))
            loop.settle()
            print(f"ok saves {name}: median {statistics.median(delays):.1f} ms, worst {max(delays):.1f} ms, {len(loop.updates) - before} updates for 60 saves, {files:,} files", flush=True)
        # The safety net must not ring for what an update has seen.
        count = len(loop.updates)
        time.sleep(2.5)
        check(len(loop.updates) == count, "no update without a change")


def many(root):
    saves(root, 10000)


def folders(root):
    """The content folder goes away and comes back in several ways."""
    with Loop(root) as loop:
        shutil.rmtree(loop.content)
        time.sleep(1)
        check(loop.updates[-1][4] > 0, "without a content folder the update says so")
        count = len(loop.updates)
        time.sleep(1.5)
        check(len(loop.updates) == count, "and it is not repeated")
        fill(loop.content, 1000)
        write(loop.content + "/probe.md", "back")
        loop.expect("back", now(), "a content folder made again is seen", wait=0.8)
        loop.settle()
        write(loop.content + "/probe.md", "edited")
        loop.expect("edited", now(), "and so is an edit in it")
        loop.settle()
        os.rename(loop.content, loop.content + "-old")
        fill(loop.content, 1000)
        write(loop.content + "/probe.md", "other")
        loop.expect("other", now(), "a folder in place of a moved one is seen", wait=0.8)
        loop.settle()
        write(loop.content + "/probe.md", "other2")
        loop.expect("other2", now(), "and so is an edit in it")
        loop.settle()
        count = len(loop.updates)
        write(loop.content + "-old/probe.md", "no")
        time.sleep(1.5)
        check(len(loop.updates) == count, "the moved folder no longer counts")


def nested(root):
    with Loop(root) as loop:
        for i in range(20):
            os.makedirs(f"{loop.content}/n{i}/a/b/c")
            write(f"{loop.content}/n{i}/a/b/c/page.md", f"{i}")
        last = now()
        loop.expect("0", last, "files in new nested folders are seen")
        loop.settle()
        write(f"{loop.content}/n7/a/b/c/page.md", "changed")
        loop.expect("0", now(), "and so is an edit in one")
        loop.settle()
        # A link to a folder inside the content: the same file under two addresses.
        os.symlink("../n7/a", loop.content + "/d0/link")
        loop.expect("0", now(), "a link to a folder inside the content is seen")
        loop.settle()
        write(loop.content + "/d0/link/b/c/page.md", "through the link")
        loop.expect("0", now(), "and so is an edit through it")
        os.rename(loop.content + "/n7", loop.content + "/n77")
        os.remove(loop.content + "/d0/link")
        write(loop.content + "/n77/a/b/c/page.md", "in the renamed folder!")
        loop.expect("0", now(), "and an edit in a renamed folder")


def storms(root):
    """Many saves, also while the process is stopped, so that the system drops events."""
    with Loop(root) as loop:
        for stopped in (False, True):
            if stopped:
                loop.process.send_signal(signal.SIGSTOP)
            before, began = len(loop.updates), now()
            for k in range(2, 22):
                for i in range(1000):
                    path = f"{loop.content}/d{i // 100}/p{i}.md"
                    write(path + "~", "y" * (k + 10 * stopped))
                    os.rename(path + "~", path)
            last = now()
            if stopped:
                loop.process.send_signal(signal.SIGCONT)
            loop.expect("0", last, f"20,000 saves in {(last - began) / 1e6:.0f} ms, {'process stopped' if stopped else 'process running'}", wait=2)
            loop.settle()
            print(f"   {len(loop.updates) - before} updates", flush=True)
            write(loop.content + "/probe.md", "0")
            loop.expect("0", now(), "an edit after it")
            loop.settle()
    with Loop(root + "/slow", busy=300) as loop:
        begun = len(loop.updates)
        for i in range(400):
            write(loop.content + "/probe.md", f"s{i}")
            time.sleep(0.005)
        loop.expect("s399", now(), "a steady stream of saves with updates of 300 ms", wait=2)
        loop.settle(quiet=0.8)
        mine = loop.updates[begun - 1:]
        check(all(a[1] <= b[0] for a, b in zip(mine, mine[1:])), "no two updates at once")
        gaps = [(b[0] - a[1]) / 1e6 for a, b in zip(mine[1:], mine[2:])]
        check(max(gaps) < 60, f"while saves go on, the next one starts at most {max(gaps):.0f} ms after the last")
        check(len(mine) - 1 < 12, f"{len(mine) - 1} updates for 400 saves")


def without(root):
    """No watcher can be made, or not for every folder."""
    with Loop(root + "/fds", limit=FEW) as loop:
        delays = []
        for i in range(20):
            time.sleep(random.uniform(0, 0.25))
            write(loop.content + "/probe.md", f"w{i}")
            delays.append(loop.expect(f"w{i}", now(), f"without a watcher, save {i}", wait=2))
        loop.settle(quiet=0.8)
        count = len(loop.updates)
        # Long enough for another attempt to watch, which comes every 10 seconds.
        time.sleep(11)
        check(len(loop.updates) == count, "no update without a change")
        loop.stop()
        check(loop.stderr.count("Cannot watch") == 1 and loop.stderr.count("\n") == 1, "one line says that there is no watcher")
        print(f"ok without a watcher: median {statistics.median(delays):.0f} ms, worst {max(delays):.0f} ms", flush=True)
    with Loop(root + "/part") as loop:
        closed = loop.content + "/closed"
        os.mkdir(closed, 0)
        write(loop.content + "/probe.md", "p")
        time.sleep(1.5)
        write(loop.content + "/probe.md", "p2")
        loop.settle(quiet=0.8)
        check(loop.updates[-1][5] == "p2" and loop.updates[-1][4] == 1, "a folder that cannot be read is a problem, and other edits are seen")
        count = len(loop.updates)
        time.sleep(11)
        check(len(loop.updates) == count, "another attempt to watch does not start an update")
        os.chmod(closed, 0o755)
        write(closed + "/new.md", "n")
        loop.expect("p2", now(), "after it can be read, it is seen", wait=2)


def lost(root):
    """The watcher stops working. The long wait between two looks beside a watcher must not stay."""
    # With so many folders one look takes long, so the next one beside a watcher is seconds away.
    with Loop(root, files=10000, per=1) as loop:
        os.mkdir(loop.content + "/closed", 0)
        loop.settle(2)
        for i in range(3):
            write(loop.content + "/probe.md", f"l{i}")
            # Alone, the wait is 20 times as long as a look. Beside a watcher it is 100 times. An update of the
            # stand-in is one look too, so the limit also holds on a busy machine.
            look = max(end - start for start, end, *_ in loop.updates) / 1e9
            loop.expect(f"l{i}", now(), f"an edit after the watcher was lost, 10,000 folders, {look * 1000:.0f} ms a look", wait=0.5 + 25 * look)
            loop.settle()
        os.chmod(loop.content + "/closed", 0o755)


def retries(root):
    """Connecting again and again leaves nothing behind, whether it works or not."""
    def used(pid):
        with open(f"/proc/{pid}/statm") as f:
            return int(f.read().split()[1]) * os.sysconf("SC_PAGE_SIZE") // 1024

    for name, limit, closed in (("every folder watched", None, False), ("a folder that cannot be watched", None, True), ("no watcher possible", FEW, False)):
        content = f"{root}/{limit}{closed}/docs"
        fill(content, 1000)
        if closed:
            os.mkdir(content + "/closed", 0)
        before = (lambda: resource.setrlimit(resource.RLIMIT_NOFILE, (limit, limit))) if limit else None
        with subprocess.Popen([DRIVER, os.path.dirname(content), content, "0", "", "connect"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, preexec_fn=before) as process:
            seen, last = {}, 0
            for line in process.stdout:
                last = int(line)
                if last in (100, 300, 900):
                    # The driver pauses here for half a second.
                    seen[last] = (len(os.listdir(f"/proc/{process.pid}/fd")), used(process.pid))
        if closed:
            os.chmod(content + "/closed", 0o755)
        assert process.returncode == 0 and last == 999, f"exit {process.returncode} after {last}"
        files, memory = zip(*seen.values())
        check(max(files) == min(files) and memory[-1] - memory[0] < 1024,
              f"{name}: after 100, 300 and 900 attempts {files} open files and {memory} KB")


def traps(root):
    """An update that traps ends the program. Otherwise it would look alive and never update again."""
    with Loop(root) as loop:
        write(loop.content + "/probe.md", "trap")
        code = loop.process.wait(timeout=5)
        text = loop.process.stderr.read()
        check(code == 101 and text.strip(), f"a trap in an update ends the program with exit code {code}: {text.strip().splitlines()[0] if text.strip() else 'no message'}")


def unheard(_):
    """The system reports no event for a write to mapped memory. Only looking at all files finds it."""
    with tempfile.TemporaryDirectory(prefix="blood-docs-watch-") as root, Loop(root) as loop:
        write(loop.content + "/probe.md", "first")
        loop.expect("first", now(), "an ordinary save")
        loop.settle()
        for text in (b"other", b"third"):
            with open(loop.content + "/probe.md", "r+b") as f, mmap.mmap(f.fileno(), 0) as m:
                m[:] = text
                m.flush()
                changed = now()
                took = loop.expect(text.decode(), changed, "a change without an event", wait=3)
            check(took > 30, "it took a look at all files")
            loop.settle()


def config(root):
    with Loop(root) as loop:
        for name, text in (("blood-docs.toml", 'title = "A"\n'), ("blood-docs.toml", 'title = "B"\n')):
            write(f"{root}/{name}", text)
            loop.expect("0", now(), "a changed configuration rings")
            loop.settle()
        os.remove(f"{root}/blood-docs.toml")
        loop.expect("0", now(), "and so does a removed one")


def rest(root):
    """No work without a change, and no ring for our own files."""
    with Loop(root, content=".", files=10000, cache=f"{root}/.blood-docs/state") as loop:
        os.makedirs(f"{root}/.blood-docs", exist_ok=True)
        write(loop.content + "/probe.md", "cache")
        loop.settle(quiet=1)
        check(os.path.exists(f"{root}/.blood-docs/state"), "the update writes its cache inside the content folder")
        count, cpu = len(loop.updates), loop.cpu()
        time.sleep(30)
        used = loop.cpu() - cpu
        check(len(loop.updates) == count, "and that does not ring")
        check(used < 0.45, f"at rest with 10,000 files: {used * 1000:.0f} ms of CPU in 30 s, {used / 0.3:.2f}% of a core")


def alone(root):
    with Loop(root, files=10000, limit=FEW) as loop:
        loop.settle(quiet=1)
        count, cpu = len(loop.updates), loop.cpu()
        time.sleep(30)
        used = loop.cpu() - cpu
        check(len(loop.updates) == count, "no update without a change, without a watcher")
        write(loop.content + "/probe.md", "alone")
        loop.expect("alone", now(), "an edit is seen, 10,000 files without a watcher", wait=2)
        loop.stop()
        check("Cannot watch" in loop.stderr, "there really was no watcher")
        check(0.3 < used < 2.1, f"at rest without a watcher: {used * 1000:.0f} ms of CPU in 30 s, {used / 0.3:.2f}% of a core")


def ends(root):
    """The process ends soon and cleanly whatever it is doing."""
    times = []
    for i in range(12):
        with Loop(f"{root}/{i}", files=300 if i % 2 else 10000, per=100 if i % 3 else 1, limit=FEW if i % 4 == 0 else None) as loop:
            time.sleep(0.05 * i)
            write(loop.content + "/probe.md", "end")
            time.sleep(0.003 * i)
            pid = loop.process.pid
            times.append(loop.stop(signal.SIGTERM if i % 2 else signal.SIGINT) * 1000)
            assert not os.path.exists(f"/proc/{pid}")
        shutil.rmtree(f"{root}/{i}")
    check(max(times) < 1500, f"12 ends at different moments: median {statistics.median(times):.0f} ms, worst {max(times):.0f} ms")


def main():
    cases = [saves, many, folders, nested, storms, without, lost, retries, traps, unheard, config, rest, alone, ends]
    wanted = sys.argv[2:]
    failed = []
    # Together they would disturb the times, so one after another.
    for case in [c for c in cases if not wanted or c.__name__ in wanted]:
        print(f"-- {case.__name__}", flush=True)
        with tempfile.TemporaryDirectory(prefix="blood-docs-watch-", dir=os.environ.get("WATCH_DIR")) as root:
            try:
                case(os.path.realpath(root))
            except (AssertionError, OSError, subprocess.SubprocessError) as err:
                print(f"FAIL {case.__name__}: {err}", flush=True)
                failed.append(case.__name__)
    print(f"FAIL: {', '.join(failed)}" if failed else "PASS")
    sys.exit(bool(failed))


DRIVER = os.path.abspath(sys.argv[1])
main()
