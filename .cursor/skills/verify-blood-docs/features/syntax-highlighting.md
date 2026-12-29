# Syntax Highlighting

Color fenced code at build time, with titles, highlighted lines and line numbers. Pages carry only HTML and CSS classes, so readers download no JavaScript for it.

## Sub-features

- Token spans from Blood's `syntax` package, for these fence languages in any letter case:
  - JavaScript and TypeScript: `js`, `jsx`, `mjs`, `cjs`, `ts`, `tsx`, `mts`, `cts`, `javascript`, `typescript`
  - `blood`, `rust`, `rs`, `swift`, `kotlin`, `kt`, `kts`
  - `python`, `python3`, `py`, `py3`
  - Shell: `bash`, `sh`, `zsh`, `ksh`, `fish`, `shell`, `console`
  - C, C++ and Objective-C: `c`, `h`, `cc`, `cpp`, `cxx`, `c++`, `hpp`, `hxx`, `m`, `mm`, `objc`, `obj-c`, `objectivec`, `objective-c`
  - SQL: `sql`, `mysql`, `plsql`, `tsql`, `sqlite`, `sqlite3`, `postgres`, `postgresql`
  - `json`, `jsonc`, `json5`, `yaml`, `yml`, `toml`, `diff`, `patch`, `udiff`
  - `generic`, for simple coloring of anything else
- Any other language, including `html`, `css`, `go` and `java`, stays plain escaped code with its `language-` class.
- Fence settings after the language, in any order: `title="x.js"` or `filename="x.js"`, `{2}` or `{1,3-5}`, `highlight={2}`, and `showLineNumbers`. Only `{…}` can follow a word without a space, as in `js{2}`. An unknown or malformed setting is skipped with all that is glued after it, so nothing inside it takes effect. An unclosed quote or brace takes the rest of the line with it. A blank title is ignored.
- `line_numbers` numbers every block on the page.
- Removing the tags gives back exactly the escaped code, for every language and fence style.
- An output limit reached inside a block never leaves part of its code on the page.

| Part | HTML |
| --- | --- |
| Block | `<pre class="bdocs-code"><code class="language-js">…</code></pre>` |
| Title | The block inside `<figure class="bdocs-figure"><figcaption>x.js</figcaption>…</figure>` |
| Line numbers | `bdocs-numbered` on the `pre`. CSS counters draw the numbers. |
| Lines | `<span class="bdocs-line">`, plus `bdocs-line-hl` when highlighted. Present only in blocks with numbers or highlighted lines. |
| Tokens | `tok-kw`, `tok-str`, `tok-cmt`, `tok-num`, `tok-ty`, `tok-fn`, `tok-prop`, `tok-param`, `tok-const`, `tok-add`, `tok-del`, `tok-info`. Punctuation, operators and variables have no span. |

## How to get to it (user POV)

`blood-docs build` colours code by default. `syntax_highlight` and `line_numbers` under `[markdown]` change that for a site. In the compiler API, set `syntax_highlight: true` in `bdocs.compiler.CompileOptions`, and optionally `line_numbers: true`. Both default to false. `CompileOptions.from_markdown_config(config, dialect)` takes them from a site's `[markdown]` settings. `bdocs-bench --compiler --highlight` measures it.

## Driving it with verify-blood-docs.sh

After launch and doctor, run this from the repository root. It builds a release program that compiles pages from standard input, then compares its HTML with literal code in the script.

