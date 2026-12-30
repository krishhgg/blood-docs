# Site Builder

Turn a folder of compiled Markdown pages into one linked site. `bdocs.site` reads no files: you pass it the configuration, a summary of each page and the asset paths. `blood-docs build` does the reading and writing (see [build-site.md](build-site.md)). A small driver calls the package directly here, to show its routes, navigation and links as text.

## Sub-features

- Routes from `index.md`, `README.md`, nested folders, Unicode names and the frontmatter `slug`.
- Base path, clean or `.html` URLs, and locale and version prefixes.
- Drafts are never written. Hidden pages are written but kept out of navigation.
- Paths outside the content folder, and asset paths that name no file, are errors.
- Output collisions name both sources and point at the `slug` line when a slug caused them.
- A sidebar per locale and version, generated from folders or taken from the configuration.
- Breadcrumbs, previous and next pages, and an outline that follows `toc` and `toc_depth`.
- Broken pages, `#anchors` and assets, each with file, line and column. They are errors when `strict_links` is on.
- Lists of versions and languages that lead to the same page, or else to a start page, and a banner on the pages of a version.
- Links and image sources in compiled HTML rewritten to their final URLs.
- Finished pages that need no JavaScript: skip link, sidebar, breadcrumbs, outline, previous and next, footer, light and dark.
- One shared stylesheet with light and dark colors, named after its contents.
- A key per page that changes only when that page's output does.
- A benchmark that builds 10,000 pages in memory, times each stage and checks every page. It can also write those pages as a project folder.

## How to get to it (user POV)

Compile each page, keep `bdocs.site.PageSummary.from_page(page)` and release the page. Then call `bdocs.site.plan_site(config, summaries, assets)`. Each entry in `site.pages` has an `address` with its canonical `route`, the `href` to link to and the `output_path` to write. A draft has no address. `site.issues` lists the problems. Call `issue.locate(src)` with the source of `issue.page` to add the line and column.

Lay content out as `[locale/][version/]page.md`. The version folder is the version `id`. Pages outside those folders belong to the default locale and version. Defaults have no URL prefix unless the version sets a `path`, which then applies to every page of that version. A slug replaces the whole path below the prefixes.

Call `Lookup.new(site)` and `plan_navigation(config, site, summaries, lookup)` for the sidebars and each page's neighbours. A generated sidebar starts with the home page, then follows `sidebar_position` and then natural name order. A folder takes its label, link and position from its `index.md` or `README.md`. With `auto_sidebar` off, the configured groups are used instead. A listed page that does not exist fails the build when `strict_links` is on. Other locales and versions reuse the shared sidebar and leave out pages they do not have.

A listed path or a configured link may name a file (`guide.md`), a folder (`guide/`) or a route (`/guide`). `guide.md` and `guide/index.md` are never mixed up. A file name means that file, wherever a slug has moved it. A listed path first means the published page with exactly that path in this locale and version, so `b` is `b.md` and not `v2/b.md` beside it. A route means the page published there, and only without one the page that a slug moved away. A configured link looks in its own locale and version first, also for assets, and is refused when that locale or version has the page as a draft. An empty link, a draft, or an address of another host without `external = true` is refused. Sidebars stop at 64 levels, and a page below that is reported. Problems are in `nav.issues`, and `nav.has_errors()` says whether to stop.

**Relative links.** A link starts in the folder that its file lies in: `features` in `guide/index.md`, `guide/README.md` or `guide/intro.md` means `guide/features.md`. That is where a browser starts from `/guide/`, and what the author sees in the folder. Clean URLs, the base path, a slug, a version or a locale do not change it. Other tools make every page a folder, and text for them has links like `../basics/#a` in `guide/intro.md` for `/guide/basics/`. So a relative link that ends in `/` can also start at the page's own address, here `/guide/intro/`. The first page found counts:

1. from the folder, in the same version and language
2. from the address, in the same version and language
3. from the folder, in any version and language
4. from the address, in any version and language

