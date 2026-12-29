# Standalone Markdown Page

Build one HTML document from a Markdown file. Read the Quickstart offline, follow its contents and check that failures leave the last successful build in place.

## Sub-features

- Native fragment links for duplicate and Unicode headings, optional nested contents and escaped page metadata.
- Embedded light and dark styles, keyboard navigation and a script-free article.
- Refusal of arguments that are not valid UTF-8, so a damaged name never selects a different file.
- Specific messages for rejected arguments, sources and outputs.
- Bounded UTF-8 input, file identity checks and atomic replacement in an existing directory.

## How to get to it (user POV)

Run `mkdir -p dist` followed by `./blood-docs build --page docs/quickstart.md --out dist/quickstart.html`. Open the file directly in a browser. Follow the [Quickstart](../../../../docs/quickstart.md) through the broken frontmatter example and reload the repaired page.

## Driving it with verify-blood-docs.sh

After launch and doctor, run from the repository root as an unprivileged user with Python 3.8+ on Linux or macOS. Use a fresh run ID. The `page-cases` and `page-names` drives run the release binary for each fixture and record commands, exit codes and diagnostics in their `.stdout` files.

```sh
(
set -eu
SCRIPT=.cursor/skills/verify-blood-docs/scripts/verify-blood-docs.sh
ROOT="/tmp/blood-docs-verify-scratch-$RUN_ID"
EV="/tmp/blood-docs-verify-evidence-$RUN_ID"
mkdir "$ROOT/docs" "$ROOT/dist"
cp docs/quickstart.md "$ROOT/docs/"
"$SCRIPT" drive page-help -- blood-docs build --help
grep -Fq 'build --page INPUT.md --out OUTPUT.html' "$EV/page-help.stdout"
"$SCRIPT" drive page-guide -- blood-docs build --page docs/quickstart.md --out dist/quickstart.html
test ! -s "$EV/page-guide.stdout"
test ! -s "$EV/page-guide.stderr"
cp "$ROOT/dist/quickstart.html" "$EV/"
"$SCRIPT" drive page-repeat -- blood-docs build --out dist/quickstart.html --page docs/quickstart.md
cmp "$ROOT/dist/quickstart.html" "$EV/quickstart.html"
"$SCRIPT" drive page-cases -- python3 - "$EV" <<'PY'
from pathlib import Path
import os, re, stat, subprocess, sys

assert __debug__ and os.geteuid() != 0
ev = Path(sys.argv[1])
guide = Path("dist/quickstart.html")
doc = guide.read_text(encoding="utf-8")
assert list(guide.parent.iterdir()) == [guide]
assert doc.count("<title>") == doc.count("<h1 ") == doc.count("<style>") == 1
assert "<title>Blood Docs Quickstart</title>" in doc
assert not re.search(r"<(script|link|img|iframe|object|embed|audio|video)\b|@import|url\(", doc, re.I)
ids = re.findall(r' id="([^"]+)"', doc)
assert len(ids) == len(set(ids))
links = re.findall(r' href="#([^"]+)"', doc)
assert {"café-notes", "check-the-result", "check-the-result-1"} <= set(links) <= set(ids)
print("guide", guide.stat().st_size, "bytes", ids, links)

def run(status, *args):
    command = [os.environ["BDOCS_BIN"], "build", *map(str, args)]
    result = subprocess.run(command, capture_output=True, timeout=15)
    print(command, result.returncode, result.stderr, flush=True)
    assert result.returncode == status and not result.stdout
    assert not status or result.stderr
    assert not list(Path(".").rglob("*.blood-tmp-*"))
    return result.stderr

src, dst = Path("note.md"), Path("note.html")
def build(status, source=src, target=dst):
    return run(status, "--page", source, "--out", target)

src.write_bytes(b"# First")
for args, reason in [
    (["--page"], b"--page needs a path"),
    (["--page", src], b"missing --out"),
    (["--page", src, "--out"], b"--out needs a path"),
    (["--page", src, "--page", src], b"--page was given more than once"),
    (["--out", dst, "--out", dst], b"--out was given more than once"),
    (["--page", "x.mdx", "--out", dst], b"'x.mdx' must end in lowercase '.md'"),
    (["--page", "x.markdown", "--out", dst], b"'x.markdown' must end in lowercase '.md'"),
    (["--page", "x.MD", "--out", dst], b"'x.MD' must end in lowercase '.md'"),
    (["--page", src, "--out", "x.htm"], b"'x.htm' must end in lowercase '.html'"),
    (["--page", "-x.md", "--out", dst], b"Write it as './-x.md'"),
    (["--page", src, "--out", "-x.html"], b"Write it as './-x.html'"),
    (["--site", src, "--out", dst], b"unknown option '--site'"),
    (["--page", src, "--out", dst, "extra"], b"unexpected argument 'extra'"),
]:
    error = run(2, *args)
    assert reason in error and b"Usage: blood-docs build" in error
assert not dst.exists()
build(0, src.absolute(), dst.absolute())
assert stat.S_IMODE(dst.stat().st_mode) == 0o600
old = dst.read_bytes()
assert b"<title>First</title>" in old and b"<nav" not in old
dst.chmod(0o400)
for data, reason in [
    (b"---\ntitle: unfinished", b"BD_FM_ERROR"),
    (b"---\ndraft: true\n---\n", b"draft"),
    (b"\xff", b"UTF-8"),
    (b"x" * 4194305, b"4194304"),
    (b"# A\n" * 2049, b"BD_CMP_HEADINGS_LIMIT"),
    (b"[x](a)\n\n" * 8193, b"incomplete link"),
    ((b"&" * 1000 + b"\n\n") * 1675, b"complete HTML document"),
]:
    src.write_bytes(data)
    assert reason in build(1)
    assert dst.read_bytes() == old and src.read_bytes() == data
    missing = Path("absent.html")
    assert reason in build(1, src, missing)
    assert not missing.exists()

# Measure the shell with one short final paragraph, then grow it byte by byte.
prefix = (b"&" * 1000 + b"\n\n") * 1670
src.write_bytes(prefix + b"x")
build(0)
limit = 8388608
exact = prefix + b"x" * (1 + limit - dst.stat().st_size)
src.write_bytes(exact)
build(0)
full = dst.read_bytes()
assert len(full) == limit and full.endswith(b"</html>\n")
src.write_bytes(exact + b"x")
assert b"complete HTML document" in build(1)
assert dst.read_bytes() == full
print("PASS exact 8 MiB and one-byte overflow")
dst.chmod(0o600)
dst.write_bytes(old)
dst.chmod(0o400)
src.write_bytes(b"# Second")
Path("sub").mkdir()
os.link(src, "alias.html")
os.symlink(src, "link.md")
os.symlink(dst, "link.html")
os.symlink("absent", "dangling.html")
os.mkfifo("pipe.md")
os.mkfifo("pipe.html")
Path("dir.md").mkdir()
Path("dir.html").mkdir()
for path, reason in [
    ("missing.md", "No such file"),
    ("link.md", "the source is a symbolic link"),
    ("dir.md", "the source is a directory"),
    ("pipe.md", "the source is a pipe, socket or device"),
]:
    error = build(1, path).decode()
    assert error.startswith(f"error: {path}: ") and reason in error
    assert dst.read_bytes() == old
for path, reason in [
    ("sub/../alias.html", "same file as the source"),
    ("link.html", "the output is a symbolic link"),
    ("dangling.html", "the output is a symbolic link"),
    ("pipe.html", "the output is a pipe, socket or device"),
    ("dir.html", "the output is a directory"),
    ("missing/out.html", "cannot write the output"),
]:
    error = build(1, src, path).decode()
    assert error.startswith(f"error: {path}: ") and reason in error
    assert src.read_bytes() == b"# Second" and dst.read_bytes() == old
assert src.samefile("alias.html") and not Path("missing").exists()
assert all(Path(p).is_symlink() for p in ["link.md", "link.html", "dangling.html"])
locked = Path("sub/no.html")
locked.write_bytes(old)
locked.parent.chmod(0o500)
try:
    build(1, src, locked)
    assert locked.read_bytes() == old
finally:
    locked.parent.chmod(0o700)
build(0, src, locked)
with dst.open("rb") as reader:
    build(0)
    assert reader.read() == old and b"<title>Second</title>" in dst.read_bytes()
assert stat.S_IMODE(dst.stat().st_mode) == 0o400

src.write_bytes(b"""---
title: '</title> & "text"'
description: '"><script>'
toc: false
---
## Hidden from contents

<script>raw</script>
""")
assert b"BD_MD_RAW_HTML" in build(0)
html = dst.read_bytes()
assert b"<nav" not in html and b"<script" not in html
assert b"&lt;/title&gt; &amp; &quot;text&quot;" in html and b"&quot;&gt;&lt;script&gt;" in html
src.write_bytes(b'---\ntitle: "a\\0b"\ndescription: "c\\0d"\n---\n## e\0f\n')
build(0)
html = dst.read_text(encoding="utf-8")
assert "\0" not in html and "<title>a\ufffdb</title>" in html
assert 'content="c\ufffdd"' in html and ">e\ufffdf</a>" in html
src.write_bytes(b'---\ndescription: "   "\n---\nText')
build(0)
assert b'name="description"' not in dst.read_bytes()
src.write_bytes(b"## Wide\n\n```sh\n" + b"x"*400 + b"\n```\n\n| A | B |\n| --- | --- |\n| " + b"W"*300 + b" | End |\n")
build(0)
(ev / "wide.html").write_bytes(dst.read_bytes())
print("PASS replacement, recovery, limits, paths, escaping and wide fixture")
PY
"$SCRIPT" drive page-names -- python3 - <<'PY'
import os, subprocess

os.mkdir("names")
os.chdir("names")
exe = os.fsencode(os.environ["BDOCS_BIN"])
good = "\ufffd".encode()

def files():
    return {
        os.path.join(base, name): open(os.path.join(base, name), "rb").read()
        for base, _, names in os.walk(b".") for name in names
    }

def run(status, *args):
    result = subprocess.run([exe, *args], capture_output=True, timeout=15)
    print(args, result.returncode, result.stderr, flush=True)
    assert result.returncode == status and not result.stdout
    return result.stderr

def put(path, data):
    with open(path, "wb") as f:
        f.write(data)

# Lookalikes hold U+FFFD, which is what a lossy decode of 0xff produces.
put(b"note.md", b"# Note")
os.mkdir(good)
put(good + b".md", b"# Lookalike")
put(good + b".html", b"KEEP")
put(good + b"/in.md", b"# Lookalike")
put(good + b"/out.html", b"KEEP")
try:
    put(b"\xff.md", b"# Real")
except OSError as error:
    print("filesystem refuses invalid UTF-8 names", error)
before = files()
failed = []
for label, source, target, position in [
    ("source", b"\xff.md", b"new.html", 3),
    ("output", b"note.md", b"\xff.html", 5),
    ("source directory", b"\xff/in.md", b"new.html", 3),
    ("output directory", b"note.md", b"\xff/out.html", 5),
]:
    try:
        error = run(2, b"build", b"--page", source, b"--out", target)
        assert b"argument %d is not valid UTF-8" % position in error
        assert files() == before
    except AssertionError:
        failed.append(label)
        for path in files().keys() - before.keys():
            os.unlink(path)
        for path, data in before.items():
            put(path, data)
assert not failed, failed
assert b"argument 1 is not valid UTF-8" in run(2, b"\xff")

# A name that really contains U+FFFD is an ordinary file.
run(0, b"build", b"--page", good + b"/in.md", b"--out", good + b".html")
assert b"<title>Lookalike</title>" in files()[b"./" + good + b".html"]
print("PASS invalid UTF-8 names refused, U+FFFD names accepted")
PY
)
```