```sh
(
set -eu
SCRIPT=.cursor/skills/verify-blood-docs/scripts/verify-blood-docs.sh
SCRATCH="/tmp/blood-docs-verify-scratch-${RUN_ID}"
stage=$(mktemp -d "$PWD/.verify-stage.XXXXXX")
trap 'rm -rf -- "$stage"' EXIT
"$SCRIPT" stage "$stage"
cat > "$stage/pkg/bench/src/verify_highlight.blood" <<'BLOOD'
namespace bdocs.bench

// A record separator ends each page, in both directions.
pub fn main() -> u8 {
    provide { std.sys.SystemEnv, std.sys.SystemStdio } {
        let args = std.os.args()
        let mode = if args.is_empty() { "off" } else { args[0u64].clone() }
        let options = bdocs.compiler.CompileOptions {
            syntax_highlight: mode != "off", line_numbers: mode == "numbers",
        }
        let .Some(raw) = (try std.sys.Stdio.read_all_bytes(16_777_216u64)).ok() else { return 3u8 }
        let .Some(all) = (try raw.to_str()).ok() else { return 3u8 }
        let worker = bdocs.compiler.MarkdownCompiler.new()
        for src in all.split("\u{1E}") {
            let page = worker.compile_page("docs/page.md", src, options)
            if !page.diagnostics.is_empty() { return 4u8 }
            if !bdocs.compiler.is_strict_zero_js_html(page.html) { return 5u8 }
            let wrote = try std.sys.Stdio.write_out("${page.html}\u{1E}")
            if wrote is .Err(_) { return 6u8 }
        }
    }
    0u8
}
BLOOD
(cd "$stage" && "${BLOOD_BIN:-blood}" build bdocs.bench.main --release -o ./verify-highlight)
mv "$stage/verify-highlight" "$SCRATCH/bin/"
cat > "$SCRATCH/check_highlight.py" <<'PY'
import html, re, subprocess

NASTY = '</script><img onerror=1>\nlet s = "<b>&amp;"; // é \'q\'\n\n\tif (a<b && c>d) return `x`\n'
ADDED = '+ added "x" 1\n'
LONG = 'let a = "</script>" + ' * 9000 + '1\nend()\n'
SUPPORTED = "js jsx ts tsx python bash json rust blood swift kotlin c yaml toml sql diff".split()
PLAIN = "html css go java what".split()
# Name, Markdown, exact code, language class, title, highlighted lines, numbered.
CASES = [
    ("plain", "```js\nlet a\n```\n", "let a\n", "js", None, [], False),
    ("glued range", "```js{2}\nlet a\nb\n```\n", "let a\nb\n", "js", None, [2], False),
    ("ranges", "```js {1,3-5}\n1\n2\n3\n4\n5\n6\n```\n", "1\n2\n3\n4\n5\n6\n", "js", None, [1, 3, 4, 5], False),
    ("highlight=", "```js highlight={2}\nlet a\nb\n```\n", "let a\nb\n", "js", None, [2], False),
    ("title", '```js title="x.js"\nlet a\n```\n', "let a\n", "js", "x.js", [], False),
    ("filename", '```js filename="<a>&.js" {1}\nlet a\n```\n', "let a\n", "js", "<a>&.js", [1], False),
    ("numbers", "```js showLineNumbers\nlet a\n\nb\n```\n", "let a\n\nb\n", "js", None, [], True),
    ("tilde", "~~~ts\n```\n~~~\n", "```\n", "ts", None, [], False),
    ("nested", "````md\n```js\nlet a\n```\n````\n", "```js\nlet a\n```\n", "md", None, [], False),
    ("unclosed", "```js\nlet a = '<", "let a = '<\n", "js", None, [], False),
    ("no language", "```\n<a>\n```\n", "<a>\n", None, None, [], False),
    ("list", "- x\n\n  ```js {2}\n  let a\n    b\n  ```\n", "let a\n  b\n", "js", None, [2], False),
    ("quote", "> ```js\n> /* a\n> b */ c\n> ```\n", "/* a\nb */ c\n", "js", None, [], False),
    ("long line", f"```js\n{LONG}```\n", LONG, "js", None, [], False),
] + [(f"skipped {i}", f"```js {bad}\nlet a\nb\n```\n", "let a\nb\n", "js", None, [], False) for i, bad in enumerate([
    "{0} {3-1}", 'title="open {2} showLineNumbers', "{1, showLineNumbers }", '{1, title="x" }', "{1,{2}}",
    "foo=bar{2}", "highlight=bar{2}", "showLineNumbers=1{2}", 'title="  "',
])] + [(f"payload {l}", f"```{l} {{2}}\n{ADDED}{NASTY}```\n", ADDED + NASTY, l, None, [2], False) for l in SUPPORTED + PLAIN]
CLASSES = {"tok-" + c for c in "kw str cmt num ty fn prop param const add del info".split()}
CLASSES |= {"bdocs-line", "bdocs-line bdocs-line-hl"}