So `../basics/` in `fr/intro.md` means `fr/basics.md` when there is one, and otherwise `basics.md`. A draft that is found this way is reported. An address is only compared with addresses: first with those of the published pages, then with those that files would give without their slug or `draft`, where the version and language with the longest matching prefix wins. So the folder `v2/` never stands for the address `/v2/` of another version. A link that climbs above the content folder names no file, so from a page with an address only steps 2 and 4 count. In steps 1 and 3 a page that a slug moved also has its new name in the folder of its version or language: `en/x.md` with `slug: /v1/setup` is `en/v1/setup` there. When `en/v1/setup.md` is published under its own name, it wins, also for a link from the version of `en/x.md`. Starting at the address needs clean URLs, because a browser at `/guide/intro.html` would not get there. A link that has no name left after its dots, like `./`, `../` or `x/../`, only ever means a folder, and a link that names a file with its ending always means that file. Without clean URLs `guide/` also finds `guide.html`, but only when no version or language publishes a folder `guide/` there. With a slash at the end a link means a page, also when its name looks like a file: `manual.pdf/` is `manual.pdf.md`.

**Links that start with `/`.** They are addresses. A configured link first looks in its own version and language, as said above: with `/v2/` as the address of `v1/`, `/v2/basics/` in the header is `v1/v2/basics.md` on the pages of `v1/`. After that, and in pages from the start, the page or file published there counts first, then the draft or moved page that would have that address, and only then a folder of that name. So `/v1/setup` finds `v1/setup.md` also when that version is published under `/old/`, but when `/v2/` is the address of `v1/`, `/v2/basics/` never leads to the folder `v2/` because `v1/basics.md` is a draft. When a folder has both `guide.md` and `guide/index.md`, `/guide/` means the second and `/guide` the first. The file with that very name comes before both, so without clean URLs `/LICENSE` is the file `LICENSE` and `/LICENSE.html` the page. When a version has `b.md` both in its own folder and outside it, and neither is published at the address, the one in the folder of the language counts first, then the one in the folder of the version.

