"""Follows docs/site-guide.md word for word in an empty folder, and builds every example of docs/reference.md.

Takes the folder with both pages and the empty folder."""
import html, os, re, subprocess, sys
from pathlib import Path
from urllib.parse import unquote

docs, folder = Path(sys.argv[1]), Path(sys.argv[2])
guide, reference = ((docs / name).read_text(encoding="utf-8") for name in ("site-guide.md", "reference.md"))
folder.mkdir()
bin_dir = folder.resolve() / "bin"
bin_dir.mkdir()
(bin_dir / "blood-docs").symlink_to(os.environ["BDOCS_BIN"])
work = folder / "work"
work.mkdir()
env = {**os.environ, "PATH": f"{bin_dir}:{os.environ['PATH']}"}

blocks = re.findall(r"^```(sh|text)\n(.*?)^```$", guide, re.M | re.S)
assert blocks and guide.count("\n```") == 2 * len(blocks), "a block is neither sh nor text"
where, links, ids = work.resolve(), 0, 0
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
    # What the guide publishes under a path must work there: every address leads to a file, and to an id in it.
    public = Path(where) / "public"
    for page in public.rglob("*.html"):
        for link in re.findall(r'\s(?:href|src)="([^"]*)"', page.read_text(encoding="utf-8")):
            if re.match(r"[a-z]+:", link):
                continue
            path, _, heading = html.unescape(link).partition("#")
            assert path.startswith("/") or not path, f"{page}: {link}"
            target = public / unquote(path)[1:] if path else page
            target = target / "index.html" if path.endswith("/") else target
            assert target.is_file(), f"{page}: {link}"
            if "#" in link:
                assert f' id="{html.escape(unquote(heading))}"' in target.read_text(encoding="utf-8"), f"{page}: {link}"
                ids += 1
            links += 1
assert links > 50 and ids > 5, "the published site was not checked"
# Every example of the reference, in a project that has the files it names.
examples = re.findall(r"^```toml\n(.*?)^```$", reference, re.M | re.S)
frontmatter = re.search(r"^```yaml\n(.*?)^```$", reference, re.M | re.S)[1]
fence = re.search(r"```` (```js .*?) ````", reference)[1]
send = f"# Send\n\n[a](install.md) [b](install) [c](/guides/install) [d](../install/) [m](../all-fields.md) [m](send-a-message)\n\n{fence}\n" + "let a = 1;\n" * 6 + "```\n"
files = {name: "# Page\n" for name in ("index.md", "faq.md", "changes.md", "guides/install.md", "guides/limits.md", "v1/index.md", "v1/guides/install.md", "ar/index.md", "ar/guides/install.md")}
files["v1/index.md"] += "\n[f](guides/install.md) [r](/guides/install)\n"
files |= {"guides/send.md": send, "all-fields.md": f"---\n{frontmatter}---\n# Page\n", "styles/extra.css": "", "images/logo.svg": "<svg/>", "images/logo-dark.svg": "<svg/>", "images/icon.svg": "<svg/>"}
for i, example in enumerate(examples):
    project = folder / f"example-{i}"
    settings = dict(re.findall(r'^(src_dir|out_dir) = "(.*)"$', example, re.M))
    for name, text in files.items():
        path = project / settings.get("src_dir", "docs") / name
        path.parent.mkdir(parents=True, exist_ok=True)
        # Only an address that ends in a slash can be a folder for links.
        path.write_text(text.replace(" [d](../install/)", "") if "clean_urls = false" in example else text)
    (project / "blood-docs.toml").write_text(example, encoding="utf-8")
    done = subprocess.run([os.environ["BDOCS_BIN"], "build", project], text=True, capture_output=True, timeout=60)
    assert done.returncode == 0 and not done.stderr, f"{example}\n{done.stderr}"
    out = project / settings.get("out_dir", "dist")
    page = next(p for p in out.rglob("*.html") if p.parts[-3:-1] == ("guides", "send") or p.name == "send.html").read_text(encoding="utf-8")
    assert len(set(re.findall(r'<a href="([^"]*)">[abcd]</a>', page))) == 1, "the four links differ"
    assert len(set(re.findall(r'<a href="([^"]*)">m</a>', page))) == 1, "a page with a slug has two addresses"
    if 'path = "old"' in example:
        old = (out / "old/index.html").read_text(encoding="utf-8")
        assert '<a href="/old/guides/install/">f</a> <a href="/guides/install/">r</a>' in old
    if "syntax_highlight" in example:
        assert "<figcaption>send.js</figcaption>" in page and page.count("bdocs-line-hl") == 4 and "bdocs-numbered" in page
assert len(examples) == 7
# Broken links stop the build, or with `strict_links = false` warn. Then a menu leaves them out, and a page keeps them.
project = folder / "broken"
(project / "docs").mkdir(parents=True)
(project / "docs/index.md").write_text("# Page\n\n[gone](gone.md)\n")
menu = '[[nav.sidebar]]\ntitle = "S"\nitems = ["index", "lost", { label = "blog", href = "/blog", external = false }]\n[nav]\n'
menu += "".join(f'{place}_links = [{{ label = "blog {place}", href = "/blog" }}]\n' for place in ("header", "footer"))
for strict in (True, False):
    (project / "blood-docs.toml").write_text(f"{menu}[markdown]\nstrict_links = {str(strict).lower()}\n")
    done = subprocess.run([os.environ["BDOCS_BIN"], "build", project], text=True, capture_output=True, timeout=60)
    assert done.returncode == strict and done.stderr.count("error: " if strict else "warning: ") == 5, done.stderr
page = (project / "dist/index.html").read_text(encoding="utf-8")
assert '<a href="gone.md">gone</a>' in page and "blog" not in page and "lost" not in page
print("PASS", len(examples), "examples")
print("PASS", len(blocks), "blocks,", links, "links and", ids, "ids")