def compile_pages(mode):
    done = subprocess.run(["verify-highlight", mode], input="\x1e".join(c[1] for c in CASES).encode(),
                          stdout=subprocess.PIPE, check=True)
    pages = done.stdout.decode().split("\x1e")
    assert pages.pop() == "" and len(pages) == len(CASES)
    return pages


def code_of(page):
    (found,) = re.findall(r"<code[^>]*>(.*?)</code>", page, re.S)
    return found


off = compile_pages("off")
for mode in ("on", "numbers"):
    for (name, _, code, lang, title, marked, numbered), page, plain in zip(CASES, compile_pages(mode), off):
        numbered = numbered or mode == "numbers"
        inner = code_of(page)
        text = re.sub(r"<[^>]*>", "", inner)
        assert text == code_of(plain) and html.unescape(text) == code, (mode, name, "text")
        assert set(re.findall(r'<span class="([^"]*)">', inner)) <= CLASSES, (mode, name, "classes")
        assert re.sub(r'<span class="[^"]*">|</span>', "", inner) == text, (mode, name, "tags")
        assert inner.count("<span ") == inner.count("</span>"), (mode, name, "balance")
        tokens = len(re.findall('class="tok-', inner))
        assert (tokens > 0) == (lang in SUPPORTED), (mode, name, "tokens")
        assert name != "long line" or 'class="tok-' not in inner.split("\n")[0], (mode, name, "long line")
        pre = '<pre class="bdocs-code%s"><code%s>' % (
            " bdocs-numbered" if numbered else "", f' class="language-{lang}"' if lang else "")
        assert page.count(pre) == 1, (mode, name, "block")
        opened = '<figure class="bdocs-figure"><figcaption>'
        if title is None:
            assert "<figure" not in page, (mode, name, "figure")
        else:
            assert opened + html.escape(title) + "</figcaption>" + pre in page, (mode, name, "figure")
            assert "</code></pre></figure>" in page, (mode, name, "figure end")
        lines = re.findall(r'<span class="(bdocs-line[^"]*)">', inner)
        assert len(lines) == (code.count("\n") if numbered or marked else 0), (mode, name, "lines")
        assert [i for i, c in enumerate(lines, 1) if c.endswith("-hl")] == marked, (mode, name, "marked")
print(f"PASS {len(CASES)} pages, two modes")
PY
"$SCRIPT" drive syntax-highlighting -- python3 check_highlight.py
grep -Fxq 'PASS 44 pages, two modes' "/tmp/blood-docs-verify-evidence-${RUN_ID}/syntax-highlighting.stdout"
)
```

Run the [formal check](../../verify-blood-docs-formal/SKILL.md) for output limits inside a block.

## Gotchas

- The program exits 4 for any diagnostic and 5 when a page fails `is_strict_zero_js_html`.
- With highlighting off, `js{2}` still yields the class `language-js2` and all settings are ignored, including `line_numbers`.
- Each `bdocs-line` span contains its own newline so copied text keeps it. `display: block` gives a full-width line without doubling the break, because the newline ends the box.
- A line over 16,384 bytes has no token spans. Later lines are colored again. A string or comment that was open before the long line is still open after it, but one that opens or closes inside it goes unnoticed.
- Neighboring tokens of one class share a span. Blanks between them can sit inside it.
- The title joins `plain_text`, so search can find it.