Call `check_links(config, site, lookup, summaries)` for every link problem, or `check_page_links` for one page. Both return issues to pass through `locate`. For many issues on one page, use one `Locator`, which reads the source once. An image must point at an asset, never at a page, a heading or a folder. When it names a page, the message says so. A broken anchor names the heading that differs only in case, or else one that differs in `_` and `-`, so links to ids from before `_` was kept say where they lead now. An address that ends in `/`, `/.` or `/..` names a folder, also when a dot is written `%2e`, or the separator `\`, `%2f` or `%5c`, so it never opens a file of that name. `write_article(out, page, site, lookup)` copies a page's compiled HTML with its links rewritten, at the positions the compiler recorded in `html_start`. The compiled page itself keeps the links as written, so it stays valid when the base path, a slug or a prefix changes.

`Plan.new(config, summaries, assets)` does all of the above in one call. Then, for each page with an address, call `plan.render_page(i, page, out)` with one reused `html.Buffer` and write the result to `output_path`. Write `plan.stylesheet` too, and copy the assets. Colors and fonts in the theme must be plain CSS values. `url()`, an unknown function, an unclosed quote or bracket, or a character that could end the declaration is an error. A logo, favicon or stylesheet must name an asset or a web address. With only one logo set, both color schemes use it. `plan.issues` holds every problem except broken links, which come from `plan.link_issues(i)`. The plan never holds page HTML, so pages can be compiled, rendered and released one at a time.

To skip work on a rebuild, call `plan.replace_page(i, summary)` for a changed page. It returns `false` when the change reaches other pages, and then the site needs a new plan. `plan.shared` is a digest of everything that pages show besides their own content. Pass it to `Graph.set_site`, which decides what to render. `plan.linked_pages(i)` names the pages whose headings `plan.link_issues(i)` looks at. `plan.pack_part` and `Plan.from_parts` save a plan and read it back. The headings and links are not in it: `summary.pack_links` saves those of one page, and `plan.put_links(i, found)` gives them back.

A sidebar of up to 150 entries is fully open. A larger one opens only the sections around the current page, and a section of more than 80 pages shows 40 with links to the rest. A closed section links to its first page. A section with only outside links has no page to open it, so it stays open. On small screens the sidebar opens from the Menu button through the Popover API. Browsers without it list the pages after the text.

With more than one version or language, the header has a list for each, and on small screens the menu does. Two pages are the same page when their paths below the scope's folders give the same route, whatever their slugs are. An entry without the same page goes to that scope's home page, or else to its first page, and adds `Start page`. When a version has no pages in the reader's language, its entry goes to the default language and names it. A language without the reader's version goes to the default version in the same way. A scope that has no visible pages either way has no entry. A page never links to a hidden counterpart, unless it is hidden itself. Drafts never count. A site without versions and languages gets no extra markup or styles.

A version's `banner` is on each of its pages, as text. Without one, `deprecated = true` shows a standard sentence. It links to the same page in the default version, or else to the start page there, and names the language when that is another one. A blank `label` of a version or language counts as missing, and its `id` or `code` is shown.

Serve the output folder at the base path. The base path appears in links but not in file names.

## Driving it with verify-blood-docs.sh

Run this after launch and doctor, from the repository root.

```sh
(
set -eu
SKILL="$PWD/.cursor/skills/verify-blood-docs"
SCRIPT="$SKILL/scripts/verify-blood-docs.sh"
EV="/tmp/blood-docs-verify-evidence-${RUN_ID}"
"$SKILL/scripts/build-site-driver.sh" "/tmp/blood-docs-verify-scratch-${RUN_ID}/bin/site-driver"

"$SCRIPT" drive site-routes -- site-driver routes "$SKILL/fixtures/site"
diff "$SKILL/fixtures/site/expected/routes.txt" "$EV/site-routes.stdout"

"$SCRIPT" drive site-navigation -- site-driver navigation "$SKILL/fixtures/site"
diff "$SKILL/fixtures/site/expected/navigation.txt" "$EV/site-navigation.stdout"

"$SCRIPT" drive --expect-exit 1 site-collisions -- site-driver routes "$SKILL/fixtures/broken-site"
diff "$SKILL/fixtures/broken-site/expected/routes.txt" "$EV/site-collisions.stdout"

"$SCRIPT" drive --expect-exit 1 site-broken-sidebar -- site-driver navigation "$SKILL/fixtures/broken-site"
diff "$SKILL/fixtures/broken-site/expected/navigation.txt" "$EV/site-broken-sidebar.stdout"

"$SCRIPT" drive site-check -- site-driver check "$SKILL/fixtures/site"
test ! -s "$EV/site-check.stdout"

"$SCRIPT" drive --expect-exit 1 site-broken -- site-driver check "$SKILL/fixtures/broken-site"
diff "$SKILL/fixtures/broken-site/expected/check.txt" "$EV/site-broken.stdout"

"$SCRIPT" drive site-html -- site-driver html "$SKILL/fixtures/site"
diff "$SKILL/fixtures/site/expected/html.txt" "$EV/site-html.stdout"

# Fails if any finished page breaks the NoScripts policy.
"$SCRIPT" drive site-build -- site-driver build "$SKILL/fixtures/site" "$EV/site-out"
(cd "$EV/site-out" && find . -name '*.html' | sed 's|^\./||' | LC_ALL=C sort) > "$EV/site-html.txt"
sed -n 's|.* -> \(.*\.html\)$|\1|p' "$SKILL/fixtures/site/expected/routes.txt" | LC_ALL=C sort | diff - "$EV/site-html.txt"
test -z "$(grep -rl bdocs-switch "$EV/site-out")"

# Two versions and two languages. The same page has another name in 1.0, and the draft and the hidden page there are not linked.
"$SCRIPT" drive site-scopes -- site-driver build "$SKILL/fixtures/scoped-site" "$EV/scoped-out"
grep -q '<li><a href="/kestrel/v1/guides/writers/"><bdi>1.0 (long-term support)</bdi></a>' "$EV/scoped-out/guides/producers/index.html"
grep -q '<li><a href="/kestrel/v1/guides/writers/"><bdi>1.0 (long-term support)</bdi> <small>Start page</small></a>' "$EV/scoped-out/guides/streams/index.html"
grep -q 'not even for &lt;security&gt;.</bdi> <a href="/kestrel/quickstart/" lang="en" dir="ltr">Read this page in' "$EV/scoped-out/v1/quickstart/index.html"
test "$(cd "$EV/scoped-out" && grep -rl v1/internal/roadmap -- * | LC_ALL=C sort | tr '\n' ' ')" = 'internal/roadmap/index.html v1/internal/roadmap/index.html '
)
```

Then open the pages in Chromium. This needs Node and `playwright-core`. Without a browser, say so and skip it.

```sh
PLAYWRIGHT=/path/to/playwright-core CHROMIUM=/path/to/chromium \
  node .cursor/skills/verify-blood-docs/scripts/check-site.mjs \
  "/tmp/blood-docs-verify-evidence-${RUN_ID}/site-out" /kestrel "/tmp/blood-docs-verify-evidence-${RUN_ID}/site-shots"
