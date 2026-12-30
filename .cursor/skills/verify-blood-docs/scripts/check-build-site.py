"""Drives the release binary through the cases of features/build-site.md. Runs in an empty folder."""
import fcntl, os, random, resource, shutil, signal, stat, subprocess, sys, time
from pathlib import Path

assert __debug__ and os.geteuid() != 0
EXE = os.environ["BDOCS_BIN"]
LIST = ".blood-docs-files"
os.umask(0o022)
root = Path("site-cases")
root.mkdir()
os.chdir(root)


def build(status, *args, cwd=".", warns=False):
    result = subprocess.run([EXE, "build", *map(str, args)], cwd=cwd, capture_output=True, timeout=60)
    print(args, result.returncode, result.stdout, result.stderr, flush=True)
    assert result.returncode == status, result
    assert bool(result.stderr) == bool(status or warns)
    return (result.stderr if status or warns else result.stdout).decode()


def put(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data if isinstance(data, bytes) else data.encode())


def tree(folder):
    found = {}
    for base, folders, names in os.walk(folder):
        for name in folders:
            found[os.path.relpath(os.path.join(base, name), folder)] = "folder"
        for name in names:
            path = os.path.join(base, name)
            found[os.path.relpath(path, folder)] = os.readlink(path) if os.path.islink(path) else open(path, "rb").read()
    return found


def clean(project):
    """What a build of the same content leaves when it has no cache and no old site."""
    shutil.rmtree("clean", ignore_errors=True)
    shutil.copytree(f"{project}/docs", "clean/docs")
    build(0, "clean")
    return tree("clean/dist")


# No configuration, the current folder, and ordinary permissions.
put("a/docs/index.md", "# Home\n\n[Next](next.md) ![x](x.svg)\n")
put("a/docs/next.md", "# Next\n")
put("a/docs/x.svg", "<svg/>")
os.chmod("a/docs/x.svg", 0o600)
assert build(0, cwd="a").startswith("Built 2 pages and 1 asset in dist: 7 files written")
for base, folders, names in os.walk("a/dist"):
    assert all(stat.S_IMODE(os.stat(os.path.join(base, n)).st_mode) == 0o755 for n in folders)
    assert all(stat.S_IMODE(os.stat(os.path.join(base, n)).st_mode) == 0o644 for n in names)
site = tree("a/dist")
assert set(site) - {n for n in site if n.startswith("assets")} >= {"index.html", "next", "next/index.html", "x.svg", LIST}

# Arguments.
for args, reason in [(["a", "b"], "one project folder"), (["--out"], "needs a path"), (["--fast"], "unknown option"),
                     (["a", "--out", "-x"], "./-x"), (["a", "--out", "x", "--out", "y"], "more than once")]:
    assert reason in build(2, *args)
assert "BD_BUILD_FOLDER" in build(1, "missing")
assert "BD_BUILD_FOLDER" in build(1, "a/docs")

# Folders that hold the content or would be read as content.
before = tree("a")
for out in ["a", "a/docs", "a/docs/site", ".", "a/docs/../docs"]:
    assert "BD_BUILD_OUTPUT" in build(1, "a", "--out", out)
    assert tree("a") == before

# Files that are not ours.
put("mine/notes.txt", "mine")
assert "did not write" in build(1, "a", "--out", "mine")
assert tree("mine") == {"notes.txt": b"mine"}
for name, data in [("extra.txt", "mine"), ("index.html", "edited"), (LIST, "damaged")]:
    put(f"a/dist/{name}", data)
    changed = tree("a/dist")
    assert build(1, "a").startswith(f"a/dist/{name}:1:1: error: BD_BUILD_OUTPUT ")
    assert tree("a/dist") == changed
    if name in site:
        put(f"a/dist/{name}", site[name])
    else:
        os.unlink(f"a/dist/{name}")
os.unlink("a/dist/index.html")
os.symlink("../docs/next.md", "a/dist/index.html")
assert "BD_BUILD_OUTPUT" in build(1, "a")
os.unlink("a/dist/index.html")
build(0, "a")
assert tree("a/dist") == site

# Things that are not regular files. A pipe must not be waited for, or taken for an empty file.
put("a/docs/.nojekyll", "")
build(0, "a")
os.unlink("a/docs/.nojekyll")
for name in [".nojekyll", LIST]:
    data = open(f"a/dist/{name}", "rb").read()
    os.unlink(f"a/dist/{name}")
    os.mkfifo(f"a/dist/{name}")
    message = build(1, "a")
    assert message.startswith(f"a/dist/{name}:1:1: error: BD_BUILD_OUTPUT ") and "Nothing was " in message
    assert stat.S_ISFIFO(os.lstat(f"a/dist/{name}").st_mode)
    os.unlink(f"a/dist/{name}")
    put(f"a/dist/{name}", data)