Open the saved `quickstart.html` and `wide.html` offline with JavaScript disabled. Reload with network recording enabled and check for zero subresource requests and zero script elements. Tab to the skip link, toggle the contents with the keyboard, follow both “Check the result” links and “Café notes”, and check the back-to-top link. Copy the build command and compare with the source. At 320 px, 375 px and desktop widths in both color schemes, check visible focus and readable text. At 320 px, build a page titled `# Troubleshooting` and check that the word stays on one line. Each field name in the guide table should fit on one line. Verify that long code wraps and the wide table can scroll to the last cell without page-wide horizontal scrolling.

## Gotchas

- Run the full native suite in both default and release modes. Blood 0.0.23 refuses host effects and exhausts its VM allocation budget on the 8 MiB fixture. Both tests carry the `native` tag. After recording the unfiltered VM result, use `blood test --engine vm --skip-tag native` for the remaining cases, including the same document boundary on a smaller UTF-8 page.
- Run `blood test -k 'page build preserves'` for partial stage write, close and `rename_os` faults. The release journey also exercises real permission denial and keeps the old file open during replacement.
- Use an ordinary local filesystem with hard links, FIFOs and owner read/write access under the current umask. Keep directories stable. The CLI refuses final symlinks and traverses symlinked parents.
- The offline assertion applies to the guide. Authored Markdown can reference remote assets.