PLAYWRIGHT=/path/to/playwright-core CHROMIUM=/path/to/chromium \
  node .cursor/skills/verify-blood-docs/scripts/check-site.mjs \
  "/tmp/blood-docs-verify-evidence-${RUN_ID}/scoped-out" /kestrel "/tmp/blood-docs-verify-evidence-${RUN_ID}/scoped-shots"
```

It turns JavaScript off and visits every page at 320, 768, 1024 and 1280 pixels in both color schemes. It fails on sideways page scroll, visible text below 4.5:1 contrast (counting transparency, and with the menu open), a request to another host, a console message, a dead link or anchor, a duplicate id, a footer that is not below the text, or a page without exactly one `h1`. It then uses only the keyboard to reach the skip link, outline and menu. In a site with versions it also opens each list on a page of the default version, of the old one and of the right-to-left language, checks it as above and follows an entry. It must report 80 switches. Then it opens each list at every 20 pixels from 320 to 1600, with and without the menu, and fails when one leaves the window. It also fails when a link is torn into pieces, which text in two directions can do. `fixtures/highlighted.html` stands in for highlighted code. Look at the screenshots too, because a page can pass and still look wrong.

Measure speed and memory when the planner, the shell or the compiler changes. Use a quiet machine and note its load before and after.

```sh
(
set -eu
SKILL="$PWD/.cursor/skills/verify-blood-docs"
SCRIPT="$SKILL/scripts/verify-blood-docs.sh"
EV="/tmp/blood-docs-verify-evidence-${RUN_ID}"
"$SKILL/scripts/build-site-driver.sh" "/tmp/blood-docs-verify-scratch-${RUN_ID}/bin/site-bench" site-bench
for workers in 1 4; do
  "$SCRIPT" drive "site-bench-$workers" -- site-bench 10000 "$workers" 7
  grep '^checksum' "$EV/site-bench-$workers.stdout" > "$EV/site-bench-$workers.sum"
done
cmp "$EV/site-bench-1.sum" "$EV/site-bench-4.sum"

# The same pages on disk, for measuring `blood-docs build`. A folder with anything in it is refused.
"$SCRIPT" drive site-bench-write -- site-bench write 1000 site-bench-project
test "$(find "/tmp/blood-docs-verify-scratch-${RUN_ID}/site-bench-project" -type f | wc -l)" -eq 1201
"$SCRIPT" drive --expect-exit 1 site-bench-write-again -- site-bench write 1000 site-bench-project
)
```

A run prints `PASS`, or `FAIL` with reasons and exit code 1. It times three things:

- A clean build.
- An edit of one page's text. Only that page may get a new key.
- An edit of one page's title. Every page gets a new key and is rendered again, although only a few change.

Each line shows the first run by itself, then the median, fastest and slowest of the other runs. The first clean build is the closest to what a command-line build does. The later clean builds use the edited pages, and the edited site stays in memory beside them. Stage medians come from different runs, so they do not add up to the median total.

**The pages.** `fixtures/site-bench/src/corpus.blood` writes them. Their sizes are those of the English Kubernetes docs: half are under 2.5 KB, one in twenty is over 50 KB, two in a thousand are over 150 KB, and the mean is 9.9 KB. The rest is chosen near what these repositories showed on 29 December 2026:

| | Benchmark | Kubernetes docs (`fc02bc0b`) | MDN (`b2fffe04`) | React docs (`3d9862bc`) |
|---|---|---|---|---|
| Pages | 10,000 | 1,792 | 14,826 | 227 |
| Mean page size | 9.9 KB | 9.4 KB | 4.2 KB | 17.8 KB |
| Share of code | 18% | 6% | 18% | 44% |
| Internal links per page | 11.3 | 5.3 | 13.0 | 11.6 |
| Headings per page | 9.3 | 7.3 | 7.3 | 12.2 |
| Headings that repeat an earlier one | 21% | 26% | 2% | none |
| Headings with inline code | 6% | 12% | 1% | 11% |
| Largest folder | 500 pages | 527 pages | one page per folder | 49 pages |
| Different words, as search counts them | 36,283 | 29,392 | 105,398 | 14,594 |
| Different words on a page, mean and median | 224 and 141 | 240 and 131 | 186 and 133 | 442 and 372 |
| Words on a page, mean and median | 1,599 and 353 | 1,504 and 290 | 605 and 318 | 2,701 and 1,396 |
| Words that only one page has | 52% | 53% | 56% | 52% |
| Text made of the 10, 100 and 1,000 most common words | 23, 58 and 88% | 20, 51 and 86% | 16, 41 and 76% | 13, 43 and 81% |

The code is JavaScript, YAML, shell, JSON and HTML. Nine pages in a hundred have a path outside ASCII, which none of the three has. The first row about words comes from the index of `pkg/search`. The other four come from one script that splits the Markdown in nearly the same way, for MDN on 10,000 pages picked at random. That script is not in the repository.

Sections, headings and compression were compared with the Kubernetes docs only:

| | Benchmark | Kubernetes docs |
|---|---|---|
| Words in a section: 10, 25, 50, 75, 90 and 95 in 100 have at most | 9, 23, 48, 147, 366, 498 | 2, 14, 42, 129, 288, 476 |
| Words in a section, mean | 121 | 125 |
| Sections per page, as search counts them | 10.3 | 8.3 |
| Words in a heading: mean, and 10, 50 and 90 in 100 have at most | 2.5; 1, 2, 5 | 2.7; 1, 2, 5 |
| Rarer words that two pages share: in one folder, anywhere | 8.4%, 0.8% | 7.5%, 0.8% |
| Pages with a title that another page has | none | 16% |
| Different words that start with a vowel | 22% | 22% |
| gzip makes Markdown smaller by a factor of | 3.1 | 4.3 |
| `search.bin` | 2.1 | 2.1 |
| Files with postings | 1.9 | 1.7 |
| Files with titles and headings | 2.6 | 4.3 |

gzip ran at level 6 on each file by itself. Markdown and the files with titles and headings compress worse than real ones. Made-up words form no common phrases. Kubernetes also has many pages made by a program, which repeat the same headings, such as "HTTP Request" and "Response", and long paths. So the benchmark is a bit harder than Kubernetes, also because it has more sections.

**Search is at its limit here.** The first file of the index, `search.bin`, has an estimated compressed size of 186,880 bytes. That is the number the limit is checked against, and a build warns from 180,000. The file itself has 398,085 bytes, and gzip at level 6 makes 185,886 of them. The estimate is on purpose a little too large: 0.5% more, rounded up to 64 bytes, and 64 more. With realistic text, today's format reaches the limit at 10,000 pages. The run prints the estimate.

The run fails when page sizes, the share of code or the number of internal links leave this shape. It also fails when `n` pages have fewer than `350 * sqrt(n)` or more than `385 * sqrt(n)` different words, or when that estimate is not between 170,000 and 200,000 bytes at 10,000 pages. The range keeps the text as it was measured. It does not say that this size is good.

`words.blood` makes up most of the words. Between them are common English words and fixed templates, and 36 little English words hold the sentences together. Nothing is copied from those sites. A common word is half as likely as one with half its rank, and rare words get rare faster than that, which gives as many words on one page only as real text has. Each page has its own words and uses some of them often. It shares an eighth of them with a group of 20 neighbours. About one word in twelve is a name: camelCase, snake_case, a flag, an error code, a dotted name or a word with accents. Names in code, headings, titles and links use the same words.

The pages are simpler than real ones in some ways:

- They have no raw HTML, no H1 and no H4 to H6. Headings are ASCII.
- There are only five code snippets, with other names and numbers each time.
- There is no text without spaces between words, such as Chinese, except in file names. No word has an apostrophe, and no made-up name has three or more parts.
- The sentences have no meaning, so they are of no use to judge ranking.
- Frontmatter is short and folders are at most two deep.

**The check.** It runs outside the clock and covers every page, not a sample. `expect.blood` works out what a page must be from the corpus and never calls `bdocs.site`. The colored HTML of the five code snippets is written out in `blocks.blood`.

- Every byte of every finished page is compared, and so is its output path. This is repeated after the text edits and after each title edit.
- So is every field that the compiler and the summary give for each page, with the table of contents and the hashes. The hash of the compile options is named in `OPTIONS_HASH`.
- The stylesheet must be the one named in `STYLESHEET`. Its name holds the hash of its contents.
- After an edit, every page that kept its key must have kept its content.
- A clean build of the edited site must equal what the edits led to.

A site without mistakes cannot show that a stage looked at every page. `faults.blood` therefore changes all pages:

| Change | What must follow |
|---|---|
| Break every internal link and image of every page, and repeat one broken link | One error for each, with its code, file, line and column. The timed check must count the same number |
| Give every second page the address of the page before it, in other case and with other accents | One error for each pair |
| Put a file where each page needs a folder | One error for each page and folder in the way |
| Hide the outline of every page, which leaves its compiled HTML alone | A new key for every page |
| Change one page's title, address or place, one image or the edit link | A new key for every page whose HTML changes |
| Put a script on every page | No page may be published |

The last but one needs a new plan for each try. Seven pages at the start, in the middle and at the end, three images and the edit link are tried against the whole site. After that, 1,000 pages are each tried against themselves, their neighbours, a page of the same folder and a page that links to them. A site of 10,000 pages does that for 100 of them, spread over the site. So run 1,000 pages too when you change how keys are made.

Today each of these changes gives every page a new key, also where its HTML stays the same. That costs time but leaves no page out of date, so it does not fail. The run prints the new keys beside the pages that changed.

When the markup of the shell changes, update `page_problem` and, for everything after the article, `page_end`. When the theme changes, run its tests and the browser check, then update `STYLESHEET`. When the compile options or the compiler version change, update `OPTIONS_HASH`. When the highlighter changes, update the snippets in `blocks.blood` and read the difference.

## Gotchas

- The lists of versions and languages stay open until they are closed or the other one opens. Closing them with Escape or a click elsewhere would need JavaScript.
- `versions.current_label` is read and not shown. The lists use each version's `label`.
- The benchmark's times leave out finding, reading and writing files. It keeps all compiled pages in memory.
- `Plan.new` builds the `Site`, `Lookup` and navigation itself. The benchmark times those three again right after a build, so do not add them to the total. The rest of `Plan.new` is the stylesheet, the shells and the hash of what pages share.
- After an edit, the old plan's summaries move into the new plan, which only a program that keeps running can do. Freeing the old plan and page is on its own line outside the total. A program that starts again for each edit must also load what it saved.
- The timed render keeps only the length of each page. The check compares that length and does the hashing.
- Memory is what the system counts as resident, on Linux only. It includes the Markdown and freed memory that the allocator keeps, so an edit can seem to need almost none. The process needs more later, when the check holds a second build.
- `site-bench write` writes the pages as they are before any edit.
- `site-driver` compiles without colors. `site-bench` compiles with them, as a site with default settings does.
- The driver is built in a temporary copy of the workspace with one extra package. Nothing in the repository depends on it.
- `RoutePath.to_output_rel_path` would include a base path if the route had one. The site builder adds the base path to links only.
- Two outputs that differ only in case, or in how an accent is encoded, are an error on every system. Default macOS and Windows disks would keep only one of them.
- `pkg/site/src/path_key_tables.blood` is generated. To move to a newer Unicode version, run `python3 tools/unicode_tables.py` in `pkg/site` with a Python that has it.
- The compiler records the block around a link, not the link itself. `locate` searches that block for the destination. A reference link, or one written with escapes, is reported at the start of its block. A copy of the same link inside a code span earlier in the block can take its place.
- The compiler resolves a relative link from the folder of its file. From `guides/index.md`, both `setup.md` and `setup` mean `/guides/setup`. The site builder adds the other ways to read a link that ends in `/`.
- The compiler puts each Markdown table in `<div class="bdocs-scroll">`, so a wide table scrolls and the page does not. A table written as raw HTML gets no wrapper.
- Wide code blocks scroll by keyboard only where the browser makes scroll areas focusable, as Chromium and Firefox do.
- `theme.preset` accepts only `default`, and `dark_mode = "toggle"` follows the system setting. Both warn.
- Links inside raw HTML are not in the compiler's link list. They are neither checked nor rewritten, so write them as final URLs with the base path.