build(0, "a")
assert tree("a/dist") == site

# A stage with somebody's file in it, also under a name that a build uses, and one that a killed build left.
# Theirs stays with a warning. What a build left is deleted. Nothing stops the build.
page = site["index.html"]
stage = "a/dist/.blood-docs-stage"
for name, data in [("notes.txt", "mine"), ("new/index.html", "mine"), ("old/index.html", page), ("new/notes.txt", page), ("both", "mine")]:
    put(f"{stage}/new/x.svg", site["x.svg"])
    put(f"{stage}/{name}", data)
    put("a/docs/index.md", f"# Edited for {name}\n")
    assert build(0, "a", warns=True).startswith(f"{stage}/{name}:1:1: warning: BD_BUILD_LEFTOVER ")
    left = tree(stage)
    assert left.pop(name) == (b"mine" if data == "mine" else data) and set(left) <= {"new", "old"}
    build(0, "a", "--out", "a/clean")
    shutil.rmtree(stage)
    assert tree("a/dist") == tree("a/clean")
    shutil.rmtree("a/clean")
put("a/docs/index.md", "# Home\n\n[Next](next.md) ![x](x.svg)\n")
build(0, "a")
assert tree("a/dist") == site
for name, data in [("new/index.html", page), ("new/index.html", ""), ("new/index.html", page[:100]), ("both", site[LIST][:90]), ("after", "")]:
    put(f"{stage}/{name}", data)
    build(0, "a")
    assert tree("a/dist") == site

# The output may not be a link, and nothing is created behind one.
os.symlink("../nowhere", "a/linked")
assert "symbolic link to nowhere" in build(1, "a", "--out", "a/linked")
assert not os.path.exists("nowhere")
os.unlink("a/linked")
os.makedirs("target/sub")
os.symlink("../target", "a/linked")
for out in ["a/linked", "a/linked/.", "a/linked/sub/.."]:
    assert "symbolic link" in build(1, "a", "--out", out)
    assert tree("target") == {"sub": "folder"}
os.unlink("a/linked")

# Content that is refused, always before the output changes.
put("secret.txt", "secret")
os.symlink("../../secret.txt", "a/docs/bad")
assert build(1, "a").startswith("a/docs/bad:1:1: error: BD_BUILD_LINK ")
os.unlink("a/docs/bad")
os.symlink(".", "a/docs/bad")
assert "leads back" in build(1, "a")
os.unlink("a/docs/bad")
os.mkfifo("a/docs/bad")
assert "BD_BUILD_SPECIAL_FILE" in build(1, "a")
os.unlink("a/docs/bad")
for name in ["C:evil.txt", "aux.txt", "a|b.txt"]:
    put(f"a/docs/{name}", "x")
    assert "BD_SITE_OUTPUT_PATH" in build(1, "a")
    os.unlink(f"a/docs/{name}")
try:
    put(b"a/docs/\xff.md".decode("utf-8", "surrogateescape"), "x")
    assert "BD_BUILD_NAME" in build(1, "a")
    os.unlink(b"a/docs/\xff.md")
except OSError as error:
    print("this disk refuses names that are not UTF-8:", error)
for text, where in [("---\nslug: /C:/evil\n---\n# Bad\n", "a/docs/bad.md:2:"), ("# Bad\n\n[x](gone.md)\n", "a/docs/bad.md:3:"),
                    (b"a" * (4 * 1024 * 1024 + 1), "a/docs/bad.md:1:1: error: BD_BUILD_READ")]:
    put("a/docs/bad.md", text)
    assert build(1, "a").startswith(where)
os.unlink("a/docs/bad.md")
assert tree("a/dist") == site

# A folder that cannot be written.
os.chmod("a/dist", 0o500)
put("a/docs/next.md", "# Changed\n")
assert "BD_BUILD_WRITE" in build(1, "a")
os.chmod("a/dist", 0o755)
assert tree("a/dist") == site

# Two builds at once.
fd = os.open("a/dist", os.O_RDONLY)
fcntl.flock(fd, fcntl.LOCK_EX)
assert "another build" in build(1, "a")
os.close(fd)
build(0, "a")

