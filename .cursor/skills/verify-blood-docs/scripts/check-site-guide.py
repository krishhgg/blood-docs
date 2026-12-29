"""Follows docs/site-guide.md word for word in an empty folder. Takes the guide and the folder."""
import os, re, subprocess, sys
from pathlib import Path

guide, folder = Path(sys.argv[1]).read_text(encoding="utf-8"), Path(sys.argv[2])
folder.mkdir()
bin_dir = folder.resolve() / "bin"
bin_dir.mkdir()
(bin_dir / "blood-docs").symlink_to(os.environ["BDOCS_BIN"])
work = folder / "work"
work.mkdir()
env = {**os.environ, "PATH": f"{bin_dir}:{os.environ['PATH']}"}

blocks = re.findall(r"^```(sh|text)\n(.*?)^```$", guide, re.M | re.S)
assert blocks and guide.count("\n```") == 2 * len(blocks), "a block is neither sh nor text"
where, links = work.resolve(), 0
for i, (kind, text) in enumerate(blocks):
    if kind == "text":
        continue
    # The guide goes on in the folder where the last block ended.
    script = f"{text}status=$?\npwd > '{folder.resolve()}/where'\nexit $status\n"
    done = subprocess.run(["bash", "-c", script], cwd=where, env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=60)
    where = (folder / "where").read_text().strip()
    print(text, done.stdout, sep="\n", flush=True)
    if i + 1 < len(blocks) and blocks[i + 1][0] == "text":
        assert done.stdout == blocks[i + 1][1], f"expected:\n{blocks[i + 1][1]}"
    else:
        assert done.returncode == 0 and "error" not in done.stdout and "warning" not in done.stdout
    # What the guide publishes under a path must work there: every address leads to a file.
    public = Path(where) / "public"
    for page in public.rglob("*.html"):
        for link in re.findall(r'(?:href|src)="(/[^"#]*)', page.read_text(encoding="utf-8")):
            target = public / link[1:]
            assert (target / "index.html" if link.endswith("/") else target).is_file(), f"{page}: {link}"
            links += 1
assert links > 50, "the published site was not checked"
print("PASS", len(blocks), "blocks and", links, "links")