# Only what changed is written, which includes the three files of the search index, and broken links are reported again although no page is compiled.
cache = "a/.blood-docs/cache"
site = tree("a/dist")
assert " 0 files written, 7 unchanged, 0 removed" in build(0, "a")
put("a/docs/next.md", "# Changed\n\nMore.\n")
assert " 3 files written, 4 unchanged, 1 removed" in build(0, "a")
assert tree("a/dist") == clean("a")
put("a/docs/next.md", "# Changed\n\n## Gone\n")
put("a/docs/index.md", "# Home\n\n[Next](next.md#gone) ![x](x.svg)\n")
build(0, "a")
put("a/docs/next.md", "# Changed\n")
broken = build(1, "a")
assert broken.startswith("a/docs/index.md:3:8: error: BD_SITE_BROKEN_ANCHOR ")
assert build(1, "a") == broken
put("a/docs/next.md", "# Changed\n\n## Gone\n")

# A warning about a page that did not change names the file from where this command was started.
put("w/docs/index.md", "# Home\n\n<b>raw</b>\n")
put("w/blood-docs.toml", "[markdown]\nstrict_links = false\n")
for args, cwd, start in [(["w"], ".", "w/"), ([], "w", ""), ([".."], "w/docs", "../"), ([os.path.abspath("w")], ".", os.path.abspath("w") + "/"), (["w", "--out", "w/other"], ".", "w/"), (["w"], ".", "w/")]:
    for _ in range(2):
        result = subprocess.run([EXE, "build", *args], cwd=cwd, capture_output=True, check=True, timeout=60)
        assert result.stderr.decode().startswith(f"{start}docs/index.md:3:1: warning: BD_MD_RAW_HTML "), (args, result.stderr)

# What a configuration says without effect is named, also when nothing changed, and errors name their line.
put("c/docs/index.md", "# Home\n")
put("c/blood-docs.toml", '[site]\ntitle = "T"\n\n[verions]\nenabled = true\n\n[rss]\nenabled = true\n')
for cwd, args, file in [(".", ["c"], "c/blood-docs.toml"), ("c", [], "blood-docs.toml"), (".", ["c"], "c/blood-docs.toml")]:
    assert build(0, *args, cwd=cwd, warns=True) == (
        f"{file}:1:2: warning: BD_CFG_UNKNOWN_KEY unknown key [site], so it changes nothing\n  hint: 'title' belongs above the first [section] of the file\n"
        f"{file}:4:2: warning: BD_CFG_UNKNOWN_KEY unknown key [verions], so it changes nothing\n  hint: did you mean 'versions'?\n"
        f"{file}:7:2: warning: BD_CFG_NO_EFFECT rss has no effect yet\n")
put("c/blood-docs.toml", '[search]\nenabled = "yes"\n')
assert build(1, "c").startswith("c/blood-docs.toml:2:1: error: BD_CFG_TYPE search.enabled: expected boolean\n")

# A cache that is old, damaged, or from another program never changes the result.
build(0, "a")
shutil.copytree(cache, "old-cache")
site = tree("a/dist")
for case in ["old", "missing", "no pack", "no state", "damaged pack", "damaged state", "foreign pack", "foreign state", "foreign file", "other program"]:
    put("a/docs/next.md", f"# Changed\n\n## Gone\n\n{case}\n")
    if case == "old":
        build(0, "a")
        put("a/docs/index.md", f"# Home {case}\n\n[Next](next.md#gone) ![x](x.svg)\n")
        shutil.rmtree(cache)
        shutil.copytree("old-cache", cache)
    elif case == "missing":
        shutil.rmtree("a/.blood-docs")
    elif case.startswith("no "):
        for name in os.listdir(cache):
            if name.startswith("pages-" if case == "no pack" else "state"):
                os.unlink(f"{cache}/{name}")
    elif case.startswith("damaged"):
        for name in os.listdir(cache):
            if name.startswith("pages-" if case == "damaged pack" else "state"):
                data = bytearray(open(f"{cache}/{name}", "rb").read())
                for at in range(40, len(data), 97):
                    data[at] ^= 1
                put(f"{cache}/{name}", bytes(data))
        put("a/docs/new.md", f"# New {case}\n")
    elif case.startswith("foreign"):
        names = [n for n in os.listdir(cache) if n.startswith({"foreign pack": "pages-", "foreign state": "state"}.get(case, "?"))] or ["notes"]
        put(f"{cache}/{names[0]}", "my own file, longer than any mark")
    elif case == "other program":
        shutil.copy2(EXE, "copy")
        subprocess.run([os.path.abspath("copy"), "build", "a"], check=True, stdout=subprocess.DEVNULL)
    result = subprocess.run([EXE, "build", "a"], capture_output=True, timeout=60)
    print(case, result, flush=True)
    assert result.returncode == 0
    # With somebody else's state it is not our folder, so it is left alone, with a warning.
    assert (b"BD_BUILD_CACHE" in result.stderr) == (case == "foreign state")
    assert tree("a/dist") == clean("a")
    if case.startswith("foreign"):
        assert tree(cache)[names[0]] == b"my own file, longer than any mark"
        shutil.rmtree("a/.blood-docs")
        build(0, "a")
# A huge state is not read into memory.
size = 512 << 20
os.truncate(f"{cache}/state", size)
limit = lambda: resource.setrlimit(resource.RLIMIT_AS, (size, size))
result = subprocess.run([EXE, "build", "a"], capture_output=True, preexec_fn=limit, timeout=60)
print("huge state", result, flush=True)
assert result.returncode == 0 and not result.stderr and os.path.getsize(f"{cache}/state") < size
assert tree("a/dist") == clean("a")

# A cache folder that is a link to nowhere is not made.
put("l/docs/index.md", "# Home\n")
os.mkdir("l/.blood-docs")
os.symlink(os.path.abspath("nowhere"), "l/.blood-docs/cache")
assert "l/.blood-docs/cache:1:1: warning: BD_BUILD_CACHE this is a symbolic link to nowhere" in build(0, "l", warns=True)
assert not os.path.exists("nowhere") and tree("l/dist") == clean("l")

# An edit of the output is found right after the build that wrote the file and after one that read it,
# also when the edit keeps the size and puts the time back. Without the cache it is still found.
shutil.rmtree("a/.blood-docs", ignore_errors=True)
page = "a/dist/next/index.html"
for n in range(20):
    put("a/docs/next.md", f"# Changed\n\n## Gone\n\nround {n}\n")
    for _ in range(1 + n % 3):
        build(0, "a")
    ours, times = open(page, "rb").read(), os.stat(page)
    with open(page, "r+b") as file:
        file.write(ours.replace(b"round", b"mine!"))
    if n % 2:
        os.utime(page, ns=(times.st_atime_ns, times.st_mtime_ns))
    assert "this file changed after Blood Docs wrote it" in build(1, "a")
    shutil.rmtree("a/.blood-docs")
    assert "this file changed after Blood Docs wrote it" in build(1, "a")
    with open(page, "r+b") as file:
        file.write(ours)
assert " 0 files written, " in build(0, "a")

# Builds that start together in a folder that does not exist yet: one of them always works.
for n in range(10):
    children = [subprocess.Popen([EXE, "build", "a", "--out", f"new{n}/site"], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE) for _ in range(3)]
    messages = [child.communicate()[1] for child in children]
    assert any(child.returncode == 0 for child in children), messages
    assert all(child.returncode == 0 or b"another build" in message for child, message in zip(children, messages)), messages
    assert tree(f"new{n}/site") == tree("a/dist")

# Killed builds. Each round changes the content, kills a build, sometimes changes it again, and compares
# the next build with a clean one. Only a half written file may stay, with a warning.
seed = int(os.environ.get("SEED", time.time_ns() % 1_000_000))
print("seed", seed, flush=True)
rng = random.Random(seed)
pages = {}


def change():
    for _ in range(rng.randint(1, 60)):
        name = f"s{rng.randrange(6)}/p{rng.randrange(40)}.md"
        if name in pages and rng.random() < 0.4:
            del pages[name]
            os.unlink(f"k/docs/{name}")
        else:
            title = rng.randrange(1000) if name not in pages or rng.random() < 0.1 else pages[name].split()[2]
            pages[name] = f"# Page {title}\n\n" + "Some text. " * rng.randrange(200) + "\n"
            put(f"k/docs/{name}", pages[name])


put("k/docs/index.md", "# Home\n")
for _ in range(4):
    change()
start = time.monotonic()
build(0, "k")
usual = time.monotonic() - start
hit = 0
left = 0
for _ in range(40):
    change()
    child = subprocess.Popen([EXE, "build", "k"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(rng.random() * usual * 1.2)
    child.send_signal(signal.SIGKILL)
    hit += child.wait() == -signal.SIGKILL
    left += os.path.exists("k/dist/.blood-docs-stage")
    if rng.random() < 0.5:
        change()
    # Other work on the computer changes how long a build takes, so the next kill goes by this one.
    start = time.monotonic()
    result = subprocess.run([EXE, "build", "k"], capture_output=True, timeout=60)
    usual = time.monotonic() - start
    print(result, flush=True)
    assert result.returncode == 0
    for line in result.stderr.decode().splitlines():
        assert " warning: BD_BUILD_LEFTOVER " in line
    if result.stderr:
        shutil.rmtree("k/dist/.blood-docs-stage")
        build(0, "k")
    assert tree("k/dist") == clean("k")
print(f"PASS {hit} of 40 builds were killed, {left} while writing")
assert hit > 5
